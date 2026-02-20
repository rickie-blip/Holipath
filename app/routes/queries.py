import os

import requests
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..extensions import db, limiter
from ..models import WebQuery

queries_bp = Blueprint("queries", __name__, url_prefix="/api/queries")


def _call_guidance_model(question):
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    if not api_key:
        # Safe fallback when no external model key is configured.
        response_text = (
            "Start with one concrete step today: remove immediate triggers, message a trusted person, "
            "and schedule a support check-in within 24 hours. If withdrawal risk exists, seek clinical help immediately."
        )
        sources = [
            "https://www.samhsa.gov/find-help/national-helpline",
            "https://www.cdc.gov/mentalhealth/stress-coping/index.html",
        ]
        return response_text, sources

    payload = {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": "You provide practical addiction recovery guidance. Keep answers short and actionable.",
            },
            {"role": "user", "content": question},
        ],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        resp = requests.post("https://api.openai.com/v1/responses", json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        output = data.get("output", [])
        answer = ""
        for block in output:
            for content in block.get("content", []):
                if content.get("type") == "output_text":
                    answer += content.get("text", "")
        answer = answer.strip() or "No response text available."
        return answer, ["https://platform.openai.com/docs/guides/text"]
    except Exception as exc:
        return f"Guidance API error: {exc}", ["https://platform.openai.com/docs"]


@queries_bp.get("")
@jwt_required()
def list_queries():
    user_id = int(get_jwt_identity())
    items = WebQuery.query.filter_by(user_id=user_id).order_by(WebQuery.created_at.desc()).all()
    return jsonify({"items": [item.to_dict() for item in items]})


@queries_bp.post("")
@jwt_required()
@limiter.limit("10 per hour")
def create_query():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()

    if not question:
        return jsonify({"error": "question is required"}), 400

    answer, sources = _call_guidance_model(question)
    item = WebQuery(user_id=user_id, question=question, response=answer, source_urls=sources)
    db.session.add(item)
    db.session.commit()

    return jsonify({"message": "Guidance generated", "item": item.to_dict()})
