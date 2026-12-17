<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.Map" %>
<%
    if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
        return;
    }
    if (request.getAttribute("doctorsLoaded") == null) {
        request.getRequestDispatcher("/DoctorServlet").forward(request, response);
        return;
    }

    String patientName = session.getAttribute("patient_name") != null
            ? session.getAttribute("patient_name").toString()
            : "Patient";
    Object patientId = session.getAttribute("patient_id");
    String selectedSpecialty = request.getAttribute("selectedSpecialty") != null
            ? request.getAttribute("selectedSpecialty").toString()
            : "";

    @SuppressWarnings("unchecked")
    List<Map<String, Object>> doctors =
            (List<Map<String, Object>>) request.getAttribute("doctors");
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Find a Doctor</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f8fb;
            padding: 32px;
            margin: 0;
        }
        .container {
            background: white;
            max-width: 880px;
            margin: auto;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
        }
        .topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #e5ecf1;
            padding-bottom: 14px;
            margin-bottom: 20px;
        }
        .topbar h1 {
            color: #1877a8;
            margin: 0;
        }
        .user-info {
            font-size: 14px;
            color: #444;
        }
        .search-form {
            display: flex;
            gap: 10px;
            align-items: center;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }
        input[type="text"] {
            padding: 10px 12px;
            border: 1px solid #ccc;
            border-radius: 6px;
            font-size: 14px;
            min-width: 240px;
        }
        button {
            background: #1877a8;
            color: white;
            border: none;
            padding: 10px 18px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            font-weight: bold;
        }
        button:hover {
            background: #145f86;
        }
        .doctor {
            border: 1px solid #dce6ee;
            padding: 16px 20px;
            margin-top: 14px;
            border-radius: 8px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
        }
        .doctor h3 {
            margin: 0 0 6px 0;
            color: #1c3547;
        }
        .doctor p {
            margin: 4px 0;
            color: #444;
            font-size: 14px;
        }
        .btn-link {
            display: inline-block;
            background: #1877a8;
            color: white;
            padding: 9px 14px;
            border-radius: 6px;
            text-decoration: none;
            font-size: 14px;
            white-space: nowrap;
        }
        .btn-link:hover {
            background: #145f86;
        }
        a {
            color: #1877a8;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
        .muted {
            color: #666;
        }
    </style>
</head>
<body>

<div class="container">
    <div class="topbar">
        <div>
            <h1><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %></h1>
            <p class="muted" style="margin: 4px 0 0 0;">Browse doctors and available appointment slots</p>
        </div>
        <div class="user-info">
            Logged in as <strong><%= ServiceClient.escapeHtml(patientName) %></strong>
            (ID: <%= ServiceClient.escapeHtml(String.valueOf(patientId)) %>)
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/MyAppointmentsServlet">My Appointments</a>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/DoctorDashboardServlet">Doctor Dashboard</a>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/LoginServlet?action=logout">Logout</a>
        </div>
    </div>

    <h2>Find a Doctor</h2>

    <form class="search-form" action="<%= request.getContextPath() %>/DoctorServlet" method="get">
        <input type="text"
               name="specialty"
               list="specialtyOptions"
               value="<%= ServiceClient.escapeHtml(selectedSpecialty) %>"
               placeholder="Filter by specialty (e.g. ENT, Cardiology)">
        <datalist id="specialtyOptions">
            <option value="Cardiology">
            <option value="ENT">
            <option value="Dermatology">
            <option value="Pediatrics">
            <option value="Dentistry">
        </datalist>
        <button type="submit">Search Doctors</button>
        <% if (!selectedSpecialty.isEmpty()) { %>
            <a href="<%= request.getContextPath() %>/DoctorServlet">Show All Doctors</a>
        <% } %>
    </form>

    <% if (doctors == null || doctors.isEmpty()) { %>
        <p class="muted">No doctors found<%= selectedSpecialty.isEmpty() ? "." : " for specialty \"" + ServiceClient.escapeHtml(selectedSpecialty) + "\"." %></p>
    <% } else {
        for (Map<String, Object> doctor : doctors) {
            String doctorId = String.valueOf(doctor.get("doctor_id"));
            String name = String.valueOf(doctor.get("name"));
            String specialty = String.valueOf(doctor.get("specialty"));
            String room = String.valueOf(doctor.get("room"));
            String feeFormatted = String.valueOf(doctor.get("consultation_fee_formatted"));
    %>
        <div class="doctor">
            <div>
                <h3><%= ServiceClient.escapeHtml(name) %></h3>
                <p><strong>Specialty:</strong> <%= ServiceClient.escapeHtml(specialty) %></p>
                <p><strong>Room:</strong> <%= ServiceClient.escapeHtml(room.isEmpty() ? "N/A" : room) %></p>
                <p><strong>Consultation Fee:</strong> <%= ServiceClient.escapeHtml(feeFormatted) %></p>
            </div>
            <div>
                <a class="btn-link" href="<%= request.getContextPath() %>/SlotServlet?doctor_id=<%= ServiceClient.escapeHtml(doctorId) %>">
                    View Available Slots
                </a>
            </div>
        </div>
    <%  }
    } %>
</div>

</body>
</html>
