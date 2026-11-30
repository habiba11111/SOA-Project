<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<%
    String flashSuccess = null;
    if (session != null) {
        Object attr = session.getAttribute("flashSuccess");
        if (attr != null) {
            flashSuccess = attr.toString();
            session.removeAttribute("flashSuccess");
        }
    }
    String message = (String) request.getAttribute("message");
    boolean isLoggedIn = (session != null && session.getAttribute("patient_id") != null);
    String patientName = (isLoggedIn && session.getAttribute("patient_name") != null)
            ? session.getAttribute("patient_name").toString()
            : "";
%>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Login</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f8fb;
            display: flex;
            justify-content: center;
            padding: 40px;
            margin: 0;
        }
        .container {
            background: white;
            padding: 30px;
            width: 400px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
        }
        h1 {
            color: #1877a8;
            text-align: center;
            margin-top: 0;
        }
        .subtitle {
            color: #555;
            text-align: center;
            margin-bottom: 20px;
        }
        .alert-success {
            background: #e6f6ec;
            color: #1e6b3a;
            border: 1px solid #b7e4c7;
            padding: 10px 12px;
            border-radius: 6px;
            margin-bottom: 16px;
            font-size: 14px;
        }
        .alert-info {
            background: #eaf4fb;
            color: #145f86;
            border: 1px solid #b8dcf0;
            padding: 10px 12px;
            border-radius: 6px;
            margin-bottom: 16px;
            font-size: 14px;
        }
        label {
            display: block;
            margin-top: 10px;
            font-weight: bold;
            font-size: 14px;
            color: #333;
        }
        input, button {
            width: 100%;
            padding: 11px;
            margin: 6px 0 10px 0;
            box-sizing: border-box;
            border: 1px solid #ccc;
            border-radius: 6px;
            font-size: 14px;
        }
        button {
            background: #1877a8;
            color: white;
            border: none;
            cursor: pointer;
            font-weight: bold;
            margin-top: 12px;
        }
        button:hover {
            background: #145f86;
        }
        .links {
            text-align: center;
            margin-top: 16px;
            font-size: 14px;
        }
        a {
            color: #1877a8;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
    </style>
</head>
<body>

<div class="container">
    <h1><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %></h1>
    <p class="subtitle">Patient Login</p>

    <% if (flashSuccess != null && !flashSuccess.isBlank()) { %>
        <div class="alert-success"><%= ServiceClient.escapeHtml(flashSuccess) %></div>
    <% } %>

    <% if (message != null && !message.isBlank()) { %>
        <div class="alert-info"><%= ServiceClient.escapeHtml(message) %></div>
    <% } %>

    <% if (isLoggedIn) { %>
        <div class="alert-info">
            Signed in<%= patientName.isBlank() ? "" : " as " + ServiceClient.escapeHtml(patientName) %>.
            <a href="<%= request.getContextPath() %>/DoctorServlet">Browse Doctors</a> |
            <a href="<%= request.getContextPath() %>/LoginServlet?action=logout">Logout</a>
        </div>
    <% } %>

    <form action="<%= request.getContextPath() %>/LoginServlet" method="post">
        <label for="email">Email</label>
        <input id="email" type="email" name="email" placeholder="sara@example.com" required>

        <label for="password">Password</label>
        <input id="password" type="password" name="password" placeholder="Password" required>

        <button type="submit">Login</button>
    </form>

    <div class="links">
        Don't have an account? <a href="<%= request.getContextPath() %>/register.jsp">Create an account</a>
    </div>
</div>

</body>
</html>
