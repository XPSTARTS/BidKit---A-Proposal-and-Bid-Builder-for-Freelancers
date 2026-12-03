import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Check,
  Download,
  Mail,
  RefreshCw,
  Save,
  Trash2,
} from "lucide-react";
import { api, extractApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { A4LiveCanvas } from "../components/editor/A4LiveCanvas";
import {
  EmailDraftResponse,
  Proposal,
  ProposalLiveTextPayload,
  ProposalStatus,
  Template,
} from "../types/api";

const NEXT_STATUS_OPTIONS: Record<ProposalStatus, ProposalStatus[]> = {
  Draft: ["Exported"],
  Exported: ["Draft", "Sent"],
  Sent: ["Won", "Lost"],
  Won: [],
  Lost: [],
};

export const ProposalEditorPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user, refreshUser } = useAuth();

  const [proposal, setProposal] = useState<Proposal | null>(null);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(true);
  const [savingText, setSavingText] = useState(false);
  const [savedToast, setSavedToast] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [regenVisualLoading, setRegenVisualLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [propRes, tmplRes] = await Promise.all([
        api.get<Proposal>(`/proposals/${id}`),
        api.get<Template[]>("/templates"),
      ]);
      setProposal(propRes.data);
      setTemplates(tmplRes.data);
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const showNotice = (msg: string) => {
    setSavedToast(msg);
    setTimeout(() => setSavedToast(null), 3500);
  };

  // Text-only inline commit -> PATCH /proposals/{id}/live-text
  const handleLiveTextCommit = async (
    field: keyof ProposalLiveTextPayload,
    value: string
  ) => {
    if (!proposal) return;
    setSavingText(true);
    try {
      const res = await api.patch<Proposal>(`/proposals/${proposal.id}/live-text`, {
        [field]: value,
      });
      setProposal(res.data);
      showNotice("Live text synced");
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setSavingText(false);
    }
  };

  const handleTemplateOrColorChange = async (templateId: number, accentColor: string) => {
    if (!proposal) return;
    try {
      const res = await api.patch<Proposal>(`/proposals/${proposal.id}`, {
        template_id: templateId,
        accent_color: accentColor,
      });
      setProposal(res.data);
      showNotice("Template style updated");
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleRegenerateVisual = async (preferredType: "auto" | "mermaid" | "ascii") => {
    if (!proposal) return;
    setRegenVisualLoading(true);
    try {
      await api.post("/ai/regenerate-visual", {
        title: proposal.title,
        scope: proposal.scope,
        deliverables: proposal.deliverables,
        preferred_type: preferredType,
        proposal_id: proposal.id,
      });
      await Promise.all([loadData(), refreshUser()]);
      showNotice("Visual blueprint updated");
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setRegenVisualLoading(false);
    }
  };

  const handleRemoveVisual = async () => {
    if (!proposal) return;
    try {
      const res = await api.patch<Proposal>(`/proposals/${proposal.id}`, {
        visual_type: "none",
        diagram_code: null,
      });
      setProposal(res.data);
      showNotice("Visual removed");
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleExportPdf = async () => {
    if (!proposal) return;
    setExporting(true);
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
      await loadData();
      showNotice("PDF exported & downloaded");
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setExporting(false);
    }
  };

  const handleStatusChange = async (nextStatus: ProposalStatus) => {
    if (!proposal) return;
    try {
      const res = await api.post<Proposal>(`/proposals/${proposal.id}/status`, {
        status: nextStatus,
      });
      setProposal(res.data);
      showNotice(`Status updated to ${nextStatus}`);
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleEmailDraft = async () => {
    if (!proposal) return;
    try {
      const res = await api.get<EmailDraftResponse>(`/proposals/${proposal.id}/email-draft`);
      window.location.href = res.data.mailto_url;
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  if (loading || !proposal || !user) {
    return <div className="text-sm text-slate-500">Loading Live A4 Studio...</div>;
  }

  const nextStatuses = NEXT_STATUS_OPTIONS[proposal.status] || [];

  return (
    <div className="space-y-4">
      {/* Top Action Bar */}
      <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/proposals"
            className="p-2 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
            title="Back to Proposals"
          >
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-bold text-slate-900 text-base">Live A4 PDF View &amp; Text Editor</h1>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                {proposal.status}
              </span>
              {savingText && (
                <span className="text-xs text-cyan-600 flex items-center gap-1">
                  <Save className="h-3 w-3 animate-pulse" />
                  Saving...
                </span>
              )}
              {savedToast && (
                <span className="text-xs text-emerald-600 font-medium flex items-center gap-1">
                  <Check className="h-3.5 w-3.5" />
                  {savedToast}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500">
              Click any text block directly on the A4 sheet to edit wording. Layout &amp; pricing are locked.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {nextStatuses.map((st) => (
            <button
              key={st}
              onClick={() => handleStatusChange(st)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Mark as {st}
            </button>
          ))}

          <button
            onClick={handleEmailDraft}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Mail className="h-3.5 w-3.5" />
            Email Draft
          </button>

          <button
            onClick={handleExportPdf}
            disabled={exporting}
            className="inline-flex items-center gap-1.5 rounded-lg bg-obsidian text-white px-4 py-2 text-xs font-bold hover:bg-slate-800 transition disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5 text-cyan-400" />
            {exporting ? "Rendering PDF..." : "Export PDF"}
          </button>
        </div>
      </div>

      {/* Workspace Split: Inspector Controls + A4 Live Paper */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Left Controls */}
        <div className="xl:col-span-3 space-y-4">
          <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-sm space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Template &amp; Accent
            </h2>
            <select
              value={proposal.template_id}
              onChange={(e) =>
                handleTemplateOrColorChange(Number(e.target.value), proposal.accent_color)
              }
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-medium"
            >
              {templates.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>

            <div className="flex items-center justify-between pt-1">
              <span className="text-xs text-slate-600">Accent Color</span>
              <input
                type="color"
                value={proposal.accent_color}
                onChange={(e) =>
                  handleTemplateOrColorChange(proposal.template_id, e.target.value)
                }
                className="h-7 w-12 rounded border border-slate-300 cursor-pointer"
              />
            </div>
          </div>

          <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Visual Blueprint
              </h2>
              <span className="text-[11px] font-semibold text-cyan-700 uppercase">
                {proposal.visual_type}
              </span>
            </div>

            {proposal.visual_type !== "none" && proposal.diagram_code && (
              <div>
                <label className="block text-[11px] text-slate-500 mb-1">
                  Diagram Source (Text-Only Edit)
                </label>
                <textarea
                  rows={6}
                  defaultValue={proposal.diagram_code}
                  onBlur={(e) => {
                    const next = e.target.value.trim();
                    if (next && next !== proposal.diagram_code) {
                      handleLiveTextCommit("diagram_code", next);
                    }
                  }}
                  className="w-full rounded-lg border border-slate-300 bg-slate-50 p-2 font-mono text-[11px]"
                />
              </div>
            )}

            <div className="grid grid-cols-2 gap-1.5">
              <button
                type="button"
                disabled={regenVisualLoading}
                onClick={() => handleRegenerateVisual("mermaid")}
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1.5 text-[11px] font-semibold text-slate-800 hover:bg-slate-200 disabled:opacity-50"
              >
                <RefreshCw className={`h-3 w-3 ${regenVisualLoading ? "animate-spin" : ""}`} />
                Mermaid
              </button>
              <button
                type="button"
                disabled={regenVisualLoading}
                onClick={() => handleRegenerateVisual("ascii")}
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1.5 text-[11px] font-semibold text-slate-800 hover:bg-slate-200 disabled:opacity-50"
              >
                <RefreshCw className={`h-3 w-3 ${regenVisualLoading ? "animate-spin" : ""}`} />
                ASCII
              </button>
            </div>

            {proposal.visual_type !== "none" && (
              <button
                type="button"
                onClick={handleRemoveVisual}
                className="w-full inline-flex items-center justify-center gap-1 rounded-lg border border-rose-200 text-rose-600 py-1.5 text-xs font-semibold hover:bg-rose-50"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Remove Visual
              </button>
            )}
          </div>
        </div>

        {/* Right Live A4 Document Canvas */}
        <div className="xl:col-span-9 overflow-x-auto pb-8">
          <A4LiveCanvas
            proposal={proposal}
            ownerName={user.name}
            ownerEmail={user.email}
            onTextChange={handleLiveTextCommit}
          />
        </div>
      </div>
    </div>
  );
};