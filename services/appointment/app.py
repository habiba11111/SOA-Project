"""MediBook - Appointment Service (port 5001)."""

import os

import requests
from flask import Flask, jsonify, request

# Downstream URLs are imported from config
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



# Standard error body
#   {"error": {"code": "SLOT_NOT_AVAILABLE", "message": "Slot 12 is already booked"}}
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



# Calls between services : timeout=3, and a clean 503 when the
# other service is down instead of crashing or returning HTML.

def call_service(method, url, **kwargs):
    try:
        return requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service is temporarily unavailable, please try again",
        )


# Health check

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"}), 200



# POST /api/appointments/book
@app.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    # validate the body 
    data = request.get_json(silent=True) or {}
    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")
    slot_id = data.get("slot_id")
    reason = data.get("reason")

    if not all([patient_id, doctor_id, slot_id, reason]):
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "patient_id, doctor_id, slot_id, and reason are required",
        )
    for value, name in [
        (patient_id, "patient_id"),
        (doctor_id, "doctor_id"),
        (slot_id, "slot_id"),
    ]:
        if not isinstance(value, int) or value <= 0:
            raise ApiError(
                400, "VALIDATION_ERROR", f"{name} must be a positive integer"
            )

    # the patient must exist
    patient_resp = call_service(
        "GET", f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}"
    )
    if patient_resp.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Patient with id {patient_id} not found")
    if patient_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Patient Service unavailable")
    patient = patient_resp.json()

    # fetch the slot
    slot_resp = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}")
    if slot_resp.status_code == 404:
        raise ApiError(
            404, "NOT_FOUND", f"Slot with id {slot_id} for doctor {doctor_id} not found"
        )
    if slot_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")
    slot = slot_resp.json()

    # the slot must belong to the requested doctor.
    if slot.get("doctor_id") != doctor_id:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            f"Slot {slot_id} does not belong to doctor {doctor_id}",
        )

    # Needed for the booking response : doctor name and room.
    doctor_resp = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}")
    if doctor_resp.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if doctor_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")
    doctor = doctor_resp.json()

    # reserve the slot (one atomic UPDATE)
    if slot.get("status") != "AVAILABLE":
        raise ApiError(
            409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked"
        )
    reserve_resp = call_service(
        "PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/reserve"
    )
    if reserve_resp.status_code == 409:
        raise ApiError(
            409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked"
        )
    if reserve_resp.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if reserve_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")

    # insert the appointment in our own table
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO appointments
                    (patient_id, doctor_id, slot_id, reason, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (patient_id, doctor_id, slot_id, reason, "CONFIRMED"),
            )
            conn.commit()
            appointment_id = cursor.lastrowid
        finally:
            cursor.close()
            conn.close()
    except Exception:
        # Section 6: "a booking must never leave a slot BOOKED with no
        # appointment". If the insert fails, give the slot back first.
        try:
            call_service(
                "PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release"
            )
        except ApiError:
            pass
        raise ApiError(
            503, "SERVICE_UNAVAILABLE", "Booking failed, please try again"
        )

    # create the invoice 
    invoice_resp = None
    try:
        invoice_resp = call_service(
            "POST",
            f"{BILLING_SERVICE_URL}/api/billing/invoices",
            json={
                "appointment_id": appointment_id,
                "patient_id": patient_id,
                "doctor_id": doctor_id,
            },
        )
    except ApiError:
        pass

    if invoice_resp is None or invoice_resp.status_code != 201:
        # Compensation: undo steps 4 and 5 so no slot stays BOOKED without an
        # appointment and no appointment is left without an invoice.
        try:
            call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release")
        except ApiError:
            pass

        try:
            rollback_conn = get_db_connection()
            rollback_cursor = rollback_conn.cursor()
            rollback_cursor.execute(
                "UPDATE appointments SET status = %s WHERE appointment_id = %s",
                ("CANCELLED", appointment_id),
            )
            rollback_conn.commit()
            rollback_cursor.close()
            rollback_conn.close()
        except Exception:
            pass

        raise ApiError(
            503, "SERVICE_UNAVAILABLE", "Booking failed, please try again"
        )

    invoice = invoice_resp.json()

    # notification (best effort)
    # If this fails the booking still succeeds, we just answer "FAILED".
    notification_status = "FAILED"
    try:
        notification_resp = call_service(
            "POST",
            f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
        )
        if notification_resp.status_code == 201:
            notification_status = "SENT"
    except ApiError:
        pass

    #  the booking response (section 5.4) 
    return (
        jsonify(
            {
                "appointment_id": appointment_id,
                "status": "CONFIRMED",
                "doctor": {
                    "doctor_id": doctor["doctor_id"],
                    "name": doctor["name"],
                    "room": doctor["room"],
                },
                "slot": {
                    "slot_id": slot["slot_id"],
                    "slot_date": slot["slot_date"],
                    "start_time": slot["start_time"],
                },
                "invoice": {
                    "total": invoice["total"],
                    "insurance_covered": invoice["insurance_covered"],
                    "booking_fee": invoice["booking_fee"],
                },
                "notification": notification_status,
            }
        ),
        201,
    )


# GET endpoints

def _format_timestamps(row):
    """Ground rule 2: dates are YYYY-MM-DD and times are HH:MM."""
    for key in ("created_at", "updated_at"):
        value = row.get(key)
        if value is not None:
            row[key] = value.strftime("%Y-%m-%d %H:%M")
    return row


@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if row is None:
        raise ApiError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

    return jsonify(_format_timestamps(row)), 200


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id = request.args.get("patient_id", type=int)
    if patient_id is None:
        raise ApiError(
            400, "VALIDATION_ERROR", "patient_id query parameter is required"
        )

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT * FROM appointments
            WHERE patient_id = %s
            ORDER BY appointment_id DESC
            """,
            (patient_id,),
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return jsonify([_format_timestamps(row) for row in rows]), 200

# PUT /api/appointments/<id>/cancel 
@app.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    # 1) load the appointment
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if row is None:
        raise ApiError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if row["status"] != "CONFIRMED":
        raise ApiError(409, "INVALID_STATUS", f"Appointment {appointment_id} is not CONFIRMED")

    # 2) set status to CANCELLED
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s",
            ("CANCELLED", appointment_id),
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    # 3) release the slot (it can be booked again)
    release_resp = call_service(
        "PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{row['slot_id']}/release"
    )
    if release_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")

    # 4) cancel the invoice
    invoice_resp = call_service(
        "PUT", f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel"
    )
    if invoice_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Billing Service unavailable")

    # 5) notification — best effort: if it fails the cancellation still succeeds
    try:
        call_service(
            "POST",
            f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CANCELLED"},
        )
    except ApiError:
        pass

    # 6) return 200 with the updated appointment
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        updated = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    return jsonify(_format_timestamps(updated)), 200

if __name__ == "__main__":
    # FLASK_DEBUG=1 turns on the reloader/debugger during development
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(port=SERVICE_PORT, debug=debug_mode)
