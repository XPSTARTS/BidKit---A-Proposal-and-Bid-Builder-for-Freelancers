import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Plus, Sparkles, Trash2 } from "lucide-react";
import { api, extractApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import {
  AIGenerateProposalResponse,
  Client,
  PricingType,
  Proposal,
  ProposalItem,
  Template,
  VisualMode,
  VisualType,
} from "../types/api";

export const ProposalBuilderPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { refreshUser } = useAuth();

  const [clients, setClients] = useState<Client[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loadingInit, setLoadingInit] = useState(true);

  // AI Studio controls
  const [brief, setBrief] = useState("");
  const [budgetHint, setBudgetHint] = useState("");
  const [visualMode, setVisualMode] = useState<VisualMode>("auto");
  const [generating, setGenerating] = useState(false);
  const [aiInsight, setAiInsight] = useState<{
    score: number;
    type: VisualType;
    reason: string;
    model: string;
  } | null>(null);

  // Proposal form fields
  const [clientId, setClientId] = useState<number>(0);
  const [templateId, setTemplateId] = useState<number>(0);
  const [accentColor, setAccentColor] = useState("#0F172A");
  const [title, setTitle] = useState("");
  const [scope, setScope] = useState("");
  const [deliverables, setDeliverables] = useState("");
  const [timeline, setTimeline] = useState("");
  const [terms, setTerms] = useState(
    "50% upfront upon acceptance, 50% upon final delivery and sign-off."
  );
  const [pricingType, setPricingType] = useState<PricingType>("fixed");
  const [taxRate, setTaxRate] = useState<number>(0);
  const [discount, setDiscount] = useState<number>(0);
  const [visualType, setVisualType] = useState<VisualType>("none");
  const [diagramCode, setDiagramCode] = useState<string>("");
  const [items, setItems] = useState<ProposalItem[]>([
    { description: "Core Implementation & Setup", quantity: 1, unit_price: 1000, milestone_date: "Week 2" },
  ]);

  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const [clientsRes, templatesRes] = await Promise.all([
          api.get<Client[]>("/clients"),
          api.get<Template[]>("/templates"),
        ]);
        setClients(clientsRes.data);
        setTemplates(templatesRes.data);

        const preselectedClient = Number(searchParams.get("clientId"));
        if (preselectedClient && clientsRes.data.some((c) => c.id === preselectedClient)) {
          setClientId(preselectedClient);
        } else if (clientsRes.data[0]) {
          setClientId(clientsRes.data[0].id);
        }

        if (templatesRes.data[0]) {
          setTemplateId(templatesRes.data[0].id);
          setAccentColor(templatesRes.data[0].default_accent_color);
        }
      } catch (err) {
        setError(extractApiError(err));
      } finally {
        setLoadingInit(false);
      }
    })();
  }, [searchParams]);

  const handleTemplateSelect = (tmpl: Template) => {
    setTemplateId(tmpl.id);
    setAccentColor(tmpl.default_accent_color);
  };

  const handleGenerateWithAI = async () => {
    if (brief.trim().length < 15) {
      setError("Enter at least 15 characters describing the client project brief.");
      return;
    }
    setError(null);
    setGenerating(true);
    try {
      const res = await api.post<AIGenerateProposalResponse>("/ai/generate-proposal", {
        project_brief: brief.trim(),
        pricing_type: pricingType,
        budget_hint: budgetHint.trim() || null,
        visual_mode: visualMode,
        save_as_draft: false,
      });

      const data = res.data;
      setTitle(data.title);
      setScope(data.scope);
      setDeliverables(data.deliverables);
      setTimeline(data.timeline);
      setTerms(data.terms);
      setVisualType(data.visual_type);
      setDiagramCode(data.diagram_code || "");
      setItems(
        data.suggested_items.map((it) => ({
          description: it.description,
          quantity: Number(it.quantity),
          unit_price: Number(it.unit_price),
          milestone_date: it.milestone_date || "",
        }))
      );
      setAiInsight({
        score: data.visual_necessity_score,
        type: data.visual_type,
        reason: data.visual_reason,
        model: data.model_used ?? "gemini",      });
      await refreshUser();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setGenerating(false);
    }
  };

  const updateItem = (idx: number, field: keyof ProposalItem, val: string | number) => {
    setItems((prev) =>
      prev.map((item, i) => (i === idx ? { ...item, [field]: val } : item))
    );
  };

  const addItem = () => {
    setItems((prev) => [
      ...prev,
      { description: "", quantity: 1, unit_price: 250, milestone_date: "" },
    ]);
  };

  const removeItem = (idx: number) => {
    if (items.length <= 1) return;
    setItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const estimatedSubtotal = items.reduce(
    (sum, it) => sum + Number(it.quantity || 0) * Number(it.unit_price || 0),
    0
  );

  const handleCreateProposal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!clientId || !templateId) {
      setError("Please select both a client and a proposal template.");
      return;
    }
    setError(null);
    setSaving(true);
    try {
      const res = await api.post<Proposal>("/proposals", {
        client_id: clientId,
        template_id: templateId,
        title,
        scope,
        deliverables,
        timeline,
        terms,
        accent_color: accentColor,
        visual_type: visualType,
        diagram_code: visualType === "none" ? null : diagramCode,
        pricing_type: pricingType,
        tax_rate: Number(taxRate),
        discount: Number(discount),
        items: items.map((it) => ({
          description: it.description,
          quantity: Number(it.quantity),
          unit_price: Number(it.unit_price),
          milestone_date: it.milestone_date || null,
        })),
      });
      navigate(`/proposals/${res.data.id}/editor`);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSaving(false);
    }
  };

  if (loadingInit) {
    return <div className="text-sm text-slate-500">Loading templates and clients...</div>;
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <Link
            to="/proposals"
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-slate-800 mb-1"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Proposals
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">Create New Proposal</h1>
        </div>
      </div>

      {clients.length === 0 && (
        <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 text-sm text-amber-900">
          You need at least one client record before creating a proposal.{" "}
          <Link to="/clients" className="font-bold underline">
            Add a client first &rarr;
          </Link>
        </div>
      )}

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* AI Proposal Studio Drawer */}
      <div className="rounded-2xl bg-obsidian text-white p-6 border border-slate-800 shadow-lg space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-cyan-400 font-bold text-sm">
            <Sparkles className="h-4 w-4" />
            AI Proposal Architect + Smart Visual Gatekeeper
          </div>
          <span className="text-xs text-slate-400">
            Adds Mermaid flowcharts or ASCII diagrams only when necessity score &ge; 7/10
          </span>
        </div>

        <textarea
          rows={3}
          value={brief}
          onChange={(e) => setBrief(e.target.value)}
          placeholder="Describe the client's project (e.g., Build a multi-vendor SaaS dashboard with React, FastAPI, PostgreSQL, and Stripe webhooks in 4 weeks)..."
          className="w-full rounded-xl bg-slate-900 border border-slate-700 p-3.5 text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
        />

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            type="text"
            value={budgetHint}
            onChange={(e) => setBudgetHint(e.target.value)}
            placeholder="Budget hint (e.g. ~$2,500 fixed)"
            className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white focus:border-cyan-400 focus:outline-none"
          />

          <select
            value={visualMode}
            onChange={(e) => setVisualMode(e.target.value as VisualMode)}
            className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white focus:border-cyan-400 focus:outline-none"
          >
            <option value="auto">Visuals: Smart Auto (Recommended)</option>
            <option value="mermaid">Visuals: Force Mermaid Flowchart</option>
            <option value="ascii">Visuals: Force ASCII Blueprint</option>
            <option value="none">Visuals: Text Only (No Diagram)</option>
          </select>

          <button
            type="button"
            onClick={handleGenerateWithAI}
            disabled={generating}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 text-obsidian font-bold text-xs px-4 py-2 hover:bg-cyan-400 transition disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {generating ? "Drafting with Gemini..." : "Generate Structured Draft"}
          </button>
        </div>

        {aiInsight && (
          <div className="rounded-lg bg-slate-900/90 border border-slate-800 px-4 py-2.5 text-xs flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-cyan-400 font-semibold">
                Visual Gatekeeper Score: {aiInsight.score}/10 ({aiInsight.type.toUpperCase()})
              </span>
              <span className="text-slate-300"> &mdash; {aiInsight.reason}</span>
            </div>
            <span className="text-[11px] text-slate-500">Model: {aiInsight.model}</span>
          </div>
        )}
      </div>

      {/* Main Proposal Form */}
      <form onSubmit={handleCreateProposal} className="space-y-6">
        {/* Client & Template Selection */}
        <div className="rounded-xl bg-white p-6 border border-slate-200 shadow-sm space-y-4">
          <h2 className="font-bold text-slate-900 text-sm">1. Client &amp; A4 Template Style</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Client *</label>
              <select
                required
                value={clientId}
                onChange={(e) => setClientId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value={0} disabled>
                  Select a client...
                </option>
                {clients.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} {c.company ? `(${c.company})` : ""}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Accent Color
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={accentColor}
                  onChange={(e) => setAccentColor(e.target.value)}
                  className="h-9 w-12 rounded border border-slate-300 cursor-pointer"
                />
                <input
                  type="text"
                  value={accentColor}
                  onChange={(e) => setAccentColor(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-mono uppercase"
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 pt-1">
            {templates.map((t) => {
              const selected = t.id === templateId;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => handleTemplateSelect(t)}
                  className={`text-left rounded-xl p-3 border transition ${
                    selected
                      ? "border-cyan-600 bg-cyan-50/50 ring-1 ring-cyan-600"
                      : "border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span
                      className="h-3 w-3 rounded-full"
                      style={{ backgroundColor: t.default_accent_color }}
                    />
                    <span className="text-[10px] font-semibold text-slate-400">A4</span>
                  </div>
                  <div className="text-xs font-bold text-slate-900">{t.name}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5 line-clamp-2">{t.category}</div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Narrative Content */}
        <div className="rounded-xl bg-white p-6 border border-slate-200 shadow-sm space-y-4">
          <h2 className="font-bold text-slate-900 text-sm">2. Proposal Content</h2>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Proposal Title *
            </label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Full-Stack E-Commerce Platform Development"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Project Scope &amp; Objectives *
              </label>
              <textarea
                rows={4}
                required
                value={scope}
                onChange={(e) => setScope(e.target.value)}
                className="w-full rounded-lg border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Key Deliverables *
              </label>
              <textarea
                rows={4}
                required
                value={deliverables}
                onChange={(e) => setDeliverables(e.target.value)}
                className="w-full rounded-lg border border-slate-300 p-3 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Estimated Timeline *
              </label>
              <textarea
                rows={3}
                required
                value={timeline}
                onChange={(e) => setTimeline(e.target.value)}
                className="w-full rounded-lg border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Terms &amp; Conditions *
              </label>
              <textarea
                rows={3}
                required
                value={terms}
                onChange={(e) => setTerms(e.target.value)}
                className="w-full rounded-lg border border-slate-300 p-3 text-sm"
              />
            </div>
          </div>

          {visualType !== "none" && (
            <div className="pt-2">
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs font-semibold text-slate-700">
                  Generated Blueprint ({visualType.toUpperCase()})
                </label>
                <button
                  type="button"
                  onClick={() => {
                    setVisualType("none");
                    setDiagramCode("");
                  }}
                  className="text-xs text-rose-600 hover:underline"
                >
                  Remove Visual
                </button>
              </div>
              <textarea
                rows={5}
                value={diagramCode}
                onChange={(e) => setDiagramCode(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-slate-50 p-3 font-mono text-xs"
              />
            </div>
          )}
        </div>

        {/* Pricing Engine Inputs */}
        <div className="rounded-xl bg-white p-6 border border-slate-200 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-bold text-slate-900 text-sm">
              3. Pricing Line Items (Backend Calculated)
            </h2>
            <div className="flex items-center gap-2">
              <select
                value={pricingType}
                onChange={(e) => setPricingType(e.target.value as PricingType)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold"
              >
                <option value="fixed">Fixed Price Model</option>
                <option value="hourly">Hourly Rate Model</option>
              </select>
              <button
                type="button"
                onClick={addItem}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-200"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Item
              </button>
            </div>
          </div>

          <div className="space-y-2.5">
            {items.map((item, idx) => (
              <div key={idx} className="grid grid-cols-12 gap-2 items-center">
                <input
                  type="text"
                  required
                  placeholder="Deliverable or work phase description"
                  value={item.description}
                  onChange={(e) => updateItem(idx, "description", e.target.value)}
                  className="col-span-5 rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  placeholder="Milestone (opt)"
                  value={item.milestone_date || ""}
                  onChange={(e) => updateItem(idx, "milestone_date", e.target.value)}
                  className="col-span-2 rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
                />
                <input
                  type="number"
                  step="0.5"
                  min="0.1"
                  required
                  placeholder={pricingType === "hourly" ? "Hours" : "Qty"}
                  value={item.quantity}
                  onChange={(e) => updateItem(idx, "quantity", Number(e.target.value))}
                  className="col-span-2 rounded-lg border border-slate-300 px-2.5 py-2 text-xs text-right"
                />
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  required
                  placeholder={pricingType === "hourly" ? "Rate" : "Price"}
                  value={item.unit_price}
                  onChange={(e) => updateItem(idx, "unit_price", Number(e.target.value))}
                  className="col-span-2 rounded-lg border border-slate-300 px-2.5 py-2 text-xs text-right"
                />
                <button
                  type="button"
                  onClick={() => removeItem(idx)}
                  disabled={items.length <= 1}
                  className="col-span-1 flex justify-center text-slate-400 hover:text-rose-600 disabled:opacity-30"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 pt-3 border-t border-slate-100">
            <div className="flex items-center gap-4">
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 mb-0.5">
                  Discount ($)
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={discount}
                  onChange={(e) => setDiscount(Number(e.target.value))}
                  className="w-28 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 mb-0.5">
                  Tax Rate (%)
                </label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  step="0.1"
                  value={taxRate}
                  onChange={(e) => setTaxRate(Number(e.target.value))}
                  className="w-24 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                />
              </div>
            </div>

            <div className="text-right">
              <div className="text-xs text-slate-500">Estimated Subtotal</div>
              <div className="text-lg font-bold text-slate-900">
                ${estimatedSubtotal.toFixed(2)}
              </div>
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-3">
          <Link
            to="/proposals"
            className="rounded-lg border border-slate-300 px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={saving || clients.length === 0}
            className="rounded-lg bg-obsidian text-white px-6 py-2.5 text-sm font-semibold hover:bg-slate-800 transition disabled:opacity-50"
          >
            {saving ? "Creating Proposal..." : "Save & Open Live A4 Editor"}
          </button>
        </div>
      </form>
    </div>
  );
};