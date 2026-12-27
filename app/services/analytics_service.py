from datetime import datetime, timedelta
from sqlalchemy import func
from ..extensions import db
from ..models import TestResult


def get_user_summary(user_id: int) -> dict:
    q = TestResult.query.filter_by(user_id=user_id, is_valid=True)
    total_tests = q.count()
    agg = q.with_entities(
        func.avg(TestResult.wpm),
        func.max(TestResult.wpm),
        func.avg(TestResult.accuracy),
        func.max(TestResult.accuracy),
        func.sum(TestResult.elapsed_seconds),
    ).first()
    avg_wpm, best_wpm, avg_acc, best_acc, total_time = agg or (0, 0, 0, 0, 0)

    # best difficulty by avg wpm
    best_diff_row = (
        q.with_entities(TestResult.difficulty, func.avg(TestResult.wpm).label("aw"))
        .group_by(TestResult.difficulty)
        .order_by(func.avg(TestResult.wpm).desc())
        .first()
    )
    best_difficulty = best_diff_row[0] if best_diff_row else "-"

    return {
        "total_tests": total_tests or 0,
        "average_wpm": round(avg_wpm or 0, 2),
        "best_wpm": round(best_wpm or 0, 2),
        "average_accuracy": round(avg_acc or 0, 2),
        "best_accuracy": round(best_acc or 0, 2),
        "total_time_seconds": int(total_time or 0),
        "best_difficulty": best_difficulty,
    }


def get_recent_results(user_id: int, limit: int = 10):
    return (
        TestResult.query.filter_by(user_id=user_id)
        .order_by(TestResult.created_at.desc())
        .limit(limit)
        .all()
    )


def get_progress_series(user_id: int, days: int = 30):
    since = datetime.utcnow() - timedelta(days=days)
    rows = (
        TestResult.query.filter(TestResult.user_id == user_id, TestResult.is_valid == True, TestResult.created_at >= since)
        .order_by(TestResult.created_at.asc())
        .all()
    )
    return rows


def get_daily_averages(user_id: int, days: int = 30):
    since = datetime.utcnow() - timedelta(days=days)
    # SQLite compatible grouping by date string
    date_expr = func.date(TestResult.created_at)
    rows = (
        db.session.query(
            date_expr.label("day"),
            func.avg(TestResult.wpm).label("avg_wpm"),
            func.avg(TestResult.accuracy).label("avg_accuracy"),
            func.count(TestResult.id).label("tests"),
        )
        .filter(TestResult.user_id == user_id, TestResult.is_valid == True, TestResult.created_at >= since)
        .group_by(date_expr)
        .order_by(date_expr.asc())
        .all()
    )
    return [
        {
            "day": str(r.day),
            "avg_wpm": round(r.avg_wpm or 0, 2),
            "avg_accuracy": round(r.avg_accuracy or 0, 2),
            "tests": int(r.tests or 0),
        }
        for r in rows
    ]


def get_difficulty_breakdown(user_id: int):
    rows = (
        db.session.query(
            TestResult.difficulty,
            func.avg(TestResult.wpm).label("avg_wpm"),
            func.avg(TestResult.accuracy).label("avg_accuracy"),
            func.count(TestResult.id).label("tests"),
        )
        .filter(TestResult.user_id == user_id, TestResult.is_valid == True)
        .group_by(TestResult.difficulty)
        .all()
    )
    out = {}
    for r in rows:
        out[r.difficulty] = {
            "avg_wpm": round(r.avg_wpm or 0, 2),
            "avg_accuracy": round(r.avg_accuracy or 0, 2),
            "tests": int(r.tests or 0),
        }
    return out


def build_recommendations(user_id: int) -> list[str]:
    summary = get_user_summary(user_id)
    recs = []
    if summary["total_tests"] == 0:
        return ["Complete your first typing test to start tracking your progress."]
    if summary["average_accuracy"] < 92:
        recs.append("Focus on accuracy first. Slow down slightly and aim for 95%+ accuracy before pushing speed.")
    else:
        recs.append("Your accuracy is solid. Try increasing speed in short bursts while keeping accuracy above 95%.")
    if summary["average_wpm"] < 35:
        recs.append("Practice daily on Easy and Medium passages to build muscle memory and confidence.")
    elif summary["average_wpm"] < 60:
        recs.append("You are making good progress. Mix Medium and Hard tests to push your speed ceiling.")
    else:
        recs.append("Great speed. Challenge yourself with Hard and Very Hard passages to improve consistency.")

    breakdown = get_difficulty_breakdown(user_id)
    easy = breakdown.get("easy", {}).get("avg_wpm", 0)
    hard = breakdown.get("hard", {}).get("avg_wpm", 0)
    very_hard = breakdown.get("very_hard", {}).get("avg_wpm", 0)
    if easy and hard and hard < easy * 0.8:
        recs.append("Your speed drops on Hard tests. Practice punctuation and complex sentence structures.")
    if very_hard and very_hard < easy * 0.7:
        recs.append("Very Hard passages are challenging for you. Try short Very Hard drills to build comfort with complex vocabulary.")

    # longer tests trend
    rows = (
        TestResult.query.filter_by(user_id=user_id, is_valid=True)
        .order_by(TestResult.created_at.desc())
        .limit(20)
        .all()
    )
    short = [r.wpm for r in rows if r.duration_seconds <= 120]
    long = [r.wpm for r in rows if r.duration_seconds >= 300]
    if short and long and (sum(long)/len(long)) < (sum(short)/len(short)) * 0.85:
        recs.append("Your speed dips in longer tests. Build endurance with 5-10 minute practice sessions.")

    return recs[:5]
