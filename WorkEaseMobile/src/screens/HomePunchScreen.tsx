import React, { useState } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  Alert,
} from "react-native";
import * as Location from "expo-location";
import * as LocalAuthentication from "expo-local-authentication";
import { apiRequest } from "../api/client";

interface PunchResponse {
  status?: string;
  message?: string;
  distance_meters?: number;
  punch_type?: "in" | "out";
}

interface HomePunchScreenProps {
  onOpenLeaves: () => void;
  onOpenPayslips: () => void;
  onLogout: () => void;
}

export function HomePunchScreen({
  onOpenLeaves,
  onOpenPayslips,
  onLogout,
}: HomePunchScreenProps) {
  const [submitting, setSubmitting] = useState(false);
  const [lastAction, setLastAction] = useState<string>("Not punched yet today");
  const [coordsText, setCoordsText] = useState<string>("GPS not fetched yet");

  const verifyBiometricIfAvailable = async (punchType: "in" | "out"): Promise<boolean> => {
    const hasHardware = await LocalAuthentication.hasHardwareAsync();
    const isEnrolled = await LocalAuthentication.isEnrolledAsync();

    // Jo device ma biometric set nathi to pilot ma block na karta proceed karva deva
    if (!hasHardware || !isEnrolled) {
      return true;
    }

    const result = await LocalAuthentication.authenticateAsync({
      promptMessage:
        punchType === "in"
          ? "Verify fingerprint or Face ID to Punch In"
          : "Verify fingerprint or Face ID to Punch Out",
      cancelLabel: "Cancel",
      fallbackLabel: "Use Passcode",
    });

    if (!result.success) {
      Alert.alert(
        "Verification Cancelled",
        "Biometric verification is required to complete your attendance punch."
      );
      return false;
    }

    return true;
  };

  const handlePunch = async (punchType: "in" | "out") => {
    if (submitting) return;
    setSubmitting(true);

    try {
      // 1. Fingerprint / Face ID verification
      const bioOk = await verifyBiometricIfAvailable(punchType);
      if (!bioOk) return;

      // 2. Mobile GPS permission maango
      const permission = await Location.requestForegroundPermissionsAsync();
      if (permission.status !== "granted") {
        Alert.alert(
          "Location Permission Required",
          "Please allow location access so WorkEase can verify your office geofence."
        );
        return;
      }

      // 3. Current GPS coordinates lao
      const position = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.High,
      });

      const { latitude, longitude, accuracy } = position.coords;
      setCoordsText(
        `Lat: ${latitude.toFixed(5)}, Lng: ${longitude.toFixed(5)} (±${Math.round(
          accuracy ?? 0
        )}m)`
      );

      // 4. Backend punch endpoint par moklo
      const res = await apiRequest<PunchResponse>("/attendance/punch/", {
        method: "POST",
        body: JSON.stringify({
          punch_type: punchType,
          latitude,
          longitude,
          accuracy,
          biometric_verified: true,
        }),
      });

      const timeNow = new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      });

      const label = punchType === "in" ? "Punched In" : "Punched Out";
      setLastAction(`${label} at ${timeNow}`);
      Alert.alert("Success", res.message || `${label} recorded successfully.`);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Could not record attendance punch.";
      Alert.alert("Punch Failed", message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.card}>
        <Text style={styles.title}>WorkEase Attendance</Text>
        <Text style={styles.subtitle}>GPS + Biometric Employee Punch</Text>

        <View style={styles.statusBox}>
          <Text style={styles.statusLabel}>Today's Status</Text>
          <Text style={styles.statusValue}>{lastAction}</Text>
          <Text style={styles.coordsText}>{coordsText}</Text>
        </View>

        <TouchableOpacity
          style={[styles.punchInBtn, submitting && styles.disabled]}
          onPress={() => handlePunch("in")}
          disabled={submitting}
          activeOpacity={0.85}
        >
          {submitting ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.btnText}>Punch In</Text>
          )}
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.punchOutBtn, submitting && styles.disabled]}
          onPress={() => handlePunch("out")}
          disabled={submitting}
          activeOpacity={0.85}
        >
          {submitting ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.btnText}>Punch Out</Text>
          )}
        </TouchableOpacity>

        <View style={styles.navRow}>
          <TouchableOpacity
            style={styles.navBtn}
            onPress={onOpenLeaves}
            disabled={submitting}
            activeOpacity={0.85}
          >
            <Text style={styles.navText}>Leave Requests</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={styles.navBtn}
            onPress={onOpenPayslips}
            disabled={submitting}
            activeOpacity={0.85}
          >
            <Text style={styles.navText}>Payslips</Text>
          </TouchableOpacity>
        </View>

        <TouchableOpacity
          style={styles.logoutBtn}
          onPress={onLogout}
          disabled={submitting}
          activeOpacity={0.85}
        >
          <Text style={styles.logoutText}>Sign Out</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: "center",
    padding: 24,
    backgroundColor: "#f1f5f9",
  },
  card: {
    backgroundColor: "#ffffff",
    borderRadius: 16,
    padding: 24,
    borderWidth: 1,
    borderColor: "#e2e8f0",
  },
  title: {
    fontSize: 26,
    fontWeight: "700",
    color: "#0f172a",
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: "#475569",
    marginBottom: 20,
  },
  statusBox: {
    backgroundColor: "#f8fafc",
    borderWidth: 1,
    borderColor: "#e2e8f0",
    borderRadius: 12,
    padding: 14,
    marginBottom: 20,
  },
  statusLabel: {
    fontSize: 12,
    fontWeight: "600",
    color: "#64748b",
    textTransform: "uppercase",
    marginBottom: 4,
  },
  statusValue: {
    fontSize: 16,
    fontWeight: "700",
    color: "#0f172a",
    marginBottom: 4,
  },
  coordsText: {
    fontSize: 12,
    color: "#475569",
  },
  punchInBtn: {
    backgroundColor: "#16a34a",
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: "center",
    marginBottom: 12,
  },
  punchOutBtn: {
    backgroundColor: "#2563eb",
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: "center",
    marginBottom: 14,
  },
  navRow: {
    flexDirection: "row",
    gap: 10,
    marginBottom: 14,
  },
  navBtn: {
    flex: 1,
    backgroundColor: "#eff6ff",
    borderWidth: 1,
    borderColor: "#bfdbfe",
    paddingVertical: 12,
    borderRadius: 10,
    alignItems: "center",
  },
  navText: {
    color: "#1d4ed8",
    fontSize: 14,
    fontWeight: "700",
  },
  btnText: {
    color: "#ffffff",
    fontSize: 16,
    fontWeight: "700",
  },
  logoutBtn: {
    alignItems: "center",
    paddingVertical: 10,
  },
  logoutText: {
    color: "#ef4444",
    fontSize: 14,
    fontWeight: "600",
  },
  disabled: {
    opacity: 0.6,
  },
});
