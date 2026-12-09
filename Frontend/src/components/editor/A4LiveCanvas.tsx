import React, { useState } from "react";
import { Proposal, ProposalLiveTextPayload } from "../../types/api";
import { getCurrencySymbol } from "../../utils/currency";
import { MermaidRenderer } from "./MermaidDiagram";

interface A4LiveCanvasProps {
  proposal: Proposal;
  ownerName: string;
  onSaveLiveText: (payload: ProposalLiveTextPayload) => Promise<void>;
  onSvgRendered?: (svg: string) => void;
}

interface EditableTextProps {
  value: string;
  onCommit: (nextValue: string) => Promise<void>;
  multiline?: boolean;
  className?: string;
  placeholder?: string;
}

const EditableText: React.FC<EditableTextProps> = ({
  value,
  onCommit,
  multiline = true,
  className = "",
  placeholder = "Click to edit...",
}) => {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(value);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    setEditing(false);
    const trimmed = draft.trim();
    if (!trimmed || trimmed === value.trim()) {
      setDraft(value);
      return;
    }
    setSaving(true);
    try {
      await onCommit(trimmed);
    } finally {
      setSaving(false);
    }
  };

  if (editing) {
    return multiline ? (
      <textarea
        autoFocus
        rows={Math.max(3, draft.split("\n").length + 1)}
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={handleSave}
        onKeyDown={(e) => {
          if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
            e.preventDefault();
            handleSave();
          }
        }}
        className={`w-full rounded border border-cyan-500 bg-cyan-50/40 p-2 text-slate-900 focus:outline-none ${className}`}
      />
    ) : (
      <input
        autoFocus
        type="text"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={handleSave}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            handleSave();
          }
        }}
        className={`w-full rounded border border-cyan-500 bg-cyan-50/40 px-2 py-1 text-slate-900 focus:outline-none ${className}`}
      />
    );
  }

  return (
    <div
      onClick={() => {
        setDraft(value);
        setEditing(true);
      }}
      title="Click to edit text inline"
      className={`group relative cursor-text rounded px-1 -mx-1 transition hover:bg-sky-50/80 hover:ring-1 hover:ring-sky-300 ${
        saving ? "opacity-60" : ""
      } ${className}`}
    >
      {value ? (
        <div className="whitespace-pre-line">{value}</div>
      ) : (
        <span className="italic text-slate-400">{placeholder}</span>
      )}
    </div>
  );
};

export const A4LiveCanvas: React.FC<A4LiveCanvasProps> = ({
  proposal,
  ownerName,
  onSaveLiveText,
  onSvgRendered,
}) => {
  const accent = proposal.accent_color || "#0F172A";
  const meta = proposal.metadata_json || {};
  const todayLabel = new Date(proposal.created_at).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

  // Currency symbol derived from persisted proposal.currency (falls back to "$")
  const currencySym = getCurrencySymbol(proposal.currency);

  const renderDiagramSection = (caption: string) => {
    if (proposal.visual_type === "none" || !proposal.diagram_code) return null;
    return (
      <div
        className="my-5 rounded-lg border border-slate-200 bg-white p-4"
        style={{ borderLeftWidth: "4px", borderLeftColor: accent }}
      >
        <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-3">
          {caption}
        </div>
        {proposal.visual_type === "mermaid" ? (
          <MermaidRenderer
            code={proposal.diagram_code}
            accentColor={accent}
            onSvgRendered={onSvgRendered}
          />
        ) : (
          <pre className="whitespace-pre-wrap font-mono text-xs bg-slate-50 p-3 rounded text-slate-800">
            {proposal.diagram_code}
          </pre>
        )}
      </div>
    );
  };

  // =========================================================================
  // 1. ACADEMIC ASSIGNMENT A4 SHEET
  // =========================================================================
  if (proposal.doc_type === "assignment") {
    const keywords = Array.isArray(meta.keywords) ? (meta.keywords as string[]) : [];

    // =======================================================================
    // 1A. QOUMI TEMPLATE (ASSIGNMENT ONLY • CONSOLAS • WHITE CANVAS)
    // =======================================================================
    if (meta.assignment_template === "qoumi") {
      return (
        <div
          className="space-y-8 mx-auto"
          style={{ fontFamily: "'Consolas', 'DejaVu Sans Mono', monospace" }}
        >
          {/* PAGE 1: QOUMI COVER & RUBRIC SHEET */}
          <div className="w-[794px] min-h-[1123px] bg-white text-slate-900 shadow-2xl p-2 mx-auto">
            <div className="relative w-full min-h-[1105px] border-2 border-slate-700 p-1">
              <div className="relative w-full min-h-[1095px] border border-slate-500 pl-36 pr-10 py-8 overflow-hidden">
                {/* Left Sweeping Wave Lines */}
                <svg
                  className="absolute top-0 left-0 h-full w-40 pointer-events-none"
                  viewBox="0 0 160 800"
                  preserveAspectRatio="none"
                >
                  <defs>
                    <linearGradient id="qoumiCanvasWave" x1="0%" y1="0%" x2="0%" y2="100%">
                      <stop offset="0%" stopColor="#0284c7" />
                      <stop offset="52%" stopColor="#3b82f6" />
                      <stop offset="100%" stopColor="#9333ea" />
                    </linearGradient>
                  </defs>
                  {Array.from({ length: 18 }).map((_, i) => (
                    <path
                      key={i}
                      d={`M ${-15 + i * 4} 0 C ${145 - i * 3} 180, ${-25 + i * 4} 380, ${115 - i * 2} 560 C ${155 - i * 3} 680, ${35 + i * 3} 750, ${10 + i * 3} 800`}
                      fill="none"
                      stroke="url(#qoumiCanvasWave)"
                      strokeWidth="1.35"
                      strokeOpacity="0.72"
                    />
                  ))}
                </svg>

                {/* Top-Right Diagonal Accent Lines */}
                <svg
                  className="absolute top-0 right-0 w-48 h-36 pointer-events-none"
                  viewBox="0 0 200 140"
                  preserveAspectRatio="none"
                >
                  {Array.from({ length: 14 }).map((_, i) => (
                    <line
                      key={i}
                      x1={25 + i * 12}
                      y1={0}
                      x2={200}
                      y2={125 - i * 8}
                      stroke="#0284c7"
                      strokeWidth="1.4"
                      strokeOpacity="0.68"
                    />
                  ))}
                </svg>

                <div className="relative z-10">
                  {/* Permanent Geometric Emblem */}
                  <div className="flex justify-center mb-4">
                    <div className="h-20 w-20 rounded-full border-[3px] border-sky-600 bg-gradient-to-br from-sky-50 via-sky-100 to-violet-100 p-1.5 flex items-center justify-center">
                      <div className="h-full w-full rounded-full border-2 border-indigo-900 bg-white flex items-center justify-center">
                        <div className="h-8 w-8 rotate-45 border-2 border-sky-600 bg-gradient-to-br from-sky-600 to-violet-700 flex items-center justify-center">
                          <div className="h-3 w-3 rounded-full bg-white border-2 border-sky-300" />
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Optional University & Department Header */}
                  {(meta.university_name || meta.department) && (
                    <div className="text-center mb-6">
                      {meta.university_name && (
                        <div className="text-xl font-bold text-slate-900">
                          {String(meta.university_name)}
                        </div>
                      )}
                      {meta.department && (
                        <div className="text-base font-bold text-slate-800 mt-0.5">
                          {String(meta.department)}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Subject / Course & Instructor */}
                  <div className="space-y-2 mb-4">
                    <div className="text-base font-bold text-slate-900">
                      {meta.course_code ? `${String(meta.course_code)}: ` : ""}
                      {String(meta.course_title || proposal.title)}
                      {meta.semester ? ` (${String(meta.semester)})` : ""}
                    </div>
                    <div className="text-sm text-slate-900">
                      <strong>Instructor:</strong>{" "}
                      {String(meta.instructor_name || "Course Instructor")}
                    </div>
                  </div>

                  <hr className="border-0 h-1 bg-sky-400 my-3.5 w-[94%]" />

                  {/* Student & Enrollment */}
                  <div className="space-y-1.5 text-sm text-slate-900">
                    <div>
                      <strong>Student:</strong> {String(meta.student_name || ownerName)}
                      {meta.partner_name ? `, ${String(meta.partner_name)}` : ""}
                    </div>
                    <div>
                      <strong>Enrollment:</strong> {String(meta.enrollment_id || "—")}
                      {meta.partner_id ? `, ${String(meta.partner_id)}` : ""}
                    </div>
                  </div>

                  <hr className="border-0 h-1 bg-sky-400 my-3.5 w-[94%]" />

                  {/* Assignment / Lab Title & Date */}
                  <div className="space-y-1.5 text-sm text-slate-900">
                    <div>
                      <strong>{String(meta.deliverable_label || "Assignment / Lab")}:</strong>{" "}
                      {proposal.title}
                    </div>
                    <div>
                      <strong>Date:</strong> {String(meta.submission_date || todayLabel)}
                    </div>
                  </div>

                  <hr className="border-0 h-1 bg-sky-400 my-3.5 w-[94%]" />

                  {/* Evaluation Marks Table */}
                  <table className="w-[94%] border-collapse text-xs text-center my-5">
                    <thead>
                      <tr className="bg-slate-50">
                        <th rowSpan={2} className="border border-slate-900 px-2 py-1.5 w-[14%]">
                          Task<br />No:
                        </th>
                        <th colSpan={2} className="border border-slate-900 px-2 py-1.5 w-[34%]">
                          Task Wise Marks
                        </th>
                        <th colSpan={2} className="border border-slate-900 px-2 py-1.5 w-[34%]">
                          Documentation<br />Marks
                        </th>
                        <th rowSpan={2} className="border border-slate-900 px-2 py-1.5 w-[18%]">
                          Total<br />Marks<br />(25)
                        </th>
                      </tr>
                      <tr className="bg-slate-50">
                        <th className="border border-slate-900 px-2 py-1">Assigned</th>
                        <th className="border border-slate-900 px-2 py-1">Obtained</th>
                        <th className="border border-slate-900 px-2 py-1">Assigned</th>
                        <th className="border border-slate-900 px-2 py-1">Obtained</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[1, 2, 3, 4, 5].map((taskNo) => (
                        <tr key={taskNo}>
                          <td className="border border-slate-900 py-1.5">{taskNo}</td>
                          <td className="border border-slate-900 py-1.5">5</td>
                          <td className="border border-slate-900 py-1.5"></td>
                          {taskNo === 1 && (
                            <>
                              <td rowSpan={5} className="border border-slate-900"></td>
                              <td rowSpan={5} className="border border-slate-900"></td>
                              <td rowSpan={5} className="border border-slate-900"></td>
                            </>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {/* Comments & Signature Box */}
                  <div className="relative w-[94%] h-28 border border-slate-900 bg-white p-3 mt-4">
                    <div className="text-sm font-bold text-slate-900">Comments:</div>
                    <div className="absolute right-4 bottom-3 text-sm font-bold text-slate-900">
                      Signature
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* PAGE 2+: QOUMI CONTENT PAGES */}
          <div className="w-[794px] min-h-[1123px] bg-white text-slate-900 shadow-2xl px-14 py-12 mx-auto">
            <div className="border-b-4 border-sky-400 pb-3 mb-5">
              <EditableText
                value={proposal.title}
                multiline={false}
                onCommit={(title) => onSaveLiveText({ title })}
                className="text-xl font-bold text-slate-900"
              />
            </div>

            {meta.abstract && (
              <div className="border border-slate-200 border-l-4 border-l-sky-400 bg-slate-50 p-3.5 mb-5 text-xs leading-relaxed">
                <div className="text-[10px] font-bold uppercase tracking-wider text-sky-700 mb-1">
                  Abstract
                </div>
                <EditableText
                  value={String(meta.abstract)}
                  onCommit={(abstract) =>
                    onSaveLiveText({ metadata_json: { ...meta, abstract } })
                  }
                />
                {keywords.length > 0 && (
                  <div className="mt-2 text-[11px] text-slate-600">
                    <strong>Keywords:</strong> {keywords.join(", ")}
                  </div>
                )}
              </div>
            )}

            <div className="space-y-5 text-[13px] leading-relaxed">
              <section>
                <h2 className="text-sm font-bold uppercase tracking-wide text-sky-700 border-b border-sky-200 pb-1 mb-2">
                  1. Problem Statement &amp; Objectives
                </h2>
                <EditableText
                  value={proposal.scope}
                  onCommit={(scope) => onSaveLiveText({ scope })}
                />
              </section>

              <section>
                <h2 className="text-sm font-bold uppercase tracking-wide text-sky-700 border-b border-sky-200 pb-1 mb-2">
                  2. Methodology &amp; System Design
                </h2>
                <EditableText
                  value={proposal.deliverables}
                  onCommit={(deliverables) => onSaveLiveText({ deliverables })}
                />
              </section>

              {renderDiagramSection("Figure 1 — System & Algorithmic Architecture")}

              <section>
                <h2 className="text-sm font-bold uppercase tracking-wide text-sky-700 border-b border-sky-200 pb-1 mb-2">
                  3. Implementation &amp; Results Analysis
                </h2>
                <EditableText
                  value={proposal.timeline}
                  onCommit={(timeline) => onSaveLiveText({ timeline })}
                />
              </section>

              <section>
                <h2 className="text-sm font-bold uppercase tracking-wide text-sky-700 border-b border-sky-200 pb-1 mb-2">
                  4. Conclusion &amp; References
                </h2>
                <EditableText
                  value={proposal.terms}
                  onCommit={(terms) => onSaveLiveText({ terms })}
                />
              </section>
            </div>
          </div>
        </div>
      );
    }

    // =======================================================================
    // 1B. STANDARD ACADEMIC TEMPLATE (existing v2 layout)
    // =======================================================================
    return (
      <div className="w-[794px] min-h-[1123px] bg-white text-slate-900 shadow-2xl px-14 py-12 mx-auto">
        <div className="border-b-2 pb-4 mb-5" style={{ borderColor: accent }}>
          <span
            className="inline-block rounded px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-white mb-2"
            style={{ backgroundColor: accent }}
          >
            {String(meta.course_code || "COURSEWORK")}
            {meta.course_title ? ` — ${String(meta.course_title)}` : ""}
          </span>

          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(title) => onSaveLiveText({ title })}
            className="text-2xl font-bold text-slate-900 leading-snug"
          />

          <table className="w-full border-collapse mt-3 text-xs">
            <tbody>
              <tr>
                <td className="border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-semibold text-slate-600 w-28">
                  Submitted By
                </td>
                <td className="border border-slate-200 px-2.5 py-1.5 text-slate-800">
                  {String(meta.student_name || ownerName)}
                  {meta.enrollment_id ? ` (${String(meta.enrollment_id)})` : ""}
                </td>
                <td className="border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-semibold text-slate-600 w-24">
                  Instructor
                </td>
                <td className="border border-slate-200 px-2.5 py-1.5 text-slate-800">
                  {String(meta.instructor_name || "Course Instructor")}
                </td>
              </tr>
              {(meta.partner_name || meta.department) && (
                <tr>
                  <td className="border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-semibold text-slate-600">
                    Co-Author
                  </td>
                  <td className="border border-slate-200 px-2.5 py-1.5 text-slate-800">
                    {String(meta.partner_name || "—")}
                  </td>
                  <td className="border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-semibold text-slate-600">
                    Date
                  </td>
                  <td className="border border-slate-200 px-2.5 py-1.5 text-slate-800">
                    {todayLabel}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {meta.abstract && (
          <div
            className="rounded-r-lg border border-slate-200 bg-slate-50 p-3.5 mb-5 text-xs leading-relaxed"
            style={{ borderLeftWidth: "4px", borderLeftColor: accent }}
          >
            <div
              className="text-[10px] font-bold uppercase tracking-wider mb-1"
              style={{ color: accent }}
            >
              Abstract
            </div>
            <EditableText
              value={String(meta.abstract)}
              onCommit={(abstract) =>
                onSaveLiveText({ metadata_json: { ...meta, abstract } })
              }
            />
            {keywords.length > 0 && (
              <div className="mt-2 text-[11px] text-slate-600">
                <strong>Keywords:</strong> {keywords.join(", ")}
              </div>
            )}
          </div>
        )}

        <div className="space-y-5 text-[13.5px] leading-relaxed">
          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              1. Problem Statement &amp; Objectives
            </h2>
            <EditableText
              value={proposal.scope}
              onCommit={(scope) => onSaveLiveText({ scope })}
            />
          </section>

          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              2. Methodology &amp; System Design
            </h2>
            <EditableText
              value={proposal.deliverables}
              onCommit={(deliverables) => onSaveLiveText({ deliverables })}
            />
          </section>

          {renderDiagramSection("Figure 1 — System & Algorithmic Architecture")}

          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              3. Implementation &amp; Results Analysis
            </h2>
            <EditableText
              value={proposal.timeline}
              onCommit={(timeline) => onSaveLiveText({ timeline })}
            />
          </section>

          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              4. Conclusion &amp; References
            </h2>
            <EditableText
              value={proposal.terms}
              onCommit={(terms) => onSaveLiveText({ terms })}
            />
          </section>
        </div>
      </div>
    );
  }

  // =========================================================================
  // 2. EXECUTIVE CV / RESUME A4 SHEET
  // =========================================================================
  if (proposal.doc_type === "cv_resume") {
    const competencies = Array.isArray(meta.core_competencies)
      ? (meta.core_competencies as string[])
      : [];
    return (
      <div className="w-[794px] min-h-[1123px] bg-white text-slate-900 shadow-2xl px-12 py-10 mx-auto">
        <div className="border-b-2 pb-3 mb-4" style={{ borderColor: accent }}>
          <EditableText
            value={String(meta.candidate_name || proposal.title)}
            multiline={false}
            onCommit={(title) => onSaveLiveText({ title })}
            className="text-2xl font-extrabold text-slate-900"
          />
          {meta.target_role && (
            <div className="text-sm font-bold mt-0.5" style={{ color: accent }}>
              {String(meta.target_role)}
            </div>
          )}
          <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-slate-500 mt-1.5">
            {meta.location && <span>{String(meta.location)}</span>}
            {meta.email && <span>&bull; {String(meta.email)}</span>}
            {meta.phone && <span>&bull; {String(meta.phone)}</span>}
            {meta.github_url && <span>&bull; {String(meta.github_url)}</span>}
            {meta.linkedin_url && <span>&bull; {String(meta.linkedin_url)}</span>}
          </div>
        </div>

        {competencies.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-4">
            {competencies.map((skill, i) => (
              <span
                key={i}
                className="rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-800"
              >
                {skill}
              </span>
            ))}
          </div>
        )}

        <div className="space-y-4 text-[13px] leading-relaxed">
          <section>
            <h2
              className="text-xs font-bold uppercase tracking-wider border-b border-slate-300 pb-1 mb-1.5"
              style={{ color: accent }}
            >
              Professional Summary
            </h2>
            <EditableText
              value={proposal.scope}
              onCommit={(scope) => onSaveLiveText({ scope })}
            />
          </section>

          <section>
            <h2
              className="text-xs font-bold uppercase tracking-wider border-b border-slate-300 pb-1 mb-1.5"
              style={{ color: accent }}
            >
              Technical Skills &amp; Stack
            </h2>
            <EditableText
              value={proposal.deliverables}
              onCommit={(deliverables) => onSaveLiveText({ deliverables })}
            />
          </section>

          <section>
            <h2
              className="text-xs font-bold uppercase tracking-wider border-b border-slate-300 pb-1 mb-1.5"
              style={{ color: accent }}
            >
              Experience &amp; Key Projects
            </h2>
            <EditableText
              value={proposal.timeline}
              onCommit={(timeline) => onSaveLiveText({ timeline })}
            />
          </section>

          {renderDiagramSection("Technical Stack & Delivery Architecture")}

          <section>
            <h2
              className="text-xs font-bold uppercase tracking-wider border-b border-slate-300 pb-1 mb-1.5"
              style={{ color: accent }}
            >
              Education &amp; Certifications
            </h2>
            <EditableText
              value={proposal.terms}
              onCommit={(terms) => onSaveLiveText({ terms })}
            />
          </section>
        </div>
      </div>
    );
  }

  // =========================================================================
  // 3. TECHNICAL & PROJECT REPORT A4 SHEET
  // =========================================================================
  if (proposal.doc_type === "report") {
    const takeaways = Array.isArray(meta.key_takeaways)
      ? (meta.key_takeaways as string[])
      : [];
    return (
      <div className="w-[794px] min-h-[1123px] bg-white text-slate-900 shadow-2xl px-14 py-12 mx-auto">
        <div
          className="rounded-md bg-slate-900 text-white p-6 mb-6 border-t-4"
          style={{ borderTopColor: accent }}
        >
          <div className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1.5">
            Technical &amp; Project Report
          </div>
          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(title) => onSaveLiveText({ title })}
            className="text-2xl font-bold text-white leading-snug"
          />
          <div className="text-xs text-slate-300 mt-2.5">
            Prepared by <strong>{String(meta.author_name || ownerName)}</strong>
            {meta.organization ? ` • ${String(meta.organization)}` : ""}
            {meta.target_audience ? ` • Audience: ${String(meta.target_audience)}` : ""}
            {` • ${todayLabel}`}
          </div>
        </div>

        {takeaways.length > 0 && (
          <div
            className="rounded-r-lg border border-slate-200 bg-slate-50 p-4 mb-6 text-xs"
            style={{ borderLeftWidth: "4px", borderLeftColor: accent }}
          >
            <div
              className="text-[10px] font-bold uppercase tracking-wider mb-1.5"
              style={{ color: accent }}
            >
              Executive Key Takeaways
            </div>
            <ul className="list-disc pl-4 space-y-1 text-slate-700">
              {takeaways.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="space-y-5 text-[13.5px] leading-relaxed">
          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              1. Executive Summary
            </h2>
            <EditableText
              value={proposal.scope}
              onCommit={(scope) => onSaveLiveText({ scope })}
            />
          </section>

          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              2. Objectives &amp; Key Findings
            </h2>
            <EditableText
              value={proposal.deliverables}
              onCommit={(deliverables) => onSaveLiveText({ deliverables })}
            />
          </section>

          {renderDiagramSection("Figure 1 — Technical Architecture & Process Flow")}

          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              3. Architecture &amp; Technical Analysis
            </h2>
            <EditableText
              value={proposal.timeline}
              onCommit={(timeline) => onSaveLiveText({ timeline })}
            />
          </section>

          <section>
            <h2
              className="text-sm font-bold uppercase tracking-wide border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              4. Recommendations &amp; Action Plan
            </h2>
            <EditableText
              value={proposal.terms}
              onCommit={(terms) => onSaveLiveText({ terms })}
            />
          </section>
        </div>
      </div>
    );
  }

  // =========================================================================
  // 4. FREELANCE COMMERCIAL PROPOSAL A4 SHEET (Null-Safe Client)
  // =========================================================================
  const clientInfo = proposal.client ?? {
    id: 0,
    name: String(meta.recipient_name || "Client"),
    email: String(meta.recipient_email || ""),
    company: null,
  };

  return (
    <div className="w-[794px] min-h-[1123px] bg-white text-slate-900 shadow-2xl px-14 py-12 mx-auto">
      <div
        className="flex items-start justify-between border-b-2 pb-5 mb-6"
        style={{ borderColor: accent }}
      >
        <div className="max-w-lg">
          <div
            className="text-[11px] font-bold uppercase tracking-widest mb-1"
            style={{ color: accent }}
          >
            Project Proposal • {proposal.template.name}
          </div>
          <EditableText
            value={proposal.title}
            multiline={false}
            onCommit={(title) => onSaveLiveText({ title })}
            className="text-2xl font-bold text-slate-900 leading-snug"
          />
          <div className="text-xs text-slate-500 mt-1.5">
            Prepared for <strong className="text-slate-700">{clientInfo.name}</strong>
            {clientInfo.company ? ` (${clientInfo.company})` : ""} &bull; {todayLabel}
          </div>
        </div>

        <div className="text-right text-xs text-slate-500">
          <div className="font-bold text-slate-800">{ownerName}</div>
          <div>Proposal #{proposal.id}</div>
          <div className="mt-1 inline-block rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
            {proposal.status}
          </div>
        </div>
      </div>

      <div className="space-y-5 text-[13.5px] leading-relaxed">
        <section>
          <h2
            className="text-xs font-bold uppercase tracking-wider border-b border-slate-200 pb-1 mb-2"
            style={{ color: accent }}
          >
            1. Scope &amp; Objectives
          </h2>
          <EditableText
            value={proposal.scope}
            onCommit={(scope) => onSaveLiveText({ scope })}
          />
        </section>

        <section>
          <h2
            className="text-xs font-bold uppercase tracking-wider border-b border-slate-200 pb-1 mb-2"
            style={{ color: accent }}
          >
            2. Deliverables
          </h2>
          <EditableText
            value={proposal.deliverables}
            onCommit={(deliverables) => onSaveLiveText({ deliverables })}
          />
        </section>

        {renderDiagramSection("Solution Architecture & Delivery Blueprint")}

        <section>
          <h2
            className="text-xs font-bold uppercase tracking-wider border-b border-slate-200 pb-1 mb-2"
            style={{ color: accent }}
          >
            3. Timeline &amp; Milestones
          </h2>
          <EditableText
            value={proposal.timeline}
            onCommit={(timeline) => onSaveLiveText({ timeline })}
          />
        </section>

        {proposal.items.length > 0 && (
          <section>
            <h2
              className="text-xs font-bold uppercase tracking-wider border-b border-slate-200 pb-1 mb-2"
              style={{ color: accent }}
            >
              4. Investment Schedule ({proposal.pricing_type})
            </h2>
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="bg-slate-100 text-slate-700">
                  <th className="border border-slate-200 px-3 py-2 text-left">Item</th>
                  <th className="border border-slate-200 px-3 py-2 text-right">Qty</th>
                  <th className="border border-slate-200 px-3 py-2 text-right">Unit Price</th>
                  <th className="border border-slate-200 px-3 py-2 text-right">Line Total</th>
                </tr>
              </thead>
              <tbody>
                {proposal.items.map((item, idx) => (
                  <tr key={item.id ?? idx}>
                    <td className="border border-slate-200 px-3 py-2">
                      <div className="font-medium text-slate-800">{item.description}</div>
                      {item.milestone_date && (
                        <div className="text-[11px] text-slate-500">{item.milestone_date}</div>
                      )}
                    </td>
                    <td className="border border-slate-200 px-3 py-2 text-right">
                      {Number(item.quantity)}
                    </td>
                    <td className="border border-slate-200 px-3 py-2 text-right">
                      {currencySym}
                      {Number(item.unit_price).toLocaleString()}
                    </td>
                    <td className="border border-slate-200 px-3 py-2 text-right font-semibold">
                      {currencySym}
                      {(Number(item.quantity) * Number(item.unit_price)).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="mt-3 flex justify-end">
              <div className="w-60 space-y-1 text-xs">
                <div className="flex justify-between text-slate-600">
                  <span>Subtotal</span>
                  <span>
                    {currencySym}
                    {Number(proposal.subtotal).toLocaleString()}
                  </span>
                </div>
                {Number(proposal.discount) > 0 && (
                  <div className="flex justify-between text-emerald-700">
                    <span>Discount</span>
                    <span>
                      -{currencySym}
                      {Number(proposal.discount).toLocaleString()}
                    </span>
                  </div>
                )}
                {Number(proposal.tax_rate) > 0 && (
                  <div className="flex justify-between text-slate-600">
                    <span>Tax ({Number(proposal.tax_rate)}%)</span>
                    <span>Included</span>
                  </div>
                )}
                <div
                  className="flex justify-between border-t border-slate-300 pt-1.5 text-sm font-bold"
                  style={{ color: accent }}
                >
                  <span>Total Investment</span>
                  <span>
                    {currencySym}
                    {Number(proposal.total).toLocaleString()}
                  </span>
                </div>
              </div>
            </div>
          </section>
        )}

        <section>
          <h2
            className="text-xs font-bold uppercase tracking-wider border-b border-slate-200 pb-1 mb-2"
            style={{ color: accent }}
          >
            {proposal.items.length > 0 ? "5. Terms & Next Steps" : "4. Terms & Next Steps"}
          </h2>
          <EditableText
            value={proposal.terms}
            onCommit={(terms) => onSaveLiveText({ terms })}
          />
        </section>
      </div>
    </div>
  );
};