import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Download,
  Edit3,
  FilePlus2,
  Search,
  Trash2,
} from "lucide-react";
import { api, extractApiError } from "../api/client";
import { Proposal, ProposalStatus } from "../types/api";

const STATUS_TABS: Array<"All" | ProposalStatus> = [
  "All",
  "Draft",
  "Exported",
  "Sent",
  "Won",
  "Lost",
];

const STATUS_STYLES: Record<ProposalStatus, string> = {
  Draft: "bg-slate-100 text-slate-700",
  Exported: "bg-indigo-100 text-indigo-700",
  Sent: "bg-amber-100 text-amber-800",
  Won: "bg-emerald-100 text-emerald-700",
  Lost: "bg-rose-100 text-rose-700",
};

export const ProposalsPage: React.FC = () => {
  const [proposals, setProposals] = useState<Proposal[]>([]);
  const [activeStatus, setActiveStatus] = useState<"All" | ProposalStatus>("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const loadProposals = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (activeStatus !== "All") params.status = activeStatus;
      if (search.trim()) params.search = search.trim();
      const res = await api.get<Proposal[]>("/proposals", { params });
      setProposals(res.data);
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [activeStatus, search]);

  useEffect(() => {
    const timer = setTimeout(loadProposals, 250);
    return () => clearTimeout(timer);
  }, [loadProposals]);

  const handleQuickPdf = async (proposal: Proposal) => {
    try {
      const res = await api.get(`/proposals/${proposal.id}/export-pdf`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = `BidKit_${proposal.title.replace(/[^a-zA-Z0-9_-]+/g, "_")}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      await loadProposals();
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleDelete = async (proposal: Proposal) => {
    if (!window.confirm(`Delete proposal "${proposal.title}"?`)) return;
    try {
      await api.delete(`/proposals/${proposal.id}`);
      await loadProposals();
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Proposals &amp; Live Studio</h1>
          <p className="text-sm text-slate-500">
            Open any proposal in the Live A4 Canvas for text-only edits, diagrams, and PDF export.
          </p>
        </div>
        <Link
          to="/proposals/new"
          className="inline-flex items-center gap-2 rounded-lg bg-obsidian text-white px-4 py-2.5 text-sm font-semibold hover:bg-slate-800 transition"
        >
          <FilePlus2 className="h-4 w-4 text-cyan-400" />
          Create Proposal
        </Link>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap gap-1.5 bg-white p-1 rounded-lg border border-slate-200">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveStatus(tab)}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition ${
                activeStatus === tab
                  ? "bg-obsidian text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search proposal title..."
            className="w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 py-1.5 text-sm focus:border-cyan-500 focus:outline-none"
          />
        </div>
      </div>

      {/* Table */}
      <div className="rounded-xl bg-white border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-sm text-slate-500">Loading proposals...</div>
        ) : proposals.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No proposals match this filter. Click <strong>Create Proposal</strong> to draft one.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3">Title &amp; Template</th>
                <th className="px-5 py-3">Client</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Total</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {proposals.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50/70">
                  <td className="px-5 py-3">
                    <div className="font-semibold text-slate-900">{p.title}</div>
                    <div className="text-xs text-slate-500 flex items-center gap-2 mt-0.5">
                      <span>{p.template.name}</span>
                      {p.visual_type !== "none" && (
                        <span className="rounded bg-cyan-50 text-cyan-700 px-1.5 py-0.5 text-[10px] font-bold uppercase">
                          {p.visual_type}
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-5 py-3 text-slate-600">
                    <div>{p.client.name}</div>
                    {p.client.company && (
                      <div className="text-xs text-slate-400">{p.client.company}</div>
                    )}
                  </td>
                  <td className="px-5 py-3">
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                        STATUS_STYLES[p.status]
                      }`}
                    >
                      {p.status}
                    </span>
                    {p.needs_followup && (
                      <div className="mt-1 flex items-center gap-1 text-[11px] font-semibold text-amber-700">
                        <AlertTriangle className="h-3 w-3" />
                        Follow-up due ({p.days_since_sent}d)
                      </div>
                    )}
                  </td>
                  <td className="px-5 py-3 text-right font-semibold text-slate-900">
                    ${Number(p.total).toLocaleString()}
                  </td>
                  <td className="px-5 py-3 text-right space-x-2">
                    <Link
                      to={`/proposals/${p.id}/editor`}
                      className="inline-flex items-center gap-1 rounded-md bg-cyan-50 text-cyan-800 px-2.5 py-1.5 text-xs font-semibold hover:bg-cyan-100"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      Live Edit
                    </Link>
                    <button
                      onClick={() => handleQuickPdf(p)}
                      title="Export PDF"
                      className="p-1.5 text-slate-500 hover:text-slate-900"
                    >
                      <Download className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(p)}
                      title="Delete"
                      className="p-1.5 text-slate-500 hover:text-rose-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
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