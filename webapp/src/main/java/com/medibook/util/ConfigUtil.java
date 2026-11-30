package com.medibook.util;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/**
 * Loads team parameters and microservice base URLs from config.properties.
 */
public final class ConfigUtil {

    private static final Properties PROPERTIES = new Properties();

    static {
        try (InputStream in = ConfigUtil.class.getClassLoader().getResourceAsStream("config.properties")) {
            if (in == null) {
                throw new IllegalStateException("config.properties not found on classpath");
            }
            PROPERTIES.load(in);
        } catch (IOException e) {
            throw new IllegalStateException("Failed to load config.properties", e);
        }
    }

    private ConfigUtil() {
    }

    public static String getTeamNumber() {
        return getRequired("TEAM_NUMBER");
    }

    public static String getClinicName() {
        String configured = PROPERTIES.getProperty("CLINIC_NAME");
        if (configured != null && !configured.isBlank()) {
            return configured.trim();
        }
        return "MediBook-" + getTeamNumber();
    }

    public static String getPatientServiceUrl() {
        return stripTrailingSlash(getRequired("PATIENT_SERVICE_URL"));
    }

    public static String getDoctorServiceUrl() {
        return stripTrailingSlash(getRequired("DOCTOR_SERVICE_URL"));
    }

    public static String getBillingServiceUrl() {
        return stripTrailingSlash(getRequired("BILLING_SERVICE_URL"));
    }

    public static String getAppointmentServiceUrl() {
        return stripTrailingSlash(getRequired("APPOINTMENT_SERVICE_URL"));
    }

    public static String getNotificationServiceUrl() {
        return stripTrailingSlash(getRequired("NOTIFICATION_SERVICE_URL"));
    }

    private static String getRequired(String key) {
        String value = PROPERTIES.getProperty(key);
        if (value == null || value.isBlank()) {
            throw new IllegalStateException("Missing property in config.properties: " + key);
        }
        return value.trim();
    }

    private static String stripTrailingSlash(String url) {
        return url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
    }
}
