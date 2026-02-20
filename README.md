# Holistic Addiction & Recovery Guide (Holipath)

A full-stack Flask + PostgreSQL web app for tracking addiction recovery, logging daily progress, setting goals, storing relapse history, and asking AI/web guidance questions.

## Tech Stack

- Backend: Flask, SQLAlchemy, Flask-Migrate, Flask-JWT-Extended
- Database: PostgreSQL
- Frontend: Jinja2 templates + Bootstrap + vanilla JavaScript
- Charts: Chart.js
- Security: bcrypt hashing, JWT auth, CSRF protection, rate limiting
- Email: Flask-Mail (password reset + reminders)

## Project Structure

```text
app/
  __init__.py
  extensions.py
  models.py
  routes/
    auth.py
    addictions.py
    checkins.py
    goals.py
    queries.py
    notifications.py
frontend/
  templates/
    base.html
    login.html
    register.html
    password_reset_request.html
    password_reset.html
    dashboard.html
    addiction_detail.html
    checkins.html
    goals.html
    guidance.html
    notifications.html
  static/
    css/styles.css
    js/app.js
run.py
requirements.txt
.env.example
README.md
```

## Features

- User auth with registration, login, JWT tokens, and bcrypt password hashing
- Password reset via email token
- CSRF protection for form/API posts (`X-CSRFToken` header from cookie)
- Rate-limited auth and guidance endpoints
- Addictions tracked per user with start date, relapse date, and live streak
- Daily check-ins (mood, cravings, journal)
- Goals/milestones per addiction
- Relapse logging with trigger and notes
- AI/web guidance query storage with source URLs
- Notification/reminder CRUD + optional reminder email sending

## Local Setup

1. Clone and open project.
2. Create and activate virtual environment:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy env template and fill secrets:

```bash
copy .env.example .env   # Windows
# or
cp .env.example .env     # macOS/Linux
```

5. Create PostgreSQL database named `holipath` (or update `DATABASE_URL`).

## Database Migrations

Run all migration commands from the project root:

```bash
# Windows PowerShell
$env:FLASK_APP = "run.py"
flask db init
flask db migrate -m "Initial schema"
flask db upgrade
```

On macOS/Linux:

```bash
export FLASK_APP=run.py
flask db init
flask db migrate -m "Initial schema"
flask db upgrade
```

## Run App (One Main File)

```bash
python run.py
```

Then open `http://localhost:5000`.

`run.py` launches both backend APIs and frontend pages in one Flask process.

## Main API Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/request-password-reset`
- `POST /api/auth/reset-password/<token>`
- `GET /api/auth/me`
- `PUT /api/auth/me`

- `GET/POST /api/addictions`
- `GET/PUT/DELETE /api/addictions/<id>`
- `GET/POST /api/addictions/<id>/relapses`
- `DELETE /api/addictions/relapses/<id>`

- `GET/POST /api/checkins`
- `PUT/DELETE /api/checkins/<id>`

- `GET/POST /api/goals`
- `PUT/DELETE /api/goals/<id>`

- `GET/POST /api/queries`

- `GET/POST /api/notifications`
- `PUT/DELETE /api/notifications/<id>`
- `POST /api/notifications/send-reminders`

## Notes

- Set `OPENAI_API_KEY` to enable live guidance responses from OpenAI.
- Without an API key, the app returns safe fallback guidance with trusted source links.
- Update `MAIL_*` variables with valid SMTP credentials to send reset/reminder emails.
