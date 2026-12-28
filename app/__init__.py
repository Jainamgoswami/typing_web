import os
from datetime import datetime
from flask import Flask, render_template
from .extensions import db, login_manager, csrf, migrate
from .models import User, UserSettings


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__, instance_relative_config=True)

    from config import config_map
    selected_config = config_map.get(config_name, config_map["default"])
    app.config.from_object(selected_config)

    # Refuse to boot in production with a missing or default/dev secret key.
    if config_name == "production":
        secret = os.environ.get("SECRET_KEY")
        if not secret or secret == "dev-secret-key-change-me" or len(secret) < 32:
            raise RuntimeError(
                "Production requires a strong SECRET_KEY (at least 32 random characters) "
                "set in the environment. Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
            )
        app.config["SECRET_KEY"] = secret

    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Normalize relative sqlite paths (leave :memory: and absolute paths untouched)
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if db_uri.startswith("sqlite:///") and not db_uri.startswith("sqlite:////"):
        db_path = db_uri.replace("sqlite:///", "", 1)
        if db_path != ":memory:" and not db_path.startswith("file:") and not os.path.isabs(db_path):
            # If it's just a filename, put in instance
            if os.path.basename(db_path) == db_path:
                db_path = os.path.join(app.instance_path, db_path)
            else:
                # resolve relative to BASE_DIR
                base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
                db_path = os.path.join(base_dir, db_path)
            app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + db_path.replace("\\", "/")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    from .routes.main import main_bp
    from .routes.auth import auth_bp
    from .routes.typing import typing_bp
    from .routes.practice import practice_bp
    from .routes.lessons import lessons_bp
    from .routes.dashboard import dashboard_bp
    from .routes.leaderboard import leaderboard_bp
    from .routes.challenges import challenges_bp
    from .routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(typing_bp)
    app.register_blueprint(practice_bp)
    app.register_blueprint(lessons_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(challenges_bp)
    app.register_blueprint(admin_bp)

    @app.after_request
    def apply_security_headers(response):
        # First layer of browser-side hardening (safe for local bundled assets)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'"
        )
        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    @app.context_processor
    def inject_globals():
        from flask import session
        from flask_login import current_user
        from .services.security import is_owner_admin
        theme = "light"
        user_settings = None
        if current_user.is_authenticated:
            user_settings = current_user.settings
            if user_settings and user_settings.theme:
                theme = user_settings.theme
        return {
            "current_year": datetime.utcnow().year,
            "app_name": app.config.get("APP_NAME", "TYPEFLOW"),
            "active_theme": theme,
            "user_settings": user_settings,
            "admin_session_active": bool(session.get("admin_authorized") and is_owner_admin(current_user)),
            "google_site_verification": app.config.get("GOOGLE_SITE_VERIFICATION", ""),
        }

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    @app.cli.command("create-admin")
    def create_admin_command():
        """Create an admin user interactively, or from ADMIN_* environment variables."""
        import getpass
        import os
        env_ready = all(os.environ.get(k) for k in (
            "ADMIN_FULL_NAME", "ADMIN_USERNAME", "ADMIN_EMAIL", "ADMIN_PASSWORD"
        ))
        if env_ready:
            full_name = os.environ["ADMIN_FULL_NAME"].strip()
            username = os.environ["ADMIN_USERNAME"].strip()
            email = os.environ["ADMIN_EMAIL"].strip().lower()
            password = os.environ["ADMIN_PASSWORD"]
        else:
            full_name = input("Full name: ").strip()
            username = input("Username: ").strip()
            email = input("Email: ").strip().lower()
            password = getpass.getpass("Password: ")
        if not (full_name and username and email and password):
            print("All fields are required.")
            return
        owner_email = (app.config.get("OWNER_EMAIL") or "").strip().lower()
        if email != owner_email:
            print(f"Refused: only the configured owner email ({owner_email or 'unset'}) can be an admin.")
            return
        # Guarantee that no other account retains admin privileges.
        User.query.filter(User.is_admin.is_(True), User.email != owner_email).update({"is_admin": False})
        if User.query.filter((User.username == username) | (User.email == email)).first():
            print("User with that username or email already exists; skipping.")
            return
        user = User(full_name=full_name, username=username, email=email, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        db.session.add(UserSettings(user_id=user.id))
        from .models import UserProgress
        db.session.add(UserProgress(user_id=user.id))
        db.session.commit()
        print(f"Admin user '{username}' created.")

    @app.cli.command("init-db")
    def init_db_command():
        """Initialize database tables."""
        db.create_all()
        print("Database initialized.")

    # Auto-create tables for local/dev convenience (safe for sqlite first run).
    # Skip during Flask-Migrate CLI commands so autogenerate can detect the schema.
    import sys
    # In production, schema is managed strictly by `flask db upgrade` (never implicit create_all).
    if "db" not in sys.argv and config_name != "production":
        with app.app_context():
            db.create_all()
            _ensure_default_settings_for_adminless()

    return app


def _ensure_default_settings_for_adminless():
    # no-op placeholder; keeps hook for future startup checks
    return None
