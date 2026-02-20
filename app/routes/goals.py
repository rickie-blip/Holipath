from datetime import date

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..extensions import db
from ..models import Addiction, Goal

goals_bp = Blueprint("goals", __name__, url_prefix="/api/goals")


def _parse_date(value):
    try:
        return date.fromisoformat(value)
    except Exception:
        raise ValueError("target_date must be in YYYY-MM-DD format")


@goals_bp.get("")
@jwt_required()
def list_goals():
    user_id = int(get_jwt_identity())
    addiction_id = request.args.get("addiction_id", type=int)

    query = Goal.query.filter_by(user_id=user_id)
    if addiction_id:
        query = query.filter_by(addiction_id=addiction_id)

    items = query.order_by(Goal.id.desc()).all()
    return jsonify({"items": [goal.to_dict() for goal in items]})


@goals_bp.post("")
@jwt_required()
def create_goal():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    if not data.get("addiction_id") or not data.get("title"):
        return jsonify({"error": "addiction_id and title are required"}), 400

    addiction = Addiction.query.filter_by(id=int(data["addiction_id"]), user_id=user_id).first()
    if not addiction:
        return jsonify({"error": "Invalid addiction_id"}), 404

    target_date = None
    if data.get("target_date"):
        try:
            target_date = _parse_date(data["target_date"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    item = Goal(
        user_id=user_id,
        addiction_id=addiction.id,
        title=data["title"].strip(),
        notes=(data.get("notes") or "").strip() or None,
        target_date=target_date,
        completed=bool(data.get("completed", False)),
        is_milestone=bool(data.get("is_milestone", False)),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "Goal created", "item": item.to_dict()}), 201


@goals_bp.put("/<int:goal_id>")
@jwt_required()
def update_goal(goal_id):
    user_id = int(get_jwt_identity())
    item = Goal.query.filter_by(id=goal_id, user_id=user_id).first_or_404()
    data = request.get_json(silent=True) or {}

    if "title" in data and data["title"].strip():
        item.title = data["title"].strip()

    if "notes" in data:
        item.notes = (data.get("notes") or "").strip() or None

    if "completed" in data:
        item.completed = bool(data["completed"])

    if "is_milestone" in data:
        item.is_milestone = bool(data["is_milestone"])

    if "target_date" in data:
        if data["target_date"]:
            try:
                item.target_date = _parse_date(data["target_date"])
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
        else:
            item.target_date = None

    db.session.commit()
    return jsonify({"message": "Goal updated", "item": item.to_dict()})


@goals_bp.delete("/<int:goal_id>")
@jwt_required()
def delete_goal(goal_id):
    user_id = int(get_jwt_identity())
    item = Goal.query.filter_by(id=goal_id, user_id=user_id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Goal deleted"})
