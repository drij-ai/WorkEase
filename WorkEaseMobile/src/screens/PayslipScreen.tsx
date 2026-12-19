import React, { useEffect, useState, useCallback } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  ScrollView,
  RefreshControl,
  Linking,
  Alert,
} from "react-native";
import { apiRequest } from "../api/client";

interface PayslipItem {
  id: number | string;
  month?: string | number;
  year?: string | number;
  period?: string;
  net_pay?: number | string;
  gross_pay?: number | string;
  deductions?: number | string;
  pdf_url?: string;
  download_url?: string;
}

interface PayslipScreenProps {
  onBackToPunch: () => void;
}

export function PayslipScreen({ onBackToPunch }: PayslipScreenProps) {
  const [payslips, setPayslips] = useState<PayslipItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchPayslips = useCallback(async () => {
    try {
      // Tamara api_urls.py mujaab payslip endpoint check karjo (e.g., "/payslips/" or "/payroll/payslips/")
      const data = await apiRequest<PayslipItem[] | { results?: PayslipItem[] }>(
        "/payslips/"
      );
      const list = Array.isArray(data) ? data : data.results ?? [];
      setPayslips(list);
    } catch {
      setPayslips([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchPayslips();
  }, [fetchPayslips]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchPayslips();
  };

  const handleOpenPdf = async (url?: string) => {
    if (!url) {
      Alert.alert("PDF Unavailable", "No payslip PDF link is attached for this record.");
      return;
    }

    const supported = await Linking.canOpenURL(url);
    if (!supported) {
      Alert.alert("Cannot Open Link", "Unable to open the payslip file on this device.");
      return;
    }

    await Linking.openURL(url);
  };

  const formatPeriod = (item: PayslipItem) => {
    if (item.period) return item.period;
    if (item.month && item.year) return `${item.month}/${item.year}`;
    return `Payslip #${item.id}`;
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
        <Text style={styles.headerTitle}>Payslips</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>My Salary Slips</Text>

        {loading ? (
          <ActivityIndicator color="#2563eb" style={{ marginVertical: 20 }} />
        ) : payslips.length === 0 ? (
          <Text style={styles.emptyText}>
            No payslips available yet (pull down to refresh).
          </Text>
        ) : (
          payslips.map((item, idx) => {
            const pdfLink = item.pdf_url || item.download_url;
            return (
              <View key={item.id ?? idx} style={styles.slipRow}>
                <View style={styles.rowTop}>
                  <Text style={styles.periodText}>{formatPeriod(item)}</Text>
                  <Text style={styles.netPayText}>
                    {item.net_pay !== undefined ? `₹ ${item.net_pay}` : "Net Pay -"}
                  </Text>
                </View>

                <View style={styles.metaRow}>
                  <Text style={styles.metaText}>
                    Gross: {item.gross_pay !== undefined ? `₹ ${item.gross_pay}` : "-"}
                  </Text>
                  <Text style={styles.metaText}>
                    Deductions:{" "}
                    {item.deductions !== undefined ? `₹ ${item.deductions}` : "-"}
                  </Text>
                </View>

                {pdfLink ? (
                  <TouchableOpacity
                    style={styles.pdfBtn}
                    onPress={() => handleOpenPdf(pdfLink)}
                    activeOpacity={0.85}
                  >
                    <Text style={styles.pdfBtnText}>View / Download PDF</Text>
                  </TouchableOpacity>
                ) : null}
              </View>
            );
          })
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
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: "700",
    color: "#0f172a",
    marginBottom: 14,
  },
  emptyText: {
    fontSize: 13,
    color: "#64748b",
    textAlign: "center",
    paddingVertical: 16,
  },
  slipRow: {
    borderTopWidth: 1,
    borderTopColor: "#f1f5f9",
    paddingVertical: 14,
  },
  rowTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 6,
  },
  periodText: {
    fontSize: 15,
    fontWeight: "700",
    color: "#0f172a",
  },
  netPayText: {
    fontSize: 15,
    fontWeight: "700",
    color: "#15803d",
  },
  metaRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: 8,
  },
  metaText: {
    fontSize: 12,
    color: "#475569",
  },
  pdfBtn: {
    alignSelf: "flex-start",
    backgroundColor: "#eff6ff",
    borderWidth: 1,
    borderColor: "#bfdbfe",
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 8,
  },
  pdfBtnText: {
    color: "#1d4ed8",
    fontSize: 13,
    fontWeight: "600",
  },
});
