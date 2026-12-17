<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.Map" %>
<%
    if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
        return;
    }
    if (request.getAttribute("slotsLoaded") == null) {
        String doctorIdParam = request.getParameter("doctor_id");
        if (doctorIdParam != null && !doctorIdParam.isBlank()) {
            request.getRequestDispatcher("/SlotServlet").forward(request, response);
        } else {
            response.sendRedirect(request.getContextPath() + "/DoctorServlet");
        }
        return;
    }

    @SuppressWarnings("unchecked")
    Map<String, Object> doctor = (Map<String, Object>) request.getAttribute("doctor");

    @SuppressWarnings("unchecked")
    Map<String, List<Map<String, Object>>> slotsByDate =
            (Map<String, List<Map<String, Object>>>) request.getAttribute("slotsByDate");

    String doctorId = request.getAttribute("doctorId") != null
            ? request.getAttribute("doctorId").toString()
            : "";
    String selectedDate = request.getAttribute("selectedDate") != null
            ? request.getAttribute("selectedDate").toString()
            : "";
    String patientName = session.getAttribute("patient_name") != null
            ? session.getAttribute("patient_name").toString()
            : "Patient";
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Available Slots</title>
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
        .doctor-summary {
            background: #f4f9fc;
            border: 1px solid #d7e7f2;
            border-radius: 8px;
            padding: 14px 18px;
            margin-bottom: 20px;
        }
        .doctor-summary h2 {
            margin: 0 0 6px 0;
            color: #1c3547;
        }
        .doctor-summary p {
            margin: 4px 0;
            color: #444;
            font-size: 14px;
        }
        .filter-form {
            display: flex;
            gap: 10px;
            align-items: center;
            margin-bottom: 22px;
            flex-wrap: wrap;
        }
        input[type="date"] {
            padding: 9px 12px;
            border: 1px solid #ccc;
            border-radius: 6px;
            font-size: 14px;
        }
        button {
            background: #1877a8;
            color: white;
            border: none;
            padding: 10px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            font-weight: bold;
        }
        button:hover {
            background: #145f86;
        }
        .date-group {
            margin-top: 22px;
        }
        .date-group h3 {
            color: #1877a8;
            margin-bottom: 10px;
            border-bottom: 2px solid #e5ecf1;
            padding-bottom: 6px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th, td {
            padding: 11px 12px;
            border: 1px solid #dce6ee;
            text-align: left;
            font-size: 14px;
        }
        th {
            background: #1877a8;
            color: white;
        }
        a {
            color: #1877a8;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
        .footer-links {
            margin-top: 24px;
            font-size: 14px;
        }
    </style>
</head>
<body>

<div class="container">
    <div class="topbar">
        <h1>Available Appointment Slots</h1>
        <div style="font-size: 14px; color: #444;">
            Logged in as <strong><%= ServiceClient.escapeHtml(patientName) %></strong>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/LoginServlet?action=logout">Logout</a>
        </div>
    </div>

    <% if (doctor != null) { %>
        <div class="doctor-summary">
            <h2><%= ServiceClient.escapeHtml(String.valueOf(doctor.get("name"))) %></h2>
            <p>
                <strong>Specialty:</strong> <%= ServiceClient.escapeHtml(String.valueOf(doctor.get("specialty"))) %>
                &nbsp;&bull;&nbsp;
                <strong>Room:</strong> <%= ServiceClient.escapeHtml(String.valueOf(doctor.get("room"))) %>
                &nbsp;&bull;&nbsp;
                <strong>Consultation Fee:</strong> <%= ServiceClient.escapeHtml(String.valueOf(doctor.get("consultation_fee_formatted"))) %>
            </p>
        </div>
    <% } %>

    <form class="filter-form" action="<%= request.getContextPath() %>/SlotServlet" method="get">
        <input type="hidden" name="doctor_id" value="<%= ServiceClient.escapeHtml(doctorId) %>">
        <label for="date"><strong>Filter by Date:</strong></label>
        <input id="date" type="date" name="date" value="<%= ServiceClient.escapeHtml(selectedDate) %>">
        <button type="submit">Find Available Slots</button>
        <% if (!selectedDate.isEmpty()) { %>
            <a href="<%= request.getContextPath() %>/SlotServlet?doctor_id=<%= ServiceClient.escapeHtml(doctorId) %>">Show All Dates</a>
        <% } %>
    </form>

    <% if (slotsByDate == null || slotsByDate.isEmpty()) { %>
        <p style="color: #666;">No available slots found<%= selectedDate.isEmpty() ? "." : " on " + ServiceClient.escapeHtml(selectedDate) + "." %></p>
    <% } else {
        for (Map.Entry<String, List<Map<String, Object>>> entry : slotsByDate.entrySet()) {
            String dateHeading = entry.getKey();
            List<Map<String, Object>> dateSlots = entry.getValue();
    %>
        <div class="date-group">
            <h3>Date: <%= ServiceClient.escapeHtml(dateHeading) %></h3>
            <table>
                <thead>
                    <tr>
                        <th>Slot ID</th>
                        <th>Start Time</th>
                        <th>Status</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
                    <% for (Map<String, Object> slot : dateSlots) { %>
                        <tr>
                            <td><%= ServiceClient.escapeHtml(String.valueOf(slot.get("slot_id"))) %></td>
                            <td><%= ServiceClient.escapeHtml(String.valueOf(slot.get("start_time"))) %></td>
                            <td><%= ServiceClient.escapeHtml(String.valueOf(slot.get("status"))) %></td>
                            <td><a href="<%= request.getContextPath() %>/QuoteServlet?doctor_id=<%= ServiceClient.escapeHtml(doctorId) %>&slot_id=<%= slot.get("slot_id") %>">Book</a></td>
                        </tr>
                    <% } %>
                </tbody>
            </table>
        </div>
    <%  }
    } %>

    <div class="footer-links">
        <a href="<%= request.getContextPath() %>/DoctorServlet">&larr; Back to Doctors</a>
        &nbsp;|&nbsp;
        <a href="<%= request.getContextPath() %>/MyAppointmentsServlet">My Appointments</a>
        &nbsp;|&nbsp;
        <a href="<%= request.getContextPath() %>/DoctorDashboardServlet">Doctor Dashboard</a>
    </div>
</div>

</body>
</html>
