package com.medibook.util;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonSyntaxException;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Locale;

/**
 * Shared HTTP client, JSON parsing, session guard, and error-forwarding helpers for servlets.
 */
public final class ServiceClient {

    public static final String SERVICE_DOWN_MESSAGE =
            "This service is temporarily unavailable, please try again";

    private static final Duration TIMEOUT = Duration.ofSeconds(5);

    private static final HttpClient HTTP_CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();

    private static final Gson GSON = new Gson();

    private ServiceClient() {
    }

    public static Gson gson() {
        return GSON;
    }

    public static HttpResponse<String> get(String url) throws IOException, InterruptedException {
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(url))
                .timeout(TIMEOUT)
                .header("Accept", "application/json")
                .GET()
                .build();
        return HTTP_CLIENT.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
    }

    public static HttpResponse<String> postJson(String url, JsonObject payload)
            throws IOException, InterruptedException {
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(url))
                .timeout(TIMEOUT)
                .header("Content-Type", "application/json; charset=UTF-8")
                .header("Accept", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(GSON.toJson(payload), StandardCharsets.UTF_8))
                .build();
        return HTTP_CLIENT.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
    }

    public static HttpResponse<String> putJson(String url, JsonObject payload)
            throws IOException, InterruptedException {
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(url))
                .timeout(TIMEOUT)
                .header("Content-Type", "application/json; charset=UTF-8")
                .header("Accept", "application/json")
                .PUT(HttpRequest.BodyPublishers.ofString(GSON.toJson(payload), StandardCharsets.UTF_8))
                .build();
        return HTTP_CLIENT.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
    }

    /** Stores a one-time success message shown by the next JSP. */
    public static void flashSuccess(HttpServletRequest request, String message) {
        request.getSession(true).setAttribute("flashSuccess", message);
    }

    /**
     * Checks that a patient is logged in; redirects to login.jsp and returns null otherwise.
     */
    public static Integer requireAuthenticatedPatientId(HttpServletRequest request,
                                                        HttpServletResponse response) throws IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return null;
        }
        Object attr = session.getAttribute("patient_id");
        if (attr instanceof Integer) {
            return (Integer) attr;
        }
        if (attr instanceof Number) {
            return ((Number) attr).intValue();
        }
        try {
            return Integer.parseInt(attr.toString());
        } catch (NumberFormatException e) {
            session.invalidate();
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return null;
        }
    }

    /**
     * Extracts error.message from the standard {"error": {"code": ..., "message": ...}} JSON payload.
     */
    public static String extractErrorMessage(String body, int statusCode) {
        if (body != null && !body.isBlank()) {
            try {
                JsonElement root = JsonParser.parseString(body);
                if (root.isJsonObject()) {
                    JsonObject obj = root.getAsJsonObject();
                    if (obj.has("error") && obj.get("error").isJsonObject()) {
                        JsonObject err = obj.getAsJsonObject("error");
                        if (err.has("message") && !err.get("message").isJsonNull()) {
                            String msg = err.get("message").getAsString();
                            if (!msg.isBlank()) {
                                return msg;
                            }
                        }
                    }
                    if (obj.has("message") && !obj.get("message").isJsonNull()) {
                        String msg = obj.get("message").getAsString();
                        if (!msg.isBlank()) {
                            return msg;
                        }
                    }
                }
            } catch (JsonSyntaxException ignored) {
                // Fall back to default status message below when body is not JSON.
            }
        }
        return "Request failed with HTTP status " + statusCode + ".";
    }

    public static String extractErrorCode(String body) {
        if (body != null && !body.isBlank()) {
            try {
                JsonElement root = JsonParser.parseString(body);
                if (root.isJsonObject()) {
                    JsonObject obj = root.getAsJsonObject();
                    if (obj.has("error") && obj.get("error").isJsonObject()) {
                        JsonObject err = obj.getAsJsonObject("error");
                        if (err.has("code") && !err.get("code").isJsonNull()) {
                            return err.get("code").getAsString();
                        }
                    }
                }
            } catch (JsonSyntaxException ignored) {
                // Ignore malformed JSON.
            }
        }
        return null;
    }

    public static void forwardError(HttpServletRequest request,
                                    HttpServletResponse response,
                                    int httpStatus,
                                    String errorCode,
                                    String message) throws ServletException, IOException {
        response.setStatus(httpStatus);
        request.setAttribute("statusCode", httpStatus);
        request.setAttribute("errorCode", errorCode);
        request.setAttribute("message", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }

    public static void forwardApiError(HttpServletRequest request,
                                       HttpServletResponse response,
                                       HttpResponse<String> apiResponse) throws ServletException, IOException {
        int status = apiResponse.statusCode();
        String code = extractErrorCode(apiResponse.body());
        String msg = extractErrorMessage(apiResponse.body(), status);
        forwardError(request, response, status, code, msg);
    }

    public static void forwardServiceUnavailable(HttpServletRequest request,
                                                 HttpServletResponse response)
            throws ServletException, IOException {
        forwardError(request, response, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                "SERVICE_UNAVAILABLE", SERVICE_DOWN_MESSAGE);
    }

    public static String escapeHtml(String value) {
        if (value == null) {
            return "";
        }
        StringBuilder sb = new StringBuilder(value.length());
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            switch (c) {
                case '&' -> sb.append("&amp;");
                case '<' -> sb.append("&lt;");
                case '>' -> sb.append("&gt;");
                case '"' -> sb.append("&quot;");
                case '\'' -> sb.append("&#39;");
                default -> sb.append(c);
            }
        }
        return sb.toString();
    }

    public static String formatMoney(double amount) {
        return String.format(Locale.US, "%.2f EGP", amount);
    }
}
