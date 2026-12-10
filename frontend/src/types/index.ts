export type Verdict = 'SAFE' | 'LOW RISK' | 'UNKNOWN' | 'SUSPICIOUS' | 'HIGH RISK' | 'CRITICAL';
export type Severity = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type ScamCategory =
  | 'PHISHING'
  | 'FINANCIAL_SCAM'
  | 'MALWARE'
  | 'SPAM'
  | 'SAFE'
  | 'UNCATEGORIZED'
  | 'BANKING_KYC_PHISHING'
  | 'OTP_CREDENTIAL_PHISHING'
  | 'PRIZE_REWARD_SCAM'
  | 'IMPERSONATION'
  | 'DELIVERY_SCAM'
  | 'JOB_SCAM'
  | 'INVESTMENT_SCAM'
  | 'PAYMENT_SCAM'
  | 'ACCOUNT_SUSPENSION_SCAM'
  | 'GENERAL_SPAM'
  | 'UNKNOWN';

export interface Evidence {
  type: string;
  severity: Severity;
  description: string;
}

export interface ScamDNA {
  urgency: number;
  fear_intimidation: number;
  financial_pressure: number;
  reward_manipulation: number;
  credential_harvesting: number;
  otp_targeting: number;
  impersonation: number;
  authority_abuse: number;
  social_engineering: number;
  external_link_usage: number;
  call_to_action_pressure: number;
  brand_impersonation: number;
}

export interface AttackChainStep {
  stage: string;
  description: string;
}

export interface Explainability {
  flagged_reasons: string[];
  top_ml_features: string[];
  rule_score: number;
  ml_score: number;
  fusion_method: string;
  threat_intel_contributed: boolean;
}

export interface ModelInfo {
  name: string;
  version: string;
  type: string;
  device?: string;
}

export interface ThreatIntelResult {
  source: string;
  query_status: string;
  known_malicious?: boolean;
  threat_type?: string;
  reputation?: string;
  timestamp?: string;
  error_status?: string;
}

export interface AnalysisReport {
  analysis_id: string;
  timestamp: string;
  input_type: 'SMS' | 'URL' | 'IMAGE' | 'SCREENSHOT' | 'QR_CODE';
  verdict: Verdict;
  risk_score: number;
  confidence: number;
  category: ScamCategory;
  evidence: Evidence[];
  suspicious_terms: string[];
  extracted_urls: string[];
  extracted_entities: Record<string, any>;
  scam_dna: ScamDNA;
  attack_chain: AttackChainStep[];
  recommended_actions: string[];
  explainability?: Explainability;
  model: ModelInfo;
  feature_version: string;
  risk_engine_version: string;
  dataset_version?: string;
  threat_intelligence: ThreatIntelResult[];
  limitations: string[];
  reason?: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  models_loaded: boolean;
  database_ok: boolean;
}

export interface StatisticsResponse {
  total_scans: number;
  sms_scans: number;
  url_scans: number;
  screenshot_scans?: number;
  qr_scans?: number;
  high_risk_count: number;
  critical_count?: number;
  suspicious_count: number;
  unknown_count: number;
  low_risk_count: number;
  average_risk_score: number;
  false_positive_feedback: number;
  false_negative_feedback: number;
  top_categories: Record<string, number>;
}

export interface ModelInfoResponse {
  sms_model: ModelInfo;
  url_model: ModelInfo;
  risk_engine_version: string;
  feature_versions: Record<string, string>;
}

export interface ThreatIntelStatusResponse {
  sources: ThreatIntelResult[];
}

export interface PasswordAnalysis {
  score: number;
  entropy: number;
  crack_time_display: string;
  character_classes: Record<string, boolean>;
  length: number;
  breach_count: number;
  suggestions: string[];
  verdict: string;
}

export interface PortResult {
  port: number;
  service: string;
  state: 'open' | 'closed';
  risk_level: string;
}

export interface PortScanResponse {
  target: string;
  scanned_at: string;
  total_scanned: number;
  open_count: number;
  results: PortResult[];
}

export interface HoneypotLog {
  timestamp: string;
  source_ip: string;
  source_port: number;
  protocol: string;
  username: string;
  auth_method: string;
  success: boolean;
  severity: string;
  geo: {
    country: string;
    city: string;
    isp: string;
  };
}

export interface VaultStoreRequest {
  ciphertext: string;
  iv: string;
  salt: string;
  label: string;
}

export interface VaultEntry {
  id: string;
  ciphertext: string;
  iv: string;
  salt: string;
  label: string;
  stored_at: string;
}

export interface VaultListEntry {
  id: string;
  label: string;
  stored_at: string;
}

export interface EmailAnalysisResult {
  subject: string;
  sender: string;
  recipient: string;
  spf_status: string;
  dkim_status: string;
  dmarc_status: string;
  received_hops: string[];
  anomalies: string[];
  risk_score: number;
}

export interface QRAnalysisResult {
  has_qr: boolean;
  decoded_url?: string;
  risk_score: number;
  verdict: string;
  message: string;
}

export interface BreachRecord {
  title: string;
  date: string;
  compromised_data: string[];
  description: string;
}

export interface DarkWebScanResult {
  email: string;
  breach_count: number;
  breaches: BreachRecord[];
}

export interface FlowchartNode {
  id: string;
  label: string;
  detail: string;
  status: 'info' | 'safe' | 'warning' | 'high' | 'critical' | string;
}

export interface FlowchartEdge {
  from: string;
  to: string;
  label?: string;
}

export interface FlowchartData {
  title: string;
  nodes: FlowchartNode[];
  edges: FlowchartEdge[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  reasoning_steps?: string[];
  flowchart?: FlowchartData | null;
  follow_up_questions?: string[];
  suggested_actions?: string[];
  detected_analysis?: {
    type: string;
    verdict: string;
    risk_score: number;
    confidence: number;
    category: string;
  } | null;
}

export interface CopilotResponse {
  reply: string;
  reasoning_steps?: string[];
  flowchart?: FlowchartData | null;
  follow_up_questions?: string[];
  suggested_actions?: string[];
  detected_analysis?: {
    type: string;
    verdict: string;
    risk_score: number;
    confidence: number;
    category: string;
  } | null;
}

export interface ContextQuestion {
  id: string;
  text: string;
  type: string;
}

export interface SMSAnalyzeResponseWithQuestions {
  analysis_id: string;
  message: string;
  sender?: string;
  sms_class: string;
  extracted_entities: Record<string, any>;
  safe_signals: Record<string, any>;
  questions: ContextQuestion[];
  ml_score: number;
  rule_score: number;
}

export interface SMSContextAnalyzeRequest {
  analysis_id: string;
  message: string;
  sender?: string;
  sms_class: string;
  extracted_entities: Record<string, any>;
  safe_signals: Record<string, any>;
  ml_score: number;
  rule_score: number;
  answers: Record<string, string>;
}

export interface AgentQuestion {
  id: string;
  text: string;
  type: string;
  options: string[];
  why_asked?: string;
  reason?: string;
  related_evidence_ids?: string[];
  uncertainty_addressed?: string;
  impact_on_next_step?: string;
  priority?: string;
  answer_type?: string;
}

export interface SpecialistFinding {
  agent_name: string;
  summary: string;
  evidence_refs: string[];
  uncertainties: string[];
  latency_ms: number;
}

export interface VerificationReport {
  verified: boolean;
  supported_claims: string[];
  rejected_or_unverified_claims: string[];
  contradictions: string[];
  prompt_injection_detected: boolean;
}

export interface AgentChatResponse {
  scan_id: string;
  conversation_id: string;
  scan_type: string;
  state: string;
  reply: string;
  investigation_summary?: string;
  investigation_status?: string;
  confirmed_findings?: string[];
  unverified_information?: string[];
  verified_evidence_summary: string[];
  evidence_against_verdict: string[];
  unverified_items: string[];
  recommended_actions: string[];
  suggested_questions: string[];
  follow_up_questions: AgentQuestion[];
  specialists: SpecialistFinding[];
  verification?: VerificationReport | null;
  flowchart?: FlowchartData | null;
  used_openai: boolean;
  ai_disclaimer: string;
}

export interface ScanInvestigationResponse {
  scan_id: string;
  conversation_id: string;
  scan_type: 'SMS' | 'URL' | 'SCREENSHOT' | string;
  state: string;
  sanitized_preview: string;
  ocr_confidence?: number | null;
  original_report: AnalysisReport;
  updated_report?: AnalysisReport | null;
  evidence_bundle: Record<string, any>;
  context_answers: Record<string, string>;
  questions: AgentQuestion[];
  suggested_questions: string[];
  initial_copilot_message?: AgentChatResponse | null;
  created_at: string;
}
