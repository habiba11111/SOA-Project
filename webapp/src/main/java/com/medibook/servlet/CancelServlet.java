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

/**
 * Phase 3: cancels a CONFIRMED appointment.
 * Appointment Service releases the slot, cancels the invoice and notifies.
 */
@WebServlet("/CancelServlet")
public class CancelServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
            return;
        }

        String idParam = trim(request.getParameter("appointment_id"));
        if (!idParam.matches("\\d+") || Integer.parseInt(idParam) <= 0) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "VALIDATION_ERROR", "Invalid appointment id."
            );
            return;
        }

        String url = ConfigUtil.getAppointmentServiceUrl()
                + "/api/appointments/" + idParam + "/cancel";

        try {
            HttpResponse<String> apiResponse = ServiceClient.putJson(url, new JsonObject());

            if (apiResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, apiResponse);
                return;
            }

            ServiceClient.flashSuccess(request,
                    "Appointment #" + idParam + " was cancelled. The slot is available again.");
            response.sendRedirect(request.getContextPath() + "/MyAppointmentsServlet");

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
                "METHOD_NOT_ALLOWED", "Use the Cancel button on My Appointments."
        );
    }

    private static String trim(String value) {
        return value != null ? value.trim() : "";
    }
}
