<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.medibook.util.ConfigUtil" %>
<%@ page import="com.medibook.util.ServiceClient" %>
<!DOCTYPE html>
<html>
<head>
    <title><%= ServiceClient.escapeHtml(ConfigUtil.getClinicName()) %> - Register</title>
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
        label {
            display: block;
            margin-top: 10px;
            font-weight: bold;
            font-size: 14px;
            color: #333;
        }
        input, select, button {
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
    <p class="subtitle">Create a patient account</p>

    <form action="<%= request.getContextPath() %>/RegisterServlet" method="post">
        <label for="name">Full Name</label>
        <input id="name" type="text" name="name" placeholder="Full Name" required>

        <label for="email">Email Address</label>
        <input id="email" type="email" name="email" placeholder="sara@example.com" required>

        <label for="phone">Phone Number</label>
        <input id="phone" type="text" name="phone" placeholder="01012345678 (11 digits)" required>

        <label for="password">Password</label>
        <input id="password" type="password" name="password" placeholder="At least 6 characters" required>

        <label for="insurance_plan_code">Insurance Plan</label>
        <select id="insurance_plan_code" name="insurance_plan_code">
            <option value="">None (No Insurance)</option>
            <option value="BASIC">BASIC - Basic Health</option>
            <option value="GOLD">GOLD - Gold Care</option>
            <option value="STAFF">STAFF - University Staff</option>
        </select>

        <button type="submit">Register</button>
    </form>

    <div class="links">
        Already have an account? <a href="<%= request.getContextPath() %>/login.jsp">Login here</a>
    </div>
</div>

</body>
</html>
