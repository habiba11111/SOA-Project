
"""MediBook - Notification Service (port 5005)."""

import os

import requests
from flask import Flask, jsonify, request

from .config import (
    APPOINTMENT_SERVICE_URL,
    BILLING_SERVICE_URL,
    DOCTOR_SERVICE_URL,
    PATIENT_SERVICE_URL,
    REQUEST_TIMEOUT,
    SERVICE_NAME,
    SERVICE_PORT,
    get_db_connection,
    CLINIC_NAME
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

# ---------------------------------------------------------------------------
# Phase 2 - Notification endpoints
# ---------------------------------------------------------------------------

VALID_TYPES = {"CONFIRMED", "CANCELLED", "COMPLETED"}
def fetch_or_raise(method, url, not_found_message):
    response = call_service(method, url)

    if response.status_code == 404:
        raise ApiError(404, "NOT_FOUND", not_found_message)

    if response.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "A required service is temporarily unavailable")

    try:
        return response.json()
    except ValueError:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "A required service returned an invalid response")


def build_messages(n_type, appointment_id, patient, doctor, slot, total):
    # Build the email subject, email body and SMS text
    first_name = patient["name"].split()[0]      
    word = n_type.lower()                        
    date = slot["slot_date"]                   
    time = slot["start_time"]          
    subject = f"[{CLINIC_NAME}] Appointment #{appointment_id} {word}"

    if n_type == "CONFIRMED":
        email_body = (
            f"Dear {first_name}, your appointment with {doctor['name']} "
            f"is on {date} at {time}, room {doctor['room']}. "
            f"Amount due: {total:.2f} EGP."
        )
        sms_text = (
            f"{CLINIC_NAME}: Appt #{appointment_id} {word} "
            f"{date} {time}. Pay {total:.2f} EGP."
        )
    else:
        # no Billing call for CANCELLED / COMPLETED, so no amount shown
        email_body = (
            f"Dear {first_name}, your appointment with {doctor['name']} "
            f"on {date} at {time}, room {doctor['room']}, has been {word}."
        )
        sms_text = (
            f"{CLINIC_NAME}: Appt #{appointment_id} {word} {date} {time}."
        )
    return subject, email_body, sms_text


# POST /api/notifications/send  ->  201 {"logged": 2}
@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json(silent=True) or {}
    appointment_id = data.get("appointment_id")
    n_type = data.get("type")

    if (not isinstance(appointment_id, int) or isinstance(appointment_id, bool) or appointment_id <= 0):
        raise ApiError(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")
    
    if n_type not in VALID_TYPES:
        raise ApiError(400, "VALIDATION_ERROR", "type must be CONFIRMED, CANCELLED or COMPLETED")

    # step 1: Appointment -> patient_id, doctor_id, slot_id 
    appointment = fetch_or_raise("GET", f"{APPOINTMENT_SERVICE_URL}/api/appointments/{appointment_id}",
                                    f"Appointment {appointment_id} not found")
    patient_id = appointment["patient_id"]
    doctor_id = appointment["doctor_id"]
    slot_id = appointment["slot_id"]

    # step 2: Patient -> name, email, phone 
    patient = fetch_or_raise("GET", f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}",
                                f"Patient {patient_id} not found")

    # step 3: Doctor service twice -> doctor + slot 
    doctor = fetch_or_raise("GET", f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
                                f"Doctor {doctor_id} not found")
    slot = fetch_or_raise("GET", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}",
                            f"Slot {slot_id} not found")

    # step 4: Billing only when CONFIRMED -> invoice total 
    total = None
    if n_type == "CONFIRMED":
        invoice = fetch_or_raise("GET", f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}",
                                    f"No invoice for appointment {appointment_id}",
        )
        total = float(invoice["total"])

    # step 5a: "send" = print EMAIL and SMS to the console 
    subject, email_body, sms_text = build_messages(
        n_type, appointment_id, patient, doctor, slot, total
    )
    print(f"EMAIL TO: {patient['email']}")
    print(f"Subject: {subject}")
    print(f"Body: {email_body}")
    print(f"SMS TO: {patient['phone']} | {sms_text}")

    # step 5b: insert the 2 log rows (EMAIL + SMS) 
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        try:
            for channel, message in (
                ("EMAIL", email_body),
                ("SMS", sms_text),
            ):
                cursor.execute(
                    """
                    INSERT INTO notification_log
                        (appointment_id, patient_id, channel, type, message)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (appointment_id, patient_id, channel, n_type, message),
                )
            connection.commit()
        finally:
            cursor.close()
            connection.close()
    except ApiError:
        raise
    except Exception:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")
    return jsonify({"logged": 2}), 201


# GET /api/notifications?patient_id=3  ->  that patient's messages, newest first
@app.route("/api/notifications", methods=["GET"])
def list_notifications():
    patient_id = request.args.get("patient_id", type=int)
    if patient_id is None:
        raise ApiError(400, "VALIDATION_ERROR", "patient_id query parameter is required")

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT notification_id, appointment_id, patient_id,
                       channel, type, message, sent_at
                FROM notification_log
                WHERE patient_id = %s
                ORDER BY notification_id DESC
                """,
                (patient_id,),
            )
            rows = cursor.fetchall()
        finally:
            cursor.close()
            connection.close()
    except ApiError:
        raise
    except Exception:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")

    for row in rows:
        if row.get("sent_at") is not None:
            row["sent_at"] = row["sent_at"].strftime("%Y-%m-%d %H:%M")
    return jsonify(rows), 200

if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(port=SERVICE_PORT, debug=debug_mode)
