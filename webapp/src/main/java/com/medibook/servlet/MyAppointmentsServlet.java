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
import java.net.http.HttpResponse;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Phase 3: shows the logged-in patient's appointments.
 * Calls Patient GET /api/patients/{id}/appointments, which in turn calls
 * Appointment on the server side. The JSP only sees JSON-ready maps.
 */
@WebServlet("/MyAppointmentsServlet")
public class MyAppointmentsServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = ServiceClient.requireAuthenticatedPatientId(request, response);
        if (patientId == null) {
            return;
        }

        String url = ConfigUtil.getPatientServiceUrl()
                + "/api/patients/" + patientId + "/appointments";

        try {
            HttpResponse<String> apiResponse = ServiceClient.get(url);

            if (apiResponse.statusCode() != HttpServletResponse.SC_OK) {
                ServiceClient.forwardApiError(request, response, apiResponse);
                return;
            }

            JsonObject body = JsonParser.parseString(apiResponse.body()).getAsJsonObject();
            JsonObject patient = (body.has("patient") && body.get("patient").isJsonObject())
                    ? body.getAsJsonObject("patient") : new JsonObject();
            JsonArray array = (body.has("appointments") && body.get("appointments").isJsonArray())
                    ? body.getAsJsonArray("appointments") : new JsonArray();

            Map<String, Object> patientView = new LinkedHashMap<>();
            patientView.put("patient_id", patientId);
            patientView.put("name", str(patient, "name"));
            patientView.put("insurance_plan_code", plan(patient));
            patientView.put("completed_visits", asInt(patient, "completed_visits"));

            List<Map<String, Object>> appointments = new ArrayList<>(array.size());
            for (JsonElement element : array) {
                JsonObject item = element.getAsJsonObject();
                Map<String, Object> appointment = new LinkedHashMap<>();
                appointment.put("appointment_id", asInt(item, "appointment_id"));
                appointment.put("doctor_id", asInt(item, "doctor_id"));
                appointment.put("slot_id", asInt(item, "slot_id"));
                appointment.put("status", str(item, "status"));
                appointment.put("reason", str(item, "reason"));
                appointment.put("created_at", str(item, "created_at"));
                appointments.add(appointment);
            }

            request.setAttribute("patient", patientView);
            request.setAttribute("appointments", appointments);
            request.setAttribute("appointmentsLoaded", Boolean.TRUE);
            request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);

        } catch (RuntimeException e) {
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

    private static String str(JsonObject obj, String key) {
        return (obj != null && obj.has(key) && !obj.get(key).isJsonNull())
                ? obj.get(key).getAsString() : "";
    }

    private static int asInt(JsonObject obj, String key) {
        return (obj != null && obj.has(key) && !obj.get(key).isJsonNull())
                ? obj.get(key).getAsInt() : 0;
    }

    private static String plan(JsonObject obj) {
        String value = str(obj, "insurance_plan_code");
        return value.isEmpty() ? "None" : value;
    }
}
