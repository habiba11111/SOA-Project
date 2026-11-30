package com.medibook.servlet;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonSyntaxException;
import com.medibook.util.ConfigUtil;
import com.medibook.util.ServiceClient;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.net.http.HttpResponse;

@WebServlet("/LoginServlet")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws IOException {
        if ("logout".equalsIgnoreCase(request.getParameter("action"))) {
            HttpSession existing = request.getSession(false);
            if (existing != null) {
                existing.invalidate();
            }
            request.getSession(true).setAttribute("flashSuccess", "You have been logged out.");
        }
        response.sendRedirect(request.getContextPath() + "/login.jsp");
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        String email = request.getParameter("email");
        String password = request.getParameter("password");

        JsonObject payload = new JsonObject();
        payload.addProperty("email", email != null ? email.trim() : "");
        payload.addProperty("password", password != null ? password : "");

        String url = ConfigUtil.getPatientServiceUrl() + "/api/patients/login";

        try {
            HttpResponse<String> apiResponse = ServiceClient.postJson(url, payload);

            if (apiResponse.statusCode() == HttpServletResponse.SC_OK) {
                JsonObject body = JsonParser.parseString(apiResponse.body()).getAsJsonObject();
                if (!body.has("patient_id") || body.get("patient_id").isJsonNull()) {
                    ServiceClient.forwardError(
                            request, response, HttpServletResponse.SC_BAD_GATEWAY,
                            "INVALID_RESPONSE", "Unexpected response from Patient Service."
                    );
                    return;
                }

                int patientId = body.get("patient_id").getAsInt();
                String patientName = (body.has("name") && !body.get("name").isJsonNull())
                        ? body.get("name").getAsString()
                        : "";

                HttpSession session = request.getSession(true);
                session.setAttribute("patient_id", patientId);
                session.setAttribute("patient_name", patientName);
                session.setAttribute("patient_email", email != null ? email.trim() : "");

                response.sendRedirect(request.getContextPath() + "/DoctorServlet");
            } else {
                ServiceClient.forwardApiError(request, response, apiResponse);
            }
        } catch (JsonSyntaxException e) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "INVALID_RESPONSE", "Invalid JSON returned by Patient Service."
            );
        } catch (IOException e) {
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        }
    }
}
