from datetime import date

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..extensions import db
from ..models import Addiction, DailyCheckIn

checkins_bp = Blueprint("checkins", __name__, url_prefix="/api/checkins")


def _parse_date(value):
    try:
        return date.fromisoformat(value)
    except Exception:
        raise ValueError("date must be in YYYY-MM-DD format")


@checkins_bp.get("")
@jwt_required()
def list_checkins():
    user_id = int(get_jwt_identity())
    addiction_id = request.args.get("addiction_id", type=int)

    query = DailyCheckIn.query.filter_by(user_id=user_id)
    if addiction_id:
        query = query.filter_by(addiction_id=addiction_id)

    records = query.order_by(DailyCheckIn.date.desc()).all()
    return jsonify({"items": [item.to_dict() for item in records]})


@checkins_bp.post("")
@jwt_required()
def create_checkin():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    required = ["addiction_id", "mood", "cravings"]
    missing = [field for field in required if field not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    if not (1 <= int(data["mood"]) <= 10 and 1 <= int(data["cravings"]) <= 10):
        return jsonify({"error": "mood and cravings must be between 1 and 10"}), 400

    addiction = Addiction.query.filter_by(id=int(data["addiction_id"]), user_id=user_id).first()
    if not addiction:
        return jsonify({"error": "Invalid addiction_id"}), 404

    checkin_date = date.today()
    if data.get("date"):
        try:
            checkin_date = _parse_date(data["date"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    item = DailyCheckIn(
        user_id=user_id,
        addiction_id=addiction.id,
        mood=int(data["mood"]),
        cravings=int(data["cravings"]),
        journal_text=(data.get("journal_text") or "").strip() or None,
        date=checkin_date,
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "Check-in recorded", "item": item.to_dict()}), 201


@checkins_bp.put("/<int:checkin_id>")
@jwt_required()
def update_checkin(checkin_id):
    user_id = int(get_jwt_identity())
    item = DailyCheckIn.query.filter_by(id=checkin_id, user_id=user_id).first_or_404()
    data = request.get_json(silent=True) or {}

    if "mood" in data:
        mood = int(data["mood"])
        if not 1 <= mood <= 10:
            return jsonify({"error": "mood must be between 1 and 10"}), 400
        item.mood = mood

    if "cravings" in data:
        cravings = int(data["cravings"])
        if not 1 <= cravings <= 10:
            return jsonify({"error": "cravings must be between 1 and 10"}), 400
        item.cravings = cravings

    if "journal_text" in data:
        item.journal_text = (data.get("journal_text") or "").strip() or None

    if "date" in data and data["date"]:
        try:
            item.date = _parse_date(data["date"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    db.session.commit()
    return jsonify({"message": "Check-in updated", "item": item.to_dict()})


@checkins_bp.delete("/<int:checkin_id>")
@jwt_required()
def delete_checkin(checkin_id):
    user_id = int(get_jwt_identity())
    item = DailyCheckIn.query.filter_by(id=checkin_id, user_id=user_id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Check-in deleted"})
