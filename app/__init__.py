import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template
from flask_wtf.csrf import generate_csrf

from .extensions import bcrypt, cors, csrf, db, jwt, limiter, mail, migrate


def create_app():
    load_dotenv()

    app = Flask(
        __name__,
        template_folder="../frontend/templates",
        static_folder="../frontend/static",
        static_url_path="/static",
    )

    # Core security and data config.
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "jwt-dev-secret-change-me")
    database_url = os.getenv("DATABASE_URL")
    using_sqlite_fallback = False
    if not database_url:
        # Development fallback so the app can run without PostgreSQL setup.
        database_url = "sqlite:///holipath_dev.db"
        using_sqlite_fallback = True
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Mail settings for reset and reminder emails.
    app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", "587"))
    app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
    app.config["MAIL_USE_SSL"] = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
    app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
    app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
    app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER", os.getenv("MAIL_USERNAME", "noreply@example.com"))

    # JWT lifetime in seconds from env.
    access_seconds = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "86400"))
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(seconds=access_seconds)

    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    from .routes.addictions import addictions_bp
    from .routes.auth import auth_bp
    from .routes.checkins import checkins_bp
    from .routes.goals import goals_bp
    from .routes.notifications import notifications_bp
    from .routes.queries import queries_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(addictions_bp)
    app.register_blueprint(checkins_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(queries_bp)
    app.register_blueprint(notifications_bp)

    # Convenience for local development: ensure SQLite fallback has tables.
    if using_sqlite_fallback:
        with app.app_context():
            db.create_all()

    @app.after_request
    def attach_csrf_cookie(response):
        # Frontend JS reads this cookie and echoes it in X-CSRFToken headers.
        response.set_cookie("csrf_token", generate_csrf(), samesite="Lax", secure=False)
        return response

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    # Frontend pages served by Flask so one process launches both UI and API.
    @app.get("/")
    def home():
        return render_template("login.html")

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/register")
    def register_page():
        return render_template("register.html")

    @app.get("/password-reset")
    def reset_request_page():
        return render_template("password_reset_request.html")

    @app.get("/reset-password/<token>")
    def reset_password_page(token):
        return render_template("password_reset.html", token=token)

    @app.get("/dashboard")
    def dashboard_page():
        return render_template("dashboard.html")

    @app.get("/addictions/<int:addiction_id>")
    def addiction_detail_page(addiction_id):
        return render_template("addiction_detail.html", addiction_id=addiction_id)

    @app.get("/checkins")
    def checkins_page():
        return render_template("checkins.html")

    @app.get("/goals")
    def goals_page():
        return render_template("goals.html")

    @app.get("/guidance")
    def guidance_page():
        return render_template("guidance.html")

    @app.get("/notifications")
    def notifications_page():
        return render_template("notifications.html")

    return app
