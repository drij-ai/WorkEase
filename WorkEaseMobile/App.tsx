import React, { useEffect, useState } from "react";
import { View, StyleSheet, ActivityIndicator } from "react-native";
import { StatusBar } from "expo-status-bar";
import { getAuthToken, clearAuthToken } from "./src/storage/secureToken";
import { LoginScreen } from "./src/screens/LoginScreen";
import { HomePunchScreen } from "./src/screens/HomePunchScreen";
import { LeaveScreen } from "./src/screens/LeaveScreen";
import { PayslipScreen } from "./src/screens/PayslipScreen";

type ActiveTab = "punch" | "leaves" | "payslips";

export default function App() {
  const [checkingSession, setCheckingSession] = useState(true);
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [activeTab, setActiveTab] = useState<ActiveTab>("punch");

  useEffect(() => {
    let isMounted = true;

    (async () => {
      try {
        const token = await getAuthToken();
        if (isMounted) {
          setIsLoggedIn(Boolean(token));
        }
      } finally {
        if (isMounted) {
          setCheckingSession(false);
        }
      }
    })();

    return () => {
      isMounted = false;
    };
  }, []);

  const handleLogout = async () => {
    await clearAuthToken();
    setActiveTab("punch");
    setIsLoggedIn(false);
  };

  if (checkingSession) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#2563eb" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <StatusBar style="auto" />
      {!isLoggedIn ? (
        <LoginScreen
          onLoginSuccess={() => {
            setActiveTab("punch");
            setIsLoggedIn(true);
          }}
        />
      ) : activeTab === "leaves" ? (
        <LeaveScreen onBackToPunch={() => setActiveTab("punch")} />
      ) : activeTab === "payslips" ? (
        <PayslipScreen onBackToPunch={() => setActiveTab("punch")} />
      ) : (
        <HomePunchScreen
          onOpenLeaves={() => setActiveTab("leaves")}
          onOpenPayslips={() => setActiveTab("payslips")}
          onLogout={handleLogout}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f1f5f9",
  },
  center: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    padding: 24,
  },
});
