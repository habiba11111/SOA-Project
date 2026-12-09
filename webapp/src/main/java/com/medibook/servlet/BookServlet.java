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

import java.io.IOException;
import java.net.http.HttpResponse;
import java.util.Locale;

@WebServlet("/BookServlet")
public class BookServlet extends HttpServlet{

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response) throws ServletException, IOException{
        request.setCharacterEncoding("UTF-8");

        // Make sure the user is logged in, id comes from the SESSION not the form
        Integer patientId = ServiceClient.requireAuthenticatedPatientId(request, response);

        // Return to login.jsp if the user is not logged in
        if (patientId == null) {
            return;
        }

        String doctorIdParam = trim(request.getParameter("doctor_id"));
        String slotIdParam = trim(request.getParameter("slot_id"));
        String reason = trim(request.getParameter("reason"));

        // check the parameters
        // doctor_id and slot_id found and positive integers, reason is not empty
        if (!doctorIdParam.matches("\\d+") || Integer.parseInt(doctorIdParam) <= 0
            || !slotIdParam.matches("\\d+") || Integer.parseInt(slotIdParam) <= 0
            || reason.isEmpty()) {

            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "VALIDATION_ERROR", "Invalid or missing booking details."
            );
            return;
        }

        JsonObject payload = new JsonObject();
        // Add the Key-Value of each parameter
        payload.addProperty("patient_id", patientId);
        payload.addProperty("doctor_id", Integer.parseInt(doctorIdParam));
        payload.addProperty("slot_id", Integer.parseInt(slotIdParam));
        payload.addProperty("reason", reason);

        // Base url of the appointment service + the endpoint
        String url = ConfigUtil.getAppointmentServiceUrl() + "/api/appointments/book";

        try {
             HttpResponse<String> apiResponse = ServiceClient.postJson(url, payload);

             // 201 = booked.
             if(apiResponse.statusCode() != HttpServletResponse.SC_CREATED){
                ServiceClient.forwardApiError(request, response, apiResponse);
                return;
             }

             JsonObject body = JsonParser.parseString(apiResponse.body()).getAsJsonObject();

             JsonObject doctor = body.getAsJsonObject("doctor");
             JsonObject slot = body.getAsJsonObject("slot");
             JsonObject invoice = body.getAsJsonObject("invoice");

             // The attributes confirmation.jsp expects
            request.setAttribute("booked", Boolean.TRUE);
            request.setAttribute("appointmentId", String.valueOf(body.get("appointment_id").getAsInt()));
            request.setAttribute("status", str(body, "status"));
            request.setAttribute("doctorName", str(doctor, "name"));
            request.setAttribute("room", str(doctor, "room"));
            request.setAttribute("slotDate", str(slot, "slot_date"));
            request.setAttribute("startTime", str(slot, "start_time"));

            // Money: two decimals without currency - confirmation.jsp appends " EGP"
            request.setAttribute("total", money(invoice.get("total").getAsDouble()));
            request.setAttribute("insuranceCovered", money(invoice.get("insurance_covered").getAsDouble()));
            request.setAttribute("bookingFee", money(invoice.get("booking_fee").getAsDouble()));
            request.setAttribute("notification", str(body, "notification"));

            request.getRequestDispatcher("/confirmation.jsp").forward(request, response);
        }
        catch (JsonSyntaxException e) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "INVALID_RESPONSE", "Invalid JSON returned by Appointment Service."
            );
        }
        catch (IOException e) {
            ServiceClient.forwardServiceUnavailable(request, response);
        }
        catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        }
    }


    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) throws ServletException, IOException {
        // The form only ever POSTs.
        ServiceClient.forwardError(
                request, response, HttpServletResponse.SC_METHOD_NOT_ALLOWED,
                "METHOD_NOT_ALLOWED", "Use the booking form to book an appointment."
        );
    }

    private static String trim(String value) {
        return value != null ? value.trim() : "";
    }

    private static String str(JsonObject obj, String key) {
        return (obj != null && obj.has(key) && !obj.get(key).isJsonNull())
                ? obj.get(key).getAsString() : "";
    }

    // Contract: "135.00" only - confirmation.jsp adds the " EGP" suffix
    private static String money(double amount) {
        return String.format(Locale.US, "%.2f", amount);
    }
}