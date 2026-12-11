import { useState } from 'react';
import {
  Shield,
  CheckCircle,
  Lightbulb,
  MessageSquare,
  ChevronDown,
  ChevronUp,
  RotateCcw,
  Sparkles,
  Flag,
  Info,
} from 'lucide-react';
import RiskGauge from '@/components/RiskGauge';
import VerdictBanner from '@/components/VerdictBanner';
import ScamDNARadar from '@/components/ScamDNARadar';
import AttackChainFlow from '@/components/AttackChainFlow';
import EvidencePanel from '@/components/EvidencePanel';
import ExplainabilityBreakdown from '@/components/ExplainabilityBreakdown';
import ReportExport from '@/components/ReportExport';
import FeedbackModal from '@/components/FeedbackModal';
import ContextQuestions from '@/components/scanner/ContextQuestions';
import EmergencyActions from '@/components/result/EmergencyActions';
import UnexpectedOTPAlert from '@/components/result/UnexpectedOTPAlert';
import InvestigationFlowchart, { buildFlowchartFromReport } from '@/components/InvestigationFlowchart';
import EvidenceFusionMatrix from '@/components/EvidenceFusionMatrix';
import IncidentPlaybook from '@/components/result/IncidentPlaybook';
import ScanCopilotPanel from '@/components/ScanCopilotPanel';
import { api } from '@/services/api';
import type { ContextQuestion, ScanInvestigationResponse } from '@/types';

const DEMO_SMS_CASES = [
  {
    label: 'Legitimate Bank OTP (Test Case)',
    badge: 'Safe Signal',
    sender: 'HDFCBK',
    message:
      'Your OTP for HDFC Bank NetBanking login is 847291. Valid for 5 minutes. Do not share this OTP with anyone.',
  },
  {
    label: 'Banking KYC Phishing (Test Case)',
    badge: 'Phishing',
    sender: '+919876543210',
    message:
      'URGENT: Your SBI KYC has expired and your account will be blocked today! Verify immediately at http://sbi-kyc-update-alert.xyz/login',
  },
  {
    label: 'Digital Arrest Scam (Test Case)',
    badge: 'Critical',
    sender: '+918123456789',
    message:
      'TRAI NOTICE: Your mobile number is used in money laundering and narcotics case. CBI officer has issued arrest warrant. Stay on call and do not tell anyone. Digital arrest initiated.',
  },
  {
    label: 'Prize / Lottery Scam (Test Case)',
    badge: 'Scam',
    sender: 'VM-WINRS',
    message:
      'Congratulations! You have won Rs. 50,00,000 in Lucky Draw! Claim immediately by paying processing fee at http://claim-prize-reward.top',
  },
  {
    label: 'Hindi Safe Bank OTP (Test Case)',
    badge: 'Safe Signal (HI)',
    sender: 'SBIBNK',
    message:
      'आपका SBI लॉगिन ओटीपी 482910 है। यह 5 मिनट के लिए मान्य है। इसे किसी के साथ साझा न करें।',
  },
  {
    label: 'Telugu Safe Bank OTP (Test Case)',
    badge: 'Safe Signal (TE)',
    sender: 'HDFCBK',
    message:
      'మీ HDFC బ్యాంక్ లాగిన్ ఓటీపీ 739204. ఇది 5 నిమిషాల వరకు చెల్లుతుంది. దీనిని ఎవరితోనూ షేర్ చేయవద్దు.',
  },
  {
    label: 'Electricity Disconnection (India Scam)',
    badge: 'High Risk',
    sender: '+919820112233',
    message:
      'Dear Customer, Your electricity bill is due, Your power supply will be cut off tonight if you do not pay now: bill-update.co.in',
  },
  {
    label: 'e-Challan APK Malware (CERT-In Alert)',
    badge: 'Malware APK',
    sender: '+917766554433',
    message:
      'Traffic Police Notice: Pending e-challan of Rs 2000. Download & install MParivahan.apk from http://rto-challan-pay.xyz/MParivahan.apk',
  },
];

export default function SMSAnalyzerPage() {
  const [loading, setLoading] = useState(false);
  const [investigation, setInvestigation] = useState<ScanInvestigationResponse | null>(null);
  const [awaitingContext, setAwaitingContext] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [demosOpen, setDemosOpen] = useState(true);
  const [text, setText] = useState('');
  const [sender, setSender] = useState('');

  const analyzeInitial = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    setInvestigation(null);
    setAwaitingContext(false);

    try {
      const inv = await api.createSmsScan(text.trim(), sender.trim());
      setInvestigation(inv);
      setAwaitingContext(false);
    } catch (err: any) {
      setError(err.message || 'Analysis failed. Please make sure the backend server is running.');
    } finally {
      setLoading(false);
    }
  };

  const submitContext = async (answers: Record<string, string>) => {
    if (!investigation) return;
    setLoading(true);
    setError(null);
    try {
      const updated = await api.submitScanAnswers(investigation.scan_id, answers);
      setInvestigation(updated);
      setAwaitingContext(false);
    } catch (err: any) {
      setError(err.message || 'Failed to process context.');
    } finally {
      setLoading(false);
    }
  };

  const handleClear = () => {
    setText('');
    setSender('');
    setInvestigation(null);
    setAwaitingContext(false);
    setError(null);
  };

  const activeReport = investigation ? investigation.updated_report || investigation.original_report : null;
  const originalReport = investigation?.original_report;
  const evidenceBundle = investigation?.evidence_bundle || {};
  const safeSignalsMeta = evidenceBundle.safe_signals;
  const entitiesMeta = evidenceBundle.entities;
  const analyzedClass = String(evidenceBundle.sms_class || '');
  const submittedAnswers = investigation?.context_answers || {};

  const isUnexpectedOtp =
    analyzedClass === 'OTP_AUTHENTICATION' &&
    submittedAnswers['otp_q1']?.toUpperCase() === 'NO';

  const isHighRiskOrCritical =
    activeReport && (activeReport.verdict === 'HIGH RISK' || activeReport.verdict === 'CRITICAL');

  const questionsForStep: ContextQuestion[] = (investigation?.questions || []).map((q) => ({
    id: q.id,
    text: q.text,
    type: q.type,
  }));

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-slate-100 flex items-center gap-2">
          <MessageSquare className="w-6 h-6 text-primary" /> Message Scam Scanner & SMS AI Copilot
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Context-aware multilingual SMS & OTP analyzer (English, Hindi/Hinglish, Telugu/Tenglish) with Multi-Agent URL & Threat Investigation
        </p>
      </div>

      {/* Input Card */}
      <div className="glass-card overflow-hidden">
        <form onSubmit={analyzeInitial} className="p-5 bg-surface/50 space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Sender Header / Phone Number (Optional — improves spoofing detection)
            </label>
            <input
              type="text"
              value={sender}
              onChange={(e) => setSender(e.target.value)}
              placeholder="e.g. HDFCBK, SBIBNK, or +919876543210"
              className="w-full bg-surface-alt border border-border rounded-xl px-4 py-2.5 text-sm text-slate-200 outline-none focus:border-primary/50 transition-colors"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Suspicious SMS / WhatsApp Message
            </label>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              maxLength={2000}
              placeholder="Paste a suspicious message here... (e.g. Congratulations! You have won... or Your OTP is...)"
              className="w-full h-32 bg-surface-alt border border-border rounded-xl p-4 text-sm text-slate-200 resize-none outline-none focus:border-primary/50 transition-colors"
            />
          </div>

          <div className="flex justify-between items-center flex-wrap gap-3">
            <span className="text-xs text-slate-500 font-mono">{text.length}/2000 chars</span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleClear}
                disabled={loading || (!text && !sender && !investigation)}
                className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-medium border border-border text-slate-400 hover:text-slate-200 hover:bg-surface-hover disabled:opacity-40 transition-colors cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Clear
              </button>
              <button type="submit" disabled={loading || !text.trim()} className="btn-primary">
                Analyze Message
              </button>
            </div>
          </div>
        </form>

        {/* Expandable Demo Test Cases */}
        <div className="border-t border-border bg-surface-alt/40 px-5 py-3">
          <button
            type="button"
            onClick={() => setDemosOpen(!demosOpen)}
            className="w-full flex items-center justify-between text-xs font-semibold text-slate-400 hover:text-slate-200 cursor-pointer"
          >
            <span className="flex items-center gap-2">
              <Sparkles className="w-3.5 h-3.5 text-primary" />
              Example Test Cases (DEMONSTRATION / TEST CASES — click to populate, never auto-submits)
            </span>
            {demosOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>

          {demosOpen && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 mt-3">
              {DEMO_SMS_CASES.map((demo, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => {
                    setSender(demo.sender);
                    setText(demo.message);
                    setInvestigation(null);
                    setAwaitingContext(false);
                    setError(null);
                  }}
                  className="text-left p-3 rounded-xl border border-border bg-surface/60 hover:border-primary/40 hover:bg-surface-hover transition-colors cursor-pointer"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="text-xs font-semibold text-slate-200">{demo.label}</span>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-primary/10 text-primary">
                      {demo.badge}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 line-clamp-2">{demo.message}</p>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="glass-card p-5 border border-danger/30 bg-danger/5">
          <p className="text-sm text-danger">{error}</p>
        </div>
      )}

      {loading && (
        <div className="glass-card p-10 flex flex-col items-center justify-center">
          <div className="w-12 h-12 rounded-full border-2 border-primary/20 border-t-primary animate-spin mb-4" />
          <p className="text-sm text-slate-400">Running multi-agent SMS classification & evidence verification...</p>
        </div>
      )}

      {/* Optional Step 2: Context Questions */}
      {investigation && awaitingContext && !loading && (
        <div className="space-y-4">
          <div className="glass-card p-4 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-slate-400 font-semibold">Detected Type:</span>
              <span className="px-2.5 py-1 rounded-lg bg-primary/15 text-primary font-mono">
                {analyzedClass.replace(/_/g, ' ')}
              </span>
              {entitiesMeta?.company_name && (
                <span className="px-2.5 py-1 rounded-lg bg-secondary/15 text-accent font-mono">
                  Entity: {entitiesMeta.company_name}
                </span>
              )}
              {safeSignalsMeta?.safe_signals_found?.length > 0 && (
                <span className="px-2.5 py-1 rounded-lg bg-success/15 text-success font-mono">
                  Safe Signals: {safeSignalsMeta.safe_signals_found.length}
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={() => setAwaitingContext(false)}
              className="text-xs text-slate-400 hover:text-primary underline cursor-pointer"
            >
              Skip to report & SMS AI Copilot →
            </button>
          </div>

          <ContextQuestions
            questions={questionsForStep}
            onComplete={(answers) => submitContext(answers)}
          />
        </div>
      )}

      {/* Step 3: Full Result + Embedded SMS AI Copilot */}
      {investigation && activeReport && !awaitingContext && !loading && (
        <div className="space-y-5">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-2 text-xs text-slate-500 flex-wrap">
              <Shield className="w-3.5 h-3.5 text-primary" />
              Scan ID: <span className="text-slate-400 font-mono">{investigation.scan_id}</span>
              {investigation.evidence_bundle?.detected_language && (
                <span className="px-2 py-0.5 rounded bg-primary/10 border border-primary/25 text-[11px] font-mono text-primary">
                  Lang: {investigation.evidence_bundle.detected_language}
                </span>
              )}
              {originalReport && investigation.updated_report && (
                <span className="ml-2 px-2 py-0.5 rounded bg-surface-alt border border-border text-[11px] font-mono text-slate-300">
                  Original: {originalReport.verdict} ({originalReport.risk_score}) → Updated: {activeReport.verdict} ({activeReport.risk_score})
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <ReportExport report={activeReport} />
              <button
                onClick={() => setFeedbackOpen(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-surface-alt border border-border text-slate-400 hover:text-slate-200 hover:border-primary/30 transition-colors cursor-pointer"
              >
                <Flag className="w-3.5 h-3.5" /> Feedback
              </button>
            </div>
          </div>

          {isUnexpectedOtp && <UnexpectedOTPAlert />}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2">
              <VerdictBanner verdict={activeReport.verdict} category={activeReport.category} riskScore={activeReport.risk_score} />
            </div>
            <div className="lg:col-span-1">
              <RiskGauge score={activeReport.risk_score} confidence={activeReport.confidence} verdict={activeReport.verdict} size={200} />
            </div>
          </div>

          {/* Dedicated Scan-Isolated SMS AI Copilot */}
          <ScanCopilotPanel
            title="TRUSTRA SMS INVESTIGATOR"
            investigation={investigation}
            onInvestigationUpdated={(nextInv) => setInvestigation(nextInv)}
          />

          <InvestigationFlowchart flowchart={buildFlowchartFromReport(activeReport, submittedAnswers)} />

          <EvidenceFusionMatrix
            report={activeReport}
            safeSignalsCount={safeSignalsMeta?.safe_signals_found?.length}
            senderSuspicious={Boolean(safeSignalsMeta?.sender_is_suspicious)}
            contextAnswers={submittedAnswers}
          />

          <IncidentPlaybook report={activeReport} />

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ScamDNARadar dna={activeReport.scam_dna} />
            {activeReport.attack_chain && activeReport.attack_chain.length > 0 && (
              <AttackChainFlow steps={activeReport.attack_chain} />
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <EvidencePanel
              evidence={activeReport.evidence}
              suspiciousTerms={activeReport.suspicious_terms}
              extractedUrls={activeReport.extracted_urls}
            />
            {activeReport.explainability && <ExplainabilityBreakdown data={activeReport.explainability} />}
          </div>

          {activeReport.recommended_actions?.length > 0 && (
            <div className="glass-card p-5">
              <div className="flex items-center gap-2 mb-3">
                <Lightbulb className="w-4 h-4 text-warning" />
                <h3 className="text-sm font-semibold text-slate-300">What You Should Do</h3>
              </div>
              <div className="space-y-2">
                {activeReport.recommended_actions.map((action, i) => (
                  <div key={i} className="flex items-start gap-2.5 text-xs text-slate-300">
                    <CheckCircle className="w-3.5 h-3.5 text-success mt-0.5 shrink-0" />
                    <span>{action}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {isHighRiskOrCritical && <EmergencyActions />}

          {activeReport.limitations?.length > 0 && (
            <div className="glass-card p-4 flex items-start gap-2.5 text-xs text-slate-500">
              <Info className="w-4 h-4 shrink-0 mt-0.5 text-slate-400" />
              <div className="space-y-1">
                {activeReport.limitations.map((lim, i) => (
                  <p key={i}>{lim}</p>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {feedbackOpen && activeReport && (
        <FeedbackModal analysisId={activeReport.analysis_id} onClose={() => setFeedbackOpen(false)} />
      )}
    </div>
  );
}
