package com.medibook.servlet;

import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.medibook.util.ConfigUtil;
import com.medibook.util.ServiceClient;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.net.http.HttpResponse;

@WebServlet("/RegisterServlet")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws IOException {
        response.sendRedirect(request.getContextPath() + "/register.jsp");
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        String name = request.getParameter("name");
        String email = request.getParameter("email");
        String phone = request.getParameter("phone");
        String password = request.getParameter("password");
        String insurance = request.getParameter("insurance_plan_code");

        JsonObject payload = new JsonObject();
        payload.addProperty("name", name != null ? name.trim() : "");
        payload.addProperty("email", email != null ? email.trim() : "");
        payload.addProperty("phone", phone != null ? phone.trim() : "");
        payload.addProperty("password", password != null ? password : "");

        if (insurance == null || insurance.isBlank() || "none".equalsIgnoreCase(insurance.trim())) {
            payload.add("insurance_plan_code", JsonNull.INSTANCE);
        } else {
            payload.addProperty("insurance_plan_code", insurance.trim().toUpperCase());
        }

        String url = ConfigUtil.getPatientServiceUrl() + "/api/patients/register";

        try {
            HttpResponse<String> apiResponse = ServiceClient.postJson(url, payload);

            if (apiResponse.statusCode() == HttpServletResponse.SC_CREATED) {
                request.getSession(true).setAttribute(
                        "flashSuccess", "Registration successful! Please log in."
                );
                response.sendRedirect(request.getContextPath() + "/login.jsp");
            } else {
                ServiceClient.forwardApiError(request, response, apiResponse);
            }
        } catch (IOException e) {
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        }
    }
}
