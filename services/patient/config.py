import os
from dotenv import load_dotenv

load_dotenv()
T = 13
# database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
    "port": int(os.getenv("DB_PORT", 3306))
}

# other services
BILLING_URL = "http://127.0.0.1:5003"
APPOINTMENT_URL = "http://127.0.0.1:5001"
PORT = 5004 # patient Service port