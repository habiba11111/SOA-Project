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
 * Optional F2 (bonus): move a CONFIRMED appointment to another free slot of
 * the same doctor. The Appointment Service reserves the new slot first,
 * releases the old one, and sends a RESCHEDULED notification.
 */
@WebServlet("/RescheduleServlet")
public class RescheduleServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
            return;
        }

        String idParam = trim(request.getParameter("appointment_id"));
        String slotParam = trim(request.getParameter("new_slot_id"));

        if (!idParam.matches("\\d+") || Integer.parseInt(idParam) <= 0
                || !slotParam.matches("\\d+") || Integer.parseInt(slotParam) <= 0) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "VALIDATION_ERROR", "Invalid appointment id or new slot id."
            );
            return;
        }

        JsonObject payload = new JsonObject();
        payload.addProperty("new_slot_id", Integer.parseInt(slotParam));

        String url = ConfigUtil.getAppointmentServiceUrl()
                + "/api/appointments/" + idParam + "/reschedule";

        try {
            HttpResponse<String> apiResponse = ServiceClient.putJson(url, payload);

            if (apiResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, apiResponse);
                return;
            }

            ServiceClient.flashSuccess(request,
                    "Appointment #" + idParam + " moved to slot #" + slotParam + ".");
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
                "METHOD_NOT_ALLOWED", "Use the Reschedule form on My Appointments."
        );
    }

    private static String trim(String value) {
        return value != null ? value.trim() : "";
    }
}
