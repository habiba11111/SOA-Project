"""MediBook - Appointment Service (port 5001)."""

import os
from datetime import datetime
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
    doctor_id = request.args.get("doctor_id", type=int)
    date_str = request.args.get("date")

    # GET /api/appointments?doctor_id=1&date=2026-12-27
    if doctor_id is not None:
        if doctor_id <= 0:
            raise ApiError(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")
        if not date_str:
            raise ApiError(
                400, "VALIDATION_ERROR", "date query parameter is required with doctor_id"
            )
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            raise ApiError(400, "VALIDATION_ERROR", "date must be in YYYY-MM-DD format")
        return doctor_appointments_by_date(doctor_id, date_str)

    # existing patient mode (unchanged, used by Patient Service / JSP)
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


def doctor_appointments_by_date(doctor_id, date_str):
    """ The appointments table has no date column, so each appointment's slot is
    fetched from the Doctor & Schedule Service (ground rule 1: we never read
    the `slots` table ourselves) and only the ones on `date_str` are kept."""

    # 1) The doctor must exist (404), and we need his name for the response.
    doctor_resp = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}")
    if doctor_resp.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if doctor_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")
    doctor = doctor_resp.json()

    # 2) This doctor's appointments
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT * FROM appointments
            WHERE doctor_id = %s
            ORDER BY appointment_id DESC
            """,
            (doctor_id,),
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    # 3) Keep the ones whose slot falls on the requested date.
    appointments = []
    for row in rows:
        # Get each slot with its date, so slots data is needed
        slot_resp = call_service(
            "GET", f"{DOCTOR_SERVICE_URL}/api/slots/{row['slot_id']}"
        )
        if slot_resp.status_code == 404:
            continue
        # call_service already raises a clean 503 if the Doctor Service is down.
        if slot_resp.status_code != 200:
            raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")
        slot = slot_resp.json()

        if slot.get("slot_date") != date_str:
            continue

        item = _format_timestamps(row)
        item["slot_date"] = slot["slot_date"]
        item["start_time"] = slot["start_time"]
        appointments.append(item)

    # 4) Patient names - one call per unique patient, only for the appointments that survived the date filter.
    #    Ground rule 1: `patients` belongs to the Patient Service, so we call its API instead of reading the table.
    patient_names = {}
    for item in appointments:
        pid = item["patient_id"]
        if pid in patient_names:
            continue  # already fetched this patient
        patient_resp = call_service(
            "GET", f"{PATIENT_SERVICE_URL}/api/patients/{pid}"
        )
        if patient_resp.status_code == 404:
            # if patient deleted show a placeholder instead of breaking the whole dashboard.
            patient_names[pid] = "Unknown patient"
            continue
        # call_service already raises a clean 503 when the service is down.
        if patient_resp.status_code != 200:
            raise ApiError(503, "SERVICE_UNAVAILABLE", "Patient Service unavailable")
        patient_names[pid] = patient_resp.json().get("name") or "Unknown patient"

    # Add the patient name in each appointment
    for item in appointments:
        item["patient_name"] = patient_names[item["patient_id"]]

    # 5) Earliest appointment of the day first.
    appointments.sort(key=lambda a: (a["slot_date"], a["start_time"]))

    return (
        jsonify(
            {
                "doctor": {
                    "doctor_id": doctor["doctor_id"],
                    "name": doctor["name"],
                    "specialty": doctor["specialty"],
                },
                "date": date_str,
                "appointments": appointments,
            }
        ),
        200,
    )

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


# PUT /api/appointments/<id>/reschedule
@app.route("/api/appointments/<int:appointment_id>/reschedule", methods=["PUT"])
def reschedule_appointment(appointment_id):
    # 1) validate the body
    data = request.get_json(silent=True) or {}
    new_slot_id = data.get("new_slot_id")

    if new_slot_id is None:
        raise ApiError(400, "VALIDATION_ERROR", "new_slot_id is required")
    if isinstance(new_slot_id, bool) or not isinstance(new_slot_id, int) or new_slot_id <= 0:
        raise ApiError(400, "VALIDATION_ERROR", "new_slot_id must be a positive integer")

    # 2) load the appointment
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
        raise ApiError(
            409, "INVALID_STATUS", f"Appointment {appointment_id} is not CONFIRMED"
        )

    old_slot_id = row["slot_id"]
    if new_slot_id == old_slot_id:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "new_slot_id must be different from the current slot",
        )

    # 3) fetch the new slot
    slot_resp = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/slots/{new_slot_id}")
    if slot_resp.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Slot {new_slot_id} not found")
    if slot_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")
    slot = slot_resp.json()

    # the new slot must belong to the same doctor as the appointment
    if slot.get("doctor_id") != row["doctor_id"]:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            f"Slot {new_slot_id} does not belong to doctor {row['doctor_id']}",
        )

    # 4) reserve the new slot (one atomic UPDATE)
    if slot.get("status") != "AVAILABLE":
        raise ApiError(
            409, "SLOT_NOT_AVAILABLE", f"Slot {new_slot_id} is already booked"
        )
    reserve_resp = call_service(
        "PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{new_slot_id}/reserve"
    )
    if reserve_resp.status_code == 409:
        raise ApiError(
            409, "SLOT_NOT_AVAILABLE", f"Slot {new_slot_id} is already booked"
        )
    if reserve_resp.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Slot {new_slot_id} not found")
    if reserve_resp.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Doctor Service unavailable")

    # 5) point the appointment at the new slot
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE appointments SET slot_id = %s WHERE appointment_id = %s",
                (new_slot_id, appointment_id),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
    except Exception:
        # never leave the new slot BOOKED without an appointment
        try:
            call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{new_slot_id}/release")
        except ApiError:
            pass
        raise ApiError(
            503, "SERVICE_UNAVAILABLE", "Rescheduling failed, please try again"
        )

    # 6) release the old slot (it can be booked again)
    try:
        release_resp = call_service(
            "PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{old_slot_id}/release"
        )
    except ApiError:
        release_resp = None
    if release_resp is None or release_resp.status_code not in (200, 409):
        # compensation: undo step 5 so the appointment keeps its old slot,
        # then give the new slot back.
        try:
            rollback_conn = get_db_connection()
            rollback_cursor = rollback_conn.cursor()
            rollback_cursor.execute(
                "UPDATE appointments SET slot_id = %s WHERE appointment_id = %s",
                (old_slot_id, appointment_id),
            )
            rollback_conn.commit()
            rollback_cursor.close()
            rollback_conn.close()
        except Exception:
            pass
        try:
            call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{new_slot_id}/release")
        except ApiError:
            pass
        raise ApiError(
            503, "SERVICE_UNAVAILABLE", "Rescheduling failed, please try again"
        )

    # 7) notification (best effort)
    # If this fails the reschedule still succeeds, we just answer "FAILED".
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

    # 8) return the updated appointment (with the old slot for the client)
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

    result = _format_timestamps(updated)
    result["previous_slot_id"] = old_slot_id
    result["notification"] = notification_status
    return jsonify(result), 200

# PUT /api/appointments/<id>/complete 
@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    # 1) load the appointment: 404 if missing, 409 if it is not CONFIRMED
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
        raise ApiError(
            409, "INVALID_STATUS", f"Appointment {appointment_id} is not CONFIRMED"
        )

    # 2) set the status to COMPLETED. The WHERE status='CONFIRMED' makes this
    #    atomic: a double click can never count the same visit twice.
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE appointments SET status = %s "
            "WHERE appointment_id = %s AND status = %s",
            ("COMPLETED", appointment_id, "CONFIRMED"),
        )
        conn.commit()
        changed = cursor.rowcount
    finally:
        cursor.close()
        conn.close()
    if changed == 0:
        raise ApiError(
            409, "INVALID_STATUS", f"Appointment {appointment_id} is not CONFIRMED"
        )

    # 3) add one completed visit to the patient (this is how loyalty is earned).
    #    If the Patient Service fails, undo step 2 so the visit is not lost.
    visits_ok = False
    try:
        visits_resp = call_service(
            "PUT", f"{PATIENT_SERVICE_URL}/api/patients/{row['patient_id']}/visits"
        )
        visits_ok = visits_resp.status_code == 200
    except ApiError:
        pass

    if not visits_ok:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE appointments SET status = %s "
                "WHERE appointment_id = %s AND status = %s",
                ("CONFIRMED", appointment_id, "COMPLETED"),
            )
            conn.commit()
            cursor.close()
            conn.close()
        except Exception:
            pass
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Patient Service unavailable")

    # 4) notification: best effort. If it fails the visit is still completed.
    notification_status = "FAILED"
    try:
        notification_resp = call_service(
            "POST",
            f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "COMPLETED"},
        )
        if notification_resp.status_code == 201:
            notification_status = "SENT"
    except ApiError:
        pass

    # 5) return 200 with the updated appointment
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

    result = _format_timestamps(updated)
    result["notification"] = notification_status
    return jsonify(result), 200

if __name__ == "__main__":
    # FLASK_DEBUG=1 turns on the reloader/debugger during development
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(port=SERVICE_PORT, debug=debug_mode)
