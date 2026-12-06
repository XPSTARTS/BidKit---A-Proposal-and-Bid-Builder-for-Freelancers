import React, { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { GoogleLogin } from "@react-oauth/google";
import { ShieldCheck, Sparkles } from "lucide-react";import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../api/client";

export const LoginPage: React.FC = () => {
  const { user, loginWithGoogle, loginAsAdmin } = useAuth();
  const navigate = useNavigate();

  const [showAdmin, setShowAdmin] = useState(false);
  const [adminEmail, setAdminEmail] = useState("owner@bidkit.com");
  const [adminPassword, setAdminPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/" replace />;
  }

  const handleGithubRedirect = () => {
    const clientId = import.meta.env.VITE_GITHUB_CLIENT_ID;
    if (!clientId) {
      setError("VITE_GITHUB_CLIENT_ID is not configured in Frontend/.env.");
      return;
    }
    const redirectUri = `${window.location.origin}/auth/github/callback`;
    const params = new URLSearchParams({
      client_id: clientId,
      redirect_uri: redirectUri,
      scope: "read:user user:email",
    });
    window.location.href = `https://github.com/login/oauth/authorize?${params.toString()}`;
  };

  const handleAdminSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await loginAsAdmin(adminEmail, adminPassword);
      navigate("/");
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#111113] text-zinc-100 flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl bg-[#18181B] border border-[#27272A] p-8 shadow-2xl space-y-6">
        <div className="text-center space-y-2">
          <div className="inline-flex items-center gap-2 rounded-full bg-cyan-500/10 border border-cyan-500/30 px-3 py-1 text-xs font-semibold text-cyan-400">
            <Sparkles className="h-3.5 w-3.5" />
            BidKit v2 • Agentic Document Studio
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Sign in to BidKit
          </h1>
          <p className="text-xs text-zinc-400">
            Draft print-ready A4 Proposals, Assignments, CVs/Resumes, and Technical Reports.
          </p>
        </div>

        {error && (
          <div className="rounded-xl bg-rose-950/60 border border-rose-800/70 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        <div className="space-y-3">
          <div className="flex justify-center">
            <GoogleLogin
              onSuccess={async (cred) => {
                if (!cred.credential) return;
                setError(null);
                try {
                  await loginWithGoogle(cred.credential);
                  navigate("/");
                } catch (err) {
                  setError(extractApiError(err));
                }
              }}
              onError={() => setError("Google Sign-In popup failed. Check your OAuth Client ID.")}
              theme="filled_black"
              size="large"
              width="340"
            />
          </div>

          <button
            type="button"
            onClick={handleGithubRedirect}
            className="w-full flex items-center justify-center gap-2.5 rounded-lg bg-[#24292F] hover:bg-[#2F363D] border border-zinc-700 text-white font-semibold text-sm py-2.5 px-4 transition"
          >
            <svg className="h-4 w-4 fill-current" viewBox="0 0 24 24" aria-hidden="true">
              <path
                fillRule="evenodd"
                clipRule="evenodd"
                d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"
              />
            </svg>
            Continue with GitHub
          </button>
        </div>

        <div className="border-t border-[#27272A] pt-4">
          <button
            type="button"
            onClick={() => setShowAdmin((v) => !v)}
            className="w-full flex items-center justify-center gap-1.5 text-xs text-zinc-400 hover:text-zinc-200 transition"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-amber-400" />
            {showAdmin ? "Hide Owner / Admin Login" : "Owner / Administrator Login"}
          </button>

          {showAdmin && (
            <form onSubmit={handleAdminSubmit} className="mt-4 space-y-3">
              <input
                type="email"
                required
                value={adminEmail}
                onChange={(e) => setAdminEmail(e.target.value)}
                placeholder="Admin Email"
                className="w-full rounded-lg bg-[#111113] border border-[#27272A] px-3.5 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
              <input
                type="password"
                required
                value={adminPassword}
                onChange={(e) => setAdminPassword(e.target.value)}
                placeholder="Admin Password"
                className="w-full rounded-lg bg-[#111113] border border-[#27272A] px-3.5 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-bold text-xs py-2.5 transition disabled:opacity-50"
              >
                {submitting ? "Signing in..." : "Sign in as Owner / Admin"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};