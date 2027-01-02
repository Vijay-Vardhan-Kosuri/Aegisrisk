export interface UserProfile {
  id: number
  username: string
  email: string
  full_name: string
  employee_id?: string | null
  phone?: string | null
  branch_id?: number | null
  branch_name?: string | null
  is_active: boolean
  is_superuser: boolean
  roles: string[]
  permissions: string[]
  last_login_at?: string | null
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: UserProfile
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface Branch {
  id: number
  code: string
  name: string
  city: string
  state: string
  region: string
  ifsc_code: string
  address?: string | null
  phone?: string | null
  is_active: boolean
}

export interface Role {
  id: number
  name: string
  slug: string
  description?: string | null
  is_system: boolean
  permissions: string[]
}

export interface PermissionItem {
  id: number
  code: string
  module: string
  action: string
  description?: string | null
}

export interface CustomerEmployment {
  id?: number
  customer_id?: number
  employment_type: string
  employer_name?: string | null
  industry?: string | null
  designation?: string | null
  employment_duration_months: number
  annual_income: number
  monthly_income: number
  other_income_monthly: number
  income_verified: boolean
}

export interface CustomerFinancialProfile {
  id?: number
  customer_id?: number
  monthly_debt_obligations: number
  existing_liabilities: number
  total_available_credit: number
  outstanding_credit: number
  liquid_assets: number
  dependents_count: number
  home_ownership: string
}

export interface Customer {
  id: number
  customer_code: string
  branch_id: number
  first_name: string
  last_name: string
  full_name: string
  date_of_birth: string
  gender?: string | null
  email: string
  phone: string
  pan_number?: string | null
  national_id_last4?: string | null
  address_line1: string
  city: string
  state: string
  postal_code: string
  country: string
  segment: string
  internal_credit_score: number
  risk_classification: string
  kyc_verified: boolean
  is_active: boolean
  created_at: string
  employment?: CustomerEmployment | null
  financial_profile?: CustomerFinancialProfile | null
}

export interface LoanProduct {
  id: number
  code: string
  name: string
  category: string
  description?: string | null
  min_amount: number
  max_amount: number
  min_tenure_months: number
  max_tenure_months: number
  base_interest_rate: number
  processing_fee_pct: number
  collateral_required: boolean
  is_active: boolean
}

export interface LoanApplication {
  id: number
  application_number: string
  customer_id: number
  branch_id: number
  product_id: number
  applicant_name: string
  date_of_birth: string
  employment_type: string
  annual_income: number
  monthly_income: number
  existing_liabilities: number
  existing_credit_obligations: number
  employment_duration_months: number
  requested_amount: number
  approved_amount?: number | null
  tenure_months: number
  interest_rate: number
  loan_purpose: string
  application_date: string
  status: string
  assigned_officer_id?: number | null
  created_by?: number | null
  submitted_at?: string | null
  decided_at?: string | null
  decided_by?: number | null
  decision_reason?: string | null
  created_at: string
  updated_at: string
}

export interface LoanApplicationDetail extends LoanApplication {
  documents: Array<{
    id: number
    document_type: string
    file_name: string
    mime_type: string
    file_size_bytes: number
    verification_status: string
    created_at: string
  }>
  notes: Array<{
    id: number
    author_user_id: number
    note_type: string
    content: string
    created_at: string
  }>
  status_history: Array<{
    id: number
    from_status?: string | null
    to_status: string
    reason?: string | null
    changed_at: string
  }>
  approvals: Array<{
    id: number
    decision: string
    approved_amount?: number | null
    decision_timestamp: string
    rationale: string
    conditions?: string | null
  }>
  balance?: {
    disbursed_principal: number
    repaid_principal: number
    outstanding_principal: number
    interest_collected: number
    overdue_amount: number
    days_past_due: number
    is_npa: boolean
    is_defaulted: boolean
    last_payment_date?: string | null
  } | null
  repayments: Array<{
    id: number
    installment_number: number
    due_date: string
    payment_date?: string | null
    principal_paid: number
    interest_paid: number
    penalty_paid: number
    total_amount: number
    payment_status: string
    days_past_due: number
    payment_reference: string
  }>
}

export interface CreditRiskAssessment {
  id: number
  application_id?: number | null
  customer_id: number
  assessed_at: string
  dti_ratio: number
  credit_utilization_ratio: number
  risk_score: number
  risk_category: string
  creditworthiness_grade: string
  engine_version: string
  inputs_snapshot: Record<string, unknown>
  factor_breakdown: Array<{
    factor: string
    value: string | number
    weight: number
    impact_score: number
    status: string
    explanation: string
  }>
  analyst_notes?: string | null
}

export interface MLModelMetric {
  id: number
  evaluation_type: string
  accuracy: number
  precision: number
  recall: number
  f1_score: number
  roc_auc: number
  pr_auc: number
  brier_score: number
  confusion_matrix: number[][]
  calibration_curve: {
    prob_true: number[]
    prob_pred: number[]
    cv_roc_auc_mean: number
    cv_roc_auc_std: number
  }
  feature_importances: Array<{ feature: string; importance: number }>
  evaluated_at: string
}

export interface MLModel {
  id: number
  name: string
  version: string
  algorithm: string
  training_rows: number
  validation_rows: number
  is_active: boolean
  status: string
  trained_at: string
  notes?: string | null
  metrics: MLModelMetric[]
}

export interface DefaultPrediction {
  id: number
  application_id: number
  customer_id: number
  model_id: number
  model_version: string
  default_probability: number
  predicted_default: boolean
  predicted_category: string
  risk_classification: string
  top_contributing_features: Array<{
    feature: string
    importance: number
    applicant_value: unknown
  }>
  disclaimer: string
  predicted_at: string
}

export interface FraudAlert {
  id: number
  alert_code: string
  customer_id?: number | null
  application_id?: number | null
  branch_id?: number | null
  rule_code: string
  rule_name: string
  severity: string
  fraud_score: number
  status: string
  description: string
  evidence: Record<string, unknown>
  assigned_investigator_id?: number | null
  detected_at: string
  resolved_at?: string | null
}

export interface DashboardData {
  kpis: {
    total_applications: number
    approved_applications: number
    rejected_applications: number
    pending_applications: number
    disbursed_applications: number
    total_disbursements: number
    outstanding_loan_balance: number
    repaid_principal: number
    overdue_amount: number
    npa_amount: number
    npa_ratio_pct: number
    predicted_default_rate_pct: number
    portfolio_risk_exposure: number
    open_fraud_alerts: number
    recovery_rate_pct: number
  }
  monthly_application_trends: Array<Record<string, unknown>>
  approval_rejection_trends: Array<Record<string, unknown>>
  portfolio_distribution: Array<Record<string, unknown>>
  risk_category_distribution: Array<Record<string, unknown>>
  default_prediction_trends: Array<Record<string, unknown>>
  repayment_performance: Array<Record<string, unknown>>
  high_risk_customers: Array<{
    id: number
    customer_code: string
    name: string
    internal_credit_score: number
    risk_classification: string
    segment: string
  }>
  loan_product_performance: Array<Record<string, unknown>>
}

export interface RiskReport {
  id: number
  report_code: string
  report_type: string
  title: string
  period_start?: string | null
  period_end?: string | null
  branch_id?: number | null
  summary_kpis: Record<string, unknown>
  generated_at: string
}

export interface AuditLogItem {
  id: number
  event_id: string
  user_id?: number | null
  username?: string | null
  action: string
  resource_type: string
  resource_id?: string | null
  status: string
  ip_address?: string | null
  correlation_id?: string | null
  metadata_json: Record<string, unknown>
  timestamp: string
}
