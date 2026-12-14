package com.medibook.servlet;

import java.io.IOException;
import java.net.http.HttpResponse;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.util.ConfigUtil;
import com.medibook.util.ServiceClient;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/QuoteServlet")
public class QuoteServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        // 1) Must be logged in; patient_id comes from the session
        Integer patientId = ServiceClient.requireAuthenticatedPatientId(request, response);
        if (patientId == null) {
            return;
        }

        // 2) Validate the URL parameters
        String doctorId = request.getParameter("doctor_id");
        String slotId = request.getParameter("slot_id");
        if (!isPositiveInt(doctorId) || !isPositiveInt(slotId)) {
            ServiceClient.forwardError(request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "VALIDATION_ERROR", "Invalid or missing doctor or slot ID.");
            return;
        }

        try {
            // 3) Doctor details (Doctor service)
            HttpResponse<String> doctorResponse = ServiceClient.get(
                    ConfigUtil.getDoctorServiceUrl() + "/api/doctors/" + doctorId);
            if (doctorResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, doctorResponse);
                return;
            }

            // 4) Slot details (Doctor service)
            HttpResponse<String> slotResponse = ServiceClient.get(
                    ConfigUtil.getDoctorServiceUrl() + "/api/slots/" + slotId);
            if (slotResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, slotResponse);
                return;
            }

            JsonObject doctorJson = JsonParser.parseString(doctorResponse.body()).getAsJsonObject();
            JsonObject slotJson = JsonParser.parseString(slotResponse.body()).getAsJsonObject();

            if (slotJson.get("doctor_id").getAsInt() != Integer.parseInt(doctorId)) {
                ServiceClient.forwardError(request, response, HttpServletResponse.SC_BAD_REQUEST,
                        "VALIDATION_ERROR", "This slot does not belong to this doctor.");
                return;
            }
            if (!"AVAILABLE".equals(slotJson.get("status").getAsString())) {
                ServiceClient.forwardError(request, response, HttpServletResponse.SC_CONFLICT,
                        "SLOT_NOT_AVAILABLE", "This slot is already booked.");
                return;
            }

            // 5) Price breakdown (Billing service). A quote saves nothing.
            JsonObject payload = new JsonObject();
            payload.addProperty("patient_id", patientId);
            payload.addProperty("doctor_id", Integer.parseInt(doctorId));

            HttpResponse<String> quoteResponse = ServiceClient.postJson(
                    ConfigUtil.getBillingServiceUrl() + "/api/billing/quote", payload);
            if (quoteResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, quoteResponse);
                return;
            }
            JsonObject quoteJson = JsonParser.parseString(quoteResponse.body()).getAsJsonObject();

            // 6) Prepare the attributes book.jsp expects
            Map<String, Object> doctor = new HashMap<>();
            doctor.put("name", text(doctorJson, "name"));
            doctor.put("specialty", text(doctorJson, "specialty"));
            doctor.put("room", text(doctorJson, "room"));

            Map<String, Object> slot = new HashMap<>();
            slot.put("slot_date", text(slotJson, "slot_date"));
            slot.put("start_time", text(slotJson, "start_time"));

            Map<String, Object> quote = new HashMap<>();
            String[] moneyFields = {"consultation_fee", "loyalty_discount",
                    "insurance_covered", "booking_fee", "total"};
            for (String field : moneyFields) {
                quote.put(field, String.format(Locale.US, "%.2f", quoteJson.get(field).getAsDouble()));
            }
            quote.put("insurance_plan",
                    quoteJson.get("insurance_plan").isJsonNull() ? null : text(quoteJson, "insurance_plan"));

            request.setAttribute("doctor", doctor);
            request.setAttribute("slot", slot);
            request.setAttribute("quote", quote);
            request.setAttribute("doctorId", doctorId);
            request.setAttribute("slotId", slotId);
            request.setAttribute("quoteLoaded", Boolean.TRUE);

            request.getRequestDispatcher("/book.jsp").forward(request, response);

        } catch (IOException e) {
            // connection refused or timeout
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (RuntimeException e) {
            // bad or incomplete JSON from a service
            ServiceClient.forwardError(request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "INVALID_RESPONSE", "Unexpected response from a service.");
        }
    }

    private static boolean isPositiveInt(String value) {
        return value != null && value.matches("[1-9]\\d{0,8}");
    }

    private static String text(JsonObject obj, String key) {
        return obj.has(key) && !obj.get(key).isJsonNull() ? obj.get(key).getAsString() : "";
    }
}