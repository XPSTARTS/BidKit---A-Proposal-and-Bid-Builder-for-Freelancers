export type UserRole = "freelancer" | "admin";
export type PlanTier = "free" | "premium";
export type ProposalStatus = "Draft" | "Exported" | "Sent" | "Won" | "Lost";
export type PricingType = "fixed" | "hourly";
export type VisualType = "none" | "mermaid" | "ascii";
export type VisualMode = "auto" | "none" | "mermaid" | "ascii";

export interface QuotaStatus {
  plan_tier: PlanTier;
  hourly_used: number;
  hourly_limit: number;
  daily_used: number;
  daily_limit: number;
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
  quota: QuotaStatus | null;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface MockPaymentNotificationResponse {
  status: string;
  invoice_id: string;
  plan_tier: PlanTier;
  notification_sent_to: string;
  message: string;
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

export interface ClientPayload {
  name: string;
  email: string;
  company?: string | null;
  phone?: string | null;
  notes?: string | null;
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
  quantity: string | number;
  unit_price: string | number;
  milestone_date?: string | null;
  sort_order?: number;
}

export interface Proposal {
  id: number;
  user_id: number;
  client_id: number;
  template_id: number;
  title: string;
  scope: string;
  deliverables: string;
  timeline: string;
  terms: string;
  accent_color: string;
  visual_type: VisualType;
  diagram_code: string | null;
  pricing_type: PricingType;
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
  client: {
    id: number;
    name: string;
    email: string;
    company: string | null;
  };
  template: Template;
  items: ProposalItem[];
}

export interface ProposalCreatePayload {
  client_id: number;
  template_id: number;
  title: string;
  scope: string;
  deliverables: string;
  timeline: string;
  terms: string;
  accent_color?: string;
  visual_type: VisualType;
  diagram_code?: string | null;
  pricing_type: PricingType;
  tax_rate: number;
  discount: number;
  items: ProposalItem[];
}

export interface ProposalLiveTextPayload {
  title?: string;
  scope?: string;
  deliverables?: string;
  timeline?: string;
  terms?: string;
  diagram_code?: string | null;
}

export interface AIGenerateProposalRequest {
  project_brief: string;
  pricing_type: PricingType;
  budget_hint?: string | null;
  visual_mode: VisualMode;
  save_as_draft: boolean;
  client_id?: number | null;
  template_id?: number | null;
}

export interface AIGenerateProposalResponse {
  title: string;
  scope: string;
  deliverables: string;
  timeline: string;
  terms: string;
  pricing_type: PricingType;
  suggested_items: ProposalItem[];
  visual_necessity_score: number;
  visual_type: VisualType;
  diagram_code: string | null;
  visual_reason: string;
  model_used: string;
  quota: QuotaStatus;
  saved_proposal: Proposal | null;
}

export interface EmailDraftResponse {
  proposal_id: number;
  recipient_email: string;
  recipient_name: string;
  subject: string;
  body: string;
  mailto_url: string;
}

export interface FollowUpProposalItem {
  id: number;
  title: string;
  client_name: string;
  client_email: string;
  company: string | null;
  total: string;
  sent_at: string;
  days_since_sent: number;
}

export interface RecentProposalItem {
  id: number;
  title: string;
  client_name: string;
  status: ProposalStatus;
  total: string;
  updated_at: string;
  needs_followup: boolean;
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
  followup_proposals: FollowUpProposalItem[];
  recent_proposals: RecentProposalItem[];
  quota: QuotaStatus;
}

export interface AdminOverviewResponse {
  total_users: number;
  freelancer_count: number;
  premium_users_count: number;
  free_users_count: number;
  total_clients: number;
  total_proposals: number;
  ai_generations_last_24h: number;
}

export interface AdminUserSummary {
  id: number;
  name: string;
  email: string;
  avatar_url: string | null;
  role: UserRole;
  plan_tier: PlanTier;
  is_active: boolean;
  client_count: number;
  proposal_count: number;
  hourly_ai_used: number;
  daily_ai_used: number;
  created_at: string;
}

export interface AdminClientDetail {
  id: number;
  name: string;
  email: string;
  company: string | null;
  phone: string | null;
  notes: string | null;
  proposal_count: number;
  freelancer_id: number;
  freelancer_name: string;
  freelancer_email: string;
  created_at: string;
  updated_at: string;
}