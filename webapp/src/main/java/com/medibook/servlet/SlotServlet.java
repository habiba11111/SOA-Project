package com.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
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
import java.net.URLEncoder;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/SlotServlet")
public class SlotServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
            return;
        }

        String doctorIdParam = request.getParameter("doctor_id");
        String trimmedDoctorId = doctorIdParam != null ? doctorIdParam.trim() : "";

        if (!trimmedDoctorId.matches("\\d+") || Integer.parseInt(trimmedDoctorId) <= 0) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "VALIDATION_ERROR", "Invalid or missing doctor ID."
            );
            return;
        }

        String dateParam = request.getParameter("date");
        String trimmedDate = dateParam != null ? dateParam.trim() : "";

        String baseUrl = ConfigUtil.getDoctorServiceUrl();
        String doctorUrl = baseUrl + "/api/doctors/" + trimmedDoctorId;
        String slotsUrl = baseUrl + "/api/doctors/" + trimmedDoctorId + "/slots";
        if (!trimmedDate.isEmpty()) {
            slotsUrl += "?date=" + URLEncoder.encode(trimmedDate, StandardCharsets.UTF_8);
        }

        try {
            HttpResponse<String> doctorResponse = ServiceClient.get(doctorUrl);
            if (doctorResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, doctorResponse);
                return;
            }

            HttpResponse<String> slotsResponse = ServiceClient.get(slotsUrl);
            if (slotsResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, slotsResponse);
                return;
            }

            JsonObject docObj = JsonParser.parseString(doctorResponse.body()).getAsJsonObject();
            Map<String, Object> doctor = new LinkedHashMap<>();
            doctor.put("doctor_id", docObj.has("doctor_id") ? docObj.get("doctor_id").getAsInt() : 0);
            doctor.put("name", getStringOrEmpty(docObj, "name"));
            doctor.put("specialty", getStringOrEmpty(docObj, "specialty"));
            doctor.put("room", getStringOrEmpty(docObj, "room"));
            double fee = (docObj.has("consultation_fee") && !docObj.get("consultation_fee").isJsonNull())
                    ? docObj.get("consultation_fee").getAsDouble()
                    : 0.0;
            doctor.put("consultation_fee_formatted", ServiceClient.formatMoney(fee));

            JsonArray slotsArray = JsonParser.parseString(slotsResponse.body()).getAsJsonArray();
            Map<String, List<Map<String, Object>>> slotsByDate = new LinkedHashMap<>();

            for (JsonElement element : slotsArray) {
                JsonObject slotObj = element.getAsJsonObject();
                String slotDate = getStringOrEmpty(slotObj, "slot_date");

                Map<String, Object> slot = new LinkedHashMap<>();
                slot.put("slot_id", slotObj.has("slot_id") ? slotObj.get("slot_id").getAsInt() : 0);
                slot.put("doctor_id", slotObj.has("doctor_id") ? slotObj.get("doctor_id").getAsInt() : 0);
                slot.put("slot_date", slotDate);
                slot.put("start_time", getStringOrEmpty(slotObj, "start_time"));
                slot.put("status", slotObj.has("status") && !slotObj.get("status").isJsonNull()
                        ? slotObj.get("status").getAsString()
                        : "AVAILABLE");

                slotsByDate.computeIfAbsent(slotDate, k -> new ArrayList<>()).add(slot);
            }

            request.setAttribute("doctor", doctor);
            request.setAttribute("slotsByDate", slotsByDate);
            request.setAttribute("slotsLoaded", Boolean.TRUE);
            request.setAttribute("doctorId", trimmedDoctorId);
            request.setAttribute("selectedDate", trimmedDate);

            request.getRequestDispatcher("/slots.jsp").forward(request, response);
        } catch (JsonSyntaxException e) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "INVALID_RESPONSE", "Invalid JSON returned by Doctor Service."
            );
        } catch (IOException e) {
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        }
    }

    private static String getStringOrEmpty(JsonObject obj, String key) {
        return (obj.has(key) && !obj.get(key).isJsonNull()) ? obj.get(key).getAsString() : "";
    }
}
