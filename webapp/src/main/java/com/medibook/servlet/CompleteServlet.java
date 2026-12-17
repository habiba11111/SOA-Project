package com.medibook.servlet;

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
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * Phase 3 / F1: "Mark completed" from the doctor dashboard.
 * Appointment Service marks the visit COMPLETED, adds one visit to the
 * patient through the Patient Service, and sends a COMPLETED notification.
 */
@WebServlet("/CompleteServlet")
public class CompleteServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
            return;
        }

        String idParam = trim(request.getParameter("appointment_id"));
        String doctorId = trim(request.getParameter("doctor_id"));
        String date = trim(request.getParameter("date"));

        if (!idParam.matches("\\d+") || Integer.parseInt(idParam) <= 0) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "VALIDATION_ERROR", "Invalid appointment id."
            );
            return;
        }

        String url = ConfigUtil.getAppointmentServiceUrl()
                + "/api/appointments/" + idParam + "/complete";

        try {
            HttpResponse<String> apiResponse = ServiceClient.putJson(url, new JsonObject());

            if (apiResponse.statusCode() != HttpServletResponse.SC_OK) {
                if (apiResponse.statusCode() == HttpServletResponse.SC_NOT_FOUND
                        && routeMissing(apiResponse.body())) {
                    ServiceClient.forwardError(
                            request, response, HttpServletResponse.SC_NOT_IMPLEMENTED,
                            "ENDPOINT_MISSING",
                            "Mark completed is not available yet: Appointment Service has no "
                                    + "PUT /api/appointments/{id}/complete route. "
                                    + "Ask the backend owner to add it, then retry."
                    );
                } else {
                    ServiceClient.forwardApiError(request, response, apiResponse);
                }
                return;
            }

            ServiceClient.flashSuccess(request, "Appointment #" + idParam + " marked as completed.");
            response.sendRedirect(dashboardTarget(request, doctorId, date));

        } catch (IOException e) {
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        }
    }

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        ServiceClient.forwardError(
                request, response, HttpServletResponse.SC_METHOD_NOT_ALLOWED,
                "METHOD_NOT_ALLOWED", "Use the Mark completed button on the doctor dashboard."
        );
    }

    private static String dashboardTarget(HttpServletRequest request, String doctorId, String date) {
        String target = request.getContextPath() + "/DoctorDashboardServlet";
        if (!doctorId.isEmpty() && !date.isEmpty()) {
            target += "?doctor_id=" + doctorId
                    + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
        }
        return target;
    }

    private static boolean routeMissing(String body) {
        return body != null
                && body.toLowerCase(Locale.ROOT).contains("requested url was not found");
    }

    private static String trim(String value) {
        return value != null ? value.trim() : "";
    }
}
