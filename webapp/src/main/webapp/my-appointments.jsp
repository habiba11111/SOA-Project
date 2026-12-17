<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.Map" %>
<%
    if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
        return;
    }
    if (request.getAttribute("appointmentsLoaded") == null) {
        request.getRequestDispatcher("/MyAppointmentsServlet").forward(request, response);
        return;
    }

    @SuppressWarnings("unchecked")
    List<Map<String, Object>> appointments =
            (List<Map<String, Object>>) request.getAttribute("appointments");

    @SuppressWarnings("unchecked")
    Map<String, Object> patient = (Map<String, Object>) request.getAttribute("patient");

    String flashSuccess = null;
    String flashError = null;
    if (session != null) {
        Object success = session.getAttribute("flashSuccess");
        if (success != null) {
            flashSuccess = success.toString();
            session.removeAttribute("flashSuccess");
        }
        Object error = session.getAttribute("flashError");
        if (error != null) {
            flashError = error.toString();
            session.removeAttribute("flashError");
        }
    }

    String patientName = session.getAttribute("patient_name") != null
            ? session.getAttribute("patient_name").toString() : "Patient";
    String plan = patient != null && patient.get("insurance_plan_code") != null
            ? patient.get("insurance_plan_code").toString() : "None";
    String visits = patient != null && patient.get("completed_visits") != null
            ? patient.get("completed_visits").toString() : "0";
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - My Appointments</title>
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
        .topbar h1 {
            color: #1877a8;
            margin: 0;
        }
        .nav a {
            color: #1877a8;
            text-decoration: none;
            font-size: 14px;
            margin-left: 12px;
        }
        .nav a:hover { text-decoration: underline; }
        .summary {
            background: #f4f9fc;
            border: 1px solid #d7e7f2;
            border-radius: 8px;
            padding: 14px 18px;
            margin-bottom: 18px;
            font-size: 14px;
            color: #444;
        }
        .summary strong { color: #1c3547; }
        .alert-success {
            background: #e6f6ec;
            color: #1e6b3a;
            border: 1px solid #b7e4c7;
            padding: 10px 12px;
            border-radius: 6px;
            margin-bottom: 14px;
            font-size: 14px;
        }
        .alert-error {
            background: #fdeaec;
            color: #a82835;
            border: 1px solid #f0bcc2;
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
        button {
            background: #1877a8;
            color: white;
            border: none;
            padding: 7px 12px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 13px;
            font-weight: bold;
        }
        button:hover { background: #145f86; }
        button.danger { background: #b02a37; }
        button.danger:hover { background: #8f202b; }
        input[type="number"] {
            padding: 6px 8px;
            border: 1px solid #ccc;
            border-radius: 6px;
            font-size: 13px;
            width: 110px;
        }
        .footer-links { margin-top: 22px; font-size: 14px; }
        .muted { color: #666; }
    </style>
</head>
<body>

<div class="container">
    <div class="topbar">
        <div>
            <h1>My Appointments</h1>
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

    <div class="summary">
        <strong>Insurance:</strong> <%= ServiceClient.escapeHtml(plan) %>
        &nbsp;&bull;&nbsp;
        <strong>Completed visits:</strong> <%= ServiceClient.escapeHtml(visits) %>
        &nbsp;&bull;&nbsp;
        4 completed visits unlock the 10% loyalty discount.
    </div>

    <% if (flashSuccess != null && !flashSuccess.isBlank()) { %>
        <div class="alert-success"><%= ServiceClient.escapeHtml(flashSuccess) %></div>
    <% } %>
    <% if (flashError != null && !flashError.isBlank()) { %>
        <div class="alert-error"><%= ServiceClient.escapeHtml(flashError) %></div>
    <% } %>

    <% if (appointments == null || appointments.isEmpty()) { %>
        <p class="muted">You have no appointments yet.</p>
    <% } else { %>
        <table>
            <thead>
                <tr>
                    <th>Appointment</th>
                    <th>Doctor ID</th>
                    <th>Slot ID</th>
                    <th>Reason</th>
                    <th>Created</th>
                    <th>Status</th>
                    <th>Action</th>
                </tr>
            </thead>
            <tbody>
                <% for (Map<String, Object> item : appointments) {
                    String id = String.valueOf(item.get("appointment_id"));
                    String status = String.valueOf(item.get("status"));
                    boolean confirmed = "CONFIRMED".equals(status);
                %>
                <tr>
                    <td>#<%= ServiceClient.escapeHtml(id) %></td>
                    <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("doctor_id"))) %></td>
                    <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("slot_id"))) %></td>
                    <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("reason"))) %></td>
                    <td><%= ServiceClient.escapeHtml(String.valueOf(item.get("created_at"))) %></td>
                    <td>
                        <span class="badge<%= confirmed ? "" : " inactive" %>">
                            <%= ServiceClient.escapeHtml(status) %>
                        </span>
                    </td>
                    <td>
                        <% if (confirmed) { %>
                            <form method="post"
                                  action="<%= request.getContextPath() %>/CancelServlet"
                                  style="display:inline;">
                                <input type="hidden" name="appointment_id" value="<%= ServiceClient.escapeHtml(id) %>">
                                <button type="submit" class="danger">Cancel</button>
                            </form>
                            <form method="post"
                                  action="<%= request.getContextPath() %>/RescheduleServlet"
                                  style="display:inline;">
                                <input type="hidden" name="appointment_id" value="<%= ServiceClient.escapeHtml(id) %>">
                                <input type="number" name="new_slot_id" min="1"
                                       placeholder="New slot #" title="New slot ID (F2)" required>
                                <button type="submit">Reschedule</button>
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

    <div class="footer-links">
        <a href="<%= request.getContextPath() %>/DoctorServlet">&larr; Book another appointment</a>
    </div>
</div>

</body>
</html>
