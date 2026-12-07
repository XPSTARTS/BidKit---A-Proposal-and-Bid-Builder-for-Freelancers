import React, { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Crown,
  FolderKanban,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { DocumentType, Proposal } from "../../types/api";

const DOC_DOT_COLORS: Record<DocumentType, string> = {
  proposal: "bg-cyan-400",
  assignment: "bg-violet-400",
  cv_resume: "bg-emerald-400",
  report: "bg-amber-400",
};

export const AppShell: React.FC = () => {
  const { user, logout, refreshUser } = useAuth();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [recentDocs, setRecentDocs] = useState<Proposal[]>([]);
  const [upgrading, setUpgrading] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .get<Proposal[]>("/documents")
      .then((res) => {
        if (active) setRecentDocs(res.data.slice(0, 10));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [location.pathname]);

  const handleQuickUpgrade = async () => {
    setUpgrading(true);
    try {
      await api.post("/auth/mock-upgrade");
      await refreshUser();
    } finally {
      setUpgrading(false);
    }
  };

  if (!user) return null;

  return (
    <div className="h-screen w-full overflow-hidden flex bg-[#141416] text-zinc-100">
      {/* Collapsible Dark Left Rail */}
      <aside
        className={`${
          collapsed ? "w-16" : "w-60 sm:w-64"
        } h-full shrink-0 bg-[#111113] border-r border-[#222226] flex flex-col justify-between transition-all duration-200 select-none`}
      >
        {/* Top Fixed Header + Nav */}
        <div className="p-3 space-y-3 shrink-0">
          <div className="flex items-center justify-between px-1.5 pt-0.5">
            {!collapsed && (
              <Link to="/" className="flex items-center gap-2 font-bold text-white tracking-tight">
                <span className="h-6 w-6 rounded-md bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center">
                  <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
                </span>
                <span>BidKit</span>
                <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400">
                  v2
                </span>
              </Link>
            )}
            <button
              type="button"
              onClick={() => setCollapsed((c) => !c)}
              className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-[#1E1E22] transition mx-auto"
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {collapsed ? (
                <PanelLeftOpen className="h-4 w-4" />
              ) : (
                <PanelLeftClose className="h-4 w-4" />
              )}
            </button>
          </div>

          <Link
            to="/"
            className="flex items-center justify-center gap-2 rounded-xl bg-[#1E1E22] hover:bg-[#27272C] border border-[#2E2E34] text-white text-xs font-semibold py-2 px-3 transition"
          >
            <Plus className="h-4 w-4 text-cyan-400 shrink-0" />
            {!collapsed && <span>New document</span>}
          </Link>

          <nav className="space-y-1">
            <NavLink
              to="/documents"
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                  isActive
                    ? "bg-[#222226] text-white"
                    : "text-zinc-400 hover:text-zinc-100 hover:bg-[#1A1A1E]"
                }`
              }
            >
              <FolderKanban className="h-4 w-4 shrink-0 text-zinc-400" />
              {!collapsed && <span className="truncate">Library &amp; Pipeline</span>}
            </NavLink>

            <NavLink
              to="/clients"
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                  isActive
                    ? "bg-[#222226] text-white"
                    : "text-zinc-400 hover:text-zinc-100 hover:bg-[#1A1A1E]"
                }`
              }
            >
              <Users className="h-4 w-4 shrink-0 text-zinc-400" />
              {!collapsed && <span className="truncate">Clients &amp; Contacts</span>}
            </NavLink>

            {user.role === "admin" && (
              <NavLink
                to="/admin"
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                    isActive
                      ? "bg-[#222226] text-amber-300"
                      : "text-amber-400/80 hover:text-amber-300 hover:bg-[#1A1A1E]"
                  }`
                }
              >
                <ShieldCheck className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">Owner / Admin</span>}
              </NavLink>
            )}
          </nav>
        </div>

        {/* Scrollable Middle Recent Documents List */}
        {!collapsed ? (
          <div className="flex-1 overflow-y-auto px-3 py-2 border-t border-[#1F1F23]">
            <div className="px-3 mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
              Recent Documents
            </div>
            {recentDocs.length === 0 ? (
              <div className="px-3 text-xs text-zinc-600">No documents yet</div>
            ) : (
              <div className="space-y-0.5">
                {recentDocs.map((doc) => (
                  <NavLink
                    key={doc.id}
                    to={`/documents/${doc.id}/editor`}
                    className={({ isActive }) =>
                      `flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs transition ${
                        isActive
                          ? "bg-[#222226] text-white font-medium"
                          : "text-zinc-400 hover:text-zinc-100 hover:bg-[#1A1A1E]"
                      }`
                    }
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full shrink-0 ${
                        DOC_DOT_COLORS[doc.doc_type] || "bg-cyan-400"
                      }`}
                    />
                    <span className="truncate">{doc.title}</span>
                  </NavLink>
                ))}
              </div>
            )}
          </div>
        ) : (
          <div className="flex-1" />
        )}

        {/* Pinned Bottom User Profile & Logout Footer */}
        <div className="p-3 border-t border-[#1F1F23] bg-[#111113] shrink-0 space-y-2">
          {!collapsed && user.plan_tier === "free" && user.role !== "admin" && (
            <button
              type="button"
              onClick={handleQuickUpgrade}
              disabled={upgrading}
              className="w-full flex items-center justify-center gap-1.5 rounded-lg bg-gradient-to-r from-amber-500/20 to-cyan-500/20 border border-amber-500/30 py-1.5 px-2.5 text-[11px] font-semibold text-amber-300 hover:border-amber-400 transition"
            >
              <Crown className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">
                {upgrading ? "Upgrading..." : "Upgrade to Pro (20/hr)"}
              </span>
            </button>
          )}

          <div className="flex items-center justify-between gap-2 px-1">
            <div className="flex items-center gap-2 min-w-0">
              <div className="h-7 w-7 rounded-full bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center text-xs font-bold text-cyan-300 shrink-0">
                {user.name.charAt(0).toUpperCase()}
              </div>
              {!collapsed && (
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-zinc-200 truncate">{user.name}</div>
                  <div className="text-[10px] text-zinc-500 uppercase truncate">
                    {user.plan_tier} &bull; {user.quota.hourly_remaining}/{user.quota.hourly_limit} AI
                  </div>
                </div>
              )}
            </div>
            <button
              type="button"
              onClick={logout}
              title="Sign out"
              className="p-1.5 rounded-lg text-zinc-400 hover:text-rose-400 hover:bg-[#1E1E22] transition shrink-0"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Scrollable Main Content Area */}
      <main className="flex-1 h-full overflow-y-auto">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
};