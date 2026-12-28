def test_home_page(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Improve Your Typing Speed." in res.data


def test_setup_defaults(client):
    res = client.get("/test/setup")
    assert res.status_code == 200
    assert b'value="60" checked' in res.data
    assert b'value="easy" checked' in res.data


def test_auth_register_login_logout(client, app):
    with client.session_transaction() as sess:
        pass
    res = client.post("/auth/register", data={
        "full_name": "Alice Smith", "username": "alice", "email": "alice@example.com",
        "password": "password123", "confirm_password": "password123",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Welcome back, Alice" in res.data

    res = client.get("/auth/logout", follow_redirects=True)
    assert res.status_code == 200

    res = client.post("/auth/login", data={"identifier": "alice", "password": "wrong"}, follow_redirects=True)
    assert b"Invalid credentials" in res.data

    res = client.post("/auth/login", data={"identifier": "alice@example.com", "password": "password123"}, follow_redirects=True)
    assert b"Welcome back, Alice" in res.data


def test_guest_test_and_submission(client, seed):
    res = client.get("/test?duration=60&difficulty=easy&mode=timed")
    assert res.status_code == 200
    res = client.get("/api/test/passage?duration=60&difficulty=easy&mode=timed")
    assert res.status_code == 200
    data = res.get_json()
    assert data["difficulty"] == "easy"
    assert len(data["text"]) > 200

    payload = {
        "target_text": "the quick brown fox jumps over the lazy dog " * 20,
        "typed_text": "the quick brown fox jumps over the lazy dog " * 10,
        "duration_seconds": 60,
        "elapsed_seconds": 60,
        "difficulty": "easy",
        "language": "english",
        "mode": "timed",
        "wpm_series": [20, 40, 45],
        "accuracy_series": [100, 98, 99],
        "errors_series": [0, 1, 1],
        "labels_series": [1, 2, 3],
    }
    res = client.post("/api/test/submit", json=payload)
    assert res.status_code == 200
    out = res.get_json()
    assert out["saved"] is False
    assert out["metrics"]["wpm"] > 0
    res2 = client.get("/results/guest")
    assert res2.status_code == 200


def test_difficulty_specific_passages(client, seed, app):
    with app.app_context():
        from app.services.paragraph_service import get_passage_bundle
        from app.models import TypingPassage
        for diff in ["easy", "medium", "hard", "very_hard"]:
            assert TypingPassage.query.filter_by(difficulty=diff, language="english").count() >= 20
            bundle = get_passage_bundle(diff, "english", duration_seconds=60)
            assert bundle["passages"]
            assert all(p["difficulty"] == diff for p in bundle["passages"])


def test_duration_text_sufficiency(client, seed, app):
    with app.app_context():
        from app.services.paragraph_service import get_passage_bundle, estimate_required_chars
        for duration in [60, 120, 180, 300, 600, 1800]:
            for diff in ["easy", "medium", "hard", "very_hard"]:
                bundle = get_passage_bundle(diff, "english", duration_seconds=duration)
                assert bundle["char_count"] >= estimate_required_chars(duration)


def test_registered_result_saved_and_dashboard(client, seed, user):
    res = client.post("/auth/login", data={"identifier": "tester", "password": "secretpassword"})
    assert res.status_code == 302
    target = "the quick brown fox jumps over the lazy dog " * 20
    payload = {
        "target_text": target,
        "typed_text": target[:len(target)//2],
        "duration_seconds": 60,
        "elapsed_seconds": 60,
        "difficulty": "medium",
        "language": "english",
        "mode": "timed",
        "wpm_series": [30, 40, 45],
        "accuracy_series": [100, 100, 100],
        "errors_series": [0, 0, 0],
        "labels_series": [1, 2, 3],
    }
    res = client.post("/api/test/submit", json=payload)
    assert res.status_code == 200
    out = res.get_json()
    assert out["saved"] is True
    assert out["result_id"]

    res = client.get("/results/" + str(out["result_id"]))
    assert res.status_code == 200
    assert b"Performance details" in res.data
    assert client.get("/results/" + str(out["result_id"]) + "/download").status_code == 200

    res = client.get("/dashboard/")
    assert res.status_code == 200
    assert b"Total Tests" in res.data
    assert client.get("/dashboard/history").status_code == 200
    assert b"Date,Mode,Difficulty" in client.get("/dashboard/export.csv").data


def test_leaderboard(client, seed, user, app):
    with app.app_context():
        from app.models import TestResult
        db_result = TestResult(user_id=user, wpm=65.5, accuracy=98.0, duration_seconds=60,
                               elapsed_seconds=60, difficulty="medium", language="english",
                               mode="timed", correct_chars=327, total_chars=327, is_valid=True)
        from app.extensions import db
        db.session.add(db_result)
        db.session.commit()
    res = client.get("/leaderboard/?period=all&difficulty=medium")
    assert res.status_code == 200
    assert b"tester" in res.data
    assert b"65.5" in res.data


def test_admin_access_control(client, user, admin):
    # regular user gets 403 (both on normal login and on the separate admin login)
    client.post("/auth/login", data={"identifier": "tester", "password": "secretpassword"})
    assert client.get("/admin/").status_code == 403
    assert client.post("/admin/login", data={"identifier": "tester", "password": "secretpassword"}).status_code == 401
    assert client.get("/admin/").status_code == 403
    client.get("/auth/logout")
    # owner login via normal /auth/login does NOT open admin panel
    client.post("/auth/login", data={"identifier": "admin@example.com", "password": "adminpassword"})
    assert client.get("/admin/").status_code == 403
    client.get("/auth/logout")
    # separate admin sign-in grants access
    client.post("/admin/login", data={"identifier": "admin@example.com", "password": "adminpassword"})
    assert client.get("/admin/").status_code == 200
    assert client.get("/admin/passages").status_code == 200
    assert client.get("/admin/passages/new").status_code == 200
    assert client.get("/admin/settings").status_code == 200
    client.get("/admin/logout")
    assert client.get("/admin/").status_code == 403


def test_signup_never_grants_admin(client, admin, app):
    from app.models import User
    res = client.post("/auth/register", data={
        "full_name": "New Person", "username": "newperson", "email": "newperson@example.com",
        "password": "password123", "confirm_password": "password123",
    }, follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        u = User.query.filter_by(username="newperson").first()
        assert u is not None and u.is_admin is False
    assert client.get("/admin/").status_code == 403
    assert client.get("/admin/login").status_code == 200
    # No privilege-escalation endpoint exists
    assert client.post("/admin/users/1/toggle-admin").status_code in (302, 403, 404)


def test_forged_admin_flag_blocked(client, app):
    from app.extensions import db
    from app.models import User, UserSettings, UserProgress
    with app.app_context():
        u = User(full_name="Sneaky", username="sneaky", email="sneaky@example.com", is_admin=True)
        u.set_password("password123")
        db.session.add(u)
        db.session.flush()
        db.session.add(UserSettings(user_id=u.id))
        db.session.add(UserProgress(user_id=u.id))
        db.session.commit()
    client.post("/auth/login", data={"identifier": "sneaky", "password": "password123"})
    assert client.get("/admin/").status_code == 403
    assert client.post("/admin/login", data={"identifier": "sneaky", "password": "password123"}).status_code == 401


def test_admin_add_passage(client, admin):
    client.post("/admin/login", data={"identifier": "admin@example.com", "password": "adminpassword"})
    res = client.post("/admin/passages/new", data={
        "title": "Admin Added", "text": "A brand new passage for very hard practice; with punctuation (and details): truly challenging.",
        "difficulty": "very_hard", "language": "english", "category": "Complex technical writing",
    }, follow_redirects=True)
    assert res.status_code == 200
    from app.models import TypingPassage
    assert TypingPassage.query.filter_by(title="Admin Added").first() is not None


def test_all_main_routes(client, seed):
    routes = [
        "/", "/about", "/test/setup", "/test", "/practice/", "/lessons/",
        "/lessons/introduction-to-typing", "/challenges/", "/leaderboard/",
        "/manifest.webmanifest", "/service-worker.js", "/robots.txt", "/sitemap.xml",
    ]
    for r in routes:
        assert client.get(r).status_code == 200, r


def test_settings_page_and_update(client, user):
    client.post("/auth/login", data={"identifier": "tester", "password": "secretpassword"})
    assert client.get("/settings").status_code == 200
    from app.models import UserSettings
    assert UserSettings.query.filter_by(user_id=user).first().keyboard_sounds is True  # sound on by default
    res = client.post("/settings", data={
        "theme": "dark", "font_size": "medium", "typing_text_size": "large",
        "default_duration": "300", "default_difficulty": "hard", "default_language": "english",
        "full_name": "Test User", "keyboard_sounds": "on",
    }, follow_redirects=True)
    assert res.status_code == 200
    s = UserSettings.query.filter_by(user_id=user).first()
    assert s.theme == "dark"
    assert s.default_duration == 300
    assert s.keyboard_sounds is True

    # Unchecking the typing sound box in Settings persists
    res = client.post("/settings", data={
        "theme": "dark", "font_size": "medium", "typing_text_size": "large",
        "default_duration": "300", "default_difficulty": "hard", "default_language": "english",
        "full_name": "Test User",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert UserSettings.query.filter_by(user_id=user).first().keyboard_sounds is False


def test_typing_sound_asset_and_guest_settings(client):
    assert client.get("/static/sounds/keyclick.wav").status_code == 200
    assert client.get("/static/js/sound.js").status_code == 200
    # Guests can mute/unmute typing sound from Settings without an account
    res = client.get("/settings")
    assert res.status_code == 200
    assert b'guestKeyboardSounds' in res.data
    assert b'Typing sound (old typewriter)' in res.data
    assert client.post("/settings", follow_redirects=True).status_code == 200


def test_index_html_url_and_security_headers(client):
    res = client.get("/")
    assert res.status_code == 200
    # old /index.html keeps working but redirects to clean root URL
    legacy = client.get("/index.html")
    assert legacy.status_code == 301
    assert legacy.headers["Location"].endswith("/")
    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert b"Disallow: /admin/" in robots.data
    assert b"Sitemap:" in robots.data
    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert b"<urlset" in sitemap.data and b"<loc>" in sitemap.data
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in res.headers
    assert "Referrer-Policy" in res.headers


def test_login_signup_hardening(client, app):
    from app.models import User
    # Weak password rejected on sign-up
    res = client.post("/auth/register", data={
        "full_name": "Weak Pass", "username": "weakpass", "email": "weak@example.com",
        "password": "onlyletters", "confirm_password": "onlyletters",
    })
    assert res.status_code == 400
    with app.app_context():
        assert User.query.filter_by(username="weakpass").first() is None
    # Valid sign-up works and is a normal user
    res = client.post("/auth/register", data={
        "full_name": "Good Pass", "username": "goodpass", "email": "good@example.com",
        "password": "letters123", "confirm_password": "letters123",
    }, follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        assert User.query.filter_by(username="goodpass").first().is_admin is False
    client.get("/auth/logout")
    # Open-redirect next parameter is refused
    res = client.post("/auth/login?next=//evil.example.com", data={
        "identifier": "goodpass", "password": "letters123",
    })
    assert res.status_code == 302
    assert "evil.example.com" not in res.headers["Location"]


def test_postgres_url_normalization():
    from config import _normalize_db_uri
    assert _normalize_db_uri("postgres://u:p@host/db").startswith("postgresql+psycopg2://")
    assert _normalize_db_uri("postgresql://u:p@host/db").startswith("postgresql+psycopg2://")
    assert _normalize_db_uri("postgresql+psycopg://u:p@host/db").startswith("postgresql+psycopg://")
    assert _normalize_db_uri("sqlite:///typeflow.db") == "sqlite:///typeflow.db"


def test_production_requires_strong_secret_key(monkeypatch):
    import pytest
    from app import create_app
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
    monkeypatch.setenv("SECRET_KEY", "x" * 48)
    app = create_app("production")
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["DEBUG"] is False


def test_all_test_modes_generate_mode_specific_text(client, seed):
    from app.services.paragraph_service import estimate_required_chars
    modes = ["timed", "words", "sentence", "quote", "numbers", "punctuation", "code", "endless"]
    for mode in modes:
        res = client.get(f"/api/test/passage?duration=60&difficulty=medium&mode={mode}")
        assert res.status_code == 200, mode
        data = res.get_json()
        assert data["mode"] == mode
        assert len(data["text"]) >= estimate_required_chars(60), (mode, len(data["text"]))
        assert client.get(f"/test?duration=60&difficulty=medium&mode={mode}").status_code == 200

    words = client.get("/api/test/passage?duration=60&mode=words").get_json()["text"]
    assert all(tok.isalpha() and tok.islower() for tok in words.split()[:50])

    numbers = client.get("/api/test/passage?duration=60&mode=numbers").get_json()["text"]
    assert all(any(c.isdigit() for c in tok) for tok in numbers.split()[:50])

    punctuation = client.get("/api/test/passage?duration=60&mode=punctuation").get_json()["text"]
    assert any(c in punctuation for c in ".,;:!?\"'()")

    code = client.get("/api/test/passage?duration=60&mode=code").get_json()["text"]
    assert any(token in code for token in ("def ", "for ", "return ", "print("))
    assert "\n    " in code  # indentation

    quotes = client.get("/api/test/passage?duration=60&mode=quote").get_json()["text"]
    assert '"' in quotes and " — " in quotes


def test_mode_text_continuation_is_unique(client, seed):
    from app.services.paragraph_service import estimate_required_chars
    for mode in ["words", "numbers", "punctuation", "code", "sentence", "quote"]:
        first = client.get(f"/api/test/passage?duration=60&difficulty=hard&mode={mode}&part=0").get_json()["text"]
        second = client.get(f"/api/test/passage?duration=60&difficulty=hard&mode={mode}&part=1").get_json()["text"]
        assert len(first) >= estimate_required_chars(60)
        assert len(second) >= estimate_required_chars(60)
        assert first != second, mode

    # Long durations must also have enough text
    for mode in ["words", "numbers", "punctuation", "code", "sentence", "quote"]:
        res = client.get(f"/api/test/passage?duration=600&difficulty=easy&mode={mode}")
        assert len(res.get_json()["text"]) >= estimate_required_chars(600), mode

