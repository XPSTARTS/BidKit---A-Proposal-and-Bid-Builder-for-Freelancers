import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, setAccessToken } from "../api/client";
import { AuthTokenResponse, User } from "../types/api";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  loginWithGoogle: (idToken: string) => Promise<void>;
  loginWithGithub: (code: string) => Promise<void>;
  loginAsAdmin: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const res = await api.get<User>("/auth/me");
      setUser(res.data);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    (async () => {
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
    })();
  }, []);

  const loginWithGoogle = async (idToken: string) => {
    const res = await api.post<AuthTokenResponse>("/auth/google", { id_token: idToken });
    setAccessToken(res.data.access_token);
    setUser(res.data.user);
  };

  const loginWithGithub = async (code: string) => {
    const redirectUri = `${window.location.origin}/auth/github/callback`;
    const res = await api.post<AuthTokenResponse>("/auth/github", {
      code,
      redirect_uri: redirectUri,
    });
    setAccessToken(res.data.access_token);
    setUser(res.data.user);
  };

  const loginAsAdmin = async (email: string, password: string) => {
    const res = await api.post<AuthTokenResponse>("/auth/admin/login", { email, password });
    setAccessToken(res.data.access_token);
    setUser(res.data.user);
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
        loginWithGithub,
        loginAsAdmin,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextValue => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
};