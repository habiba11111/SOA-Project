"""MediBook - Billing Service (port 5003)."""

import os

import requests
import mysql.connector
from flask import Flask, jsonify, request
from decimal import Decimal, ROUND_HALF_UP

from services.billing.config import (
    BOOKING_FEE, LOYALTY_DISCOUNT, LOYALTY_THRESHOLD,
    DOCTOR_SERVICE_URL, PATIENT_SERVICE_URL, REQUEST_TIMEOUT,
    SERVICE_NAME, SERVICE_PORT, get_db_connection,
)

# python -m services.billing.app

app = Flask(__name__)

# Errors Handling: all errors return JSON with "error" object, and a proper HTTP status code.
def error_response(code, message, status_code):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code

class ApiError(Exception):
    # used to raise an error with a specific HTTP status code and message
    def __init__(self, status_code, code, message):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


@app.errorhandler(ApiError)
def handle_api_error(error):
    return error_response(error.code, error.message, error.status_code)


@app.errorhandler(404)
def handle_not_found(error):
    return error_response("NOT_FOUND", "Resource not found", 404)


@app.errorhandler(400)
def handle_bad_request(error):
    return error_response("VALIDATION_ERROR", "Missing or invalid input", 400)


@app.errorhandler(409)
def handle_conflict(error):
    return error_response("CONFLICT", "Request conflicts with the current state", 409)

@app.errorhandler(405)
def handle_method_not_allowed(error):
    return error_response("VALIDATION_ERROR", "Method not allowed", 405)

@app.errorhandler(503)
def handle_service_unavailable(error):
    return error_response(
        "SERVICE_UNAVAILABLE",
        "A required service is temporarily unavailable, please try again",
        503,
    )


@app.errorhandler(500)
def handle_internal_error(error):
    # This is a catch-all for unexpected errors
    return error_response("INTERNAL_ERROR", "An unexpected error occurred", 500)


# Helper function to call downstream services with a timeout
def call_service(method, url, **kwargs):
    try:
        return requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service is temporarily unavailable, please try again",
        )

# Rules: everything is Decimal, rounded to 2 places
TWO_PLACES = Decimal("0.01")

# used to round money amounts to 2 decimal places, with ROUND_HALF_UP
def money(amount):
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

# used to convert Decimals to floats for JSON serialization
def to_floats(payload):
    return {
        key: (float(value) if isinstance(value, Decimal) else value)
        for key, value in payload.items()
    }


# Validation: ensure a field is a positive integer, else raise 400
def require_positive_int(payload, field):
    value = payload.get(field)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ApiError(400, "VALIDATION_ERROR", f"{field} must be a positive integer")
    return value


# Calling other services: propagate a real 404, turn anything else that goes wrong into 503
def fetch_or_raise(method, url, not_found_message):
    response = call_service(method, url)  # connection refused -> 503

    if response.status_code == 404:
        raise ApiError(404, "NOT_FOUND", not_found_message)

    if response.status_code != 200:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service is temporarily unavailable, please try again",
        )

    try:
        return response.json()
    except ValueError:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service returned an invalid response",
        )

def lookup_plan(plan_code):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT plan_code, coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
            """,
            (plan_code,),
        )
        return cursor.fetchone()
    except mysql.connector.Error:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "Database is temporarily unavailable",
        )
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def calculate_price(patient_id, doctor_id):
    # fee <- Doctor service
    doctor = fetch_or_raise(
        "GET",
        f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
        "Doctor not found",
    )
    fee = Decimal(str(doctor["consultation_fee"]))

    # plan + visits <- Patient service
    patient = fetch_or_raise(
        "GET",
        f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}",
        "Patient not found",
    )
    plan_code = patient.get("insurance_plan_code")       # NULL = no insurance
    completed_visits = int(patient.get("completed_visits") or 0)

    # loyalty discount: 10% of fee when visits >= threshold
    if completed_visits >= LOYALTY_THRESHOLD:
        loyalty_discount = money(fee * LOYALTY_DISCOUNT)
    else:
        loyalty_discount = Decimal("0.00")
    after_discount = money(fee - loyalty_discount)

    # insurance: coverage% of after_discount, capped at max_coverage
    insurance_covered = Decimal("0.00")
    if plan_code:
        plan = lookup_plan(plan_code)
        if plan is None:
            raise ApiError(
                404, "NOT_FOUND",
                f"Insurance plan {plan_code} not found",
            )
        covered = after_discount * plan["coverage_percent"] / Decimal("100")
        if covered > plan["max_coverage"]:
            covered = plan["max_coverage"]
        insurance_covered = money(covered)

    # booking fee: never covered by insurance
    booking_fee = money(Decimal(BOOKING_FEE))

    # what the patient pays
    total = money(after_discount - insurance_covered + booking_fee)

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": money(fee),
        "loyalty_discount": loyalty_discount,
        "insurance_plan": plan_code,             # "GOLD" or null
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total,
    }

# Billing Service API Endpoints

# GET /api/billing/plans/{plan_code} - get insurance plan details
@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_plan(plan_code):
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT plan_code, plan_name, coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
            """,
            (plan_code,),
        )

        plan = cursor.fetchone()

        if plan is None:
            raise ApiError(
                404,
                "NOT_FOUND",
                f"Insurance plan {plan_code} not found"
            )

        plan["coverage_percent"] = float(plan["coverage_percent"])
        plan["max_coverage"] = float(plan["max_coverage"])

        return jsonify(plan), 200

    except ApiError:
        raise

    except mysql.connector.Error:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "Database is temporarily unavailable"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conn is not None and conn.is_connected():
            conn.close()


# POST /api/billing/quote - price breakdown, saves NOTHING
@app.route("/api/billing/quote", methods=["POST"])
def quote():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    patient_id = require_positive_int(payload, "patient_id")
    doctor_id = require_positive_int(payload, "doctor_id")

    price = calculate_price(patient_id, doctor_id)

    return jsonify(to_floats(price)), 200


# POST /api/billing/invoices - same calculation, stored as an invoice
@app.route("/api/billing/invoices", methods=["POST"])
def create_invoice():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    appointment_id = require_positive_int(payload, "appointment_id")
    patient_id = require_positive_int(payload, "patient_id")
    doctor_id = require_positive_int(payload, "doctor_id")

    price = calculate_price(patient_id, doctor_id)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO invoices
                (appointment_id, patient_id, consultation_fee,
                 loyalty_discount, insurance_covered, booking_fee, total)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                appointment_id,
                patient_id,
                price["consultation_fee"],
                price["loyalty_discount"],
                price["insurance_covered"],
                price["booking_fee"],
                price["total"],
            ),
        )
        conn.commit()
        invoice_id = cursor.lastrowid

    except mysql.connector.IntegrityError:
        raise ApiError(
            409,
            "INVOICE_EXISTS",
            f"Appointment {appointment_id} already has an invoice",
        )

    except mysql.connector.Error:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()

    return jsonify(to_floats({
        "invoice_id": invoice_id,
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "consultation_fee": price["consultation_fee"],
        "loyalty_discount": price["loyalty_discount"],
        "insurance_covered": price["insurance_covered"],
        "booking_fee": price["booking_fee"],
        "total": price["total"],
        "status": "ISSUED",
    })), 201


# GET /api/billing/invoices/{appointment_id} - one invoice
@app.route("/api/billing/invoices/<int:appointment_id>", methods=["GET"])
def get_invoice(appointment_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT invoice_id, appointment_id, patient_id, consultation_fee,
                   loyalty_discount, insurance_covered, booking_fee, total, status
            FROM invoices
            WHERE appointment_id = %s
            """,
            (appointment_id,),
        )
        invoice = cursor.fetchone()

        if invoice is None:
            raise ApiError(
                404, "NOT_FOUND",
                f"No invoice for appointment {appointment_id}",
            )

        return jsonify(to_floats(invoice)), 200

    except ApiError:
        raise

    except mysql.connector.Error:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


# PUT /api/billing/invoices/{appointment_id}/cancel -> CANCELLED
@app.route("/api/billing/invoices/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_invoice(appointment_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            UPDATE invoices
            SET status = 'CANCELLED'
            WHERE appointment_id = %s AND status = 'ISSUED'
            """,
            (appointment_id,),
        )

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT status FROM invoices WHERE appointment_id = %s",
                (appointment_id,),
            )
            existing = cursor.fetchone()

            if existing is None:
                raise ApiError(
                    404, "NOT_FOUND",
                    f"No invoice for appointment {appointment_id}",
                )
            raise ApiError(
                409, "INVALID_STATUS",
                f"Invoice for appointment {appointment_id} is already cancelled",
            )

        conn.commit()

        # Return the invoice as it now stands
        cursor.execute(
            """
            SELECT invoice_id, appointment_id, patient_id, consultation_fee,
                   loyalty_discount, insurance_covered, booking_fee, total, status
            FROM invoices
            WHERE appointment_id = %s
            """,
            (appointment_id,),
        )
        invoice = cursor.fetchone()
        return jsonify(to_floats(invoice)), 200

    except ApiError:
        raise

    except mysql.connector.Error:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()

# Health check (required on every service)
@app.route("/health", methods=["GET"])
def health():
    return jsonify(
        {
        "service": SERVICE_NAME,
        "status": "UP"}
        ), 200


if __name__ == "__main__":
    # FLASK_DEBUG=1 turns on the reloader/debugger during development
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(port=SERVICE_PORT, debug=debug_mode)
