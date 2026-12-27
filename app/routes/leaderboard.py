from datetime import datetime, timedelta, date
from flask import Blueprint, render_template, request
from sqlalchemy import func
from ..extensions import db
from ..models import TestResult, User

leaderboard_bp = Blueprint("leaderboard", __name__, url_prefix="/leaderboard")


@leaderboard_bp.route("/")
def index():
    period = (request.args.get("period") or "all").lower()
    difficulty = (request.args.get("difficulty") or "all").lower()

    q = db.session.query(
        TestResult.user_id.label("user_id"),
        func.max(TestResult.wpm).label("best_wpm"),
        func.count(TestResult.id).label("tests"),
        func.avg(TestResult.accuracy).label("avg_accuracy"),
    ).filter(TestResult.is_valid == True, TestResult.user_id.isnot(None))

    now = datetime.utcnow()
    if period == "daily":
        start = datetime(now.year, now.month, now.day)
        q = q.filter(TestResult.created_at >= start)
    elif period == "weekly":
        q = q.filter(TestResult.created_at >= now - timedelta(days=7))
    elif period == "monthly":
        q = q.filter(TestResult.created_at >= now - timedelta(days=30))
    else:
        period = "all"

    if difficulty in {"easy", "medium", "hard", "very_hard"}:
        q = q.filter(TestResult.difficulty == difficulty)
    else:
        difficulty = "all"

    rows = (
        q.group_by(TestResult.user_id)
        .order_by(func.max(TestResult.wpm).desc(), func.avg(TestResult.accuracy).desc())
        .limit(100)
        .all()
    )

    entries = []
    for i, row in enumerate(rows, start=1):
        user = db.session.get(User, row.user_id)
        if not user:
            continue
        # get best test for difficulty display
        best_q = TestResult.query.filter_by(user_id=user.id, is_valid=True)
        if period == "daily":
            best_q = best_q.filter(TestResult.created_at >= datetime(now.year, now.month, now.day))
        elif period == "weekly":
            best_q = best_q.filter(TestResult.created_at >= now - timedelta(days=7))
        elif period == "monthly":
            best_q = best_q.filter(TestResult.created_at >= now - timedelta(days=30))
        if difficulty != "all":
            best_q = best_q.filter(TestResult.difficulty == difficulty)
        best_test = best_q.order_by(TestResult.wpm.desc()).first()
        entries.append({
            "rank": i,
            "username": user.username,
            "profile_image": user.profile_image,
            "best_wpm": round(row.best_wpm or 0, 2),
            "accuracy": round((best_test.accuracy if best_test else row.avg_accuracy) or 0, 2),
            "difficulty": best_test.difficulty if best_test else "-",
            "tests": int(row.tests or 0),
        })

    return render_template("leaderboard.html", entries=entries, period=period, difficulty=difficulty)
