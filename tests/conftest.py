import pytest
from app import create_app
from app.extensions import db
from app.models import User, UserSettings, UserProgress, TypingPassage, Achievement


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seed(app):
    from seed_data import EASY, MEDIUM, HARD, VERY_HARD, ACHIEVEMENTS, LESSONS, make_passage
    from app.models import Lesson
    for title, text, cat in EASY:
        db.session.add(make_passage(title, text, "easy", "english", cat))
    for title, text, cat in MEDIUM:
        db.session.add(make_passage(title, text, "medium", "english", cat))
    for title, text, cat in HARD:
        db.session.add(make_passage(title, text, "hard", "english", cat))
    for title, text, cat in VERY_HARD:
        db.session.add(make_passage(title, text, "very_hard", "english", cat))
    for title, slug, desc, content, diff, order, mins, practice in LESSONS:
        db.session.add(Lesson(title=title, slug=slug, description=desc, content=content,
                              difficulty=diff, order_index=order, estimated_minutes=mins,
                              practice_text=practice, is_published=True))
    for code, name, desc, icon, cat, xp, ct, cv in ACHIEVEMENTS:
        db.session.add(Achievement(code=code, name=name, description=desc, icon=icon, category=cat, xp_points=xp, condition_type=ct, condition_value=cv))
    db.session.commit()


@pytest.fixture
def user(client, app):
    with app.app_context():
        u = User(full_name="Test User", username="tester", email="tester@example.com")
        u.set_password("secretpassword")
        db.session.add(u)
        db.session.flush()
        db.session.add(UserSettings(user_id=u.id))
        db.session.add(UserProgress(user_id=u.id))
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def admin(client, app):
    with app.app_context():
        u = User(full_name="Admin User", username="adminuser", email="admin@example.com", is_admin=True)
        u.set_password("adminpassword")
        db.session.add(u)
        db.session.flush()
        db.session.add(UserSettings(user_id=u.id))
        db.session.add(UserProgress(user_id=u.id))
        db.session.commit()
        return u.id
