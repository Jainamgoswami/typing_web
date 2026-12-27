from flask import Blueprint, render_template, request, redirect, url_for
from ..models import PracticeExercise
from ..services.paragraph_service import normalize_difficulty, normalize_language

practice_bp = Blueprint("practice", __name__, url_prefix="/practice")


@practice_bp.route("/")
def index():
    difficulty = normalize_difficulty(request.args.get("difficulty", "easy"))
    category = (request.args.get("category") or "paragraph").strip().lower()
    language = normalize_language(request.args.get("language", "english"))
    categories = [
        ("paragraph", "Paragraph Practice", "fa-align-left"),
        ("words", "Word Practice", "fa-font"),
        ("sentence", "Sentence Practice", "fa-quote-left"),
        ("numbers", "Number Practice", "fa-hashtag"),
        ("punctuation", "Punctuation Practice", "fa-circle-exclamation"),
        ("special", "Special Characters", "fa-keyboard"),
        ("code", "Code Practice", "fa-code"),
    ]
    exercises = PracticeExercise.query.filter_by(is_active=True).order_by(PracticeExercise.difficulty.asc(), PracticeExercise.id.asc()).limit(30).all()
    return render_template("practice.html", difficulty=difficulty, category=category, language=language, categories=categories, exercises=exercises)


@practice_bp.route("/start")
def start():
    difficulty = normalize_difficulty(request.args.get("difficulty", "easy"))
    language = normalize_language(request.args.get("language", "english"))
    category = (request.args.get("category") or "paragraph").strip().lower()
    timed = request.args.get("timed", "1") == "1"
    duration = int(request.args.get("duration", 60) or 60)
    if duration not in (60, 120, 180, 300, 600):
        duration = 60
    if not timed:
        # endless mode
        duration = 600
        mode = "endless"
    else:
        mode = "timed"

    # map category to mode
    mode_map = {
        "words": "words",
        "sentence": "sentence",
        "numbers": "numbers",
        "punctuation": "punctuation",
        "paragraph": "timed",
        "special": "punctuation",
        "code": "code",
    }
    mode = mode_map.get(category, mode)
    if not timed and category == "paragraph":
        mode = "endless"

    return redirect(url_for("typing.typing_test", duration=duration, difficulty=difficulty, language=language, mode=mode, practice=1, timed=1 if timed else 0))
