"""MediBook - Appointment Service (port 5001).

Phase 1 scope: the Flask skeleton, GET /health and the one standard JSON
error format (ground rules 3 and 5).
The booking flows (book / cancel / complete) arrive in phases 2 and 3.

Run from the project root:  python -m services.appointment.app
"""

import os

import requests
from flask import Flask, jsonify

# Downstream URLs are imported from config for phases 2/3 (ground rule 6)
from services.appointment.config import (
    BILLING_SERVICE_URL,
    DOCTOR_SERVICE_URL,
    NOTIFICATION_SERVICE_URL,
    PATIENT_SERVICE_URL,
    REQUEST_TIMEOUT,
    SERVICE_NAME,
    SERVICE_PORT,
    get_db_connection,  # noqa: F401  (used once the appointments endpoints arrive)
)

# Initialize the web service
app = Flask(__name__)


# ---------------------------------------------------------------------------
# Standard error body (ground rule 3), used by every error below:
#   {"error": {"code": "SLOT_NOT_AVAILABLE", "message": "Slot 12 is already booked"}}
# ---------------------------------------------------------------------------
class ApiError(Exception):
    """Raise inside a route to answer with a JSON error and the right status."""

    def __init__(self, status_code, code, message):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def error_response(status_code, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status_code


@app.errorhandler(ApiError)
def handle_api_error(error):
    return error_response(error.status_code, error.code, error.message)


@app.errorhandler(400)
def handle_bad_request(error):
    return error_response(400, "VALIDATION_ERROR", "Missing or invalid input")


@app.errorhandler(401)
def handle_unauthorized(error):
    return error_response(401, "INVALID_CREDENTIALS", "Wrong email or password")


@app.errorhandler(404)
def handle_not_found(error):
    return error_response(404, "NOT_FOUND", "Resource not found")


@app.errorhandler(409)
def handle_conflict(error):
    return error_response(409, "CONFLICT", "Request conflicts with the current state")


@app.errorhandler(503)
def handle_service_unavailable(error):
    return error_response(
        503, "SERVICE_UNAVAILABLE", "A required service is temporarily unavailable"
    )


@app.errorhandler(500)
def handle_internal_error(error):
    # Safety net so a bug never answers with an HTML error page (ground rule 5)
    return error_response(500, "INTERNAL_ERROR", "An unexpected error occurred")


# ---------------------------------------------------------------------------
# Calls between services (ground rule 5): timeout=3, and a clean 503 when the
# other service is down instead of crashing or returning HTML.
# ---------------------------------------------------------------------------
def call_service(method, url, **kwargs):
    try:
        return requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service is temporarily unavailable, please try again",
        )


# ---------------------------------------------------------------------------
# Health check (required on all five services)
# ---------------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"}), 200


if __name__ == "__main__":
    # FLASK_DEBUG=1 turns on the reloader/debugger during development
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(port=SERVICE_PORT, debug=debug_mode)
