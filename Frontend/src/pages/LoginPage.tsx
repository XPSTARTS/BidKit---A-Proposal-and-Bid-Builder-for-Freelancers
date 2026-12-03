import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CredentialResponse, GoogleLogin } from "@react-oauth/google";
import { ShieldCheck, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../api/client";

export const LoginPage: React.FC = () => {
  const { loginWithGoogle, loginAsAdmin } = useAuth();
  const navigate = useNavigate();

  const [showAdminForm, setShowAdminForm] = useState(false);
  const [adminEmail, setAdminEmail] = useState("owner@bidkit.com");
  const [adminPassword, setAdminPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleGoogleSuccess = async (credentialResponse: CredentialResponse) => {
    if (!credentialResponse.credential) {
      setError("Google did not return a valid ID token.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      await loginWithGoogle(credentialResponse.credential);
      navigate("/");
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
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
    <div className="min-h-screen bg-obsidian flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl bg-slate-900 border border-slate-800 p-8 shadow-2xl text-white">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-10 w-10 rounded-xl bg-cyan-500 text-obsidian font-extrabold text-xl flex items-center justify-center">
            B
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">BidKit</h1>
            <p className="text-xs text-slate-400">Freelance Proposal &amp; Bid Management</p>
          </div>
        </div>

        <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-4 mb-6">
          <div className="flex items-center gap-2 text-cyan-400 text-xs font-semibold mb-1">
            <Sparkles className="h-3.5 w-3.5" />
            AI-Assisted Proposals + Live A4 PDF Studio
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Sign in with your Google account to manage clients, draft structured proposals with
            smart flowcharts, edit text live on A4 paper, and export print-ready PDFs.
          </p>
        </div>

        {error && (
          <div className="mb-4 rounded-lg bg-rose-500/15 border border-rose-500/40 px-3.5 py-2.5 text-xs text-rose-300">
            {error}
          </div>
        )}

        <div className="flex flex-col items-center justify-center py-2">
          <GoogleLogin
            onSuccess={handleGoogleSuccess}
            onError={() => setError("Google Sign-In popup failed or was closed.")}
            theme="filled_black"
            size="large"
            width="340"
          />
        </div>

        <div className="mt-6 pt-5 border-t border-slate-800">
          <button
            type="button"
            onClick={() => setShowAdminForm((prev) => !prev)}
            className="w-full flex items-center justify-center gap-1.5 text-xs text-slate-400 hover:text-cyan-400 transition"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            {showAdminForm ? "Hide Owner / Admin Login" : "Owner / Administrator Access"}
          </button>

          {showAdminForm && (
            <form onSubmit={handleAdminSubmit} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs text-slate-400 mb-1">Owner Email</label>
                <input
                  type="email"
                  required
                  value={adminEmail}
                  onChange={(e) => setAdminEmail(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white focus:border-cyan-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Password</label>
                <input
                  type="password"
                  required
                  value={adminPassword}
                  onChange={(e) => setAdminPassword(e.target.value)}
                  placeholder="Admin@BidKit2026!"
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white focus:border-cyan-400 focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-lg bg-cyan-500 text-obsidian font-bold text-sm py-2.5 hover:bg-cyan-400 transition disabled:opacity-50"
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