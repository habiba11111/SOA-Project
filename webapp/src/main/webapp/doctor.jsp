<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.Map" %>
<%
    if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
        return;
    }
    if (request.getAttribute("dashboardLoaded") == null) {
        request.getRequestDispatcher("/DoctorDashboardServlet").forward(request, response);
        return;
    }

    @SuppressWarnings("unchecked")
    List<Map<String, Object>> doctors = (List<Map<String, Object>>) request.getAttribute("doctors");

    @SuppressWarnings("unchecked")
    Map<String, Object> dashboard = (Map<String, Object>) request.getAttribute("dashboard");

    String selectedDoctorId = request.getAttribute("selectedDoctorId") != null
            ? request.getAttribute("selectedDoctorId").toString() : "";
    String selectedDate = request.getAttribute("selectedDate") != null
            ? request.getAttribute("selectedDate").toString() : "";
    String dateValue = selectedDate.isEmpty() ? "2026-12-27" : selectedDate;

    String flashSuccess = null;
    if (session != null) {
        Object success = session.getAttribute("flashSuccess");
        if (success != null) {
            flashSuccess = success.toString();
            session.removeAttribute("flashSuccess");
        }
    }
    String patientName = session.getAttribute("patient_name") != null
            ? session.getAttribute("patient_name").toString() : "Patient";
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Doctor Dashboard</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f8fb;
            padding: 32px;
            margin: 0;
        }
        .container {
            background: white;
            max-width: 980px;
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
        .topbar h1 { color: #1877a8; margin: 0; }
        .nav a {
            color: #1877a8;
            text-decoration: none;
            font-size: 14px;
            margin-left: 12px;
        }
        .nav a:hover { text-decoration: underline; }
        .muted { color: #666; }
        .filter-form {
            display: flex;
            gap: 12px;
            align-items: center;
            flex-wrap: wrap;
            margin-bottom: 22px;
            background: #f4f9fc;
            border: 1px solid #d7e7f2;
            border-radius: 8px;
            padding: 16px 18px;
        }
        select, input[type="date"] {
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
        button:hover { background: #145f86; }
        .alert-success {
            background: #e6f6ec;
            color: #1e6b3a;
            border: 1px solid #b7e4c7;
            padding: 10px 12px;
            border-radius: 6px;
            margin-bottom: 14px;
            font-size: 14px;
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
        th { background: #1877a8; color: white; }
        .badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-weight: bold;
            font-size: 12px;
            background: #e2f5e9;
            color: #1a7f37;
            border: 1px solid #b7e4c7;
        }
        .badge.inactive {
            background: #eef1f3;
            color: #5d6b75;
            border-color: #d7dfe5;
        }
        .footer-links { margin-top: 22px; font-size: 14px; }
    </style>
</head>
<body>

<div class="container">
    <div class="topbar">
        <div>
            <h1>Doctor Dashboard</h1>
            <p class="muted" style="margin: 4px 0 0 0;">
                Logged in as <strong><%= ServiceClient.escapeHtml(patientName) %></strong>
                &nbsp;|&nbsp;
                <a href="<%= request.getContextPath() %>/LoginServlet?action=logout">Logout</a>
            </p>
        </div>
        <div class="nav">
            <a href="<%= request.getContextPath() %>/DoctorServlet">Doctors</a>
            <a href="<%= request.getContextPath() %>/DoctorDashboardServlet">Doctor Dashboard</a>
            <a href="<%= request.getContextPath() %>/MyAppointmentsServlet">My Appointments</a>
        </div>
    </div>

    <% if (flashSuccess != null && !flashSuccess.isBlank()) { %>
        <div class="alert-success"><%= ServiceClient.escapeHtml(flashSuccess) %></div>
    <% } %>

    <form class="filter-form" method="get"
          action="<%= request.getContextPath() %>/DoctorDashboardServlet">
        <label for="doctor_id"><strong>Doctor:</strong></label>
        <select id="doctor_id" name="doctor_id" required>
            <option value="">-- Select a doctor --</option>
            <% if (doctors != null) {
                for (Map<String, Object> doctor : doctors) {
                    String id = String.valueOf(doctor.get("doctor_id"));
            %>
            <option value="<%= ServiceClient.escapeHtml(id) %>"
                <%= id.equals(selectedDoctorId) ? "selected" : "" %>>
                <%= ServiceClient.escapeHtml(String.valueOf(doctor.get("name"))) %>
                (<%= ServiceClient.escapeHtml(String.valueOf(doctor.get("specialty"))) %>)
            </option>
            <%  }
            } %>
        </select>
        <label for="date"><strong>Date:</strong></label>
        <input id="date" type="date" name="date" value="<%= ServiceClient.escapeHtml(dateValue) %>" required>
        <button type="submit">View Appointments</button>
    </form>

    <% if (dashboard == null) { %>
        <p class="muted">Choose a doctor and a date to see that day's appointments.</p>
    <% } else {
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) dashboard.get("appointments");
    %>
        <h2>
            <%= ServiceClient.escapeHtml(String.valueOf(dashboard.get("doctorName"))) %>
            &mdash;
            <%= ServiceClient.escapeHtml(String.valueOf(dashboard.get("date"))) %>
        </h2>

        <% if (items == null || items.isEmpty()) { %>
            <p class="muted">No appointments on this date.</p>
        <% } else { %>
            <table>
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Patient</th>
                        <th>Appointment</th>
                        <th>Reason</th>
                        <th>Status</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
                    <% for (Map<String, Object> item : items) {
                        String id = String.valueOf(item.get("appointment_id"));
                        String status = String.valueOf(item.get("status"));
                        boolean confirmed = "CONFIRMED".equals(status);
                        String doctorId = String.valueOf(item.get("doctor_id") != null
                                ? item.get("doctor_id") : selectedDoctorId);
                        String date = String.valueOf(dashboard.get("date"));
                    %>
                    <tr>
                        <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("start_time"))) %></td>
                        <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("patient_name"))) %></td>
                        <td>#<%= ServiceClient.escapeHtml(id) %></td>
                        <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("reason"))) %></td>
                        <td>
                            <span class="badge<%= confirmed ? "" : " inactive" %>">
                                <%= ServiceClient.escapeHtml(status) %>
                            </span>
                        </td>
                        <td>
                            <% if (confirmed) { %>
                                <form method="post"
                                      action="<%= request.getContextPath() %>/CompleteServlet">
                                    <input type="hidden" name="appointment_id" value="<%= ServiceClient.escapeHtml(id) %>">
                                    <input type="hidden" name="doctor_id" value="<%= ServiceClient.escapeHtml(doctorId) %>">
                                    <input type="hidden" name="date" value="<%= ServiceClient.escapeHtml(date) %>">
                                    <button type="submit">Mark completed</button>
                                </form>
                            <% } else { %>
                                &mdash;
                            <% } %>
                        </td>
                    </tr>
                    <% } %>
                </tbody>
            </table>
        <% } %>
    <% } %>

    <div class="footer-links">
        <a href="<%= request.getContextPath() %>/MyAppointmentsServlet">&larr; My Appointments</a>
    </div>
</div>

</body>
</html>
