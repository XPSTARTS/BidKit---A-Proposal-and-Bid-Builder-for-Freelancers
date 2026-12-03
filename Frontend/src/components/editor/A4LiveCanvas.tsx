import React from "react";
import { Proposal, ProposalLiveTextPayload } from "../../types/api";
import { MermaidDiagram } from "./MermaidDiagram";

interface A4LiveCanvasProps {
  proposal: Proposal;
  ownerName: string;
  ownerEmail: string;
  onTextChange: (field: keyof ProposalLiveTextPayload, value: string) => void;
}

interface EditableTextProps {
  value: string;
  onCommit: (nextValue: string) => void;
  className?: string;
  multiline?: boolean;
}

const EditableText: React.FC<EditableTextProps> = ({
  value,
  onCommit,
  className = "",
  multiline = true,
}) => {
  const handleBlur = (e: React.FocusEvent<HTMLDivElement>) => {
    const next = e.currentTarget.innerText.trim();
    if (next && next !== value) {
      onCommit(next);
    } else if (!next) {
      e.currentTarget.innerText = value;
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (!multiline && e.key === "Enter") {
      e.preventDefault();
      e.currentTarget.blur();
    }
  };

  return (
    <div
      contentEditable
      suppressContentEditableWarning
      onBlur={handleBlur}
      onKeyDown={handleKeyDown}
      title="Click to edit text directly"
      className={`outline-none rounded px-1 -mx-1 transition hover:bg-cyan-500/10 focus:bg-cyan-500/10 focus:ring-1 focus:ring-cyan-500 cursor-text ${
        multiline ? "whitespace-pre-line" : ""
      } ${className}`}
    >
      {value}
    </div>
  );
};

export const A4LiveCanvas: React.FC<A4LiveCanvasProps> = ({
  proposal,
  ownerName,
  ownerEmail,
  onTextChange,
}) => {
  const accent = proposal.accent_color || "#0F172A";
  const slug = proposal.template.slug;
  const subtotal = Number(proposal.subtotal);
  const discount = Number(proposal.discount);
  const taxRate = Number(proposal.tax_rate);
  const taxable = Math.max(0, subtotal - discount);
  const taxAmount = Number((taxable * (taxRate / 100)).toFixed(2));
  const total = Number(proposal.total);
  const todayLabel = new Date().toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  const renderTemplateHeader = () => {
    if (slug === "midnight-neon") {
      return (
        <div
          className="rounded-md bg-[#0D0D1A] p-6 text-white"
          style={{ borderBottom: `4px solid ${accent}` }}
        >
          <span
            className="inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#0D0D1A]"
            style={{ backgroundColor: accent }}
          >
            Technical Proposal
          </span>
          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(val) => onTextChange("title", val)}
            className="mt-2 text-2xl font-bold text-white hover:bg-white/10 focus:bg-white/10"
          />
          <div className="mt-1.5 text-xs text-slate-400 select-none">
            Prepared for {proposal.client.name}
            {proposal.client.company ? ` (${proposal.client.company})` : ""} &bull; {todayLabel}
          </div>
        </div>
      );
    }

    if (slug === "editorial-atelier") {
      return (
        <div className="border-b border-dashed border-slate-300 pb-4">
          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(val) => onTextChange("title", val)}
            className="font-serif text-3xl text-slate-900"
          />
          <div className="mt-1.5 text-xs font-semibold select-none" style={{ color: accent }}>
            Client: {proposal.client.name}
            {proposal.client.company ? ` — ${proposal.client.company}` : ""} &bull; {todayLabel}
          </div>
        </div>
      );
    }

    if (slug === "agile-blueprint") {
      return (
        <div
          className="flex items-center justify-between border border-slate-300 bg-slate-50 p-4"
          style={{ borderLeft: `6px solid ${accent}` }}
        >
          <div className="flex-1 pr-4">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 select-none">
              Delivery &amp; Sprint Plan
            </div>
            <EditableText
              value={proposal.title}
              multiline={false}
              onCommit={(val) => onTextChange("title", val)}
              className="text-xl font-bold text-slate-900"
            />
            <div className="mt-0.5 text-xs text-slate-600 select-none">
              For {proposal.client.name}
              {proposal.client.company ? ` (${proposal.client.company})` : ""}
            </div>
          </div>
          <div
            className="rounded border px-2.5 py-1 text-xs font-bold shrink-0 select-none"
            style={{ borderColor: accent, color: accent }}
          >
            {todayLabel}
          </div>
        </div>
      );
    }

    if (slug === "consultancy-standard") {
      return (
        <div
          className="pb-4 text-center"
          style={{ borderBottom: `3px double ${accent}` }}
        >
          <div
            className="text-[10px] font-bold uppercase tracking-[0.18em] select-none"
            style={{ color: accent }}
          >
            Statement of Work &amp; Proposal
          </div>
          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(val) => onTextChange("title", val)}
            className="mt-1 text-2xl font-bold text-slate-900 text-center"
          />
          <div className="mt-1 text-xs text-slate-600 select-none">
            Submitted to {proposal.client.name}
            {proposal.client.company ? `, ${proposal.client.company}` : ""} | {todayLabel}
          </div>
        </div>
      );
    }

    // Default: executive-slate
    return (
      <div
        className="flex items-start justify-between border-b border-slate-300 pb-4 pt-3.5"
        style={{ borderTop: `6px solid ${accent}` }}
      >
        <div className="flex-1 pr-4">
          <div
            className="text-[10px] font-bold uppercase tracking-[0.14em] select-none"
            style={{ color: accent }}
          >
            Project Proposal
          </div>
          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(val) => onTextChange("title", val)}
            className="mt-1 text-2xl font-bold text-slate-900"
          />
        </div>
        <div className="text-right text-xs text-slate-600 shrink-0 space-y-0.5 select-none">
          <div>
            <strong>Client:</strong> {proposal.client.name}
          </div>
          {proposal.client.company && (
            <div>
              <strong>Company:</strong> {proposal.client.company}
            </div>
          )}
          <div>
            <strong>Date:</strong> {todayLabel}
          </div>
          <div>
            <strong>Status:</strong> {proposal.status}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div
      className="mx-auto w-[794px] min-h-[1123px] bg-white px-[68px] py-[64px] text-slate-800 shadow-xl border border-slate-200 text-[13.5px] leading-relaxed"
      style={
        slug === "editorial-atelier"
          ? { borderLeft: `12px solid ${accent}` }
          : undefined
      }
    >
      {renderTemplateHeader()}

      {/* Section 1: Scope */}
      <div className="mt-6">
        <h3
          className="text-xs font-bold uppercase tracking-wider mb-1.5 select-none"
          style={{ color: accent }}
        >
          1. Project Scope &amp; Objectives
        </h3>
        <EditableText
          value={proposal.scope}
          onCommit={(val) => onTextChange("scope", val)}
          className="text-slate-700"
        />
      </div>

      {/* Section 2: Deliverables */}
      <div className="mt-5">
        <h3
          className="text-xs font-bold uppercase tracking-wider mb-1.5 select-none"
          style={{ color: accent }}
        >
          2. Key Deliverables
        </h3>
        <EditableText
          value={proposal.deliverables}
          onCommit={(val) => onTextChange("deliverables", val)}
          className="text-slate-700"
        />
      </div>

      {/* Conditional Visual Blueprint (Only when Gatekeeper kept a visual) */}
      {proposal.visual_type !== "none" && proposal.diagram_code && (
        <div
          className="mt-5 rounded border border-slate-300 bg-slate-50 px-4 py-3"
          style={{ borderLeft: `4px solid ${accent}` }}
        >
          <div
            className="text-[11px] font-bold uppercase tracking-wider mb-2 select-none"
            style={{ color: accent }}
          >
            Architecture &amp; Workflow Blueprint ({proposal.visual_type.toUpperCase()})
          </div>
          {proposal.visual_type === "mermaid" ? (
            <MermaidDiagram code={proposal.diagram_code} />
          ) : (
            <pre className="font-mono text-[11px] leading-snug text-slate-800 overflow-x-auto whitespace-pre">
              {proposal.diagram_code}
            </pre>
          )}
        </div>
      )}

      {/* Section 3: Timeline */}
      <div className="mt-5">
        <h3
          className="text-xs font-bold uppercase tracking-wider mb-1.5 select-none"
          style={{ color: accent }}
        >
          3. Estimated Timeline
        </h3>
        <EditableText
          value={proposal.timeline}
          onCommit={(val) => onTextChange("timeline", val)}
          className="text-slate-700"
        />
      </div>

      {/* Section 4: Locked Backend-Computed Pricing Ledger */}
      <div className="mt-6 select-none">
        <h3
          className="text-xs font-bold uppercase tracking-wider mb-2"
          style={{ color: accent }}
        >
          4. Investment &amp; Pricing ({proposal.pricing_type === "hourly" ? "Hourly" : "Fixed"})
        </h3>
        <table className="w-full border-collapse text-xs">
          <thead>
            <tr style={{ backgroundColor: accent }} className="text-white">
              <th className="px-3 py-2 text-left font-semibold">Description</th>
              <th className="px-3 py-2 text-right font-semibold">
                {proposal.pricing_type === "hourly" ? "Hours" : "Qty"}
              </th>
              <th className="px-3 py-2 text-right font-semibold">
                {proposal.pricing_type === "hourly" ? "Rate ($)" : "Unit Price ($)"}
              </th>
              <th className="px-3 py-2 text-right font-semibold">Amount ($)</th>
            </tr>
          </thead>
          <tbody>
            {proposal.items.map((item, idx) => {
              const qty = Number(item.quantity);
              const price = Number(item.unit_price);
              return (
                <tr key={item.id ?? idx} className="border-b border-slate-200">
                  <td className="px-3 py-2 text-slate-800">
                    {item.description}
                    {item.milestone_date && (
                      <span className="ml-1.5 text-[11px] text-slate-500">
                        ({item.milestone_date})
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right">{qty.toFixed(2)}</td>
                  <td className="px-3 py-2 text-right">${price.toFixed(2)}</td>
                  <td className="px-3 py-2 text-right font-medium">
                    ${(qty * price).toFixed(2)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>

        <div className="ml-auto mt-3 w-64 space-y-1 text-xs">
          <div className="flex justify-between text-slate-600">
            <span>Subtotal</span>
            <span>${subtotal.toFixed(2)}</span>
          </div>
          {discount > 0 && (
            <div className="flex justify-between text-slate-600">
              <span>Discount</span>
              <span>-${discount.toFixed(2)}</span>
            </div>
          )}
          <div className="flex justify-between text-slate-600">
            <span>Tax ({taxRate.toFixed(2)}%)</span>
            <span>${taxAmount.toFixed(2)}</span>
          </div>
          <div
            className="flex justify-between border-t-2 pt-1.5 text-sm font-bold text-slate-900"
            style={{ borderColor: accent }}
          >
            <span>Total Investment</span>
            <span>${total.toFixed(2)}</span>
          </div>
        </div>
      </div>

      {/* Section 5: Terms */}
      <div className="mt-6">
        <h3
          className="text-xs font-bold uppercase tracking-wider mb-1.5 select-none"
          style={{ color: accent }}
        >
          5. Terms &amp; Conditions
        </h3>
        <EditableText
          value={proposal.terms}
          onCommit={(val) => onTextChange("terms", val)}
          className="text-slate-700"
        />
      </div>

      {/* Locked Footer Signoff */}
      <div className="mt-8 flex justify-between border-t border-slate-300 pt-3.5 text-[11px] text-slate-500 select-none">
        <div>
          Prepared by: <strong className="text-slate-700">{ownerName}</strong> ({ownerEmail})
        </div>
        <div>
          Prepared for: <strong className="text-slate-700">{proposal.client.name}</strong>
          {proposal.client.company ? ` — ${proposal.client.company}` : ""}
        </div>
      </div>
    </div>
  );
};