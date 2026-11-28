from flask import Flask, jsonify, request
from datetime import date, datetime, timedelta
from services.doctor.config import get_db_connection

# Terminal command to run the app -> python -m services.doctor.app

# To initialize the web service
app = Flask(__name__)

def error_response(code, message, status_code):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code

# The url and method that will activate the function
@app.route("/api/doctors", methods=["GET"])
def get_doctors():
    # If specialty is found in the url, get it
    specialty = request.args.get("specialty")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        if specialty:
            cursor.execute(
                "SELECT * FROM doctors WHERE specialty = %s",
                (specialty,)
            )
        else:
            cursor.execute("SELECT * FROM doctors")

        doctors = cursor.fetchall()

        for doctor in doctors:
            doctor["consultation_fee"] = float(doctor["consultation_fee"])

        return jsonify(doctors), 200
    finally:
        cursor.close()
        conn.close()


@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor_by_id(doctor_id):

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM doctors WHERE doctor_id = %s",
            (doctor_id,)
        )

        doctor = cursor.fetchone()

        if doctor is None:
            return error_response("NOT_FOUND", "Doctor not found", 404)

        doctor["consultation_fee"] = float(doctor["consultation_fee"])

        return jsonify(doctor), 200

    finally:
        cursor.close()
        conn.close()


@app.route("/api/doctors/<int:doctor_id>/slots", methods=["GET"])
def get_doctor_slots(doctor_id):

    # Get the optional date from the URL
    requested_date = request.args.get("date")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # First: Check if the doctor exists
        cursor.execute(
            "SELECT * FROM doctors WHERE doctor_id = %s",
            (doctor_id,)
        )
        doctor = cursor.fetchone()

        if doctor is None:
            return error_response("NOT_FOUND", "Doctor not found", 404)

        # Second: Get available slots for this doctor

        if requested_date:
            cursor.execute(
                """
                SELECT * FROM slots
                WHERE doctor_id = %s
                AND status = 'AVAILABLE'
                AND slot_date = %s
                ORDER BY slot_date, start_time
                """,
                (doctor_id, requested_date)
            )
        else:
            cursor.execute(
                """
                SELECT * FROM slots
                WHERE doctor_id = %s
                AND status = 'AVAILABLE'
                ORDER BY slot_date, start_time
                """,
                (doctor_id,)
            )

        # Return the slots
        slots = cursor.fetchall()

        for slot in slots:
            for key, value in slot.items():
                if isinstance(value, timedelta):
                    slot[key] = (datetime.min + value).strftime("%H:%M")
                elif isinstance(value, date):
                    slot[key] = value.isoformat()

        return jsonify(slots), 200
    finally:
        cursor.close()
        conn.close()


@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM slots WHERE slot_id = %s",
            (slot_id,)
        )

        slot = cursor.fetchone()

        if slot is None:
            return error_response("NOT_FOUND", "Slot not found", 404)

        for key, value in slot.items():
            if isinstance(value, timedelta):
                slot[key] = (datetime.min + value).strftime("%H:%M")
            elif isinstance(value, date):
                slot[key] = value.isoformat()

        return jsonify(slot), 200
    finally:
        cursor.close()
        conn.close()


@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Try to reserve the slot
        cursor.execute(
            """
            UPDATE slots
            SET status = 'BOOKED'
            WHERE slot_id = %s AND status = 'AVAILABLE'
            """,
            (slot_id,)
        )

        # Check if any row was updated
        if cursor.rowcount == 0:

            # Check whether the slot exists
            cursor.execute(
                "SELECT slot_id FROM slots WHERE slot_id = %s",
                (slot_id,)
            )
            slot = cursor.fetchone()

            if slot is None:
                return error_response("NOT_FOUND", "Slot not found", 404)

            return error_response(
                "SLOT_NOT_AVAILABLE",
                "Slot is already booked",
                409
            )

        conn.commit()
        return jsonify({"message": "Slot reserved successfully"}), 200

    finally:
        cursor.close()
        conn.close()


@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Release the slot
        cursor.execute(
            """
            UPDATE slots
            SET status = 'AVAILABLE'
            WHERE slot_id = %s AND status = 'BOOKED'
            """,
            (slot_id,)
        )

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT slot_id FROM slots WHERE slot_id = %s",
                (slot_id,)
            )

            slot = cursor.fetchone()

            if slot is None:
                return error_response("NOT_FOUND", "Slot not found", 404)

            return error_response(
                "INVALID_STATUS",
                "Slot is not currently booked",
                409
            )

        conn.commit()

        return jsonify({"message": "Slot released successfully"}), 200

    finally:
        cursor.close()
        conn.close()

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "doctor",
        "status": "UP"
    }), 200

if __name__ == "__main__":
    app.run(port=5002, debug=True)
