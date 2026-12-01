
"""MediBook - Notification Service (port 5005)."""

import os

import requests
from flask import Flask, jsonify

from services.notification.config import (
    APPOINTMENT_SERVICE_URL,
    BILLING_SERVICE_URL,
    DOCTOR_SERVICE_URL,
    PATIENT_SERVICE_URL,
    REQUEST_TIMEOUT,
    SERVICE_NAME,
    SERVICE_PORT,
)

app = Flask(__name__)


# Standard API error
class ApiError(Exception):

    def __init__(self, status_code, code, message):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def error_response(status_code, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code


# Centralized error handlers
@app.errorhandler(ApiError)
def handle_api_error(error):
    return error_response(
        error.status_code,
        error.code,
        error.message
    )


@app.errorhandler(400)
def handle_bad_request(error):
    return error_response(
        400, "VALIDATION_ERROR", "Missing or invalid input"
    )


@app.errorhandler(401)
def handle_unauthorized(error):
    return error_response(
        401, "INVALID_CREDENTIALS", "Wrong email or password"
    )


@app.errorhandler(404)
def handle_not_found(error):
    return error_response(
        404, "NOT_FOUND", "Resource not found"
    )


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return error_response(
        405, "METHOD_NOT_ALLOWED", "Method not allowed"
    )


@app.errorhandler(409)
def handle_conflict(error):
    return error_response(
        409, "CONFLICT", "Request conflicts with the current state"
    )


@app.errorhandler(500)
def handle_internal_error(error):
    return error_response(
        500, "INTERNAL_ERROR", "An unexpected error occurred"
    )


@app.errorhandler(503)
def handle_service_unavailable(error):
    return error_response(
        503, "SERVICE_UNAVAILABLE",
        "A required service is temporarily unavailable"
    )


# Communicate with other services
def call_service(method, url, **kwargs):
    try:
        return requests.request(
            method,
            url,
            timeout=REQUEST_TIMEOUT,
            **kwargs
        )
    except requests.RequestException:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service is temporarily unavailable"
        )


# Health Check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": SERVICE_NAME,
        "status": "UP"
    }), 200


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(port=SERVICE_PORT, debug=debug_mode)
