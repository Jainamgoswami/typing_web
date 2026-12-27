from datetime import date, datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, request
from flask_login import current_user
from sqlalchemy import func
from ..extensions import db
from ..models import DailyChallenge, TypingPassage, TestResult, User, UserProgress
from ..services.paragraph_service import get_passages_query

challenges_bp = Blueprint("challenges", __name__, url_prefix="/challenges")


def _ensure_today_challenge():
    today = date.today()
    challenge = DailyChallenge.query.filter_by(challenge_date=today).first()
    if challenge:
        return challenge
    # pick a medium passage by default
    passage = get_passages_query("medium", "english").order_by(func.random()).first()
    if not passage:
        passage = TypingPassage.query.filter_by(is_active=True).order_by(func.random()).first()
    challenge = DailyChallenge(
        challenge_date=today,
        title=f"Daily Challenge - {today.strftime('%b %d, %Y')}",
        passage_id=passage.id if passage else None,
        difficulty=passage.difficulty if passage else "medium",
        target_wpm=45,
        target_accuracy=95.0,
        duration_seconds=60,
        is_active=True,
    )
    db.session.add(challenge)
    db.session.commit()
    return challenge


@challenges_bp.route("/")
def index():
    today = date.today()
    challenge = _ensure_today_challenge()

    # user completion status
    completed_today = False
    today_result = None
    streak = 0
    if current_user.is_authenticated:
        start = datetime(today.year, today.month, today.day)
        end = start + timedelta(days=1)
        today_result = (
            TestResult.query.filter(
                TestResult.user_id == current_user.id,
                TestResult.is_daily_challenge == True,
                TestResult.is_valid == True,
                TestResult.created_at >= start,
                TestResult.created_at < end,
            )
            .order_by(TestResult.wpm.desc())
            .first()
        )
        completed_today = today_result is not None
        progress = UserProgress.query.filter_by(user_id=current_user.id).first()
        streak = progress.current_streak if progress else 0

    # daily leaderboard (today's challenge results)
    start = datetime(today.year, today.month, today.day)
    end = start + timedelta(days=1)
    rows = (
        db.session.query(
            TestResult.user_id,
            func.max(TestResult.wpm).label("best_wpm"),
            func.max(TestResult.accuracy).label("best_accuracy"),
        )
        .filter(
            TestResult.is_daily_challenge == True,
            TestResult.is_valid == True,
            TestResult.created_at >= start,
            TestResult.created_at < end,
            TestResult.user_id.isnot(None),
        )
        .group_by(TestResult.user_id)
        .order_by(func.max(TestResult.wpm).desc())
        .limit(20)
        .all()
    )
    leaderboard = []
    for i, row in enumerate(rows, start=1):
        u = db.session.get(User, row.user_id)
        if u:
            leaderboard.append({"rank": i, "username": u.username, "best_wpm": round(row.best_wpm or 0, 2), "accuracy": round(row.best_accuracy or 0, 2)})

    # recent challenges
    recent = DailyChallenge.query.order_by(DailyChallenge.challenge_date.desc()).limit(7).all()
    return render_template("challenges.html", challenge=challenge, completed_today=completed_today, today_result=today_result, streak=streak, leaderboard=leaderboard, recent_challenges=recent)


@challenges_bp.route("/start")
def start():
    challenge = _ensure_today_challenge()
    # store challenge text in session for the typing page via custom mode-like approach? easier: use passage id
    # We'll redirect to typing test with special params.
    return redirect(url_for("typing.typing_test", duration=challenge.duration_seconds, difficulty=challenge.difficulty, language="english", mode="timed", challenge=1))
