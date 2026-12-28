from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session
from flask_login import login_user, logout_user, current_user, login_required
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from ..extensions import db
from ..models import User, UserSettings, UserProgress
from ..services.security import rate_limit

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")


def _send_reset_email(user, reset_url):
    # Minimal SMTP send; if not configured, return False.
    cfg = current_app.config
    server = cfg.get("MAIL_SERVER")
    sender = cfg.get("MAIL_DEFAULT_SENDER")
    username = cfg.get("MAIL_USERNAME")
    password = cfg.get("MAIL_PASSWORD")
    port = cfg.get("MAIL_PORT", 587)
    use_tls = cfg.get("MAIL_USE_TLS", True)
    if not server:
        return False
    import smtplib
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["Subject"] = "Reset your TYPEFLOW password"
    msg["From"] = sender
    msg["To"] = user.email
    msg.set_content(f"Hi {user.full_name},\n\nUse this link to reset your TYPEFLOW password:\n{reset_url}\n\nThis link expires in 1 hour.\n")
    with smtplib.SMTP(server, port, timeout=10) as smtp:
        if use_tls:
            smtp.starttls()
        if username:
            smtp.login(username, password)
        smtp.send_message(msg)
    return True


@auth_bp.route("/register", methods=["GET", "POST"])
@rate_limit(10, 60)
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        errors = []
        if len(full_name) < 2:
            errors.append("Full name is required.")
        if len(username) < 3:
            errors.append("Username must be at least 3 characters.")
        if not email or "@" not in email or "." not in email.split("@")[-1]:
            errors.append("A valid email is required.")
        if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            errors.append("Password must be at least 8 characters and include both letters and numbers.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if not any(c.isalnum() for c in username):
            errors.append("Username must contain letters or numbers.")
        owner_email = (current_app.config.get("OWNER_EMAIL") or "").strip().lower()
        if owner_email and email == owner_email:
            errors.append("Email is already registered.")
        elif User.query.filter_by(username=username).first():
            errors.append("Username is already taken.")
        if User.query.filter_by(email=email).first():
            errors.append("Email is already registered.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html"), 400

        # Sign-ups are ALWAYS normal users; admin rights are never self-assignable.
        user = User(full_name=full_name, username=username, email=email, is_admin=False)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        db.session.add(UserSettings(user_id=user.id))
        db.session.add(UserProgress(user_id=user.id))
        db.session.commit()

        login_user(user)
        flash("Welcome to TYPEFLOW! Your account has been created.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@rate_limit(10, 60)
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = request.form.get("remember") == "on"

        user = User.query.filter((User.email == identifier) | (User.username == identifier)).first()
        if not user or not user.check_password(password):
            flash("Invalid credentials.", "danger")
            return render_template("login.html"), 401
        if not user.is_active_account:
            flash("This account is disabled.", "danger")
            return render_template("login.html"), 403

        user.last_login_at = datetime.utcnow()
        db.session.commit()
        session.pop("admin_authorized", None)  # normal login never grants admin access
        login_user(user, remember=remember)
        flash("Logged in successfully.", "success")
        next_url = request.form.get("next") or request.args.get("next")
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("dashboard.index"))

    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    session.pop("admin_authorized", None)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@rate_limit(10, 300)
def forgot_password():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        user = User.query.filter_by(email=email).first()
        # Always show generic message to avoid enumeration
        if user:
            token = _serializer().dumps(user.email)
            reset_url = url_for("auth.reset_password", token=token, _external=True)
            try:
                sent = _send_reset_email(user, reset_url)
            except Exception:
                sent = False
            if not sent and current_app.debug:
                flash(f"Email is not configured. Local reset link: {reset_url}", "warning")
        flash("If an account exists for that email, a password reset link has been generated.", "info")
        return redirect(url_for("auth.login"))
    return render_template("forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
@rate_limit(20, 300)
def reset_password(token):
    try:
        email = _serializer().loads(token, max_age=3600)
    except SignatureExpired:
        flash("This reset link has expired.", "danger")
        return redirect(url_for("auth.forgot_password"))
    except BadSignature:
        flash("Invalid reset link.", "danger")
        return redirect(url_for("auth.forgot_password"))

    user = User.query.filter_by(email=email).first_or_404()
    if request.method == "POST":
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            flash("Password must be at least 8 characters and include both letters and numbers.", "danger")
            return render_template("reset_password.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("reset_password.html")
        user.set_password(password)
        db.session.commit()
        flash("Password updated. Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("reset_password.html")
