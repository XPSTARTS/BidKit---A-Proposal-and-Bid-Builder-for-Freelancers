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
import { getCurrencySymbol } from "../utils/currency";
import { DashboardStatsResponse, DocumentType, Proposal, ProposalStatus } from "../types/api";

const TYPE_TABS: Array<{ id: "all" | DocumentType; label: string }> = [
  { id: "all", label: "All Documents" },
  { id: "proposal", label: "Proposals" },
  { id: "assignment", label: "Assignments" },
  { id: "cv_resume", label: "CV / Resumes" },
  { id: "report", label: "Reports" },
];

const TYPE_BADGES: Record<DocumentType, { label: string; style: string }> = {
  proposal: { label: "Proposal", style: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30" },
  assignment: { label: "Assignment", style: "bg-violet-500/15 text-violet-300 border-violet-500/30" },
  cv_resume: { label: "CV / Resume", style: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30" },
  report: { label: "Report", style: "bg-amber-500/15 text-amber-300 border-amber-500/30" },
};

const STATUS_STYLES: Record<ProposalStatus, string> = {
  Draft: "bg-zinc-800 text-zinc-300",
  Exported: "bg-indigo-500/20 text-indigo-300",
  Sent: "bg-amber-500/20 text-amber-300",
  Won: "bg-emerald-500/20 text-emerald-300",
  Lost: "bg-rose-500/20 text-rose-300",
};

export const ProposalsPage: React.FC = () => {
  const [documents, setDocuments] = useState<Proposal[]>([]);
  const [stats, setStats] = useState<DashboardStatsResponse | null>(null);
  const [activeType, setActiveType] = useState<"all" | DocumentType>("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (activeType !== "all") params.doc_type = activeType;
      if (search.trim()) params.search = search.trim();

      const [docsRes, statsRes] = await Promise.all([
        api.get<Proposal[]>("/documents", { params }),
        api.get<DashboardStatsResponse>("/dashboard"),
      ]);
      setDocuments(docsRes.data);
      setStats(statsRes.data);
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [activeType, search]);

  useEffect(() => {
    const timer = setTimeout(loadData, 200);
    return () => clearTimeout(timer);
  }, [loadData]);

  const handleQuickPdf = async (doc: Proposal) => {
    try {
      const res = await api.get(`/documents/${doc.id}/export-pdf`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = `${doc.doc_type}_${doc.title.replace(/[^a-zA-Z0-9_-]+/g, "_")}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      await loadData();
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleDelete = async (doc: Proposal) => {
    if (!window.confirm(`Delete "${doc.title}"?`)) return;
    try {
      await api.delete(`/documents/${doc.id}`);
      await loadData();
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Document Library &amp; Pipeline</h1>
          <p className="text-xs text-zinc-400">
            Manage all generated Proposals, Assignments, CVs/Resumes, and Technical Reports.
          </p>
        </div>
        <Link
          to="/"
          className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-zinc-950 px-4 py-2.5 text-xs font-bold transition"
        >
          <FilePlus2 className="h-4 w-4" />
          New Document
        </Link>
      </div>

      {/* Compact Pipeline KPI Bar — amounts are shown in the reporting currency (USD) */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="rounded-xl bg-[#1A1A1E] border border-[#27272C] p-4">
            <div className="text-[11px] text-zinc-500">Total Documents</div>
            <div className="mt-1 text-xl font-bold text-white">{stats.total_proposals}</div>
          </div>
          <div className="rounded-xl bg-[#1A1A1E] border border-[#27272C] p-4">
            <div className="text-[11px] text-zinc-500">
              Active Proposal Pipeline <span className="text-zinc-600">(USD)</span>
            </div>
            <div className="mt-1 text-xl font-bold text-cyan-400">
              ${Number(stats.pipeline_value).toLocaleString()}
            </div>
          </div>
          <div className="rounded-xl bg-[#1A1A1E] border border-[#27272C] p-4">
            <div className="text-[11px] text-zinc-500">
              Won Proposal Revenue <span className="text-zinc-600">(USD)</span>
            </div>
            <div className="mt-1 text-xl font-bold text-emerald-400">
              ${Number(stats.won_revenue).toLocaleString()}
            </div>
          </div>
          <div className="rounded-xl bg-[#1A1A1E] border border-[#27272C] p-4">
            <div className="text-[11px] text-zinc-500">Follow-Ups Due (&gt;5d)</div>
            <div className="mt-1 text-xl font-bold text-amber-400">
              {stats.followup_required_count}
            </div>
          </div>
        </div>
      )}

      {/* Filter Tabs & Search */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5 bg-[#1A1A1E] p-1 rounded-xl border border-[#27272C]">
          {TYPE_TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveType(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                activeType === tab.id
                  ? "bg-cyan-500 text-zinc-950"
                  : "text-zinc-400 hover:text-white hover:bg-[#232329]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="h-4 w-4 text-zinc-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents..."
            className="w-full rounded-xl bg-[#1A1A1E] border border-[#27272C] pl-9 pr-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none"
          />
        </div>
      </div>

      {/* Documents Table */}
      <div className="rounded-2xl bg-[#1A1A1E] border border-[#27272C] overflow-hidden">
        {loading ? (
          <div className="p-8 text-xs text-zinc-400">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="p-10 text-center text-xs text-zinc-400">
            No documents found. Return to the{" "}
            <Link to="/" className="text-cyan-400 font-semibold underline">
              Document Hub
            </Link>{" "}
            to generate your first document.
          </div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="bg-[#141417] text-[11px] uppercase text-zinc-500 border-b border-[#27272C]">
              <tr>
                <th className="px-5 py-3">Document &amp; Type</th>
                <th className="px-5 py-3">Context / Client</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Value</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#232329]">
              {documents.map((doc) => {
                const badge = TYPE_BADGES[doc.doc_type] || TYPE_BADGES.proposal;
                const contextLabel = doc.client
                  ? `${doc.client.name}${doc.client.company ? ` (${doc.client.company})` : ""}`
                  : doc.metadata_json?.course_code ||
                    doc.metadata_json?.target_role ||
                    doc.metadata_json?.organization ||
                    "Standalone A4";
                const currencySym = getCurrencySymbol(doc.currency);

                return (
                  <tr key={doc.id} className="hover:bg-[#202026] transition">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded-md border px-2 py-0.5 text-[10px] font-bold ${badge.style}`}
                        >
                          {badge.label}
                        </span>
                        <span className="font-semibold text-zinc-100 text-sm">{doc.title}</span>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-zinc-400">{contextLabel}</td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold ${
                          STATUS_STYLES[doc.status]
                        }`}
                      >
                        {doc.status}
                      </span>
                      {doc.needs_followup && (
                        <div className="mt-1 flex items-center gap-1 text-[11px] text-amber-400">
                          <AlertTriangle className="h-3 w-3" />
                          Follow-up due ({doc.days_since_sent}d)
                        </div>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-right font-semibold text-zinc-200">
                      {doc.doc_type === "proposal"
                        ? `${currencySym}${Number(doc.total).toLocaleString()}`
                        : "—"}
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <Link
                        to={`/documents/${doc.id}/editor`}
                        className="inline-flex items-center gap-1 rounded-lg bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 px-2.5 py-1.5 text-xs font-semibold hover:bg-cyan-500/25"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                        Open A4
                      </Link>
                      <button
                        onClick={() => handleQuickPdf(doc)}
                        title="Export PDF"
                        className="p-1.5 text-zinc-400 hover:text-white"
                      >
                        <Download className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(doc)}
                        title="Delete"
                        className="p-1.5 text-zinc-400 hover:text-rose-400"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};