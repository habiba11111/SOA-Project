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

@WebServlet("/DoctorServlet")
public class DoctorServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        if (ServiceClient.requireAuthenticatedPatientId(request, response) == null) {
            return;
        }

        String specialty = request.getParameter("specialty");
        String trimmedSpecialty = specialty != null ? specialty.trim() : "";

        String endpoint = ConfigUtil.getDoctorServiceUrl() + "/api/doctors";
        if (!trimmedSpecialty.isEmpty()) {
            endpoint += "?specialty=" + URLEncoder.encode(trimmedSpecialty, StandardCharsets.UTF_8);
        }

        try {
            HttpResponse<String> apiResponse = ServiceClient.get(endpoint);

            if (apiResponse.statusCode() == HttpServletResponse.SC_OK) {
                JsonArray array = JsonParser.parseString(apiResponse.body()).getAsJsonArray();
                List<Map<String, Object>> doctors = new ArrayList<>(array.size());

                for (JsonElement element : array) {
                    JsonObject obj = element.getAsJsonObject();
                    Map<String, Object> doc = new LinkedHashMap<>();
                    doc.put("doctor_id", obj.has("doctor_id") ? obj.get("doctor_id").getAsInt() : 0);
                    doc.put("name", getStringOrEmpty(obj, "name"));
                    doc.put("specialty", getStringOrEmpty(obj, "specialty"));
                    doc.put("room", getStringOrEmpty(obj, "room"));

                    double fee = (obj.has("consultation_fee") && !obj.get("consultation_fee").isJsonNull())
                            ? obj.get("consultation_fee").getAsDouble()
                            : 0.0;
                    doc.put("consultation_fee", fee);
                    doc.put("consultation_fee_formatted", ServiceClient.formatMoney(fee));
                    doctors.add(doc);
                }

                request.setAttribute("doctors", doctors);
                request.setAttribute("doctorsLoaded", Boolean.TRUE);
                request.setAttribute("selectedSpecialty", trimmedSpecialty);
                request.getRequestDispatcher("/index.jsp").forward(request, response);
            } else {
                ServiceClient.forwardApiError(request, response, apiResponse);
            }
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
