<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%
    // 1) Rule: no session -> login page
    if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
        return;
    }
    // 2) This page only makes sense after a booking. If BookServlet has not
    //    forwarded us here, go back to the doctor list.
    if (request.getAttribute("booked") == null) {
        response.sendRedirect(request.getContextPath() + "/DoctorServlet");
        return;
    }

    String appointmentId = String.valueOf(request.getAttribute("appointmentId"));
    String status        = String.valueOf(request.getAttribute("status"));
    String doctorName    = String.valueOf(request.getAttribute("doctorName"));
    String room          = String.valueOf(request.getAttribute("room"));
    String slotDate      = String.valueOf(request.getAttribute("slotDate"));
    String startTime     = String.valueOf(request.getAttribute("startTime"));
    String total         = String.valueOf(request.getAttribute("total"));
    String insuranceCovered = String.valueOf(request.getAttribute("insuranceCovered"));
    String bookingFee    = String.valueOf(request.getAttribute("bookingFee"));
    String notification  = String.valueOf(request.getAttribute("notification"));

    boolean notificationSent = "SENT".equals(notification);
    String patientName = session.getAttribute("patient_name") != null
            ? session.getAttribute("patient_name").toString() : "Patient";
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Booking Confirmed</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f4f8fb; padding: 32px; margin: 0; }
        .container { background: white; max-width: 760px; margin: auto; padding: 30px;
                     border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
        .topbar { display: flex; justify-content: space-between; align-items: center;
                  border-bottom: 1px solid #e5ecf1; padding-bottom: 14px; margin-bottom: 20px; }
        .topbar h1 { color: #1877a8; margin: 0; }
        .badge { display: inline-block; background: #e2f5e9; color: #1a7f37; border: 1px solid #b7e4c7;
                 padding: 4px 12px; border-radius: 999px; font-weight: bold; font-size: 13px; }
        .notice { background: #f4f9fc; border: 1px solid #d7e7f2; border-radius: 8px;
                  padding: 16px 20px; margin-bottom: 20px; }
        .notice h2 { margin: 0 0 8px 0; color: #1c3547; }
        .notice p { margin: 5px 0; color: #444; font-size: 14px; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 20px; }
        th, td { padding: 11px 12px; border: 1px solid #dce6ee; text-align: left; font-size: 14px; }
        th { background: #1877a8; color: white; }
        td.amount { text-align: right; font-family: monospace; }
        tr.total td { background: #eaf5fb; font-weight: bold; font-size: 15px; }
        .notif-sent { color: #1a7f37; font-weight: bold; }
        .notif-failed { color: #b02a37; font-weight: bold; }
        button { background: #1877a8; color: white; border: none; padding: 11px 18px;
                 border-radius: 6px; cursor: pointer; font-size: 14px; font-weight: bold;
                 text-decoration: none; display: inline-block; }
        button:hover { background: #145f86; }
        a { color: #1877a8; text-decoration: none; }
    </style>
</head>
<body>
<div class="container">
    <div class="topbar">
        <h1>Booking Confirmation</h1>
        <div style="font-size: 14px; color: #444;">
            Logged in as <strong><%= ServiceClient.escapeHtml(patientName) %></strong>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/MyAppointmentsServlet">My Appointments</a>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/DoctorDashboardServlet">Doctor Dashboard</a>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/LoginServlet?action=logout">Logout</a>
        </div>
    </div>

    <div class="notice">
        <h2>
            Appointment #<%= ServiceClient.escapeHtml(appointmentId) %>
            <span class="badge"><%= ServiceClient.escapeHtml(status) %></span>
        </h2>
        <p><strong>Doctor:</strong> <%= ServiceClient.escapeHtml(doctorName) %>
           &nbsp;&bull;&nbsp; <strong>Room:</strong> <%= ServiceClient.escapeHtml(room) %></p>
        <p><strong>Date:</strong> <%= ServiceClient.escapeHtml(slotDate) %>
           &nbsp;&bull;&nbsp; <strong>Time:</strong> <%= ServiceClient.escapeHtml(startTime) %></p>
        <p>
            <strong>Notification:</strong>
            <% if (notificationSent) { %>
                <span class="notif-sent">SENT (email + SMS)</span>
            <% } else { %>
                <span class="notif-failed">FAILED</span>
                <span style="color:#777; font-size:13px;">
                    - your booking is confirmed, but the message could not be sent
                </span>
            <% } %>
        </p>
    </div>

    <!-- What the patient pays (2 decimals + currency, ground rule 2) -->
    <table>
        <thead>
            <tr><th>Payment</th><th style="text-align:right;">Amount</th></tr>
        </thead>
        <tbody>
            <tr>
                <td>Insurance covered</td>
                <td class="amount"><%= ServiceClient.escapeHtml(insuranceCovered) %> EGP</td>
            </tr>
            <tr>
                <td>Booking fee</td>
                <td class="amount"><%= ServiceClient.escapeHtml(bookingFee) %> EGP</td>
            </tr>
            <tr class="total">
                <td>Total to pay</td>
                <td class="amount"><%= ServiceClient.escapeHtml(total) %> EGP</td>
            </tr>
        </tbody>
    </table>

    <a class="button-link" href="<%= request.getContextPath() %>/DoctorServlet">
        <button type="button">Book Another Appointment</button>
    </a>
</div>
</body>
</html>