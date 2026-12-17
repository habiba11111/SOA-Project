from flask import Flask, request, jsonify
import mysql.connector
import requests
from werkzeug.security import (generate_password_hash,check_password_hash)
from mysql.connector import IntegrityError
from .config import DB_CONFIG, BILLING_URL, APPOINTMENT_URL, PORT

app = Flask(__name__)

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def error_response(code, message, status):
    return jsonify({"error": {"code": code,"message": message}}), status


# ----------------------------------
# Health of service
# ----------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "patient","status": "UP"}), 200


# ----------------------------------
# Register Patient
# ----------------------------------
@app.route("/api/patients/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    phone = data.get("phone", "").strip()
    password = data.get("password", "")
    insurance_plan_code = data.get("insurance_plan_code")

    # validations
    if not name:
        return error_response("VALIDATION_ERROR","Name is required",400)
    
    if not email or "@" not in email:
        return error_response("VALIDATION_ERROR","Invalid email",400)

    if len(phone) != 11 or not phone.isdigit() or not phone.startswith("01"):
        return error_response("VALIDATION_ERROR","Phone must be 11 digits and start with 01",400)

    if not isinstance(password, str) or len(password) < 6:
        return error_response("VALIDATION_ERROR","Password must be at least 6 characters",400)

    # check insurance plan through Billing Service
    if insurance_plan_code:
        insurance_plan_code = insurance_plan_code.strip().upper()
        try:
            response = requests.get(f"{BILLING_URL}/api/billing/plans/{insurance_plan_code}", timeout=3)

            if response.status_code == 404:
                return error_response("VALIDATION_ERROR","Insurance plan does not exist",400)

            if response.status_code != 200:
                return error_response("SERVICE_UNAVAILABLE","Billing Service is unavailable",503)

        except requests.RequestException:
            return error_response("SERVICE_UNAVAILABLE","Billing Service is unavailable",503)

    else:
        insurance_plan_code = None

    # hash password
    password_hash = generate_password_hash(password)
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()
        sql = """
            INSERT INTO patients
            (name, email, phone, password_hash, insurance_plan_code)
            VALUES (%s, %s, %s, %s, %s)
        """

        values = (
            name,
            email,
            phone,
            password_hash,
            insurance_plan_code
        )

        cursor.execute(sql, values)
        connection.commit()
        patient_id = cursor.lastrowid
        return jsonify({"patient_id": patient_id, "name": name, "email": email,
                        "phone": phone, "insurance_plan_code": insurance_plan_code, "completed_visits": 0}), 201

    except IntegrityError as e:
        if e.errno == 1062:
            return error_response("EMAIL_EXISTS","Email already exists",409)
        return error_response("DATABASE_ERROR","Database error",500)

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ----------------------------------
# Login Patient
# ----------------------------------
@app.route("/api/patients/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return error_response("VALIDATION_ERROR","Email and password are required",400)
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        sql = """
            SELECT patient_id, name, password_hash
            FROM patients
            WHERE email = %s
        """

        cursor.execute(sql, (email,))
        patient = cursor.fetchone()
        if not patient or not check_password_hash(patient["password_hash"], password):
            return error_response("INVALID_CREDENTIALS","Incorrect email or password",401)

        return jsonify({"patient_id": patient["patient_id"],"name": patient["name"]}), 200

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ----------------------------------
# Get Patient Profile
# ----------------------------------
@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    connection = None
    cursor = None

    try: 
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        sql = """
            SELECT patient_id, name, email, phone,
                   insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
        """
        cursor.execute(sql, (patient_id,))
        patient = cursor.fetchone()

        if not patient:
            return error_response("NOT_FOUND","Patient not found",404)
        return jsonify(patient), 200

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

# ----------------------------------
# Update Completed Visits
# ----------------------------------
@app.route("/api/patients/<int:patient_id>/visits",methods=["PUT"])
def update_visits(patient_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()
        sql = """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
        """

        cursor.execute(sql, (patient_id,))
        if cursor.rowcount == 0:
            return error_response("NOT_FOUND","Patient not found",404)
        connection.commit()
        return jsonify({"message": "Visit count updated successfully"}), 200

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ----------------------------------
# Get Patient Appointments
# ----------------------------------
@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def get_patient_appointments(patient_id):
    connection = None
    cursor = None

    try:
        # check if patient exists
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT patient_id, name, email, phone,
                   insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
        """
        cursor.execute(sql, (patient_id,))
        patient = cursor.fetchone()

        if not patient:
            return error_response("NOT_FOUND", "Patient not found", 404)

        # get appointments from appointment service
        try:
            response = requests.get(f"{APPOINTMENT_URL}/api/appointments", params={"patient_id": patient_id}, timeout=3)
            if response.status_code != 200:
                return error_response("SERVICE_UNAVAILABLE", "Appointment Service is unavailable", 503)
            appointments = response.json()

        except requests.RequestException:
            return error_response("SERVICE_UNAVAILABLE", "Appointment Service is unavailable", 503)
        except ValueError:
            return error_response("SERVICE_UNAVAILABLE", "Invalid response from Appointment Service", 503)

        # return patient information and appointments
        return jsonify({
            "patient": patient,
            "appointments": appointments
        }), 200

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

if __name__ == "__main__":
    app.run(port=PORT,debug=True)