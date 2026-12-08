import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowUp,
  BarChart3,
  Briefcase,
  FilePlus2,
  GraduationCap,
  Layers,
  Sparkles,
  UserCheck,
  Workflow,
} from "lucide-react";
import { api, extractApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { CURRENCY_OPTIONS, getCurrencySymbol } from "../utils/currency";
import {
  AIGenerateProposalResponse,
  Client,
  DiagramStyle,
  DocumentType,
  PricingType,
  Proposal,
  Template,
} from "../types/api";

interface DocTypeCardConfig {
  type: DocumentType;
  label: string;
  subtitle: string;
  icon: React.FC<{ className?: string }>;
  iconColor: string;
  placeholder: string;
  defaultDiagram: DiagramStyle;
  starters: string[];
}

const DOC_CARDS: DocTypeCardConfig[] = [
  {
    type: "proposal",
    label: "Freelance Proposal",
    subtitle: "Scope, deliverables, timeline & pricing",
    icon: Briefcase,
    iconColor: "text-cyan-400",
    placeholder:
      "Describe the client's project, required tech stack, milestones, and deliverables...",
    defaultDiagram: "auto",
    starters: [
      "Build a responsive e-commerce storefront with product filtering, cart management, Stripe checkout integration, and an admin inventory dashboard. Include phased milestones, acceptance criteria, and fixed-price deliverables.",
      "Redesign a B2B SaaS marketing site and component library with responsive layouts, interactive pricing calculator, SEO optimization, and developer handoff documentation.",
      "Develop a custom client onboarding portal with role-based access, automated email notifications, live status tracking, and PDF invoice generation.",
    ],
  },
  {
    type: "assignment",
    label: "Academic Assignment",
    subtitle: "Coursework, methodology, diagrams & references",
    icon: GraduationCap,
    iconColor: "text-violet-400",
    placeholder:
      "Paste your assignment prompt, lab requirements, algorithms, or system specifications...",
    defaultDiagram: "flowchart",
    starters: [
      "Compare NRZ-L, NRZI, and Manchester line encoding schemes for Data Communications. Include bit-stream encoding rules, clock synchronization analysis, DC component comparison, and signal flow diagrams.",
      "Design a modular multi-tier web application architecture for a university lab submission. Cover functional and non-functional requirements, system architecture diagram, database schema, and verification test cases.",
      "Normalize an unnormalized university course registration table up to Third Normal Form (3NF), present the Entity-Relationship diagram, and analyze index selectivity for common queries.",
    ],
  },
  {
    type: "cv_resume",
    label: "CV / Resume",
    subtitle: "ATS-ready summary, skills, projects & education",
    icon: UserCheck,
    iconColor: "text-emerald-400",
    placeholder:
      "Summarize your experience, key projects, tech stack, education, and target role...",
    defaultDiagram: "auto",
    starters: [
      "Create an ATS-optimized single-page CV for a Full-Stack Software Engineer experienced in React, TypeScript, C#/.NET, Python, PostgreSQL, and Docker. Highlight end-to-end web platforms, API performance, and cloud deployments.",
      "Draft a modern technical resume for a Frontend Engineer specializing in React, TypeScript, Tailwind CSS, responsive design systems, and interactive data visualization.",
      "Structure an engineering CV emphasizing RESTful API architecture, relational database modeling, Redis caching, JWT authentication, and automated CI/CD pipelines.",
    ],
  },
  {
    type: "report",
    label: "Technical Report",
    subtitle: "Executive summary, findings & recommendations",
    icon: BarChart3,
    iconColor: "text-amber-400",
    placeholder:
      "Describe the system evaluation, audit findings, benchmarks, or project status to report...",
    defaultDiagram: "sequence",
    starters: [
      "Write an executive engineering report analyzing API response latency, relational query bottlenecks, read-through caching impact, and phased scalability recommendations.",
      "Prepare a stakeholder progress report summarizing completed sprint deliverables, QA test coverage, resolved technical risks, and next-phase release milestones.",
      "Document a technical security assessment covering OAuth 2.0 login flows, multi-tenant data isolation, input sanitization, and prioritized hardening actions.",
    ],
  },
];

const STARTER_PROMPTS: Record<DocumentType, { label: string; prompt: string }[]> = {
  proposal: [
    {
      label: "E-Commerce Web Platform",
      prompt:
        "Build a responsive e-commerce storefront with product filtering, cart management, Stripe checkout integration, and an admin inventory dashboard. Include phased milestones, acceptance criteria, and fixed-price deliverables.",
    },
    {
      label: "SaaS Landing & UI Redesign",
      prompt:
        "Redesign a B2B SaaS marketing site and component library with responsive layouts, interactive pricing calculator, SEO optimization, and developer handoff documentation.",
    },
    {
      label: "Client Portal & Workflow Automation",
      prompt:
        "Develop a custom client onboarding portal with role-based access, automated email notifications, live status tracking, and PDF invoice generation.",
    },
  ],
  assignment: [
    {
      label: "Line Encoding & Signal Analysis",
      prompt:
        "Compare NRZ-L, NRZI, and Manchester line encoding schemes for Data Communications. Include bit-stream encoding rules, clock synchronization analysis, DC component comparison, and signal flow diagrams.",
    },
    {
      label: "Software Architecture & SRS",
      prompt:
        "Design a modular multi-tier web application architecture for a university lab submission. Cover functional and non-functional requirements, system architecture diagram, database schema, and verification test cases.",
    },
    {
      label: "Database Normalization (1NF–3NF)",
      prompt:
        "Normalize an unnormalized university course registration table up to Third Normal Form (3NF), present the Entity-Relationship diagram, and analyze index selectivity for common queries.",
    },
  ],
  cv_resume: [
    {
      label: "Full-Stack Software Engineer",
      prompt:
        "Create an ATS-optimized single-page CV for a Full-Stack Software Engineer experienced in React, TypeScript, C#/.NET, Python, PostgreSQL, and Docker. Highlight end-to-end web platforms, API performance, and cloud deployments.",
    },
    {
      label: "Frontend & UI Engineer",
      prompt:
        "Draft a modern technical resume for a Frontend Engineer specializing in React, TypeScript, Tailwind CSS, responsive design systems, and interactive data visualization.",
    },
    {
      label: "Backend & Cloud Systems Engineer",
      prompt:
        "Structure an engineering CV emphasizing RESTful API architecture, relational database modeling, Redis caching, JWT authentication, and automated CI/CD pipelines.",
    },
  ],
  report: [
    {
      label: "System Architecture & Latency Audit",
      prompt:
        "Write an executive engineering report analyzing API response latency, relational query bottlenecks, read-through caching impact, and phased scalability recommendations.",
    },
    {
      label: "Project Delivery & Milestone Review",
      prompt:
        "Prepare a stakeholder progress report summarizing completed sprint deliverables, QA test coverage, resolved technical risks, and next-phase release milestones.",
    },
    {
      label: "Security & Access Control Review",
      prompt:
        "Document a technical security assessment covering OAuth 2.0 login flows, multi-tenant data isolation, input sanitization, and prioritized hardening actions.",
    },
  ],
};

export const DocumentHubPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();

  const [selectedType, setSelectedType] = useState<DocumentType>("proposal");
  const [brief, setBrief] = useState("");
  const [clients, setClients] = useState<Client[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [templateId, setTemplateId] = useState<number>(0);

  // Proposal-specific fields
  const [clientId, setClientId] = useState<number>(0);
  const [pricingType, setPricingType] = useState<PricingType>("fixed");
  const [currency, setCurrency] = useState<string>("USD");
  const [budgetHint, setBudgetHint] = useState("");

  // Assignment-specific fields
  const [courseCode, setCourseCode] = useState("");
  const [courseTitle, setCourseTitle] = useState("");
  const [studentName, setStudentName] = useState(user?.name || "");
  const [enrollmentId, setEnrollmentId] = useState("");
  const [partnerName, setPartnerName] = useState("");
  const [instructorName, setInstructorName] = useState("");

  // CV / Resume-specific fields
  const [candidateName, setCandidateName] = useState(user?.name || "");
  const [targetRole, setTargetRole] = useState("");
  const [location, setLocation] = useState("");
  const [phone, setPhone] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");

  // Report-specific fields
  const [authorName, setAuthorName] = useState(user?.name || "");
  const [organization, setOrganization] = useState("");
  const [targetAudience, setTargetAudience] = useState("");

  // Diagram control
  const [diagramChoice, setDiagramChoice] = useState<DiagramStyle | "none">("auto");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.get<Client[]>("/clients"), api.get<Template[]>("/templates")])
      .then(([cRes, tRes]) => {
        setClients(cRes.data);
        setTemplates(tRes.data);
        if (cRes.data[0]) setClientId(cRes.data[0].id);
        if (tRes.data[0]) setTemplateId(tRes.data[0].id);
      })
      .catch(() => {});
  }, []);

  const activeConfig = DOC_CARDS.find((c) => c.type === selectedType) || DOC_CARDS[0];

  const handleSelectType = (type: DocumentType) => {
    setSelectedType(type);
    setError(null);
    if (type === "cv_resume") {
      setDiagramChoice("none");
    } else if (type === "assignment") {
      setDiagramChoice("flowchart");
    } else {
      setDiagramChoice("auto");
    }
  };

  const buildMetadata = (): Record<string, any> => {
    if (selectedType === "assignment") {
      return {
        course_code: courseCode.trim(),
        course_title: courseTitle.trim(),
        student_name: studentName.trim() || user?.name,
        enrollment_id: enrollmentId.trim(),
        partner_name: partnerName.trim(),
        instructor_name: instructorName.trim(),
      };
    }
    if (selectedType === "cv_resume") {
      return {
        candidate_name: candidateName.trim() || user?.name,
        target_role: targetRole.trim(),
        location: location.trim(),
        email: user?.email,
        phone: phone.trim(),
        github_url: githubUrl.trim(),
        linkedin_url: linkedinUrl.trim(),
      };
    }
    if (selectedType === "report") {
      return {
        author_name: authorName.trim() || user?.name,
        organization: organization.trim(),
        target_audience: targetAudience.trim(),
      };
    }
    return {};
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (brief.trim().length < 10) {
      setError("Please describe your document in at least 10 characters.");
      return;
    }
    if (selectedType === "proposal" && !clientId) {
      setError("Please select or add a client before generating a freelance proposal.");
      return;
    }

    setError(null);
    setSubmitting(true);
    try {
      const visualMode = diagramChoice === "none" ? "none" : diagramChoice === "auto" ? "auto" : "mermaid";
      const diagramStyle: DiagramStyle = diagramChoice === "none" ? "auto" : diagramChoice;

      const res = await api.post<AIGenerateProposalResponse>("/ai/generate-document", {
        doc_type: selectedType,
        project_brief: brief.trim(),
        client_id: selectedType === "proposal" ? clientId : null,
        template_id: templateId || null,
        pricing_type: pricingType,
        budget_hint: budgetHint ? Number(budgetHint) : null,
        currency,
        visual_mode: visualMode,
        diagram_style: diagramStyle,
        metadata_json: buildMetadata(),
        save_as_draft: true,
      });

      await refreshUser();
      if (res.data.saved_proposal) {
        navigate(`/documents/${res.data.saved_proposal.id}/editor`);
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateBlank = async () => {
    if (selectedType === "proposal" && !clientId) {
      setError("Please select a client first for a blank proposal.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const res = await api.post<Proposal>("/documents", {
        doc_type: selectedType,
        client_id: selectedType === "proposal" ? clientId : null,
        template_id: templateId,
        metadata_json: buildMetadata(),
        title: `Untitled ${activeConfig.label}`,
        scope: "Click directly on any section in the A4 canvas to write or refine your content.",
        deliverables: "- Key point or deliverable 1\n- Key point or deliverable 2",
        timeline: "Phase 1 — Initial Draft & Review",
        terms: "Standard terms and references.",
        items:
          selectedType === "proposal"
            ? [{ description: "Core Project Delivery", quantity: 1, unit_price: 1000 }]
            : [],
      });
      navigate(`/documents/${res.data.id}/editor`);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[82vh] flex flex-col items-center justify-center py-6">
      <div className="w-full max-w-3xl space-y-8">
        {/* Centered Serif/Clean Hero Title */}
        <div className="text-center space-y-2">
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight text-white">
            What document are we creating?
          </h1>
          <p className="text-sm text-zinc-400">
            Select a document studio below, provide key details, and generate a formatted A4 PDF.
          </p>
        </div>

        {/* 4 Document Type Cards */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {DOC_CARDS.map((card) => {
            const Icon = card.icon;
            const active = card.type === selectedType;
            return (
              <button
                key={card.type}
                type="button"
                onClick={() => handleSelectType(card.type)}
                className={`text-left rounded-2xl p-4 border transition flex flex-col justify-between min-h-[118px] ${
                  active
                    ? "bg-[#222227] border-cyan-500/70 ring-1 ring-cyan-500/40 shadow-lg"
                    : "bg-[#1A1A1E] border-[#27272C] hover:bg-[#202025] hover:border-zinc-700"
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="h-8 w-8 rounded-lg bg-[#121215] border border-[#2A2A30] flex items-center justify-center">
                    <Icon className={`h-4 w-4 ${card.iconColor}`} />
                  </div>
                  {active && (
                    <span className="h-2 w-2 rounded-full bg-cyan-400" />
                  )}
                </div>
                <div className="mt-3">
                  <div className="text-xs font-semibold text-zinc-100">{card.label}</div>
                  <div className="text-[11px] text-zinc-500 mt-0.5 line-clamp-2">
                    {card.subtitle}
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {error && (
          <div className="rounded-xl bg-rose-950/60 border border-rose-800/70 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        {/* Guided Context Inputs Tailored to Selected Document Type */}
        <form onSubmit={handleGenerate} className="space-y-4">
          <div className="rounded-2xl bg-[#1A1A1E] border border-[#27272C] p-4">
            {selectedType === "proposal" && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-[11px] font-medium text-zinc-400">Client *</label>
                    <Link to="/clients" className="text-[11px] text-cyan-400 hover:underline">
                      + Add client
                    </Link>
                  </div>
                  <select
                    value={clientId}
                    onChange={(e) => setClientId(Number(e.target.value))}
                    className="w-full rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 focus:border-cyan-500 focus:outline-none"
                  >
                    <option value={0} disabled>
                      {clients.length === 0 ? "No clients yet — add one" : "Select client..."}
                    </option>
                    {clients.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} {c.company ? `(${c.company})` : ""}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-zinc-400 mb-1">
                    Pricing Model
                  </label>
                  <select
                    value={pricingType}
                    onChange={(e) => setPricingType(e.target.value as PricingType)}
                    className="w-full rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 focus:border-cyan-500 focus:outline-none"
                  >
                    <option value="fixed">Fixed Price Milestone</option>
                    <option value="hourly">Hourly Rate Estimate</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-zinc-400 mb-1">
                    Currency
                  </label>
                  <select
                    value={currency}
                    onChange={(e) => setCurrency(e.target.value)}
                    className="w-full rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 focus:border-cyan-500 focus:outline-none"
                  >
                    {CURRENCY_OPTIONS.map((opt) => (
                      <option key={opt.code} value={opt.code}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-zinc-400 mb-1">
                    Target Budget ({currency === "AUTO" ? "AI" : getCurrencySymbol(currency).trim()} optional)
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    value={budgetHint}
                    onChange={(e) => setBudgetHint(e.target.value)}
                    placeholder={currency === "PKR" ? "e.g. 150000" : "e.g. 2500"}
                    className="w-full rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-600 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
              </div>
            )}

            {selectedType === "assignment" && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  value={courseCode}
                  onChange={(e) => setCourseCode(e.target.value)}
                  placeholder="Course Code (e.g. CSC-313)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-violet-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={courseTitle}
                  onChange={(e) => setCourseTitle(e.target.value)}
                  placeholder="Course Title (e.g. Software Construction)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-violet-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={instructorName}
                  onChange={(e) => setInstructorName(e.target.value)}
                  placeholder="Instructor Name"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-violet-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={studentName}
                  onChange={(e) => setStudentName(e.target.value)}
                  placeholder="Student Name"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-violet-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={enrollmentId}
                  onChange={(e) => setEnrollmentId(e.target.value)}
                  placeholder="Enrollment ID (optional)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-violet-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={partnerName}
                  onChange={(e) => setPartnerName(e.target.value)}
                  placeholder="Partner Name & ID (optional)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-violet-500 focus:outline-none"
                />
              </div>
            )}

            {selectedType === "cv_resume" && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  value={candidateName}
                  onChange={(e) => setCandidateName(e.target.value)}
                  placeholder="Full Name"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-emerald-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="Target Role (e.g. Full-Stack Engineer)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-emerald-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="Location (e.g. Islamabad, Pakistan)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-emerald-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="Phone Number (optional)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-emerald-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={githubUrl}
                  onChange={(e) => setGithubUrl(e.target.value)}
                  placeholder="GitHub URL / Handle"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-emerald-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={linkedinUrl}
                  onChange={(e) => setLinkedinUrl(e.target.value)}
                  placeholder="LinkedIn URL / Handle"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-emerald-500 focus:outline-none"
                />
              </div>
            )}

            {selectedType === "report" && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  value={authorName}
                  onChange={(e) => setAuthorName(e.target.value)}
                  placeholder="Prepared By (Author Name)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-amber-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  placeholder="Organization / Project"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-amber-500 focus:outline-none"
                />
                <input
                  type="text"
                  value={targetAudience}
                  onChange={(e) => setTargetAudience(e.target.value)}
                  placeholder="Audience (e.g. Engineering Leads)"
                  className="rounded-lg bg-[#121215] border border-[#2A2A30] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-500 focus:border-amber-500 focus:outline-none"
                />
              </div>
            )}
          </div>

          {/* Central Dark Prompt Composer Box */}
          <div className="rounded-2xl bg-[#1E1E22] border border-[#2E2E35] p-4 shadow-xl space-y-3 focus-within:border-cyan-500/60 transition">
            <textarea
              rows={3}
              value={brief}
              onChange={(e) => setBrief(e.target.value)}
              placeholder={activeConfig.placeholder}
              className="w-full bg-transparent text-sm text-zinc-100 placeholder-zinc-500 resize-none focus:outline-none"
            />

            {/* Bottom Composer Pill Bar */}
            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#2A2A31]">
              <div className="flex flex-wrap items-center gap-2">
                {selectedType === "proposal" && templates.length > 0 && (
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-[#141417] border border-[#2B2B32] px-3 py-1 text-xs text-zinc-300">
                    <Layers className="h-3.5 w-3.5 text-cyan-400" />
                    <select
                      value={templateId}
                      onChange={(e) => setTemplateId(Number(e.target.value))}
                      className="bg-transparent text-xs text-zinc-200 focus:outline-none"
                    >
                      {templates.map((t) => (
                        <option key={t.id} value={t.id} className="bg-[#18181B]">
                          {t.name}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div className="inline-flex items-center gap-1.5 rounded-full bg-[#141417] border border-[#2B2B32] px-3 py-1 text-xs text-zinc-300">
                  <Workflow className="h-3.5 w-3.5 text-violet-400" />
                  <select
                    value={diagramChoice}
                    onChange={(e) => setDiagramChoice(e.target.value as DiagramStyle | "none")}
                    className="bg-transparent text-xs text-zinc-200 focus:outline-none"
                  >
                    <option value="auto" className="bg-[#18181B]">Diagram: Smart Auto</option>
                    <option value="flowchart" className="bg-[#18181B]">Flowchart (Rich Shapes)</option>
                    <option value="sequence" className="bg-[#18181B]">Sequence Diagram</option>
                    <option value="er" className="bg-[#18181B]">ER Database Schema</option>
                    <option value="gantt" className="bg-[#18181B]">Gantt Milestone Chart</option>
                    <option value="none" className="bg-[#18181B]">No Diagram (Text Only)</option>
                  </select>
                </div>

                <button
                  type="button"
                  onClick={handleCreateBlank}
                  disabled={submitting}
                  className="inline-flex items-center gap-1 rounded-full bg-[#141417] hover:bg-[#25252B] border border-[#2B2B32] px-3 py-1 text-xs text-zinc-400 hover:text-zinc-200 transition"
                >
                  <FilePlus2 className="h-3.5 w-3.5" />
                  Blank A4
                </button>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center gap-2 rounded-full bg-cyan-500 hover:bg-cyan-400 text-zinc-950 font-bold text-xs px-4 py-2 transition disabled:opacity-50"
              >
                <Sparkles className="h-3.5 w-3.5" />
                <span>{submitting ? "Generating A4..." : "Generate A4"}</span>
                <ArrowUp className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          {/* One-Click Starter Prompt Chips */}
          <div className="space-y-1.5">
            <div className="text-[11px] text-zinc-500 px-1">Quick starter prompts:</div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              {STARTER_PROMPTS[selectedType].map((starter, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setBrief(starter.prompt)}
                  className="text-left rounded-xl bg-[#18181C] hover:bg-[#202026] border border-[#25252B] px-3.5 py-2.5 transition"
                >
                  <div className="text-xs font-semibold text-zinc-200 mb-0.5">
                    {starter.label}
                  </div>
                  <div className="text-[11px] text-zinc-500 line-clamp-2">
                    {starter.prompt}
                  </div>
                </button>
              ))}
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};