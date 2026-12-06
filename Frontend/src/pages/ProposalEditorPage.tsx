import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Download,
  Mail,
  RefreshCw,
  Send,
  Sparkles,
  Workflow,
  XCircle,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { api, extractApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { A4LiveCanvas } from "../components/editor/A4LiveCanvas";
import {
  DiagramStyle,
  EmailDraftResponse,
  Proposal,
  ProposalLiveTextPayload,
  ProposalStatus,
} from "../types/api";

export const ProposalEditorPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user, refreshUser } = useAuth();

  const [proposal, setProposal] = useState<Proposal | null>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [renderedSvg, setRenderedSvg] = useState<string>("");
  const [zoom, setZoom] = useState<number>(90);

  // Diagram inspector state
  const [diagramStyle, setDiagramStyle] = useState<DiagramStyle>("auto");
  const [diagramPrompt, setDiagramPrompt] = useState("");
  const [regeneratingDiagram, setRegeneratingDiagram] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const loadDocument = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    try {
      const res = await api.get<Proposal>(`/documents/${id}`);
      setProposal(res.data);
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadDocument();
  }, [loadDocument]);

  const handleSaveLiveText = async (payload: ProposalLiveTextPayload) => {
    if (!proposal) return;
    try {
      const res = await api.patch<Proposal>(`/documents/${proposal.id}/live-text`, payload);
      setProposal(res.data);
      setStatusMessage("Saved to A4 document");
      setTimeout(() => setStatusMessage(null), 2000);
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleExportPdf = async () => {
    if (!proposal) return;
    setExporting(true);
    try {
      const res = await api.post(
        `/documents/${proposal.id}/export-pdf`,
        { rendered_svg: renderedSvg || null },
        { responseType: "blob" }
      );
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = `${proposal.doc_type}_${proposal.title.replace(/[^a-zA-Z0-9_-]+/g, "_")}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      await loadDocument();
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setExporting(false);
    }
  };

  const handleTransitionStatus = async (nextStatus: ProposalStatus) => {
    if (!proposal) return;
    try {
      const res = await api.post<Proposal>(`/documents/${proposal.id}/status`, {
        status: nextStatus,
      });
      setProposal(res.data);
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleOpenEmailDraft = async () => {
    if (!proposal) return;
    try {
      const res = await api.get<EmailDraftResponse>(`/documents/${proposal.id}/email-draft`);
      window.location.href = res.data.mailto_url;
    } catch (err) {
      alert(extractApiError(err));
    }
  };

  const handleRegenerateDiagram = async () => {
    if (!proposal) return;
    setRegeneratingDiagram(true);
    try {
      const res = await api.post<{
        visual_type: "none" | "mermaid" | "ascii";
        diagram_code: string | null;
      }>("/ai/regenerate-visual", {
        doc_type: proposal.doc_type,
        title: proposal.title,
        scope: proposal.scope,
        deliverables: proposal.deliverables,
        timeline: proposal.timeline,
        visual_mode: "mermaid",
        diagram_style: diagramStyle,
        current_diagram_code: proposal.diagram_code,
        instructions: diagramPrompt.trim() || null,
      });

      const updated = await api.patch<Proposal>(`/documents/${proposal.id}`, {
        visual_type: res.data.visual_type,
        diagram_code: res.data.diagram_code,
      });
      setProposal(updated.data);
      setDiagramPrompt("");
      await refreshUser();
    } catch (err) {
      alert(extractApiError(err));
    } finally {
      setRegeneratingDiagram(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-xs text-zinc-400">Loading A4 studio canvas...</div>;
  }

  if (!proposal) {
    return <div className="p-8 text-xs text-rose-400">Document not found.</div>;
  }

  return (
    <div className="space-y-5">
      {/* Top Studio Control Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-[#1A1A1E] border border-[#27272C] px-4 py-3">
        <div className="flex items-center gap-3">
          <Link
            to="/documents"
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#232329] hover:bg-[#2C2C34] px-3 py-1.5 text-xs font-medium text-zinc-300 transition"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Library
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                {proposal.doc_type.replace("_", " ")}
              </span>
              <span className="text-xs text-zinc-400">Status: {proposal.status}</span>
              {statusMessage && (
                <span className="text-xs text-emerald-400 font-medium">&bull; {statusMessage}</span>
              )}
            </div>
          </div>
        </div>

        {/* Zoom & Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1 rounded-lg bg-[#121215] border border-[#2A2A30] px-2 py-1 text-xs text-zinc-300">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(70, z - 10))}
              className="p-1 hover:text-white"
              title="Zoom out"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <span className="w-10 text-center font-mono text-[11px]">{zoom}%</span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(110, z + 10))}
              className="p-1 hover:text-white"
              title="Zoom in"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
          </div>

          {proposal.doc_type === "proposal" && proposal.status === "Exported" && (
            <button
              type="button"
              onClick={() => handleTransitionStatus("Sent")}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 border border-amber-500/40 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/30"
            >
              <Send className="h-3.5 w-3.5" />
              Mark Sent
            </button>
          )}

          {proposal.doc_type === "proposal" && proposal.status === "Sent" && (
            <>
              <button
                type="button"
                onClick={handleOpenEmailDraft}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#232329] hover:bg-[#2C2C34] px-3 py-1.5 text-xs font-semibold text-zinc-200"
              >
                <Mail className="h-3.5 w-3.5" />
                Email Draft
              </button>
              <button
                type="button"
                onClick={() => handleTransitionStatus("Won")}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500/20 border border-emerald-500/40 px-3 py-1.5 text-xs font-semibold text-emerald-300"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                Won
              </button>
              <button
                type="button"
                onClick={() => handleTransitionStatus("Lost")}
                className="inline-flex items-center gap-1.5 rounded-lg bg-rose-500/20 border border-rose-500/40 px-3 py-1.5 text-xs font-semibold text-rose-300"
              >
                <XCircle className="h-3.5 w-3.5" />
                Lost
              </button>
            </>
          )}

          <button
            type="button"
            onClick={handleExportPdf}
            disabled={exporting}
            className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-zinc-950 font-bold text-xs px-4 py-2 transition disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5" />
            {exporting ? "Rendering Vector PDF..." : "Export A4 PDF"}
          </button>
        </div>
      </div>

      {/* Main Studio Workspace: A4 Canvas + Diagram Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-[1fr_290px] gap-6 items-start">
        <div className="overflow-x-auto pb-8">
          <div
            style={{
              transform: `scale(${zoom / 100})`,
              transformOrigin: "top center",
            }}
          >
            <A4LiveCanvas
              proposal={proposal}
              ownerName={user?.name || "Author"}
              onSaveLiveText={handleSaveLiveText}
              onSvgRendered={setRenderedSvg}
            />
          </div>
        </div>

        {/* Right AI Diagram & Style Sidebar */}
        <aside className="rounded-2xl bg-[#1A1A1E] border border-[#27272C] p-4 space-y-4">
          <div className="flex items-center gap-2 text-xs font-bold text-white">
            <Workflow className="h-4 w-4 text-violet-400" />
            <span>Vector Diagram Engine</span>
          </div>
          <p className="text-[11px] text-zinc-400 leading-relaxed">
            Click any text block directly on the A4 sheet to edit inline. Use the controls below to
            generate or upgrade the embedded vector diagram.
          </p>

          <div className="space-y-2">
            <label className="block text-[11px] font-medium text-zinc-400">Diagram Type</label>
            <select
              value={diagramStyle}
              onChange={(e) => setDiagramStyle(e.target.value as DiagramStyle)}
              className="w-full rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 focus:border-violet-500 focus:outline-none"
            >
              <option value="auto">Smart Auto</option>
              <option value="flowchart">Flowchart (Rich Shapes)</option>
              <option value="sequence">Sequence Diagram</option>
              <option value="er">ER Database Schema</option>
              <option value="gantt">Gantt Milestone Chart</option>
            </select>
          </div>

          <div className="space-y-2">
            <label className="block text-[11px] font-medium text-zinc-400">
              Diagram Instructions (optional)
            </label>
            <textarea
              rows={3}
              value={diagramPrompt}
              onChange={(e) => setDiagramPrompt(e.target.value)}
              placeholder="e.g. Show JWT authentication flow with Redis cache and PostgreSQL..."
              className="w-full rounded-lg bg-[#121215] border border-[#2A2A30] p-2.5 text-xs text-zinc-100 placeholder-zinc-600 focus:border-violet-500 focus:outline-none"
            />
          </div>

          <button
            type="button"
            onClick={handleRegenerateDiagram}
            disabled={regeneratingDiagram}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-violet-500 hover:bg-violet-400 text-zinc-950 font-bold text-xs py-2.5 transition disabled:opacity-50"
          >
            {regeneratingDiagram ? (
              <>
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                Generating Diagram...
              </>
            ) : (
              <>
                <Sparkles className="h-3.5 w-3.5" />
                Generate / Upgrade Diagram
              </>
            )}
          </button>
        </aside>
      </div>
    </div>
  );
};