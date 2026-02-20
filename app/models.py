from datetime import date, datetime

from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    addictions = db.relationship("Addiction", backref="user", lazy=True, cascade="all, delete-orphan")
    checkins = db.relationship("DailyCheckIn", backref="user", lazy=True, cascade="all, delete-orphan")
    goals = db.relationship("Goal", backref="user", lazy=True, cascade="all, delete-orphan")
    relapses = db.relationship("RelapseLog", backref="user", lazy=True, cascade="all, delete-orphan")
    web_queries = db.relationship("WebQuery", backref="user", lazy=True, cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="user", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "created_at": self.created_at.isoformat(),
        }


class Addiction(db.Model):
    __tablename__ = "addictions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    start_date = db.Column(db.Date, nullable=False)
    last_relapse = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    checkins = db.relationship("DailyCheckIn", backref="addiction", lazy=True, cascade="all, delete-orphan")
    goals = db.relationship("Goal", backref="addiction", lazy=True, cascade="all, delete-orphan")
    relapses = db.relationship("RelapseLog", backref="addiction", lazy=True, cascade="all, delete-orphan")

    @property
    def streak(self):
        baseline = self.last_relapse or self.start_date
        return max((date.today() - baseline).days, 0)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "start_date": self.start_date.isoformat(),
            "last_relapse": self.last_relapse.isoformat() if self.last_relapse else None,
            "streak": self.streak,
            "created_at": self.created_at.isoformat(),
        }


class DailyCheckIn(db.Model):
    __tablename__ = "daily_checkins"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    addiction_id = db.Column(db.Integer, db.ForeignKey("addictions.id"), nullable=False, index=True)
    mood = db.Column(db.Integer, nullable=False)
    cravings = db.Column(db.Integer, nullable=False)
    journal_text = db.Column(db.Text, nullable=True)
    date = db.Column(db.Date, nullable=False, default=date.today)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "addiction_id": self.addiction_id,
            "mood": self.mood,
            "cravings": self.cravings,
            "journal_text": self.journal_text,
            "date": self.date.isoformat(),
        }


class Goal(db.Model):
    __tablename__ = "goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    addiction_id = db.Column(db.Integer, db.ForeignKey("addictions.id"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    target_date = db.Column(db.Date, nullable=True)
    completed = db.Column(db.Boolean, default=False, nullable=False)
    is_milestone = db.Column(db.Boolean, default=False, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "addiction_id": self.addiction_id,
            "title": self.title,
            "notes": self.notes,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "completed": self.completed,
            "is_milestone": self.is_milestone,
        }


class RelapseLog(db.Model):
    __tablename__ = "relapse_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    addiction_id = db.Column(db.Integer, db.ForeignKey("addictions.id"), nullable=False, index=True)
    trigger = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    date = db.Column(db.Date, nullable=False, default=date.today)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "addiction_id": self.addiction_id,
            "trigger": self.trigger,
            "notes": self.notes,
            "date": self.date.isoformat(),
        }


class WebQuery(db.Model):
    __tablename__ = "web_queries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    source_urls = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "question": self.question,
            "response": self.response,
            "source_urls": self.source_urls or [],
            "created_at": self.created_at.isoformat(),
        }


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    kind = db.Column(db.String(50), nullable=False, default="reminder")
    send_at = db.Column(db.DateTime, nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "kind": self.kind,
            "send_at": self.send_at.isoformat() if self.send_at else None,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat(),
        }
