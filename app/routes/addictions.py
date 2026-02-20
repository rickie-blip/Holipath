from datetime import date

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..extensions import db
from ..models import Addiction, RelapseLog

addictions_bp = Blueprint("addictions", __name__, url_prefix="/api/addictions")


def _parse_date(value, field_name):
    try:
        return date.fromisoformat(value)
    except Exception:
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format")


@addictions_bp.get("")
@jwt_required()
def list_addictions():
    user_id = int(get_jwt_identity())
    addictions = Addiction.query.filter_by(user_id=user_id).order_by(Addiction.created_at.desc()).all()
    return jsonify({"items": [item.to_dict() for item in addictions]})


@addictions_bp.post("")
@jwt_required()
def create_addiction():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    if not data.get("name") or not data.get("start_date"):
        return jsonify({"error": "name and start_date are required"}), 400

    try:
        start_date = _parse_date(data["start_date"], "start_date")
        last_relapse = _parse_date(data["last_relapse"], "last_relapse") if data.get("last_relapse") else None
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    addiction = Addiction(
        user_id=user_id,
        name=data["name"].strip(),
        description=data.get("description", "").strip() or None,
        start_date=start_date,
        last_relapse=last_relapse,
    )
    db.session.add(addiction)
    db.session.commit()
    return jsonify({"message": "Addiction created", "item": addiction.to_dict()}), 201


@addictions_bp.get("/<int:addiction_id>")
@jwt_required()
def get_addiction(addiction_id):
    user_id = int(get_jwt_identity())
    addiction = Addiction.query.filter_by(id=addiction_id, user_id=user_id).first_or_404()
    return jsonify({"item": addiction.to_dict()})


@addictions_bp.put("/<int:addiction_id>")
@jwt_required()
def update_addiction(addiction_id):
    user_id = int(get_jwt_identity())
    addiction = Addiction.query.filter_by(id=addiction_id, user_id=user_id).first_or_404()
    data = request.get_json(silent=True) or {}

    if "name" in data and data["name"].strip():
        addiction.name = data["name"].strip()

    if "description" in data:
        addiction.description = data.get("description") or None

    if "start_date" in data and data["start_date"]:
        try:
            addiction.start_date = _parse_date(data["start_date"], "start_date")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    if "last_relapse" in data:
        try:
            addiction.last_relapse = _parse_date(data["last_relapse"], "last_relapse") if data["last_relapse"] else None
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    db.session.commit()
    return jsonify({"message": "Addiction updated", "item": addiction.to_dict()})


@addictions_bp.delete("/<int:addiction_id>")
@jwt_required()
def delete_addiction(addiction_id):
    user_id = int(get_jwt_identity())
    addiction = Addiction.query.filter_by(id=addiction_id, user_id=user_id).first_or_404()
    db.session.delete(addiction)
    db.session.commit()
    return jsonify({"message": "Addiction deleted"})


@addictions_bp.get("/<int:addiction_id>/relapses")
@jwt_required()
def list_relapses(addiction_id):
    user_id = int(get_jwt_identity())
    Addiction.query.filter_by(id=addiction_id, user_id=user_id).first_or_404()
    relapses = RelapseLog.query.filter_by(user_id=user_id, addiction_id=addiction_id).order_by(RelapseLog.date.desc()).all()
    return jsonify({"items": [r.to_dict() for r in relapses]})


@addictions_bp.post("/<int:addiction_id>/relapses")
@jwt_required()
def create_relapse(addiction_id):
    user_id = int(get_jwt_identity())
    addiction = Addiction.query.filter_by(id=addiction_id, user_id=user_id).first_or_404()
    data = request.get_json(silent=True) or {}

    if not data.get("trigger"):
        return jsonify({"error": "trigger is required"}), 400

    relapse_date = date.today()
    if data.get("date"):
        try:
            relapse_date = _parse_date(data["date"], "date")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    relapse = RelapseLog(
        user_id=user_id,
        addiction_id=addiction_id,
        trigger=data["trigger"].strip(),
        notes=data.get("notes", "").strip() or None,
        date=relapse_date,
    )
    addiction.last_relapse = relapse_date
    db.session.add(relapse)
    db.session.commit()
    return jsonify({"message": "Relapse logged", "item": relapse.to_dict(), "addiction": addiction.to_dict()}), 201


@addictions_bp.delete("/relapses/<int:relapse_id>")
@jwt_required()
def delete_relapse(relapse_id):
    user_id = int(get_jwt_identity())
    relapse = RelapseLog.query.filter_by(id=relapse_id, user_id=user_id).first_or_404()
    db.session.delete(relapse)
    db.session.commit()
    return jsonify({"message": "Relapse deleted"})
