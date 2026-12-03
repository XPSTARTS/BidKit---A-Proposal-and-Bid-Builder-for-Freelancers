import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Crown,
  FileText,
  LayoutDashboard,
  LogOut,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { extractApiError } from "../../api/client";

export const AppShell: React.FC = () => {
  const { user, logout, simulatePremiumUpgrade } = useAuth();
  const navigate = useNavigate();
  const [upgrading, setUpgrading] = useState(false);
  const [billingBanner, setBillingBanner] = useState<string | null>(null);

  if (!user) return null;

  const quota = user.quota;
  const hourlyPct = quota
    ? Math.min(100, Math.round((quota.hourly_used / Math.max(1, quota.hourly_limit)) * 100))
    : 0;

  const handleUpgrade = async () => {
    setUpgrading(true);
    try {
      const receipt = await simulatePremiumUpgrade();
      setBillingBanner(receipt.message);
      setTimeout(() => setBillingBanner(null), 6000);
    } catch (err) {
      setBillingBanner(extractApiError(err));
    } finally {
      setUpgrading(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
      isActive
        ? "bg-cyan-500/15 text-cyan-400 border border-cyan-500/30"
        : "text-slate-300 hover:bg-white/5 hover:text-white"
    }`;

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Dark Obsidian Sidebar */}
      <aside className="w-64 bg-obsidian text-white flex flex-col justify-between shrink-0 border-r border-slate-800">
        <div>
          <div className="px-5 py-5 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="h-8 w-8 rounded-lg bg-cyan-500 text-obsidian font-extrabold flex items-center justify-center">
                B
              </div>
              <div>
                <div className="font-bold tracking-tight text-white">BidKit</div>
                <div className="text-[11px] text-slate-400">Proposal Studio</div>
              </div>
            </div>
            <span
              className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                user.plan_tier === "premium"
                  ? "bg-amber-400/20 text-amber-300 border border-amber-400/40"
                  : "bg-slate-800 text-slate-300"
              }`}
            >
              {user.plan_tier}
            </span>
          </div>

          <nav className="p-3 space-y-1">
            <NavLink to="/" end className={navClass}>
              <LayoutDashboard className="h-4 w-4" />
              Dashboard
            </NavLink>
            <NavLink to="/clients" className={navClass}>
              <Users className="h-4 w-4" />
              Clients
            </NavLink>
            <NavLink to="/proposals" className={navClass}>
              <FileText className="h-4 w-4" />
              Proposals &amp; Editor
            </NavLink>
            {user.role === "admin" && (
              <NavLink to="/admin" className={navClass}>
                <ShieldCheck className="h-4 w-4 text-amber-400" />
                Owner / Admin Panel
              </NavLink>
            )}
          </nav>
        </div>

        {/* Bottom Quota & Account Card */}
        <div className="p-4 border-t border-slate-800 space-y-3">
          {quota && (
            <div className="rounded-lg bg-slate-900/90 p-3 border border-slate-800">
              <div className="flex items-center justify-between text-xs mb-1.5">
                <span className="text-slate-400 flex items-center gap-1">
                  <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
                  AI Quota (Hourly)
                </span>
                <span className="font-semibold text-white">
                  {quota.hourly_used}/{quota.hourly_limit}
                </span>
              </div>
              <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all ${
                    hourlyPct >= 90 ? "bg-rose-500" : "bg-cyan-400"
                  }`}
                  style={{ width: `${hourlyPct}%` }}
                />
              </div>
              <div className="text-[11px] text-slate-400 mt-1.5">
                Daily: {quota.daily_used}/{quota.daily_limit} used
              </div>
            </div>
          )}

          {user.plan_tier === "free" && (
            <button
              onClick={handleUpgrade}
              disabled={upgrading}
              className="w-full flex items-center justify-center gap-1.5 rounded-lg bg-gradient-to-r from-amber-400 to-orange-500 text-obsidian font-bold text-xs py-2 px-3 hover:opacity-95 transition disabled:opacity-50"
            >
              <Crown className="h-3.5 w-3.5" />
              {upgrading ? "Processing..." : "Upgrade to Premium (20/hr)"}
            </button>
          )}

          <div className="flex items-center justify-between pt-1">
            <div className="min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user.name}</div>
              <div className="text-[11px] text-slate-400 truncate">{user.email}</div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign out"
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-white/10 transition"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="flex-1 flex flex-col min-w-0">
        {billingBanner && (
          <div className="bg-emerald-600 text-white text-xs font-medium px-6 py-2.5 flex items-center justify-between">
            <span>{billingBanner}</span>
            <button onClick={() => setBillingBanner(null)} className="underline ml-4">
              Dismiss
            </button>
          </div>
        )}
        <div className="flex-1 p-6 md:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </div>
      </main>
    </div>
  );
};