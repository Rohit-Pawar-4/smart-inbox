import logging
import os
import re

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

load_dotenv()

import db  # noqa: E402  (after load_dotenv so env vars are available)
from triage import triage_message  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("api")

app = Flask(__name__)

# Comma-separated list of allowed frontend origins, e.g.
# "https://my-app.vercel.app,http://localhost:5173". "*" allows all.
origins = [o.strip() for o in os.getenv("FRONTEND_ORIGIN", "*").split(",") if o.strip()]
CORS(app, origins=origins)

MAX_MESSAGE_LEN = 2000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[\d\s\-().]{7,20}$")


def validate_payload(data):
    """Return (clean_dict, error_message)."""
    if not isinstance(data, dict):
        return None, "Request body must be JSON"
    name = str(data.get("name", "")).strip()
    contact = str(data.get("contact", "")).strip()
    message = str(data.get("message", "")).strip()

    if not name:
        return None, "Name is required"
    if len(name) > 100:
        return None, "Name is too long (max 100 characters)"
    if not contact:
        return None, "Email or phone is required"
    if not (EMAIL_RE.match(contact) or PHONE_RE.match(contact)):
        return None, "Contact must be a valid email or phone number"
    if not message:
        return None, "Message is required"
    if len(message) > MAX_MESSAGE_LEN:
        return None, f"Message is too long (max {MAX_MESSAGE_LEN} characters)"
    return {"name": name, "contact": contact, "message": message}, None


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/inquiries")
def create_inquiry():
    clean, err = validate_payload(request.get_json(silent=True))
    if err:
        return jsonify({"error": err}), 400

    # Never raises: returns a safe fallback + error text if the LLM fails.
    triage, llm_error = triage_message(**clean)
    if llm_error:
        logger.warning("Saving inquiry with fallback triage: %s", llm_error)

    try:
        row = db.insert_inquiry(
            clean["name"], clean["contact"], clean["message"], triage, llm_error
        )
    except Exception:
        logger.exception("Database insert failed")
        return jsonify({"error": "Could not save inquiry. Please try again."}), 500

    return jsonify(row), 201


@app.get("/api/inquiries")
def get_inquiries():
    status = request.args.get("status")
    if status and status not in db.VALID_STATUSES:
        return jsonify({"error": f"status must be one of {db.VALID_STATUSES}"}), 400
    try:
        return jsonify(db.list_inquiries(status))
    except Exception:
        logger.exception("Database read failed")
        return jsonify({"error": "Could not load inquiries."}), 500


@app.patch("/api/inquiries/<int:inquiry_id>")
def patch_inquiry(inquiry_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in db.VALID_STATUSES:
        return jsonify({"error": f"status must be one of {db.VALID_STATUSES}"}), 400
    try:
        row = db.update_status(inquiry_id, status)
    except Exception:
        logger.exception("Database update failed")
        return jsonify({"error": "Could not update inquiry."}), 500
    if row is None:
        return jsonify({"error": "Inquiry not found"}), 404
    return jsonify(row)


@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def method_not_allowed(_):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(Exception)
def unhandled(exc):
    logger.exception("Unhandled error: %s", exc)
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
