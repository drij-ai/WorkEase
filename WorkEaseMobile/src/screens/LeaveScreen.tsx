import React, { useEffect, useState, useCallback } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  Alert,
  ScrollView,
  RefreshControl,
} from "react-native";
import { apiRequest } from "../api/client";

interface LeaveItem {
  id: number | string;
  leave_type?: string;
  start_date?: string;
  end_date?: string;
  status?: string;
  reason?: string;
}

interface LeaveScreenProps {
  onBackToPunch: () => void;
}

export function LeaveScreen({ onBackToPunch }: LeaveScreenProps) {
  const [leaves, setLeaves] = useState<LeaveItem[]>([]);
  const [loadingList, setLoadingList] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const [leaveType, setLeaveType] = useState("Casual");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const fetchLeaves = useCallback(async () => {
    try {
      // Tamara api_urls.py mujaab leave list endpoint check karjo (e.g., "/leaves/" or "/attendance/leaves/")
      const data = await apiRequest<LeaveItem[] | { results?: LeaveItem[] }>("/leaves/");
      const list = Array.isArray(data) ? data : data.results ?? [];
      setLeaves(list);
    } catch {
      // Backend endpoint haju link na thayu hoy to empty list rakhvi jethi UI crash na thay
      setLeaves([]);
    } finally {
      setLoadingList(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchLeaves();
  }, [fetchLeaves]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchLeaves();
  };

  const handleSubmitLeave = async () => {
    if (submitting) return;
    if (!startDate.trim() || !endDate.trim() || !reason.trim()) {
      Alert.alert("Missing details", "Please enter start date, end date, and reason.");
      return;
    }

    setSubmitting(true);
    try {
      await apiRequest("/leaves/", {
        method: "POST",
        body: JSON.stringify({
          leave_type: leaveType.trim() || "Casual",
          start_date: startDate.trim(),
          end_date: endDate.trim(),
          reason: reason.trim(),
        }),
      });

      setStartDate("");
      setEndDate("");
      setReason("");
      Alert.alert("Submitted", "Leave request sent to HR/Admin.");
      await fetchLeaves();
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Could not submit leave request.";
      Alert.alert("Submission Failed", message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
      }
    >
      <View style={styles.topRow}>
        <TouchableOpacity onPress={onBackToPunch} style={styles.backBtn}>
          <Text style={styles.backText}>← Punch Screen</Text>
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Leave Requests</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Apply for Leave</Text>

        <Text style={styles.label}>Leave Type (e.g., Casual, Sick, Earned)</Text>
        <TextInput
          style={styles.input}
          placeholder="Casual"
          placeholderTextColor="#94a3b8"
          value={leaveType}
          onChangeText={setLeaveType}
          editable={!submitting}
        />

        <Text style={styles.label}>Start Date (YYYY-MM-DD)</Text>
        <TextInput
          style={styles.input}
          placeholder="2026-12-24"
          placeholderTextColor="#94a3b8"
          value={startDate}
          onChangeText={setStartDate}
          editable={!submitting}
        />

        <Text style={styles.label}>End Date (YYYY-MM-DD)</Text>
        <TextInput
          style={styles.input}
          placeholder="2026-12-25"
          placeholderTextColor="#94a3b8"
          value={endDate}
          onChangeText={setEndDate}
          editable={!submitting}
        />

        <Text style={styles.label}>Reason</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Enter reason for leave..."
          placeholderTextColor="#94a3b8"
          multiline
          numberOfLines={3}
          value={reason}
          onChangeText={setReason}
          editable={!submitting}
        />

        <TouchableOpacity
          style={[styles.submitBtn, submitting && styles.disabled]}
          onPress={handleSubmitLeave}
          disabled={submitting}
          activeOpacity={0.85}
        >
          {submitting ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.submitText}>Submit Leave Request</Text>
          )}
        </TouchableOpacity>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>My Leave History</Text>

        {loadingList ? (
          <ActivityIndicator color="#2563eb" style={{ marginVertical: 16 }} />
        ) : leaves.length === 0 ? (
          <Text style={styles.emptyText}>
            No leave records found yet (pull down to refresh).
          </Text>
        ) : (
          leaves.map((item, idx) => (
            <View key={item.id ?? idx} style={styles.leaveRow}>
              <View style={styles.rowTop}>
                <Text style={styles.leaveType}>
                  {item.leave_type || "Leave"}
                </Text>
                <Text style={styles.statusBadge}>
                  {item.status || "Pending"}
                </Text>
              </View>
              <Text style={styles.dateText}>
                {item.start_date || "-"} → {item.end_date || "-"}
              </Text>
              {item.reason ? (
                <Text style={styles.reasonText}>{item.reason}</Text>
              ) : null}
            </View>
          ))
        )}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f1f5f9",
  },
  content: {
    padding: 20,
    paddingTop: 48,
    paddingBottom: 36,
  },
  topRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 16,
  },
  backBtn: {
    paddingVertical: 6,
    paddingHorizontal: 10,
    backgroundColor: "#e2e8f0",
    borderRadius: 8,
  },
  backText: {
    color: "#0f172a",
    fontWeight: "600",
    fontSize: 13,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: "700",
    color: "#0f172a",
  },
  card: {
    backgroundColor: "#ffffff",
    borderRadius: 16,
    padding: 18,
    borderWidth: 1,
    borderColor: "#e2e8f0",
    marginBottom: 16,
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: "700",
    color: "#0f172a",
    marginBottom: 14,
  },
  label: {
    fontSize: 12,
    fontWeight: "600",
    color: "#334155",
    marginBottom: 6,
  },
  input: {
    backgroundColor: "#f8fafc",
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: "#0f172a",
    marginBottom: 12,
  },
  textArea: {
    minHeight: 72,
    textAlignVertical: "top",
  },
  submitBtn: {
    backgroundColor: "#2563eb",
    paddingVertical: 13,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 4,
  },
  submitText: {
    color: "#ffffff",
    fontSize: 15,
    fontWeight: "700",
  },
  disabled: {
    opacity: 0.6,
  },
  emptyText: {
    fontSize: 13,
    color: "#64748b",
    textAlign: "center",
    paddingVertical: 12,
  },
  leaveRow: {
    borderTopWidth: 1,
    borderTopColor: "#f1f5f9",
    paddingVertical: 10,
  },
  rowTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 4,
  },
  leaveType: {
    fontSize: 15,
    fontWeight: "700",
    color: "#0f172a",
  },
  statusBadge: {
    fontSize: 12,
    fontWeight: "700",
    color: "#1d4ed8",
    backgroundColor: "#eff6ff",
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 6,
  },
  dateText: {
    fontSize: 13,
    color: "#475569",
    marginBottom: 2,
  },
  reasonText: {
    fontSize: 13,
    color: "#334155",
  },
});
