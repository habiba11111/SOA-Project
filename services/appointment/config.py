import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

# Load .env from the project root (two levels above services/appointment/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

T = 13  # TODO: set to your team number, e.g. T = 7 -> MediBook-7

CLINIC_NAME = f"MediBook-{T}"
SERVICE_NAME = "appointment"
SERVICE_PORT = 5001

# Every call between services uses timeout=3 
REQUEST_TIMEOUT = 3


# Database (this service owns the `appointments` table only)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "port": int(os.getenv("DB_PORT", 3306)),
}


def get_db_connection():
    """Open a connection to the clinic_system database."""
    return mysql.connector.connect(**DB_CONFIG)



# Downstream services 
DOCTOR_SERVICE_URL = os.getenv(
    "DOCTOR_SERVICE_URL", "http://localhost:5002"
).rstrip("/")
BILLING_SERVICE_URL = os.getenv(
    "BILLING_SERVICE_URL", "http://localhost:5003"
).rstrip("/")
PATIENT_SERVICE_URL = os.getenv(
    "PATIENT_SERVICE_URL", "http://localhost:5004"
).rstrip("/")
NOTIFICATION_SERVICE_URL = os.getenv(
    "NOTIFICATION_SERVICE_URL", "http://localhost:5005"
).rstrip("/")
