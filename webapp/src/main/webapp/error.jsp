<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%
    Object statusAttr = request.getAttribute("statusCode");
    String errorCode = request.getAttribute("errorCode") != null
            ? request.getAttribute("errorCode").toString()
            : "";
    String message = request.getAttribute("message") != null
            ? request.getAttribute("message").toString()
            : "An unexpected error occurred. Please try again.";
    boolean isLoggedIn = (session != null && session.getAttribute("patient_id") != null);
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Error</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f8fb;
            text-align: center;
            padding: 70px 20px;
            margin: 0;
        }
        .container {
            background: white;
            max-width: 520px;
            margin: auto;
            padding: 32px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
        }
        h1 {
            color: #c0392b;
            margin-top: 0;
        }
        .meta {
            color: #777;
            font-size: 13px;
            margin-bottom: 12px;
        }
        .message {
            color: #333;
            font-size: 16px;
            margin: 16px 0 24px 0;
        }
        .links a {
            color: #1877a8;
            text-decoration: none;
            margin: 0 10px;
            font-weight: bold;
        }
        .links a:hover {
            text-decoration: underline;
        }
    </style>
</head>
<body>

<div class="container">
    <h1>Something Went Wrong</h1>

    <% if (statusAttr != null || !errorCode.isEmpty()) { %>
        <div class="meta">
            <%= statusAttr != null ? "HTTP " + ServiceClient.escapeHtml(statusAttr.toString()) : "" %>
            <%= (statusAttr != null && !errorCode.isEmpty()) ? " &bull; " : "" %>
            <%= !errorCode.isEmpty() ? ServiceClient.escapeHtml(errorCode) : "" %>
        </div>
    <% } %>

    <p class="message"><%= ServiceClient.escapeHtml(message) %></p>

    <div class="links">
        <% if (isLoggedIn) { %>
            <a href="<%= request.getContextPath() %>/DoctorServlet">Doctors</a>
            <a href="<%= request.getContextPath() %>/MyAppointmentsServlet">My Appointments</a>
            <a href="<%= request.getContextPath() %>/DoctorDashboardServlet">Doctor Dashboard</a>
        <% } else { %>
            <a href="<%= request.getContextPath() %>/login.jsp">Back to Login</a>
            <a href="<%= request.getContextPath() %>/register.jsp">Register</a>
        <% } %>
    </div>
</div>

</body>
</html>
