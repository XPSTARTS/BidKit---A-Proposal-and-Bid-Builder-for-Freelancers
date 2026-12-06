import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { GoogleOAuthProvider } from "@react-oauth/google";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { LoginPage } from "./pages/LoginPage";
import { GitHubCallbackPage } from "./pages/GitHubCallbackPage";
import { DocumentHubPage } from "./pages/DocumentHubPage";
import { ClientsPage } from "./pages/ClientsPage";
import { ProposalsPage } from "./pages/ProposalsPage";
import { ProposalBuilderPage } from "./pages/ProposalBuilderPage";
import { ProposalEditorPage } from "./pages/ProposalEditorPage";
import { AdminPanelPage } from "./pages/AdminPanelPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#111113] text-xs text-zinc-400">
        Restoring BidKit studio session...
      </div>
    );
  }
  return user ? <>{children}</> : <Navigate to="/login" replace />;
};

const AdminRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  if (!user || user.role !== "admin") {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

  return (
    <GoogleOAuthProvider clientId={googleClientId}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/auth/github/callback" element={<GitHubCallbackPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<DocumentHubPage />} />
              <Route path="documents" element={<ProposalsPage />} />
              <Route path="documents/:id/editor" element={<ProposalEditorPage />} />
              <Route path="clients" element={<ClientsPage />} />
              <Route path="proposals" element={<ProposalsPage />} />
              <Route path="proposals/new" element={<ProposalBuilderPage />} />
              <Route path="proposals/:id/editor" element={<ProposalEditorPage />} />
              <Route
                path="admin"
                element={
                  <AdminRoute>
                    <AdminPanelPage />
                  </AdminRoute>
                }
              />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </GoogleOAuthProvider>
  );
};

export default App;