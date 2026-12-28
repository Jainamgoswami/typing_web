from datetime import date, datetime
from functools import wraps
from flask import Blueprint, current_app, render_template, request, redirect, url_for, flash, abort, session
from flask_login import login_required, current_user, login_user
from ..extensions import db
from ..models import User, TypingPassage, Lesson, DailyChallenge, Achievement, TestResult, PracticeExercise
from ..services.paragraph_service import normalize_difficulty, normalize_language
from ..services.security import is_owner_admin, rate_limit

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        # Two independent checks: owner identity AND a separate admin sign-in session.
        if not is_owner_admin(current_user) or not session.get("admin_authorized"):
            abort(403)
        return fn(*args, **kwargs)
    return wrapper


@admin_bp.route("/login", methods=["GET", "POST"])
@rate_limit(8, 300)
def admin_login():
    """Separate owner-only sign-in; normal sign-up accounts can never reach the panel."""
    owner_email = (current_app.config.get("OWNER_EMAIL") or "").strip().lower()
    if current_user.is_authenticated and is_owner_admin(current_user) and session.get("admin_authorized"):
        return redirect(url_for("admin.index"))
    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip().lower()
        password = request.form.get("password") or ""
        user = User.query.filter((User.email == identifier) | (User.username == identifier)).first()
        if (
            not user
            or not owner_email
            or (user.email or "").strip().lower() != owner_email
            or not user.check_password(password)
            or not user.is_active_account
        ):
            flash("Invalid admin credentials.", "danger")
            return render_template("admin/login.html"), 401
        if not user.is_admin:
            user.is_admin = True
            db.session.commit()
        login_user(user)
        session["admin_authorized"] = True
        session.permanent = False  # admin session ends when the browser closes
        flash("Admin session started.", "success")
        return redirect(url_for("admin.index"))
    return render_template("admin/login.html")


@admin_bp.route("/logout")
def admin_logout():
    session.pop("admin_authorized", None)
    flash("Admin session ended.", "info")
    return redirect(url_for("main.home"))


@admin_bp.route("/")
@admin_required
def index():
    stats = {
        "total_users": User.query.count(),
        "active_users": User.query.filter_by(is_active_account=True).count(),
        "total_tests": TestResult.query.count(),
        "total_passages": TypingPassage.query.count(),
        "total_lessons": Lesson.query.count(),
        "total_challenges": DailyChallenge.query.count(),
    }
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_tests = TestResult.query.order_by(TestResult.created_at.desc()).limit(10).all()
    return render_template("admin/index.html", stats=stats, recent_users=recent_users, recent_tests=recent_tests)


# ---- Users ----
@admin_bp.route("/users")
@admin_required
def users():
    q = (request.args.get("q") or "").strip()
    query = User.query
    if q:
        like = f"%{q}%"
        query = query.filter((User.username.ilike(like)) | (User.email.ilike(like)) | (User.full_name.ilike(like)))
    users = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users, q=q)


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@admin_required
def toggle_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot deactivate your own account.", "warning")
        return redirect(url_for("admin.users"))
    user.is_active_account = not user.is_active_account
    db.session.commit()
    flash("User status updated.", "success")
    return redirect(url_for("admin.users"))


# ---- Passages ----
@admin_bp.route("/passages")
@admin_required
def passages():
    difficulty = (request.args.get("difficulty") or "").strip().lower()
    language = (request.args.get("language") or "").strip().lower()
    q = TypingPassage.query
    if difficulty:
        q = q.filter_by(difficulty=difficulty)
    if language:
        q = q.filter_by(language=language)
    passages = q.order_by(TypingPassage.created_at.desc()).all()
    return render_template("admin/passages.html", passages=passages, difficulty=difficulty, language=language)


@admin_bp.route("/passages/new", methods=["GET", "POST"])
@admin_required
def passage_new():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        text = (request.form.get("text") or "").strip()
        difficulty = normalize_difficulty(request.form.get("difficulty", "easy"))
        language = normalize_language(request.form.get("language", "english"))
        category = (request.form.get("category") or "General").strip()
        if not title or not text:
            flash("Title and text are required.", "danger")
            return render_template("admin/passage_form.html", passage=None)
        p = TypingPassage(
            title=title, text=text, difficulty=difficulty, language=language, category=category,
            word_count=len(text.split()), char_count=len(text), is_active=True
        )
        db.session.add(p)
        db.session.commit()
        flash("Passage created.", "success")
        return redirect(url_for("admin.passages"))
    return render_template("admin/passage_form.html", passage=None)


@admin_bp.route("/passages/<int:passage_id>/edit", methods=["GET", "POST"])
@admin_required
def passage_edit(passage_id):
    passage = TypingPassage.query.get_or_404(passage_id)
    if request.method == "POST":
        passage.title = (request.form.get("title") or passage.title).strip()
        passage.text = (request.form.get("text") or passage.text).strip()
        passage.difficulty = normalize_difficulty(request.form.get("difficulty", passage.difficulty))
        passage.language = normalize_language(request.form.get("language", passage.language))
        passage.category = (request.form.get("category") or passage.category).strip()
        passage.is_active = request.form.get("is_active") == "on"
        passage.word_count = len(passage.text.split())
        passage.char_count = len(passage.text)
        db.session.commit()
        flash("Passage updated.", "success")
        return redirect(url_for("admin.passages"))
    return render_template("admin/passage_form.html", passage=passage)


@admin_bp.route("/passages/<int:passage_id>/delete", methods=["POST"])
@admin_required
def passage_delete(passage_id):
    passage = TypingPassage.query.get_or_404(passage_id)
    db.session.delete(passage)
    db.session.commit()
    flash("Passage deleted.", "success")
    return redirect(url_for("admin.passages"))


# ---- Lessons ----
@admin_bp.route("/lessons")
@admin_required
def lessons():
    lessons = Lesson.query.order_by(Lesson.order_index.asc(), Lesson.id.asc()).all()
    return render_template("admin/lessons.html", lessons=lessons)


@admin_bp.route("/lessons/new", methods=["GET", "POST"])
@admin_required
def lesson_new():
    if request.method == "POST":
        lesson = Lesson(
            title=(request.form.get("title") or "").strip(),
            slug=(request.form.get("slug") or "").strip().lower().replace(" ", "-"),
            description=(request.form.get("description") or "").strip(),
            content=(request.form.get("content") or "").strip(),
            lesson_type=(request.form.get("lesson_type") or "lesson").strip(),
            difficulty=normalize_difficulty(request.form.get("difficulty", "easy")),
            order_index=int(request.form.get("order_index") or 0),
            practice_text=(request.form.get("practice_text") or "").strip() or None,
            estimated_minutes=int(request.form.get("estimated_minutes") or 5),
            is_published=request.form.get("is_published") == "on",
        )
        if not lesson.title or not lesson.slug or not lesson.content:
            flash("Title, slug, and content are required.", "danger")
            return render_template("admin/lesson_form.html", lesson=None)
        db.session.add(lesson)
        db.session.commit()
        flash("Lesson created.", "success")
        return redirect(url_for("admin.lessons"))
    return render_template("admin/lesson_form.html", lesson=None)


@admin_bp.route("/lessons/<int:lesson_id>/edit", methods=["GET", "POST"])
@admin_required
def lesson_edit(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    if request.method == "POST":
        lesson.title = (request.form.get("title") or lesson.title).strip()
        lesson.slug = (request.form.get("slug") or lesson.slug).strip().lower().replace(" ", "-")
        lesson.description = (request.form.get("description") or lesson.description).strip()
        lesson.content = (request.form.get("content") or lesson.content).strip()
        lesson.lesson_type = (request.form.get("lesson_type") or lesson.lesson_type).strip()
        lesson.difficulty = normalize_difficulty(request.form.get("difficulty", lesson.difficulty))
        lesson.order_index = int(request.form.get("order_index") or lesson.order_index)
        lesson.practice_text = (request.form.get("practice_text") or "").strip() or None
        lesson.estimated_minutes = int(request.form.get("estimated_minutes") or lesson.estimated_minutes)
        lesson.is_published = request.form.get("is_published") == "on"
        db.session.commit()
        flash("Lesson updated.", "success")
        return redirect(url_for("admin.lessons"))
    return render_template("admin/lesson_form.html", lesson=lesson)


@admin_bp.route("/lessons/<int:lesson_id>/delete", methods=["POST"])
@admin_required
def lesson_delete(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    db.session.delete(lesson)
    db.session.commit()
    flash("Lesson deleted.", "success")
    return redirect(url_for("admin.lessons"))


# ---- Challenges ----
@admin_bp.route("/challenges")
@admin_required
def challenges():
    challenges = DailyChallenge.query.order_by(DailyChallenge.challenge_date.desc()).limit(100).all()
    passages = TypingPassage.query.filter_by(is_active=True).order_by(TypingPassage.difficulty.asc()).limit(200).all()
    return render_template("admin/challenges.html", challenges=challenges, passages=passages)


@admin_bp.route("/challenges/new", methods=["POST"])
@admin_required
def challenge_new():
    try:
        challenge_date = datetime.strptime(request.form.get("challenge_date"), "%Y-%m-%d").date()
    except Exception:
        flash("Invalid date.", "danger")
        return redirect(url_for("admin.challenges"))
    existing = DailyChallenge.query.filter_by(challenge_date=challenge_date).first()
    if existing:
        flash("A challenge already exists for that date.", "warning")
        return redirect(url_for("admin.challenges"))
    passage_id = request.form.get("passage_id")
    passage = TypingPassage.query.get(int(passage_id)) if passage_id and passage_id.isdigit() else None
    ch = DailyChallenge(
        challenge_date=challenge_date,
        title=(request.form.get("title") or f"Daily Challenge - {challenge_date}").strip(),
        passage_id=passage.id if passage else None,
        difficulty=normalize_difficulty(request.form.get("difficulty", "medium")),
        target_wpm=int(request.form.get("target_wpm") or 40),
        target_accuracy=float(request.form.get("target_accuracy") or 95),
        duration_seconds=int(request.form.get("duration_seconds") or 60),
        is_active=True,
    )
    db.session.add(ch)
    db.session.commit()
    flash("Challenge created.", "success")
    return redirect(url_for("admin.challenges"))


@admin_bp.route("/challenges/<int:challenge_id>/delete", methods=["POST"])
@admin_required
def challenge_delete(challenge_id):
    ch = DailyChallenge.query.get_or_404(challenge_id)
    db.session.delete(ch)
    db.session.commit()
    flash("Challenge deleted.", "success")
    return redirect(url_for("admin.challenges"))


# ---- Achievements ----
@admin_bp.route("/achievements")
@admin_required
def achievements():
    achievements = Achievement.query.order_by(Achievement.id.asc()).all()
    return render_template("admin/achievements.html", achievements=achievements)


@admin_bp.route("/achievements/new", methods=["POST"])
@admin_required
def achievement_new():
    a = Achievement(
        code=(request.form.get("code") or "").strip().lower().replace(" ", "_"),
        name=(request.form.get("name") or "").strip(),
        description=(request.form.get("description") or "").strip(),
        icon=(request.form.get("icon") or "fa-trophy").strip(),
        category=(request.form.get("category") or "general").strip(),
        xp_points=int(request.form.get("xp_points") or 10),
        condition_type=(request.form.get("condition_type") or "tests_completed").strip(),
        condition_value=(request.form.get("condition_value") or "1").strip(),
    )
    if not a.code or not a.name:
        flash("Code and name are required.", "danger")
        return redirect(url_for("admin.achievements"))
    db.session.add(a)
    db.session.commit()
    flash("Achievement created.", "success")
    return redirect(url_for("admin.achievements"))


@admin_bp.route("/achievements/<int:achievement_id>/delete", methods=["POST"])
@admin_required
def achievement_delete(achievement_id):
    a = Achievement.query.get_or_404(achievement_id)
    db.session.delete(a)
    db.session.commit()
    flash("Achievement deleted.", "success")
    return redirect(url_for("admin.achievements"))


# ---- Practice exercises ----
@admin_bp.route("/exercises")
@admin_required
def exercises():
    exercises = PracticeExercise.query.order_by(PracticeExercise.id.desc()).all()
    return render_template("admin/exercises.html", exercises=exercises)


@admin_bp.route("/exercises/new", methods=["POST"])
@admin_required
def exercise_new():
    ex = PracticeExercise(
        title=(request.form.get("title") or "").strip(),
        category=(request.form.get("category") or "paragraph").strip(),
        difficulty=normalize_difficulty(request.form.get("difficulty", "easy")),
        language=normalize_language(request.form.get("language", "english")),
        content=(request.form.get("content") or "").strip(),
        description=(request.form.get("description") or "").strip(),
        is_active=True,
    )
    if not ex.title or not ex.content:
        flash("Title and content are required.", "danger")
        return redirect(url_for("admin.exercises"))
    db.session.add(ex)
    db.session.commit()
    flash("Exercise created.", "success")
    return redirect(url_for("admin.exercises"))


@admin_bp.route("/exercises/<int:exercise_id>/delete", methods=["POST"])
@admin_required
def exercise_delete(exercise_id):
    ex = PracticeExercise.query.get_or_404(exercise_id)
    db.session.delete(ex)
    db.session.commit()
    flash("Exercise deleted.", "success")
    return redirect(url_for("admin.exercises"))

@admin_bp.route('/settings')
@admin_required
def settings():
    # Simple settings overview; core settings are in config/.env
    from flask import current_app
    langs = []
    for lang in ['english']:
        langs.append({
            'name': lang,
            'count': TypingPassage.query.filter_by(language=lang).count(),
            'active': TypingPassage.query.filter_by(language=lang, is_active=True).count(),
        })
    cfg = {
        'default_duration': current_app.config.get('DEFAULT_TEST_DURATION'),
        'default_difficulty': current_app.config.get('DEFAULT_DIFFICULTY'),
        'default_language': current_app.config.get('DEFAULT_LANGUAGE'),
        'database_uri': current_app.config.get('SQLALCHEMY_DATABASE_URI'),
        'mail_configured': bool(current_app.config.get('MAIL_SERVER')),
    }
    return render_template('admin/settings.html', langs=langs, cfg=cfg)
