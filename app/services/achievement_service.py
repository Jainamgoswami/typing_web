from datetime import datetime, date, timedelta
from ..extensions import db
from ..models import Achievement, UserAchievement, UserProgress, TestResult


def get_or_create_progress(user_id: int) -> UserProgress:
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    if not progress:
        progress = UserProgress(user_id=user_id)
        db.session.add(progress)
        db.session.flush()
    return progress


def update_streak(progress: UserProgress, when: datetime = None):
    when = when or datetime.utcnow()
    today = when.date()
    last = progress.last_practice_date
    if last == today:
        return
    if last == today - timedelta(days=1):
        progress.current_streak = (progress.current_streak or 0) + 1
    else:
        progress.current_streak = 1
    progress.longest_streak = max(progress.longest_streak or 0, progress.current_streak or 0)
    progress.last_practice_date = today


def add_xp(progress: UserProgress, amount: int):
    progress.xp_points = (progress.xp_points or 0) + max(0, int(amount))
    # simple level curve: 100 XP per level, increasing slightly
    xp = progress.xp_points
    level = 1
    threshold = 100
    remaining = xp
    while remaining >= threshold and level < 999:
        remaining -= threshold
        level += 1
        threshold = 100 + (level - 1) * 25
    progress.level = level


def award_achievement(user_id: int, achievement: Achievement) -> UserAchievement | None:
    existing = UserAchievement.query.filter_by(user_id=user_id, achievement_id=achievement.id).first()
    if existing:
        return None
    ua = UserAchievement(user_id=user_id, achievement_id=achievement.id)
    db.session.add(ua)
    progress = get_or_create_progress(user_id)
    add_xp(progress, achievement.xp_points or 0)
    return ua


def evaluate_achievements(user_id: int, latest_result: TestResult | None = None) -> list[UserAchievement]:
    progress = get_or_create_progress(user_id)
    achievements = Achievement.query.all()
    newly_awarded = []

    # Stats
    total_tests = TestResult.query.filter_by(user_id=user_id, is_valid=True).count()
    best_wpm = db.session.query(db.func.max(TestResult.wpm)).filter_by(user_id=user_id, is_valid=True).scalar() or 0
    best_accuracy = db.session.query(db.func.max(TestResult.accuracy)).filter_by(user_id=user_id, is_valid=True).scalar() or 0

    # difficulty master checks
    def has_difficulty_master(diff: str, min_tests: int = 10, min_wpm: float = 45, min_acc: float = 93):
        q = TestResult.query.filter_by(user_id=user_id, is_valid=True, difficulty=diff)
        count = q.count()
        if count < min_tests:
            return False
        avg_wpm = db.session.query(db.func.avg(TestResult.wpm)).filter_by(user_id=user_id, is_valid=True, difficulty=diff).scalar() or 0
        avg_acc = db.session.query(db.func.avg(TestResult.accuracy)).filter_by(user_id=user_id, is_valid=True, difficulty=diff).scalar() or 0
        return avg_wpm >= min_wpm and avg_acc >= min_acc

    hard_master = has_difficulty_master("hard", min_tests=10, min_wpm=45, min_acc=93)
    very_hard_master = has_difficulty_master("very_hard", min_tests=10, min_wpm=40, min_acc=92)

    for ach in achievements:
        earned = False
        ct = ach.condition_type
        cv = ach.condition_value
        if ct == "tests_completed":
            earned = total_tests >= int(cv)
        elif ct == "wpm":
            earned = best_wpm >= float(cv)
        elif ct == "accuracy":
            # cv like "95" means >=95% accuracy in any valid test
            earned = best_accuracy >= float(cv)
        elif ct == "streak":
            earned = (progress.current_streak or 0) >= int(cv) or (progress.longest_streak or 0) >= int(cv)
        elif ct == "difficulty_master":
            if cv == "hard":
                earned = hard_master
            elif cv == "very_hard":
                earned = very_hard_master
        elif ct == "special":
            if cv == "first_test":
                earned = total_tests >= 1
        if earned:
            ua = award_achievement(user_id, ach)
            if ua:
                newly_awarded.append(ua)

    return newly_awarded


def record_test_completion(user_id: int, result: TestResult):
    """Update progress/streak/xp after a valid test and evaluate achievements."""
    progress = get_or_create_progress(user_id)
    if result.is_valid:
        progress.total_tests = (progress.total_tests or 0) + 1
        progress.total_time_seconds = int((progress.total_time_seconds or 0) + (result.elapsed_seconds or 0))
        # rolling averages
        total = progress.total_tests
        progress.average_wpm = round(((progress.average_wpm or 0) * (total - 1) + (result.wpm or 0)) / total, 2)
        progress.average_accuracy = round(((progress.average_accuracy or 0) * (total - 1) + (result.accuracy or 0)) / total, 2)
        progress.best_wpm = max(progress.best_wpm or 0, result.wpm or 0)
        progress.best_accuracy = max(progress.best_accuracy or 0, result.accuracy or 0)
        update_streak(progress, result.created_at or datetime.utcnow())
        # base XP
        base_xp = 10 + int((result.wpm or 0) / 10) + int((result.accuracy or 0) / 20)
        add_xp(progress, base_xp)
    db.session.flush()
    newly = evaluate_achievements(user_id, result)
    return newly
