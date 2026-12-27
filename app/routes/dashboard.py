import csv
import io
import json
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, Response
from flask_login import login_required, current_user
from ..extensions import db
from ..models import TestResult, UserAchievement, Achievement, UserProgress
from ..services.analytics_service import get_user_summary, get_recent_results, get_daily_averages, get_difficulty_breakdown, build_recommendations

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def index():
    summary = get_user_summary(current_user.id)
    recent = get_recent_results(current_user.id, limit=10)
    daily = get_daily_averages(current_user.id, days=30)
    weekly = get_daily_averages(current_user.id, days=7)
    breakdown = get_difficulty_breakdown(current_user.id)
    recommendations = build_recommendations(current_user.id)

    # achievements
    earned = UserAchievement.query.filter_by(user_id=current_user.id).all()
    earned_ids = {ua.achievement_id for ua in earned}
    all_achievements = Achievement.query.order_by(Achievement.xp_points.asc()).all()
    achievements_progress = []
    for a in all_achievements:
        achievements_progress.append({
            "name": a.name,
            "description": a.description,
            "icon": a.icon,
            "xp": a.xp_points,
            "earned": a.id in earned_ids,
        })

    progress = UserProgress.query.filter_by(user_id=current_user.id).first()

    # personal records
    best = TestResult.query.filter_by(user_id=current_user.id, is_valid=True).order_by(TestResult.wpm.desc()).first()

    return render_template(
        "dashboard.html",
        summary=summary,
        recent=recent,
        daily=daily,
        weekly=weekly,
        breakdown=breakdown,
        recommendations=recommendations,
        achievements=achievements_progress,
        progress=progress,
        best_result=best,
    )


@dashboard_bp.route("/history")
@login_required
def history():
    page = max(1, int(request.args.get("page", 1) or 1))
    per_page = 20
    q = TestResult.query.filter_by(user_id=current_user.id)

    difficulty = (request.args.get("difficulty") or "").strip().lower()
    language = (request.args.get("language") or "").strip().lower()
    mode = (request.args.get("mode") or "").strip().lower()
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()
    duration = (request.args.get("duration") or "").strip()

    if difficulty:
        q = q.filter(TestResult.difficulty == difficulty)
    if language:
        q = q.filter(TestResult.language == language)
    if mode:
        q = q.filter(TestResult.mode == mode)
    if duration.isdigit():
        q = q.filter(TestResult.duration_seconds == int(duration))
    if date_from:
        try:
            df = datetime.strptime(date_from, "%Y-%m-%d")
            q = q.filter(TestResult.created_at >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
            q = q.filter(TestResult.created_at < dt)
        except ValueError:
            pass

    q = q.order_by(TestResult.created_at.desc())
    pagination = q.paginate(page=page, per_page=per_page, error_out=False)
    return render_template("history.html", pagination=pagination, results=pagination.items, filters={
        "difficulty": difficulty, "language": language, "mode": mode, "date_from": date_from, "date_to": date_to, "duration": duration
    })


@dashboard_bp.route("/export.csv")
@login_required
def export_csv():
    results = TestResult.query.filter_by(user_id=current_user.id).order_by(TestResult.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Mode", "Difficulty", "Language", "Duration(s)", "WPM", "Gross WPM", "CPM", "Accuracy", "Correct Chars", "Incorrect Chars", "Total Chars", "Errors/Min", "Consistency", "Valid"])
    for r in results:
        writer.writerow([r.created_at.strftime("%Y-%m-%d %H:%M:%S"), r.mode, r.difficulty, r.language, r.duration_seconds, r.wpm, r.gross_wpm, r.cpm, r.accuracy, r.correct_chars, r.incorrect_chars, r.total_chars, r.errors_per_min, r.consistency, r.is_valid])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=typeflow_history.csv"}
    )
