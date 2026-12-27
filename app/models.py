from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    profile_image = db.Column(db.String(255), default="default-avatar.svg")
    bio = db.Column(db.String(300), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime, nullable=True)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)

    results = db.relationship("TestResult", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    achievements = db.relationship("UserAchievement", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    settings = db.relationship("UserSettings", backref="user", uselist=False, cascade="all, delete-orphan")
    progress = db.relationship("UserProgress", backref="user", uselist=False, cascade="all, delete-orphan")
    sessions = db.relationship("TypingSession", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return str(self.id)

    @property
    def is_active(self):
        # Flask-Login expects this property name.
        return self.is_active_account

    def __repr__(self):
        return f"<User {self.username}>"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class TypingPassage(db.Model):
    __tablename__ = "typing_passages"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    text = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20), nullable=False, index=True)  # easy, medium, hard, very_hard
    language = db.Column(db.String(30), nullable=False, default="english", index=True)
    word_count = db.Column(db.Integer, nullable=False, default=0)
    char_count = db.Column(db.Integer, nullable=False, default=0)
    category = db.Column(db.String(80), nullable=False, default="General")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<TypingPassage {self.id} {self.difficulty}>"


class TestResult(db.Model):
    __tablename__ = "test_results"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    passage_id = db.Column(db.Integer, db.ForeignKey("typing_passages.id"), nullable=True)
    mode = db.Column(db.String(40), nullable=False, default="timed")  # timed, words, quote, sentence, custom, numbers, punctuation, code, endless
    difficulty = db.Column(db.String(20), nullable=False, default="easy")
    language = db.Column(db.String(30), nullable=False, default="english")
    duration_seconds = db.Column(db.Integer, nullable=False, default=60)
    elapsed_seconds = db.Column(db.Float, nullable=False, default=0)
    wpm = db.Column(db.Float, nullable=False, default=0)  # net WPM
    gross_wpm = db.Column(db.Float, nullable=False, default=0)
    raw_wpm = db.Column(db.Float, nullable=False, default=0)
    cpm = db.Column(db.Float, nullable=False, default=0)
    accuracy = db.Column(db.Float, nullable=False, default=0)
    correct_chars = db.Column(db.Integer, nullable=False, default=0)
    incorrect_chars = db.Column(db.Integer, nullable=False, default=0)
    total_chars = db.Column(db.Integer, nullable=False, default=0)
    correct_words = db.Column(db.Integer, nullable=False, default=0)
    incorrect_words = db.Column(db.Integer, nullable=False, default=0)
    errors_per_min = db.Column(db.Float, nullable=False, default=0)
    consistency = db.Column(db.Float, nullable=False, default=0)
    completion_rate = db.Column(db.Float, nullable=False, default=0)
    is_personal_best = db.Column(db.Boolean, default=False, nullable=False)
    is_valid = db.Column(db.Boolean, default=True, nullable=False)
    is_daily_challenge = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    passage = db.relationship("TypingPassage")
    metrics = db.relationship("TypingMetrics", backref="test_result", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<TestResult {self.id} wpm={self.wpm}>"


class Lesson(db.Model):
    __tablename__ = "lessons"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False)
    description = db.Column(db.String(400), nullable=False)
    content = db.Column(db.Text, nullable=False)
    lesson_type = db.Column(db.String(50), nullable=False, default="lesson")  # lesson, drill
    difficulty = db.Column(db.String(20), nullable=False, default="easy")
    order_index = db.Column(db.Integer, default=0)
    practice_text = db.Column(db.Text, nullable=True)
    estimated_minutes = db.Column(db.Integer, default=5)
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Lesson {self.slug}>"


class PracticeExercise(db.Model):
    __tablename__ = "practice_exercises"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # beginner, medium, hard, very_hard, words, sentence, paragraph, numbers, punctuation, special
    difficulty = db.Column(db.String(20), nullable=False, default="easy")
    language = db.Column(db.String(30), nullable=False, default="english")
    content = db.Column(db.Text, nullable=False)
    description = db.Column(db.String(300), default="")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class Achievement(db.Model):
    __tablename__ = "achievements"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(60), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    icon = db.Column(db.String(80), default="fa-trophy")
    category = db.Column(db.String(50), default="general")
    xp_points = db.Column(db.Integer, default=10, nullable=False)
    condition_type = db.Column(db.String(50), nullable=False)  # tests_completed, wpm, accuracy, streak, difficulty_master
    condition_value = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class UserAchievement(db.Model):
    __tablename__ = "user_achievements"
    __table_args__ = (db.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    achievement_id = db.Column(db.Integer, db.ForeignKey("achievements.id"), nullable=False)
    earned_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    notified = db.Column(db.Boolean, default=False, nullable=False)

    achievement = db.relationship("Achievement")


class DailyChallenge(db.Model):
    __tablename__ = "daily_challenges"

    id = db.Column(db.Integer, primary_key=True)
    challenge_date = db.Column(db.Date, unique=True, nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    passage_id = db.Column(db.Integer, db.ForeignKey("typing_passages.id"), nullable=True)
    difficulty = db.Column(db.String(20), nullable=False, default="medium")
    target_wpm = db.Column(db.Integer, nullable=False, default=40)
    target_accuracy = db.Column(db.Float, nullable=False, default=95.0)
    duration_seconds = db.Column(db.Integer, nullable=False, default=60)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    passage = db.relationship("TypingPassage")


class UserProgress(db.Model):
    __tablename__ = "user_progress"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    total_tests = db.Column(db.Integer, default=0, nullable=False)
    total_time_seconds = db.Column(db.Integer, default=0, nullable=False)
    average_wpm = db.Column(db.Float, default=0, nullable=False)
    best_wpm = db.Column(db.Float, default=0, nullable=False)
    average_accuracy = db.Column(db.Float, default=0, nullable=False)
    best_accuracy = db.Column(db.Float, default=0, nullable=False)
    current_streak = db.Column(db.Integer, default=0, nullable=False)
    longest_streak = db.Column(db.Integer, default=0, nullable=False)
    last_practice_date = db.Column(db.Date, nullable=True)
    xp_points = db.Column(db.Integer, default=0, nullable=False)
    level = db.Column(db.Integer, default=1, nullable=False)
    completed_lessons = db.Column(db.Text, default="")  # comma-separated lesson IDs
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class UserSettings(db.Model):
    __tablename__ = "user_settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    theme = db.Column(db.String(20), default="light")
    font_size = db.Column(db.String(20), default="medium")
    typing_text_size = db.Column(db.String(20), default="medium")
    sound_effects = db.Column(db.Boolean, default=False)
    keyboard_sounds = db.Column(db.Boolean, default=True)
    fullscreen_preference = db.Column(db.Boolean, default=False)
    default_duration = db.Column(db.Integer, default=60)
    default_difficulty = db.Column(db.String(20), default="easy")
    default_language = db.Column(db.String(30), default="english")
    show_live_wpm = db.Column(db.Boolean, default=True)
    show_live_accuracy = db.Column(db.Boolean, default=True)
    smooth_caret = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class TypingSession(db.Model):
    __tablename__ = "typing_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    session_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    mode = db.Column(db.String(40), default="timed")
    difficulty = db.Column(db.String(20), default="easy")
    language = db.Column(db.String(30), default="english")
    duration_seconds = db.Column(db.Integer, default=60)
    started_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ended_at = db.Column(db.DateTime, nullable=True)
    is_guest = db.Column(db.Boolean, default=True, nullable=False)
    ip_hash = db.Column(db.String(128), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class TypingMetrics(db.Model):
    __tablename__ = "typing_metrics"

    id = db.Column(db.Integer, primary_key=True)
    test_result_id = db.Column(db.Integer, db.ForeignKey("test_results.id"), nullable=False, unique=True)
    wpm_series = db.Column(db.Text, default="[]")      # JSON list
    accuracy_series = db.Column(db.Text, default="[]")  # JSON list
    errors_series = db.Column(db.Text, default="[]")    # JSON list
    labels_series = db.Column(db.Text, default="[]")    # JSON list (seconds)
    raw_events_count = db.Column(db.Integer, default=0)
    peak_wpm = db.Column(db.Float, default=0)
    min_wpm = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
