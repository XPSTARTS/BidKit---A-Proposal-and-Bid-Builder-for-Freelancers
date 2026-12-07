export type UserRole = "freelancer" | "admin";
export type PlanTier = "free" | "premium";
export type DocumentType = "proposal" | "assignment" | "cv_resume" | "report";
export type ProposalStatus = "Draft" | "Exported" | "Sent" | "Won" | "Lost";
export type PricingType = "fixed" | "hourly";
export type VisualType = "none" | "mermaid" | "ascii";
export type VisualMode = "auto" | "mermaid" | "ascii" | "none";
export type DiagramStyle = "auto" | "flowchart" | "sequence" | "er" | "gantt";

export interface QuotaStatus {
  plan_tier: PlanTier;
  hourly_limit: number;
  hourly_used: number;
  hourly_remaining: number;
  reset_window_minutes: number;
}

export interface User {
  id: number;
  email: string;
  name: string;
  avatar_url: string | null;
  role: UserRole;
  plan_tier: PlanTier;
  is_active: boolean;
  created_at: string;
  quota: QuotaStatus;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Client {
  id: number;
  user_id: number;
  name: string;
  email: string;
  company: string | null;
  phone: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface Template {
  id: number;
  slug: string;
  name: string;
  category: string;
  description: string;
  layout_file: string;
  default_accent_color: string;
  is_active: boolean;
}

export interface ProposalItem {
  id?: number;
  description: string;
  quantity: number;
  unit_price: number;
  milestone_date?: string | null;
  sort_order?: number;
}

export interface ProposalClientSummary {
  id: number;
  name: string;
  email: string;
  company?: string | null;
}

export interface Proposal {
  id: number;
  user_id: number;
  client_id: number | null;
  template_id: number;
  doc_type: DocumentType;
  metadata_json: Record<string, any>;
  title: string;
  scope: string;
  deliverables: string;
  timeline: string;
  terms: string;
  accent_color: string;
  visual_type: VisualType;
  diagram_code: string | null;
  pricing_type: PricingType;
  currency: string;            // ← ADD (defaults to "USD" on backend)
  subtotal: string;
  tax_rate: string;
  discount: string;
  total: string;
  status: ProposalStatus;
  created_at: string;
  updated_at: string;
  exported_at: string | null;
  sent_at: string | null;
  needs_followup: boolean;
  days_since_sent: number | null;
  client: ProposalClientSummary | null;
  template: Template;
  items: ProposalItem[];
}

export interface ProposalLiveTextPayload {
  title?: string;
  scope?: string;
  deliverables?: string;
  timeline?: string;
  terms?: string;
  diagram_code?: string;
  metadata_json?: Record<string, any>;
}

export interface AIGenerateProposalResponse {
  doc_type: DocumentType;
  currency: string;            // ← ADD (backend already returns this after the ai_service fix)
  title: string;
  scope: string;
  deliverables: string;
  timeline: string;
  terms: string;
  metadata_json: Record<string, any>;
  visual_necessity_score: number;
  visual_type: VisualType;
  diagram_code: string | null;
  visual_reason: string;
  suggested_items: ProposalItem[];
  saved_proposal?: Proposal | null;
  model_used?: string;
  quota: QuotaStatus;
}

export interface EmailDraftResponse {
  proposal_id: number;
  recipient_email: string;
  recipient_name: string;
  subject: string;
  body: string;
  mailto_url: string;
}

export interface DashboardStatsResponse {
  total_proposals: number;
  draft_count: number;
  exported_count: number;
  sent_count: number;
  won_count: number;
  lost_count: number;
  followup_required_count: number;
  total_clients: number;
  pipeline_value: string;
  won_revenue: string;
  win_rate_percent: number;
  followup_proposals: Array<{
    id: number;
    title: string;
    client_name: string;
    client_email: string;
    company: string | null;
    total: string;
    sent_at: string;
    days_since_sent: number;
  }>;
  recent_proposals: Array<{
    id: number;
    title: string;
    client_name: string;
    status: ProposalStatus;
    total: string;
    updated_at: string;
    needs_followup: boolean;
  }>;
  quota: QuotaStatus;
}

export interface AdminOverviewResponse {
  freelancer_count: number;
  free_users_count: number;
  premium_users_count: number;
  total_clients: number;
  total_proposals: number;
  ai_generations_last_24h: number;
}

export interface AdminUserSummary {
  id: number;
  email: string;
  name: string;
  role: UserRole;
  plan_tier: PlanTier;
  is_active: boolean;
  client_count: number;
  proposal_count: number;
  hourly_ai_used: number;
  daily_ai_used: number;
}

export interface AdminClientDetail {
  id: number;
  name: string;
  email: string;
  company: string | null;
  phone: string | null;
  notes: string | null;
  freelancer_id: number;
  freelancer_name: string;
  freelancer_email: string;
  proposal_count: number;
}

export interface ClientPayload {
  name: string;
  email: string;
  company?: string | null;
  phone?: string | null;
  notes?: string | null;
}

