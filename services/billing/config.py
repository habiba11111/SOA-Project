import os
from decimal import Decimal
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

# Load .env from the project root (two levels above services/billing/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

T = 13
CLINIC_NAME = f"MediBook-{T}"
SERVICE_NAME = "billing"
SERVICE_PORT = 5003

# One constant here is used by every calculation, so the whole service always matches team number
BOOKING_FEE = 20 + T               # EGP, never covered by insurance
LOYALTY_THRESHOLD = 3 + (T % 3)    # completed visits needed for the discount
LOYALTY_DISCOUNT = Decimal("0.10")  # 10% of the consultation fee

# Every call between services uses 3 seconds as timeout
REQUEST_TIMEOUT = 3

# Database -> insurance_plans + invoices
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


# Downstream services (billing calls doctor + patient)
DOCTOR_SERVICE_URL = os.getenv(
    "DOCTOR_SERVICE_URL", "http://localhost:5002"
).rstrip("/")
PATIENT_SERVICE_URL = os.getenv(
    "PATIENT_SERVICE_URL", "http://localhost:5004"
).rstrip("/")