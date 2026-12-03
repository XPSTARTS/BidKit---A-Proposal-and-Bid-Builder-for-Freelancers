import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  DollarSign,
  FilePlus2,
  Mail,
  Users,
} from "lucide-react";
import { api, extractApiError } from "../api/client";
import { DashboardStatsResponse, EmailDraftResponse } from "../types/api";

const STATUS_BADGES: Record<string, string> = {
  Draft: "bg-slate-100 text-slate-700",
  Exported: "bg-indigo-100 text-indigo-700",
  Sent: "bg-amber-100 text-amber-800",
  Won: "bg-emerald-100 text-emerald-700",
  Lost: "bg-rose-100 text-rose-700",
};

export const DashboardPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get<DashboardStatsResponse>("/dashboard");
        setStats(res.data);
      } catch (err) {
        setError(extractApiError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleOpenMailto = async (proposalId: number) => {
    try {
      const res = await api.get<EmailDraftResponse>(`/proposals/${proposalId}/email-draft`);
      window.location.href = res.data.mailto_url;
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  if (loading) {
    return <div className="text-sm text-slate-500">Loading workspace analytics...</div>;
  }

  if (error || !stats) {
    return <div className="text-sm text-rose-600">{error || "Failed to load dashboard."}</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Freelancer Dashboard</h1>
          <p className="text-sm text-slate-500">
            Track proposal statuses, follow-ups (&gt;5 days sent), and won revenue.
          </p>
        </div>
        <Link
          to="/proposals/new"
          className="inline-flex items-center gap-2 rounded-lg bg-obsidian text-white px-4 py-2.5 text-sm font-semibold hover:bg-slate-800 transition"
        >
          <FilePlus2 className="h-4 w-4 text-cyan-400" />
          New Proposal
        </Link>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl bg-white p-5 border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Total Proposals</span>
            <Clock className="h-4 w-4 text-slate-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{stats.total_proposals}</div>
          <div className="mt-1 text-xs text-slate-500">
            {stats.draft_count} Draft &bull; {stats.sent_count} Sent
          </div>
        </div>

        <div className="rounded-xl bg-white p-5 border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Active Pipeline</span>
            <DollarSign className="h-4 w-4 text-amber-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">
            ${Number(stats.pipeline_value).toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-slate-500">Awaiting client decision</div>
        </div>

        <div className="rounded-xl bg-white p-5 border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Won Revenue</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-600">
            ${Number(stats.won_revenue).toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {stats.won_count} Won ({stats.win_rate_percent}% win rate)
          </div>
        </div>

        <div className="rounded-xl bg-white p-5 border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Total Clients</span>
            <Users className="h-4 w-4 text-cyan-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{stats.total_clients}</div>
          <div className="mt-1 text-xs text-slate-500">
            {stats.followup_required_count} need follow-up
          </div>
        </div>
      </div>

      {/* Overdue Follow-Up Alerts (>5 Days in Sent) */}
      {stats.followup_proposals.length > 0 && (
        <div className="rounded-xl bg-amber-50 border border-amber-200 p-5">
          <div className="flex items-center gap-2 text-amber-900 font-semibold text-sm mb-3">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            Action Required: Proposals Sent Over 5 Days Ago ({stats.followup_proposals.length})
          </div>
          <div className="divide-y divide-amber-200/70">
            {stats.followup_proposals.map((item) => (
              <div
                key={item.id}
                className="py-2.5 flex flex-wrap items-center justify-between gap-3 text-sm"
              >
                <div>
                  <span className="font-semibold text-slate-900">{item.title}</span>
                  <span className="text-slate-600">
                    {" "}
                    &mdash; {item.client_name} ({item.days_since_sent} days ago)
                  </span>
                </div>
                <button
                  onClick={() => handleOpenMailto(item.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 text-white px-3 py-1.5 text-xs font-semibold hover:bg-amber-700 transition"
                >
                  <Mail className="h-3.5 w-3.5" />
                  Send Follow-Up Email
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent Proposals Table */}
      <div className="rounded-xl bg-white border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="font-semibold text-slate-900 text-sm">Recent Proposals</h2>
          <Link to="/proposals" className="text-xs font-semibold text-cyan-700 hover:underline">
            View all
          </Link>
        </div>

        {stats.recent_proposals.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No proposals yet. Add a client first, then create your first AI-powered proposal.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3">Proposal</th>
                <th className="px-5 py-3">Client</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Total</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {stats.recent_proposals.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50/70">
                  <td className="px-5 py-3 font-medium text-slate-900">{p.title}</td>
                  <td className="px-5 py-3 text-slate-600">{p.client_name}</td>
                  <td className="px-5 py-3">
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                        STATUS_BADGES[p.status] || "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {p.status}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-right font-semibold text-slate-900">
                    ${Number(p.total).toLocaleString()}
                  </td>
                  <td className="px-5 py-3 text-right">
                    <Link
                      to={`/proposals/${p.id}/editor`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-cyan-700 hover:text-cyan-900"
                    >
                      Live A4 Editor
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};