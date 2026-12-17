package com.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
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

/**
 * Phase 3 / F1: doctor dashboard.
 * Loads doctors for the dropdown, then (when doctor_id and date are supplied)
 * calls Appointment GET /api/appointments?doctor_id=...&date=... The
 * Appointment Service adds slot time and patient names by calling its peers.
 */
@WebServlet("/DoctorDashboardServlet")
public class DoctorDashboardServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
            return;
        }

        String doctorId = trim(request.getParameter("doctor_id"));
        String date = trim(request.getParameter("date"));

        try {
            HttpResponse<String> doctorsResponse = ServiceClient.get(
                    ConfigUtil.getDoctorServiceUrl() + "/api/doctors"
            );
            if (doctorsResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, doctorsResponse);
                return;
            }

            JsonArray doctorsArray = JsonParser.parseString(doctorsResponse.body()).getAsJsonArray();
            List<Map<String, Object>> doctors = new ArrayList<>(doctorsArray.size());
            for (JsonElement element : doctorsArray) {
                JsonObject obj = element.getAsJsonObject();
                Map<String, Object> doctor = new LinkedHashMap<>();
                doctor.put("doctor_id", asInt(obj, "doctor_id"));
                doctor.put("name", str(obj, "name"));
                doctor.put("specialty", str(obj, "specialty"));
                doctors.add(doctor);
            }
            request.setAttribute("doctors", doctors);

            boolean hasFilter = !doctorId.isEmpty() && !date.isEmpty();
            if (hasFilter && (!doctorId.matches("\\d+") || Integer.parseInt(doctorId) <= 0
                    || !date.matches("\\d{4}-\\d{2}-\\d{2}"))) {
                ServiceClient.forwardError(
                        request, response, HttpServletResponse.SC_BAD_REQUEST,
                        "VALIDATION_ERROR", "Choose a doctor and a valid date (YYYY-MM-DD)."
                );
                return;
            }

            if (hasFilter) {
                String url = ConfigUtil.getAppointmentServiceUrl()
                        + "/api/appointments?doctor_id=" + doctorId
                        + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);

                HttpResponse<String> apiResponse = ServiceClient.get(url);
                if (apiResponse.statusCode() != HttpServletResponse.SC_OK) {
                    ServiceClient.forwardApiError(request, response, apiResponse);
                    return;
                }

                JsonObject body = JsonParser.parseString(apiResponse.body()).getAsJsonObject();
                JsonObject doctor = (body.has("doctor") && body.get("doctor").isJsonObject())
                        ? body.getAsJsonObject("doctor") : new JsonObject();
                JsonArray items = (body.has("appointments") && body.get("appointments").isJsonArray())
                        ? body.getAsJsonArray("appointments") : new JsonArray();

                List<Map<String, Object>> appointments = new ArrayList<>(items.size());
                for (JsonElement element : items) {
                    JsonObject item = element.getAsJsonObject();
                    Map<String, Object> appointment = new LinkedHashMap<>();
                    appointment.put("appointment_id", asInt(item, "appointment_id"));
                    appointment.put("doctor_id", asInt(item, "doctor_id"));
                    appointment.put("patient_id", asInt(item, "patient_id"));
                    appointment.put("patient_name", str(item, "patient_name"));
                    appointment.put("slot_date", str(item, "slot_date"));
                    appointment.put("start_time", str(item, "start_time"));
                    appointment.put("status", str(item, "status"));
                    appointment.put("reason", str(item, "reason"));
                    appointments.add(appointment);
                }

                Map<String, Object> dashboard = new LinkedHashMap<>();
                dashboard.put("doctorName", str(doctor, "name"));
                dashboard.put("date", str(body, "date"));
                dashboard.put("appointments", appointments);
                request.setAttribute("dashboard", dashboard);
            }

            request.setAttribute("selectedDoctorId", doctorId);
            request.setAttribute("selectedDate", date);
            request.setAttribute("dashboardLoaded", Boolean.TRUE);
            request.getRequestDispatcher("/doctor.jsp").forward(request, response);

        } catch (RuntimeException e) {
            ServiceClient.forwardError(
                    request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "INVALID_RESPONSE", "Invalid JSON returned by a service."
            );
        } catch (IOException e) {
            ServiceClient.forwardServiceUnavailable(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            ServiceClient.forwardServiceUnavailable(request, response);
        }
    }

    private static String str(JsonObject obj, String key) {
        return (obj != null && obj.has(key) && !obj.get(key).isJsonNull())
                ? obj.get(key).getAsString() : "";
    }

    private static int asInt(JsonObject obj, String key) {
        return (obj != null && obj.has(key) && !obj.get(key).isJsonNull())
                ? obj.get(key).getAsInt() : 0;
    }

    private static String trim(String value) {
        return value != null ? value.trim() : "";
    }
}
