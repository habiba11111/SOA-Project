<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%@ page import="java.util.Map" %>
<%
    // 1) Rule: no session -> login page (same as slots.jsp)
    if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
        return;
    }
    // 2) If QuoteServlet has not run yet, forward to it (it loads the price, comes back here)
    if (request.getAttribute("quoteLoaded") == null) {
        String doctorIdParam = request.getParameter("doctor_id");
        String slotIdParam = request.getParameter("slot_id");
        if (doctorIdParam != null && !doctorIdParam.isBlank()
                && slotIdParam != null && !slotIdParam.isBlank()) {
            request.getRequestDispatcher("/QuoteServlet").forward(request, response);
        } else {
            response.sendRedirect(request.getContextPath() + "/DoctorServlet");
        }
        return;
    }

    @SuppressWarnings("unchecked")
    Map<String, Object> doctor = (Map<String, Object>) request.getAttribute("doctor");
    @SuppressWarnings("unchecked")
    Map<String, Object> slot = (Map<String, Object>) request.getAttribute("slot");
    @SuppressWarnings("unchecked")
    Map<String, Object> quote = (Map<String, Object>) request.getAttribute("quote");

    String doctorId = String.valueOf(request.getAttribute("doctorId"));
    String slotId = String.valueOf(request.getAttribute("slotId"));
    String insurancePlan = quote.get("insurance_plan") != null
            ? String.valueOf(quote.get("insurance_plan")) : null;
    String patientName = session.getAttribute("patient_name") != null
            ? session.getAttribute("patient_name").toString() : "Patient";
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Book Appointment</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f4f8fb; padding: 32px; margin: 0; }
        .container { background: white; max-width: 880px; margin: auto; padding: 30px;
                     border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
        .topbar { display: flex; justify-content: space-between; align-items: center;
                  border-bottom: 1px solid #e5ecf1; padding-bottom: 14px; margin-bottom: 20px; }
        .topbar h1 { color: #1877a8; margin: 0; }
        .summary { background: #f4f9fc; border: 1px solid #d7e7f2; border-radius: 8px;
                   padding: 14px 18px; margin-bottom: 20px; }
        .summary h2 { margin: 0 0 6px 0; color: #1c3547; }
        .summary p { margin: 4px 0; color: #444; font-size: 14px; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 20px; }
        th, td { padding: 11px 12px; border: 1px solid #dce6ee; text-align: left; font-size: 14px; }
        th { background: #1877a8; color: white; }
        td.amount { text-align: right; font-family: monospace; }
        tr.total td { background: #eaf5fb; font-weight: bold; font-size: 15px; }
        textarea { width: 100%; padding: 9px 12px; border: 1px solid #ccc; border-radius: 6px;
                   font-size: 14px; box-sizing: border-box; min-height: 70px; }
        button { background: #1877a8; color: white; border: none; padding: 11px 18px;
                 border-radius: 6px; cursor: pointer; font-size: 14px; font-weight: bold; }
        button:hover { background: #145f86; }
        a { color: #1877a8; text-decoration: none; }
        .footer-links { margin-top: 24px; font-size: 14px; }
        .muted { color: #777; font-size: 12px; }
    </style>
</head>
<body>
<div class="container">
    <div class="topbar">
        <h1>Book Appointment</h1>
        <div style="font-size: 14px; color: #444;">
            Logged in as <strong><%= ServiceClient.escapeHtml(patientName) %></strong>
            &nbsp;|&nbsp;
            <a href="<%= request.getContextPath() %>/LoginServlet?action=logout">Logout</a>
        </div>
    </div>

    <!-- Booking summary: doctor + slot -->
    <div class="summary">
        <h2><%= ServiceClient.escapeHtml(String.valueOf(doctor.get("name"))) %></h2>
        <p>
            <strong>Specialty:</strong> <%= ServiceClient.escapeHtml(String.valueOf(doctor.get("specialty"))) %>
            &nbsp;&bull;&nbsp;
            <strong>Room:</strong> <%= ServiceClient.escapeHtml(String.valueOf(doctor.get("room"))) %>
        </p>
        <p>
            <strong>Date:</strong> <%= ServiceClient.escapeHtml(String.valueOf(slot.get("slot_date"))) %>
            &nbsp;&bull;&nbsp;
            <strong>Time:</strong> <%= ServiceClient.escapeHtml(String.valueOf(slot.get("start_time"))) %>
        </p>
    </div>

    <!-- Price breakdown (the graded part of this page) -->
    <table>
        <thead>
            <tr><th>Item</th><th style="text-align:right;">Amount</th></tr>
        </thead>
        <tbody>
            <tr>
                <td>Consultation fee</td>
                <td class="amount"><%= ServiceClient.escapeHtml(String.valueOf(quote.get("consultation_fee"))) %> EGP</td>
            </tr>
            <tr>
                <td>Loyalty discount (10%)
                    <% if ("0.00".equals(String.valueOf(quote.get("loyalty_discount")))) { %>
                        <span class="muted">- not applicable yet</span>
                    <% } %>
                </td>
                <td class="amount">- <%= ServiceClient.escapeHtml(String.valueOf(quote.get("loyalty_discount"))) %> EGP</td>
            </tr>
            <tr>
                <td>Insurance coverage<%= insurancePlan != null ? " (" + ServiceClient.escapeHtml(insurancePlan) + ")" : " - no insurance" %></td>
                <td class="amount">- <%= ServiceClient.escapeHtml(String.valueOf(quote.get("insurance_covered"))) %> EGP</td>
            </tr>
            <tr>
                <td>Booking fee <span class="muted">(never covered by insurance)</span></td>
                <td class="amount">+ <%= ServiceClient.escapeHtml(String.valueOf(quote.get("booking_fee"))) %> EGP</td>
            </tr>
            <tr class="total">
                <td>Total to pay</td>
                <td class="amount"><%= ServiceClient.escapeHtml(String.valueOf(quote.get("total"))) %> EGP</td>
            </tr>
        </tbody>
    </table>

    <!-- Confirm form: posts to BookServlet (Israa) -->
    <form action="<%= request.getContextPath() %>/BookServlet" method="post">
        <input type="hidden" name="doctor_id" value="<%= ServiceClient.escapeHtml(doctorId) %>">
        <input type="hidden" name="slot_id" value="<%= ServiceClient.escapeHtml(slotId) %>">
        <label for="reason"><strong>Reason for visit</strong> (required)</label><br>
        <textarea id="reason" name="reason" required
                  placeholder="e.g. Chest pain follow-up"></textarea>
        <br><br>
        <button type="submit">Confirm Booking</button>
        <a href="<%= request.getContextPath() %>/SlotServlet?doctor_id=<%= ServiceClient.escapeHtml(doctorId) %>"
           style="margin-left: 12px;">&larr; Back to slots</a>
    </form>
</div>
</body>
</html>