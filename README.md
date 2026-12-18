# MediBook — Clinic Appointment System (MediBook-13)

MediBook is a Service-Oriented Architecture (SOA) clinic appointment system built with **Python Flask** microservices, a **MySQL** database, and a **Java JSP/Servlet** web application.

## Team

- **Clinic name:** `MediBook-13`
- **Team number:** `T = 13`
- **Course project:** SOA — Clinic Appointment System

### Team Members & Responsibilities

| Member | Name | Student ID | Responsibility / Ownership |
|---|---|---:|---|
| Member 1 | Menna Allah Mohy | 20230571 | Database schema/sample data + Doctor & Schedule Service (5002) |
| Member 2 | Habiba Mahmoud | 20230119 | Patient Service (5004) |
| Member 3 | Nada Amin | 20230440 | Billing Service (5003) |
| Member 4 | Salma Yasser Saied | 20230172 | Appointment Service (5001) |
| Member 5 | Israa Abdelhaq | 20230053 | Notification Service (5005) + cancel/complete appointment flow support |
| Member 6 | Jasmine Mohamed | 20230103 | FrontEnd JSP pages + Postman
| Team | — | — | Phase 3 JSP/Servlet frontend (webapp, port 8080) |

## Team Configuration (T = 13)

| Parameter | Value |
|---|---:|
| Team number (`T`) | 13 |
| Clinic name | `MediBook-13` |
| Booking fee | `20 + T = 33.00 EGP` |
| Loyalty threshold | `3 + (T % 3) = 4 completed visits` |
| Loyalty discount | `10%` of consultation fee |
| Discount applies when | completed visits >= 4 |

Money is shown/formatted as **2 decimals EGP** (e.g. `141.00 EGP`).

## Technologies Used

- **Backend:** Python Flask
- **Web Application:** Java JSP / Servlets (Jakarta Servlet, Tomcat 10.1)
- **Database:** MySQL (`clinic_system`)
- **JSON (frontend):** Gson
- **API Testing:** Postman
- **Version Control:** Git & GitHub

## System Architecture

The system consists of 5 independent Flask microservices, a shared MySQL database, and a Java web application.

| Component | Port | URL |
|---|---:|---|
| Appointment Service | 5001 | `http://127.0.0.1:5001` |
| Doctor & Schedule Service | 5002 | `http://127.0.0.1:5002` |
| Billing Service | 5003 | `http://127.0.0.1:5003` |
| Patient Service | 5004 | `http://127.0.0.1:5004` |
| Notification Service | 5005 | `http://127.0.0.1:5005` |
| Java Web Application (Tomcat) | 8080 | `http://localhost:8080/medibook/` |
| MySQL Database | 3306 | `localhost:3306` |

### Design Rules

- JSP pages **never** call Flask services directly.
- Servlets call Flask services using `java.net.http.HttpClient`.
- Microservices own their data; cross-service data is fetched through APIs.
- Passwords are hashed before storing.
- Patients are created through the Patient Service API (`POST /api/patients/register`), not by inserting rows into SQL.

## Repository Structure

```text
SOA-Project/
├── database/
│   ├── schema.sql
│   └── sample_data.sql
├── postman/
│   └── medibook-13.postman_collection.json
├── services/
│   ├── appointment/
│   ├── billing/
│   ├── doctor/
│   ├── notification/
│   ├── patient/
│   └── postman/
│       └── MediBook-13.postman_collection.json
├── webapp/
│   ├── pom.xml
│   ├── src/main/java/com/medibook/
│   ├── src/main/webapp/
│   └── target/medibook.war
├── .gitignore
└── README.md
```

## Database Setup

1. Install and start **MySQL Server** (MySQL80).
2. Open **MySQL Workbench**.
3. Execute `database/schema.sql` to create the `clinic_system` database and tables.
4. Execute `database/sample_data.sql` to insert sample doctors, slots, and insurance plans.

The database name is:

```sql
clinic_system
```

### Environment Variables

Create a `.env` file in the project root (`D:\Service_assignmnets\SOA-Project\.env`):

```env
DB_HOST=localhost
DB_USER=clinic_user
DB_PASSWORD=your_password
DB_NAME=clinic_system
DB_PORT=3306

DOCTOR_SERVICE_URL=http://127.0.0.1:5002
PATIENT_SERVICE_URL=http://127.0.0.1:5004
BILLING_SERVICE_URL=http://127.0.0.1:5003
NOTIFICATION_SERVICE_URL=http://127.0.0.1:5005
APPOINTMENT_SERVICE_URL=http://127.0.0.1:5001
```

**Important:** never commit or push `.env`, `.venv`, or local machine files.

## How to Run (Run Order)

### 1. Start MySQL

Make sure MySQL80 is running.

Windows (PowerShell as Administrator):

```powershell
Get-Service MySQL80
Start-Service MySQL80
```

### 2. Create/activate Python environment

From the project root:

```bash
python -m venv .venv
```

Activate it (Windows PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies for the services (or install from each `services/*/requirements.txt`).

### 3. Start the 5 Flask microservices

Open **5 separate terminals** in the project root and run one command per terminal:

```bash
python -m services.doctor.app
python -m services.appointment.app
python -m services.billing.app
python -m services.patient.app
python -m services.notification.app
```

Health checks:

- `http://127.0.0.1:5001/health`
- `http://127.0.0.1:5002/health`
- `http://127.0.0.1:5003/health`
- `http://127.0.0.1:5004/health`
- `http://127.0.0.1:5005/health`

### 4. Start the Java web app (Tomcat 10.1)

1. Use **Apache Tomcat 10.1** (Jakarta namespace).
2. Copy the built WAR:

   ```text
   webapp/target/medibook.war
   ```

   to:

   ```text
   <TOMCAT_HOME>/webapps/medibook.war
   ```

3. Start Tomcat:

   ```powershell
   $env:JAVA_HOME = "C:\Program Files\Java\latest\jdk-27"   # adjust if needed
   $env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
   .\startup.bat
   ```

4. Open:

   ```text
   http://localhost:8080/medibook/
   ```

If using IntelliJ SmartTomcat, run the `webapp` deployment with context path `/medibook` on port `8080`.

## Web Application (Phase 3)

### Main Pages / Servlets

| Page / URL | Purpose |
|---|---|
| `/login.jsp` + `LoginServlet` | Login, stores `patient_id` in session |
| `/register.jsp` + `RegisterServlet` | Register patient via Patient Service |
| `/index.jsp` + `DoctorServlet` | List/search doctors |
| `/slots.jsp` + `SlotServlet` | View available slots |
| `/book.jsp` + `QuoteServlet` / `BookServlet` | Quote and confirm booking |
| `/confirmation.jsp` | Booking confirmation |
| `/my-appointments.jsp` + `MyAppointmentsServlet` | List patient appointments, cancel/reschedule |
| `/doctor.jsp` + `DoctorDashboardServlet` | Doctor dashboard (F1), mark completed |
| `/error.jsp` | Friendly error page |

### Phase 3 Frontend Flows

- **Login:** authenticates through Patient Service and stores `patient_id` in `HttpSession`.
- **Book:** selects doctor/slot, gets quote, confirms booking through Appointment Service.
- **My Appointments:** calls Patient Service `GET /api/patients/{patient_id}/appointments`.
- **Cancel:** calls Appointment Service `PUT /api/appointments/{id}/cancel`.
- **Doctor Dashboard (F1):** calls Appointment Service `GET /api/appointments?doctor_id=...&date=...`.
- **Mark Completed:** frontend calls Appointment Service `PUT /api/appointments/{id}/complete`.
- **Reschedule (F2 bonus):** calls Appointment Service `PUT /api/appointments/{id}/reschedule`.

### Frontend Test Sequence

1. Start MySQL, all 5 services, and Tomcat.
2. Login (example: `sara@example.com` / `secret1`, if that patient exists in your DB).
3. Book an available slot.
4. Open **My Appointments** and confirm the appointment appears as `CONFIRMED`.
5. Cancel a confirmed appointment; confirm slot becomes available again.
6. Open **Doctor Dashboard**, select a doctor and date (e.g. Doctor 1 / `2026-12-27`).
7. For a confirmed appointment, test **Mark completed**.
8. Optional F2: test **Reschedule** with a free slot of the same doctor.
9. Stop a service (e.g. Doctor Service) and confirm UI shows the friendly unavailable/error page.

## API Endpoints

### Doctor & Schedule Service (5002)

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

### Patient Service (5004)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/patients/register` | Register a new patient |
| POST | `/api/patients/login` | Log in a patient |
| GET | `/api/patients/{patient_id}` | Get patient information |
| PUT | `/api/patients/{patient_id}/visits` | Increment completed visits |
| GET | `/api/patients/{patient_id}/appointments` | Get patient + appointments |
| GET | `/health` | Check service health |

### Billing Service (5003)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/billing/plans/{plan_code}` | Get insurance plan (`BASIC`, `GOLD`, `STAFF`) |
| POST | `/api/billing/quote` | Price breakdown (saves nothing) |
| POST | `/api/billing/invoices` | Calculate and store invoice |
| GET | `/api/billing/invoices/{appointment_id}` | Get appointment invoice |
| PUT | `/api/billing/invoices/{appointment_id}/cancel` | Cancel issued invoice |
| GET | `/health` | Check service health |

### Appointment Service (5001)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/appointments/book` | Book appointment (reserve slot + create invoice + notification) |
| GET | `/api/appointments/{id}` | Get appointment by ID |
| GET | `/api/appointments?patient_id=...` | List patient appointments |
| GET | `/api/appointments?doctor_id=...&date=YYYY-MM-DD` | Doctor dashboard appointments by date |
| PUT | `/api/appointments/{id}/cancel` | Cancel confirmed appointment |
| PUT | `/api/appointments/{id}/reschedule` | Reschedule confirmed appointment (F2 bonus) |
| GET | `/health` | Check service health |

### Notification Service (5005)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/notifications/send` | Send/log EMAIL + SMS (`CONFIRMED`, `CANCELLED`, `COMPLETED`) |
| GET | `/api/notifications?patient_id=...` | Get patient notification log |
| GET | `/health` | Check service health |

## Postman Testing

Postman collection:

```text
postman/medibook-13.postman_collection.json
```

(Another copy may exist in `services/postman/MediBook-13.postman_collection.json`.)

### How to run

1. Start MySQL and all 5 Flask services.
2. Import the Postman collection.
3. Make sure test patients exist. **Do not create patients with SQL**; use:

   ```http
   POST http://127.0.0.1:5004/api/patients/register
   ```

4. For GOLD discount quote tests, the patient must be on `GOLD` and have enough completed visits (>= 4). Use:

   ```http
   PUT http://127.0.0.1:5004/api/patients/{id}/visits
   ```

5. Run requests/folders in order when needed (book/create before get/cancel/reschedule).
6. The three `503` tests pass only when the named service is stopped manually:
   - `503 · Billing service down (stop 5003 first)`
   - `503 · Doctor service down (stop 5002 first)`
   - `503 · Patient service down (stop 5004 first)`

   Uncheck these in a normal full collection run.

### What to verify

- Successful requests (200/201)
- Validation errors (400)
- Not found (404)
- Conflict/invalid status (409)
- Service unavailable handling (503) when a service is stopped
- Slot reserve/release behavior
- Quote/invoice totals for T=13
- Notification rows/log output

## Known Notes

- `database/schema.sql` and `database/sample_data.sql` are the canonical DB setup scripts.
- The webapp includes a frontend action for **Mark completed**; this requires Appointment Service endpoint `PUT /api/appointments/{id}/complete`. If that backend route is not running, the UI reports the endpoint as unavailable.
- Do not commit `.env` or local virtual environments.

## Submission Checklist

- [x] Source code for 5 services + webapp
- [x] `database/schema.sql` and `database/sample_data.sql`
- [x] Postman collection
- [x] README with team, ownership, setup, run order, and testing steps
- [x] Team config values for `MediBook-13` (`T=13`)
