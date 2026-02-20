import os
from datetime import datetime

from flask import Blueprint, current_app, jsonify, request, url_for
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from flask_mail import Message
from itsdangerous import URLSafeTimedSerializer

from ..extensions import bcrypt, db, limiter, mail
from ..models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def _create_reset_token(user):
    return _serializer().dumps(user.email, salt="password-reset")


def _verify_reset_token(token, max_age=3600):
    try:
        email = _serializer().loads(token, salt="password-reset", max_age=max_age)
    except Exception:
        return None
    return User.query.filter_by(email=email).first()


def _get_json(required_fields):
    payload = request.get_json(silent=True) or {}
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return None, jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400
    return payload, None, None


@auth_bp.post("/register")
@limiter.limit("5 per minute")
def register():
    data, error_response, status = _get_json(["name", "email", "password"])
    if error_response:
        return error_response, status

    email = data["email"].strip().lower()
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email is already registered"}), 409

    password_hash = bcrypt.generate_password_hash(data["password"]).decode("utf-8")
    user = User(name=data["name"].strip(), email=email, password_hash=password_hash)
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({"message": "Registration successful", "access_token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data, error_response, status = _get_json(["email", "password"])
    if error_response:
        return error_response, status

    email = data["email"].strip().lower()
    user = User.query.filter_by(email=email).first()
    if not user or not bcrypt.check_password_hash(user.password_hash, data["password"]):
        return jsonify({"error": "Invalid email or password"}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({"message": "Login successful", "access_token": token, "user": user.to_dict()})


@auth_bp.get("/me")
@jwt_required()
def current_user():
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    return jsonify({"user": user.to_dict()})


@auth_bp.post("/request-password-reset")
@limiter.limit("3 per minute")
def request_password_reset():
    data, error_response, status = _get_json(["email"])
    if error_response:
        return error_response, status

    email = data["email"].strip().lower()
    user = User.query.filter_by(email=email).first()

    # Keep response generic to avoid account discovery.
    if user:
        token = _create_reset_token(user)
        reset_url = url_for("reset_password_page", token=token, _external=True)
        msg = Message(
            subject="Holipath Password Reset",
            recipients=[user.email],
            body=f"Reset your password: {reset_url}\nThis link expires in 1 hour.",
        )
        try:
            mail.send(msg)
        except Exception as exc:
            current_app.logger.warning("Failed to send reset email: %s", exc)

    return jsonify({"message": "If that email exists, a reset link was sent."})


@auth_bp.post("/reset-password/<token>")
@limiter.limit("5 per minute")
def reset_password(token):
    data, error_response, status = _get_json(["password"])
    if error_response:
        return error_response, status

    if len(data["password"]) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    user = _verify_reset_token(token)
    if not user:
        return jsonify({"error": "Invalid or expired reset token"}), 400

    user.password_hash = bcrypt.generate_password_hash(data["password"]).decode("utf-8")
    db.session.commit()
    return jsonify({"message": "Password reset successful"})


@auth_bp.put("/me")
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    data = request.get_json(silent=True) or {}

    if "name" in data and data["name"].strip():
        user.name = data["name"].strip()

    if "email" in data and data["email"].strip():
        email = data["email"].strip().lower()
        existing = User.query.filter_by(email=email).first()
        if existing and existing.id != user.id:
            return jsonify({"error": "Email is already in use"}), 409
        user.email = email

    db.session.commit()
    return jsonify({"message": "Profile updated", "user": user.to_dict()})


@auth_bp.delete("/me")
@jwt_required()
def delete_profile():
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "User account deleted"})
