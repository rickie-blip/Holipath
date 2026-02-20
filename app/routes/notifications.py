from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_mail import Message

from ..extensions import db, mail
from ..models import Notification, User

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


def _parse_datetime(value):
    try:
        return datetime.fromisoformat(value)
    except Exception:
        raise ValueError("send_at must be an ISO datetime")


@notifications_bp.get("")
@jwt_required()
def list_notifications():
    user_id = int(get_jwt_identity())
    items = Notification.query.filter_by(user_id=user_id).order_by(Notification.created_at.desc()).all()
    return jsonify({"items": [item.to_dict() for item in items]})


@notifications_bp.post("")
@jwt_required()
def create_notification():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    if not data.get("title") or not data.get("message"):
        return jsonify({"error": "title and message are required"}), 400

    send_at = None
    if data.get("send_at"):
        try:
            send_at = _parse_datetime(data["send_at"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    item = Notification(
        user_id=user_id,
        title=data["title"].strip(),
        message=data["message"].strip(),
        kind=(data.get("kind") or "reminder").strip(),
        send_at=send_at,
        is_read=bool(data.get("is_read", False)),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "Notification created", "item": item.to_dict()}), 201


@notifications_bp.put("/<int:notification_id>")
@jwt_required()
def update_notification(notification_id):
    user_id = int(get_jwt_identity())
    item = Notification.query.filter_by(id=notification_id, user_id=user_id).first_or_404()
    data = request.get_json(silent=True) or {}

    if "title" in data and data["title"].strip():
        item.title = data["title"].strip()

    if "message" in data and data["message"].strip():
        item.message = data["message"].strip()

    if "kind" in data and data["kind"].strip():
        item.kind = data["kind"].strip()

    if "is_read" in data:
        item.is_read = bool(data["is_read"])

    if "send_at" in data:
        if data["send_at"]:
            try:
                item.send_at = _parse_datetime(data["send_at"])
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
        else:
            item.send_at = None

    db.session.commit()
    return jsonify({"message": "Notification updated", "item": item.to_dict()})


@notifications_bp.delete("/<int:notification_id>")
@jwt_required()
def delete_notification(notification_id):
    user_id = int(get_jwt_identity())
    item = Notification.query.filter_by(id=notification_id, user_id=user_id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Notification deleted"})


@notifications_bp.post("/send-reminders")
@jwt_required()
def send_reminders():
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    reminders = Notification.query.filter_by(user_id=user_id, kind="reminder", is_read=False).all()

    sent = 0
    for reminder in reminders:
        msg = Message(
            subject=f"Holipath Reminder: {reminder.title}",
            recipients=[user.email],
            body=reminder.message,
        )
        try:
            mail.send(msg)
            sent += 1
        except Exception:
            continue

    return jsonify({"message": "Reminder send attempt completed", "sent": sent})
