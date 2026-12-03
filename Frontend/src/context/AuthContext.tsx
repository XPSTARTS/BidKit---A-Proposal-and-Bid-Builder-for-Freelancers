import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, setAccessToken } from "../api/client";
// ../api/client
import {
  AuthTokenResponse,
  MockPaymentNotificationResponse,
  User,
} from "../types/api";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  loginWithGoogle: (idToken: string) => Promise<void>;
  loginAsAdmin: (email: string, password: string) => Promise<void>;
  refreshUser: () => Promise<void>;
  simulatePremiumUpgrade: () => Promise<MockPaymentNotificationResponse>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const restoreSession = useCallback(async () => {
    try {
      const res = await api.post<AuthTokenResponse>("/auth/refresh");
      setAccessToken(res.data.access_token);
      setUser(res.data.user);
    } catch {
      setAccessToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    restoreSession();
  }, [restoreSession]);

  const loginWithGoogle = async (idToken: string) => {
    const res = await api.post<AuthTokenResponse>("/auth/google", { id_token: idToken });
    setAccessToken(res.data.access_token);
    setUser(res.data.user);
  };

  const loginAsAdmin = async (email: string, password: string) => {
    const res = await api.post<AuthTokenResponse>("/auth/admin/login", { email, password });
    setAccessToken(res.data.access_token);
    setUser(res.data.user);
  };

  const refreshUser = async () => {
    const res = await api.get<User>("/auth/me");
    setUser(res.data);
  };

  const simulatePremiumUpgrade = async () => {
    const res = await api.post<MockPaymentNotificationResponse>("/auth/mock-upgrade");
    setUser(res.data.user);
    return res.data;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        loginWithGoogle,
        loginAsAdmin,
        refreshUser,
        simulatePremiumUpgrade,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}