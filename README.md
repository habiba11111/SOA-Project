# MediBook — Clinic Appointment System

A Service-Oriented Architecture (SOA) project for managing clinic appointments, doctors, patients, schedules, and billing.

## Project Overview

MediBook is a clinic appointment system built using Java JSP/Servlets, Python Flask microservices, and MySQL.

The system is divided into independent services, each responsible for a specific business function.

## Technologies Used

- **Backend:** Python Flask
- **Web Application:** Java JSP / Servlets
- **Database:** MySQL
- **API Testing:** Postman
- **Version Control:** Git & GitHub

## System Architecture

The system consists of five Flask microservices connected to a shared MySQL database, along with a Java web application.

| Component | Port |
|---|---:|
| Appointment Service | 5001 |
| Doctor & Schedule Service | 5002 |
| Billing Service | 5003 |
| Patient Service | 5004 |
| Notification Service | 5005 |
| Java Web Application | 8080 |
| MySQL Database | 3306 |

## Repository Structure

```text
SOA-Project/
│
├── database/
│   ├── schema.sql
│   └── sample_data.sql
│
├── services/
│   ├── appointment/
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   ├── doctor/
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   ├── billing/
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   ├── patient/
        ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   └── notification/
│
├── webapp/
│
├── postman/
│
├── .gitignore
└── README.md
```

## Database Setup

1. Install and start MySQL Server.
2. Open MySQL Workbench.
3. Execute `database/schema.sql` to create the database and tables.
4. Execute `database/sample_data.sql` to insert the sample data.

The database is named:

```sql
clinic_system
```

### Environment Variables

Create a `.env` file in the project root directory.

Add the following configuration:

```env
DB_HOST=localhost
DB_USER=clinic_user
DB_PASSWORD=your_password
DB_NAME=clinic_system
DB_PORT=3306
```

**Important:** Never commit or push the `.env` file to GitHub.

## Running the Microservices

### Python Environment

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Install the required packages for each service using its `requirements.txt`.

### Doctor & Schedule Service

Run the following command from the project root:

```bash
python -m services.doctor.app
```

The service runs on:

```text
http://localhost:5002
```

### Available Doctor & Schedule Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/doctors` | Get all doctors |
| GET | `/api/doctors?specialty=ENT` | Filter doctors by specialty |
| GET | `/api/doctors/{doctor_id}` | Get a doctor by ID |
| GET | `/api/doctors/{doctor_id}/slots` | Get available slots |
| GET | `/api/doctors/{doctor_id}/slots?date=YYYY-MM-DD` | Filter slots by date |
| GET | `/api/slots/{slot_id}` | Get a slot by ID |
| PUT | `/api/slots/{slot_id}/reserve` | Reserve an available slot |
| PUT | `/api/slots/{slot_id}/release` | Release a booked slot |
| GET | `/health` | Check service health |

### Available Appointment Endpoints

Phase 1 (the booking endpoints arrive in Phase 2 and Phase 3).

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check service health |

### Billing Service

Run the following command from the project root:

```bash
python -m services.billing.app
```

The service runs on:

```text
http://localhost:5003
```

### Available Billing Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/billing/plans/{plan_code}` | Get an insurance plan (`BASIC`, `GOLD`, `STAFF`) |
| POST | `/api/billing/quote` | Price breakdown (loyalty discount + insurance), saves nothing |
| POST | `/api/billing/invoices` | Calculate and store an invoice, returns 201 |
| GET | `/api/billing/invoices/{appointment_id}` | Get the invoice of an appointment |
| PUT | `/api/billing/invoices/{appointment_id}/cancel` | Cancel an issued invoice |
| GET | `/health` | Check service health |

### Patient Service

Run the following command from the project root:

```bash
python -m services.patient.app
```

The service runs on:

```text
http://localhost:5004
```

### Available Patient Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check service health |
| POST | `/api/patients/register` | Register a new patient |
| POST | `/api/patients/login` | Log in a patient |
| GET | `/api/patients/{patient_id}` | Get patient information |
| PUT | `/api/patients/{patient_id}/visits` | Increment completed visits |

Patient registration validates the patient's name, email, phone number, and password. Passwords are securely hashed before being stored.

If an insurance plan code is provided, it is validated through the Billing Service.

### Notification Service

Run the following command from the project root:

```bash
python -m services.notification.app
```

The service runs on:
```bash
http://127.0.0.1:5005
```

### Available Notification Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/notifications/send` | Build and "send" an EMAIL + SMS for an appointment, and log both. Body: `appointment_id` and `type` (`CONFIRMED`, `CANCELLED`, `COMPLETED`). Returns `201 {"logged": 2}` |
| GET | `/api/notifications?patient_id=3` | That patient's logged messages, newest first |
| GET | `/health` | Check service health |

The send endpoint calls the Appointment, Patient, Doctor & Schedule and Billing services (Billing only for `CONFIRMED`), prints the EMAIL and the SMS to the console, and inserts 2 rows in `notification_log`. Errors follow the standard format: `400` (`VALIDATION_ERROR`), `404` (`NOT_FOUND`), `503` (`SERVICE_UNAVAILABLE`).

## API Testing

Postman is used to test the microservices endpoints.

The Postman collection is stored in the `postman/` directory.

Tests should cover:
- Successful requests.
- Invalid or missing IDs.
- Error responses.
- Slot reservation and release.
- Service health checks.

## Team Members & Responsibilities

| Member | Name | Student ID | Responsibility |
|---|---|---|---|
| Member 1 | Menna Allah Mohy | [20230571] | Database + Doctor & Schedule Service |
| Member 2 | Habiba Mahmoud | [20230119] | Patient Service (5004) |
| Member 3 | Nada Amin | [20230440] | Billing Service (5003) |
| Member 4 | Salma Yasser Saied | [20230172] | Appointment Service (5001) |
| Member 5 | Israa Abdelhaq | 20230053 | Notification Service (5005) |

## Team Configuration

- Team: MediBook-13

## Notes

- Each microservice runs independently on its assigned port.
- Database credentials must be configured locally using environment variables.
- Use parameterized SQL queries when accessing the database.
- Do not commit `.env`, `.venv`, or other local configuration files.
The project is maintained in a shared GitHub repository.

Each team member is responsible for committing and pushing their assigned work.
