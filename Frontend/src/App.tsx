import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { GoogleOAuthProvider } from "@react-oauth/google";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ClientsPage } from "./pages/ClientsPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-sm text-slate-500">
        Restoring BidKit session...
      </div>
    );
  }
  return user ? <>{children}</> : <Navigate to="/login" replace />;
};

const PlaceholderPage: React.FC<{ title: string }> = ({ title }) => (
  <div className="rounded-xl bg-white border border-slate-200 p-8 text-sm text-slate-600">
    <strong>{title}</strong> — Ready to connect in Step 7B.
  </div>
);

export const App: React.FC = () => {
  const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

  return (
    <GoogleOAuthProvider clientId={googleClientId}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<DashboardPage />} />
              <Route path="clients" element={<ClientsPage />} />
              <Route path="proposals" element={<PlaceholderPage title="Proposals List" />} />
              <Route path="proposals/new" element={<PlaceholderPage title="AI Proposal Builder" />} />
              <Route path="proposals/:id/editor" element={<PlaceholderPage title="Live A4 Editor" />} />
              <Route path="admin" element={<PlaceholderPage title="Owner / Admin Panel" />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </GoogleOAuthProvider>
  );
};

export default App;