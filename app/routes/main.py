from datetime import date, datetime
from flask import Blueprint, Response, render_template, request, redirect, url_for, flash, jsonify, current_app, send_from_directory
from flask_login import current_user, login_required
from ..extensions import db
from ..models import TypingPassage, TestResult, DailyChallenge, UserSettings
from ..services.analytics_service import get_user_summary

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    # Leaderboard preview (top 5 all-time by best wpm)
    leaderboard_preview = (
        db.session.query(
            TestResult.user_id,
            db.func.max(TestResult.wpm).label("best_wpm"),
            db.func.avg(TestResult.accuracy).label("avg_accuracy"),
            db.func.count(TestResult.id).label("tests"),
        )
        .filter(TestResult.is_valid == True, TestResult.user_id.isnot(None))
        .group_by(TestResult.user_id)
        .order_by(db.func.max(TestResult.wpm).desc())
        .limit(5)
        .all()
    )
    # attach usernames
    from ..models import User
    preview_rows = []
    for row in leaderboard_preview:
        user = db.session.get(User, row.user_id)
        if user:
            preview_rows.append({
                "username": user.username,
                "best_wpm": round(row.best_wpm or 0, 1),
                "accuracy": round(row.avg_accuracy or 0, 1),
                "tests": row.tests,
            })

    today = date.today()
    daily = DailyChallenge.query.filter_by(challenge_date=today, is_active=True).first()

    stats = {
        "total_tests": TestResult.query.filter_by(is_valid=True).count(),
        "total_users": User.query.count(),
        "best_speed": round(db.session.query(db.func.max(TestResult.wpm)).filter(TestResult.is_valid == True).scalar() or 0, 1),
    }
    return render_template("home.html", leaderboard_preview=preview_rows, daily_challenge=daily, stats=stats)


@main_bp.route("/index.html")
def legacy_index():
    # Keep old links/bookmarks working while serving the homepage at the clean root URL.
    return redirect(url_for("main.home"), code=301)


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/settings", methods=["GET", "POST"])
def settings():
    if not current_user.is_authenticated:
        # Guests can still turn the typing sound on/off via browser storage.
        if request.method == "POST":
            flash("Typing sound preference saved in this browser.", "success")
            return redirect(url_for("main.settings"))
        return render_template("settings.html", settings=None)

    s = current_user.settings
    if not s:
        s = UserSettings(user_id=current_user.id)
        db.session.add(s)
        db.session.commit()
    if request.method == "POST":
        s.theme = request.form.get("theme", s.theme)
        s.font_size = request.form.get("font_size", s.font_size)
        s.typing_text_size = request.form.get("typing_text_size", s.typing_text_size)
        s.sound_effects = request.form.get("sound_effects") == "on"
        s.keyboard_sounds = request.form.get("keyboard_sounds") == "on"
        s.fullscreen_preference = request.form.get("fullscreen_preference") == "on"
        s.default_duration = int(request.form.get("default_duration", s.default_duration) or 60)
        s.default_difficulty = request.form.get("default_difficulty", s.default_difficulty)
        s.default_language = request.form.get("default_language", s.default_language)
        s.show_live_wpm = request.form.get("show_live_wpm") == "on"
        s.show_live_accuracy = request.form.get("show_live_accuracy") == "on"
        s.smooth_caret = request.form.get("smooth_caret") == "on"
        # also update profile
        full_name = (request.form.get("full_name") or "").strip()
        bio = (request.form.get("bio") or "").strip()
        if full_name:
            current_user.full_name = full_name
        current_user.bio = bio[:300]
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("main.settings"))
    return render_template("settings.html", settings=s)


@main_bp.route("/profile")
@login_required
def profile():
    summary = get_user_summary(current_user.id)
    recent = TestResult.query.filter_by(user_id=current_user.id).order_by(TestResult.created_at.desc()).limit(10).all()
    return render_template("profile.html", summary=summary, recent=recent)


@main_bp.route("/service-worker.js")
def service_worker():
    return send_from_directory(current_app.static_folder, "js/service-worker.js", mimetype="application/javascript")


@main_bp.route("/manifest.webmanifest")
def manifest():
    return send_from_directory(current_app.static_folder, "manifest.webmanifest", mimetype="application/manifest+json")


@main_bp.route("/robots.txt")
def robots():
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /auth/",
        "Disallow: /dashboard/",
        "Disallow: /settings",
        "Disallow: /profile",
        "",
        f"Sitemap: {url_for('main.sitemap', _external=True)}",
    ]
    return Response("\n".join(lines), mimetype="text/plain")


@main_bp.route("/sitemap.xml")
def sitemap():
    urls = [
        url_for("main.home", _external=True),
        url_for("main.about", _external=True),
        url_for("typing.test_setup", _external=True),
        url_for("practice.index", _external=True),
        url_for("lessons.index", _external=True),
        url_for("challenges.index", _external=True),
        url_for("leaderboard.index", _external=True),
    ]
    try:
        from ..models import Lesson
        for lesson in Lesson.query.filter_by(is_published=True).all():
            urls.append(url_for("lessons.detail", slug=lesson.slug, _external=True))
    except Exception:
        pass
    today = datetime.utcnow().strftime("%Y-%m-%d")
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        body.append(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq></url>")
    body.append("</urlset>")
    return Response("\n".join(body), mimetype="application/xml")
