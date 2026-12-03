import React, { useCallback, useEffect, useState } from "react";
import { Crown, ShieldCheck, Users } from "lucide-react";
import { api, extractApiError } from "../api/client";
import {
  AdminClientDetail,
  AdminOverviewResponse,
  AdminUserSummary,
  PlanTier,
  Template,
} from "../types/api";

export const AdminPanelPage: React.FC = () => {
  const [overview, setOverview] = useState<AdminOverviewResponse | null>(null);
  const [users, setUsers] = useState<AdminUserSummary[]>([]);
  const [clients, setClients] = useState<AdminClientDetail[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [activeTab, setActiveTab] = useState<"users" | "clients" | "templates">("users");
  const [loading, setLoading] = useState(true);

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    try {
      const [ovRes, usersRes, clientsRes, tmplRes] = await Promise.all([
        api.get<AdminOverviewResponse>("/admin/overview"),
        api.get<AdminUserSummary[]>("/admin/users"),
        api.get<AdminClientDetail[]>("/admin/clients"),
        api.get<Template[]>("/admin/templates"),
      ]);
      setOverview(ovRes.data);
      setUsers(usersRes.data);
      setClients(clientsRes.data);
      setTemplates(tmplRes.data);
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const handleTogglePlan = async (target: AdminUserSummary) => {
    const nextTier: PlanTier = target.plan_tier === "premium" ? "free" : "premium";
    try {
      await api.patch(`/admin/users/${target.id}/plan`, { plan_tier: nextTier });
      await loadAdminData();
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleToggleTemplate = async (tmpl: Template) => {
    try {
      await api.patch(`/admin/templates/${tmpl.id}`, { is_active: !tmpl.is_active });
      await loadAdminData();
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  if (loading || !overview) {
    return <div className="text-sm text-slate-500">Loading Owner / Admin telemetry...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <ShieldCheck className="h-6 w-6 text-amber-500" />
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Owner &amp; Administrator Panel</h1>
          <p className="text-sm text-slate-500">
            Inspect registered freelancers, view client records, manage Free/Premium tiers, and control templates.
          </p>
        </div>
      </div>

      {/* Platform Overview Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl bg-white p-4 border border-slate-200">
          <div className="text-xs text-slate-500">Registered Freelancers</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{overview.freelancer_count}</div>
          <div className="text-[11px] text-slate-400">
            {overview.premium_users_count} Premium &bull; {overview.free_users_count} Free
          </div>
        </div>
        <div className="rounded-xl bg-white p-4 border border-slate-200">
          <div className="text-xs text-slate-500">Total Client Records</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{overview.total_clients}</div>
        </div>
        <div className="rounded-xl bg-white p-4 border border-slate-200">
          <div className="text-xs text-slate-500">Total Proposals Built</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{overview.total_proposals}</div>
        </div>
        <div className="rounded-xl bg-white p-4 border border-slate-200">
          <div className="text-xs text-slate-500">AI Generations (24h)</div>
          <div className="mt-1 text-2xl font-bold text-cyan-700">
            {overview.ai_generations_last_24h}
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex gap-2 border-b border-slate-200 pb-2">
        <button
          onClick={() => setActiveTab("users")}
          className={`px-4 py-2 rounded-lg text-xs font-bold transition ${
            activeTab === "users"
              ? "bg-obsidian text-white"
              : "bg-white text-slate-600 border border-slate-200"
          }`}
        >
          Users &amp; Tier Management ({users.length})
        </button>
        <button
          onClick={() => setActiveTab("clients")}
          className={`px-4 py-2 rounded-lg text-xs font-bold transition ${
            activeTab === "clients"
              ? "bg-obsidian text-white"
              : "bg-white text-slate-600 border border-slate-200"
          }`}
        >
          Client Details Directory ({clients.length})
        </button>
        <button
          onClick={() => setActiveTab("templates")}
          className={`px-4 py-2 rounded-lg text-xs font-bold transition ${
            activeTab === "templates"
              ? "bg-obsidian text-white"
              : "bg-white text-slate-600 border border-slate-200"
          }`}
        >
          Global Templates ({templates.length})
        </button>
      </div>

      {/* Tab 1: Users */}
      {activeTab === "users" && (
        <div className="rounded-xl bg-white border border-slate-200 shadow-sm overflow-hidden">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3">User</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Plan Tier</th>
                <th className="px-5 py-3">Clients / Proposals</th>
                <th className="px-5 py-3">AI Usage (1h / 24h)</th>
                <th className="px-5 py-3 text-right">Tier Control</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3">
                    <div className="font-semibold text-slate-900">{u.name}</div>
                    <div className="text-xs text-slate-500">{u.email}</div>
                  </td>
                  <td className="px-5 py-3 uppercase text-xs font-bold text-slate-600">
                    {u.role}
                  </td>
                  <td className="px-5 py-3">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                        u.plan_tier === "premium"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {u.plan_tier === "premium" && <Crown className="h-3 w-3" />}
                      {u.plan_tier}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-slate-600">
                    {u.client_count} clients &bull; {u.proposal_count} proposals
                  </td>
                  <td className="px-5 py-3 text-slate-600">
                    {u.hourly_ai_used} / {u.daily_ai_used}
                  </td>
                  <td className="px-5 py-3 text-right">
                    <button
                      onClick={() => handleTogglePlan(u)}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50"
                    >
                      Switch to {u.plan_tier === "premium" ? "Free" : "Premium"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 2: Client Details Directory */}
      {activeTab === "clients" && (
        <div className="rounded-xl bg-white border border-slate-200 shadow-sm overflow-hidden">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3">Client Name</th>
                <th className="px-5 py-3">Contact &amp; Company</th>
                <th className="px-5 py-3">Owned By (Freelancer)</th>
                <th className="px-5 py-3">Proposals</th>
                <th className="px-5 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {clients.map((c) => (
                <tr key={c.id}>
                  <td className="px-5 py-3 font-semibold text-slate-900">{c.name}</td>
                  <td className="px-5 py-3 text-slate-600">
                    <div>{c.email}</div>
                    <div className="text-xs text-slate-400">
                      {c.company || "Individual"} {c.phone ? `• ${c.phone}` : ""}
                    </div>
                  </td>
                  <td className="px-5 py-3">
                    <div className="text-xs font-semibold text-slate-800 flex items-center gap-1">
                      <Users className="h-3.5 w-3.5 text-cyan-600" />
                      {c.freelancer_name}
                    </div>
                    <div className="text-[11px] text-slate-400">{c.freelancer_email}</div>
                  </td>
                  <td className="px-5 py-3 font-semibold text-slate-800">{c.proposal_count}</td>
                  <td className="px-5 py-3 text-xs text-slate-500 max-w-xs truncate">
                    {c.notes || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Templates */}
      {activeTab === "templates" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {templates.map((t) => (
            <div
              key={t.id}
              className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col justify-between gap-4"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-400 uppercase">{t.category}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      t.is_active
                        ? "bg-emerald-100 text-emerald-700"
                        : "bg-slate-200 text-slate-600"
                    }`}
                  >
                    {t.is_active ? "Active" : "Disabled"}
                  </span>
                </div>
                <h3 className="mt-1 font-bold text-slate-900">{t.name}</h3>
                <p className="mt-1 text-xs text-slate-500">{t.description}</p>
              </div>
              <button
                onClick={() => handleToggleTemplate(t)}
                className="w-full rounded-lg border border-slate-300 py-2 text-xs font-semibold hover:bg-slate-50"
              >
                {t.is_active ? "Disable Template" : "Enable Template"}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};