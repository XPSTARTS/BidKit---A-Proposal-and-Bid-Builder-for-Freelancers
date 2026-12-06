import React, { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../api/client";

export const GitHubCallbackPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { loginWithGithub } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const exchangedRef = useRef(false);

  useEffect(() => {
    if (exchangedRef.current) return;
    exchangedRef.current = true;

    const code = searchParams.get("code");
    const ghError = searchParams.get("error_description") || searchParams.get("error");

    if (ghError) {
      setError(ghError);
      return;
    }
    if (!code) {
      setError("Missing authorization code from GitHub callback.");
      return;
    }

    (async () => {
      try {
        await loginWithGithub(code);
        navigate("/", { replace: true });
      } catch (err) {
        setError(extractApiError(err));
      }
    })();
  }, [searchParams, loginWithGithub, navigate]);

  return (
    <div className="min-h-screen bg-[#111113] text-zinc-100 flex items-center justify-center px-4">
      <div className="w-full max-w-sm rounded-2xl bg-[#18181B] border border-[#27272A] p-6 text-center space-y-4">
        {error ? (
          <>
            <div className="text-sm font-semibold text-rose-400">GitHub Sign-In Failed</div>
            <p className="text-xs text-zinc-400">{error}</p>
            <Link
              to="/login"
              className="inline-block rounded-lg bg-cyan-500 text-zinc-950 font-bold text-xs px-4 py-2"
            >
              Back to Login
            </Link>
          </>
        ) : (
          <>
            <Loader2 className="h-6 w-6 text-cyan-400 animate-spin mx-auto" />
            <div className="text-sm font-medium text-zinc-200">
              Completing GitHub authentication...
            </div>
          </>
        )}
      </div>
    </div>
  );
};