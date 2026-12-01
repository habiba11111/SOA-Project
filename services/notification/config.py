
import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

# Load .env from the project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

T = 13

CLINIC_NAME = f"MediBook-{T}"
SERVICE_NAME = "notification"
SERVICE_PORT = 5005

REQUEST_TIMEOUT = 3

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "port": int(os.getenv("DB_PORT", 3306)),
}


def get_db_connection():
    """Open a connection to the clinic database."""
    return mysql.connector.connect(**DB_CONFIG)


# Other services URLs
APPOINTMENT_SERVICE_URL = os.getenv(
    "APPOINTMENT_SERVICE_URL", "http://localhost:5001"
).rstrip("/")

DOCTOR_SERVICE_URL = os.getenv(
    "DOCTOR_SERVICE_URL", "http://localhost:5002"
).rstrip("/")

BILLING_SERVICE_URL = os.getenv(
    "BILLING_SERVICE_URL", "http://localhost:5003"
).rstrip("/")

PATIENT_SERVICE_URL = os.getenv(
    "PATIENT_SERVICE_URL", "http://localhost:5004"
).rstrip("/")
