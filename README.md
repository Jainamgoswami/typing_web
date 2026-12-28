# TYPEFLOW

A complete Python + Flask typing speed test, practice, learning, analytics, and administration platform.

TYPEFLOW measures typing speed and accuracy with a distraction-free typing area, stores real periodic performance samples, and turns them into progress charts, personalized analytics, leaderboards, achievements, and guided lessons.

---

## Features

- **Typing test**
  - Default 1-minute test; presets of 1, 2, 3, 5, and 10 minutes plus custom durations from 1 to 30 minutes.
  - Quick Start launches a 1-minute Easy English test immediately.
  - Four strictly separated difficulties: **Easy**, **Medium**, **Hard**, **Very Hard** (20+ original English passages each in the database).
  - English-only passages; standard words-per-minute (WPM) measurement.
  - Difficulty- and language-specific random passage selection, with automatic continuation so fast typists never run out of text.
  - 9 test modes: Timed Paragraph, Random Words, Sentence, Quote, Numbers, Punctuation, Code, Custom Text, and Endless.
  - Live WPM, accuracy, errors, progress bar, caret highlighting, pause/resume, restart, and a loud old typewriter click sound on every keystroke (on by default; turn it off anytime in **Settings → Experience → Typing sound**).
- **Metrics & reports**
  - Net WPM `(Correct characters / 5) / minutes`, Gross WPM, Raw WPM, CPM (characters per minute), Accuracy, consistency, errors per minute, completion rate, and correct/incorrect character and word counts.
  - Charts built from real periodic samples captured during the test.
  - Guest results stored in the session; registered results saved to the database.
  - PDF result download, CSV history export, and one-click share.
- **Accounts & personalization**
  - Registration, login, remember-me, secure password hashing (Werkzeug `scrypt`/`pbkdf2`), optional SMTP password reset, profile and settings (theme, font size, defaults, sounds, live stats).
  - Light productivity-first UI with an optional dark theme; responsive on desktop, tablet, and mobile.
- **Learning & practice**
  - Practice center with targeted drills (home row, numbers, punctuation, symbols, code, vocabulary).
  - 10 structured lessons including QWERTY layout and finger placement guidance, practice text, and completion tracking.
  - Daily challenge, leaderboards (daily/weekly/monthly/all-time by difficulty), dashboard, test history, and 12 unlockable achievements with XP.
- **Administration**
  - Role-based admin panel to manage users, passages, lessons, daily challenges, achievements, exercises, and site settings.
  - First admin is created securely from the command line (interactive password prompt, no hardcoded admin password).
- **Offline / PWA-ish support**
  - Bootstrap 5, Chart.js, Font Awesome, and Inter / JetBrains Mono fonts are **bundled locally** under `app/static/vendor/` — no CDN required.
  - Web app manifest, SVG app icon, and a service worker that precaches the UI shell and serves static assets offline.

---

## Requirements

- Python 3.12+
- SQLite (included with Python) for local development
- PostgreSQL 14+ (optional, for production)

---

## Quick start (Windows)

```bat
setup_windows.bat
```

Then:

```bat
flask --app run.py create-admin
run_windows.bat
```

Open <http://127.0.0.1:5000>.

## Quick start (Linux / macOS)

```bash
chmod +x setup_linux.sh
./setup_linux.sh
flask --app run.py create-admin
python run.py
```

## Manual setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # Windows: copy .env.example .env
# IMPORTANT: replace SECRET_KEY with a long random value, e.g.
# python -c "import secrets; print(secrets.token_hex(32))"

flask --app run.py init-db
python seed_data.py
flask --app run.py create-admin
python run.py
```

The app also creates missing tables on normal startup, so `init-db` is optional for a first local run. `seed_data.py` is idempotent and adds **80 English passages** (20 per difficulty across four levels), 10 lessons, 12 achievements, and 8 practice exercises along with the daily challenge.

### Creating the first administrator

`flask --app run.py create-admin` prompts for full name, username, email, and password using `getpass` (input is hidden). There is **no default admin account or password**.

Admin access is owner-only and strictly separated from normal accounts:
- Set `ADMIN_EMAIL` in the environment to the owner's email; only that email can ever be an admin (sign-ups are always normal users and cannot grant themselves admin rights).
- The admin panel requires a **separate owner sign-in at `/admin/login`** in addition to the owner account, and admins can sign out of it with `/admin/logout`.
- `create-admin` also supports non-interactive bootstrap via `ADMIN_FULL_NAME`, `ADMIN_USERNAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` (used by the Render build command), and removes admin flags from any non-owner account.

---

## Configuration (`.env`)

| Variable | Purpose |
| --- | --- |
| `FLASK_APP` | `run.py` |
| `FLASK_ENV` | `development` or `production` (defaults to development) |
| `SECRET_KEY` | Strong random secret for sessions, CSRF, and reset tokens. **Change this before use.** |
| `DATABASE_URL` | SQLAlchemy URI. Defaults to `sqlite:///typeflow.db` which resolves to `instance/typeflow.db`. |
| `ADMIN_EMAIL` | Owner email for the single administrator account and `/admin/login` (optional locally; required in production). |
| `MAIL_SERVER` | SMTP host for password reset emails (optional) |
| `MAIL_PORT` | SMTP port (default `587`) |
| `MAIL_USE_TLS` | `true` / `false` (default `true`) |
| `MAIL_USERNAME` | SMTP username |
| `MAIL_PASSWORD` | SMTP password / app password |
| `MAIL_DEFAULT_SENDER` | From address for reset emails |

If SMTP is not configured, password reset is available in debug mode via a locally flashed reset link; in production, configure SMTP to enable email delivery.

### PostgreSQL (production)

```bash
pip install psycopg2-binary
```

Set in `.env`:

```dotenv
FLASK_ENV=production
SECRET_KEY=<long-random-secret>
DATABASE_URL=postgresql://typeflow_user:strong_password@localhost:5432/typeflow
```

Then initialize schema and seed:

```bash
flask --app run.py db upgrade
python seed_data.py
flask --app run.py create-admin
```

Run behind a production WSGI server and HTTPS reverse proxy, e.g.:

```bash
gunicorn -w 4 -b 127.0.0.1:8000 "run:app"
```

Production config enables secure session and remember-me cookies; HTTPS is required for them to work.

---

## Database migrations & backups

Migrations live in `migrations/` (Flask-Migrate / Alembic):

```bash
flask --app run.py db migrate -m "Describe change"
flask --app run.py db upgrade
```

**SQLite backup** (copy the database file while the app is stopped or use SQLite's backup API):

```bash
python -c "import sqlite3; src=sqlite3.connect('instance/typeflow.db'); dst=sqlite3.connect('instance/typeflow.backup.db'); src.backup(dst); dst.close(); src.close()"
```

**PostgreSQL backup:**

```bash
pg_dump -U typeflow_user -Fc typeflow > typeflow_backup.dump
pg_restore -U typeflow_user -d typeflow typeflow_backup.dump
```

Back up `instance/typeflow.db` (or the PostgreSQL database) **and** `.env`, since `.env` holds `SECRET_KEY` and database credentials. Keep backups outside the project directory and restrict file permissions.

---

## Testing

```bash
python -m pytest -q
```

Tests cover metric calculations, passage sufficiency across all durations and difficulties, auth, guest and registered test submission, results/PDF/CSV, leaderboard, admin access control, settings, and main routes.

---

## Project structure

```text
TYPEFLOW/
├── app/
│   ├── __init__.py             # App factory, CLI commands, startup checks
│   ├── extensions.py           # db, login_manager, csrf, migrate
│   ├── models.py               # SQLAlchemy models
│   ├── routes/                 # main, auth, typing, practice, lessons,
│   │                           # dashboard, leaderboard, challenges, admin
│   ├── services/               # typing_engine, paragraph_service,
│   │                           # analytics_service, achievement_service, ...
│   ├── static/
│   │   ├── css/style.css
│   │   ├── js/                 # main.js, typing.js, service-worker.js
│   │   ├── images/icon.svg
│   │   ├── vendor/             # Local Bootstrap, Chart.js, Font Awesome, fonts
│   │   └── manifest.webmanifest
│   └── templates/              # Jinja2 templates (base.html + pages)
├── migrations/                 # Flask-Migrate versions
├── tests/                      # pytest suite
├── config.py
├── run.py
├── seed_data.py
├── requirements.txt
├── .env.example
├── setup_windows.bat / run_windows.bat
├── setup_linux.sh
└── README.md
```

---

## Security notes

- Passwords are hashed with Werkzeug; never stored in plain text.
- CSRF tokens protect all forms and JSON POST requests (`X-CSRFToken`).
- SQLAlchemy ORM parameterization prevents SQL injection; Jinja2 autoescaping prevents XSS.
- Session cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` in production.
- Owner-only admin panel with a separate `/admin/login` session; sign-ups can never become admins; rate limiting is applied to login, registration, password reset, and admin sign-in.
- Input validation enforces duration (1–30 min), difficulty, language, and mode values.
- 404/403/500 error handlers render dedicated templates without leaking stack traces.
