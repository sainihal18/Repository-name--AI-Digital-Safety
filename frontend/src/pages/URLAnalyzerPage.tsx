import { useMemo, useState } from 'react';
import {
  Shield,
  Link2,
  Sparkles,
  ChevronDown,
  ChevronUp,
  RotateCcw,
  Lightbulb,
  CheckCircle,
  AlertTriangle,
  Lock,
  Unlock,
} from 'lucide-react';
import RiskGauge from '@/components/RiskGauge';
import VerdictBanner from '@/components/VerdictBanner';
import ScamDNARadar from '@/components/ScamDNARadar';
import AttackChainFlow from '@/components/AttackChainFlow';
import EvidencePanel from '@/components/EvidencePanel';
import ThreatIntelCards from '@/components/ThreatIntelCards';
import ExplainabilityBreakdown from '@/components/ExplainabilityBreakdown';
import ReportExport from '@/components/ReportExport';
import EmergencyActions from '@/components/result/EmergencyActions';
import InvestigationFlowchart, { buildFlowchartFromReport } from '@/components/InvestigationFlowchart';
import EvidenceFusionMatrix from '@/components/EvidenceFusionMatrix';
import IncidentPlaybook from '@/components/result/IncidentPlaybook';
import ScanCopilotPanel from '@/components/ScanCopilotPanel';
import { api } from '@/services/api';
import type { ScanInvestigationResponse } from '@/types';

const DEMO_URLS = [
  {
    label: 'Trusted Official Domain (Demo)',
    badge: 'Low Risk',
    url: 'https://www.hdfcbank.com/personal/ways-to-bank/online-banking',
  },
  {
    label: 'Lookalike Banking Phishing (Demo)',
    badge: 'High Risk',
    url: 'http://sbi-kyc-verify-account-update.xyz/login.php?session=verify',
  },
  {
    label: 'IP-Hosted Credential Trap (Demo)',
    badge: 'Critical',
    url: 'http://192.168.45.12/paytm-wallet-kyc/confirm-otp.html',
  },
];

export default function URLAnalyzerPage() {
  const [loading, setLoading] = useState(false);
  const [investigation, setInvestigation] = useState<ScanInvestigationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [demosOpen, setDemosOpen] = useState(true);
  const [url, setUrl] = useState('');

  const parsedPreview = useMemo(() => {
    const trimmed = url.trim();
    if (!trimmed) return null;
    try {
      const normalized = /^https?:\/\//i.test(trimmed) ? trimmed : `http://${trimmed}`;
      const parsed = new URL(normalized);
      return {
        protocol: parsed.protocol.replace(':', '').toUpperCase(),
        isHttps: parsed.protocol === 'https:',
        host: parsed.hostname,
        path: parsed.pathname + parsed.search,
      };
    } catch {
      return null;
    }
  }, [url]);

  const analyzeInitial = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError(null);
    setInvestigation(null);
    try {
      const inv = await api.createUrlScan(url.trim());
      setInvestigation(inv);
    } catch (err: any) {
      setError(err.message || 'Analysis failed. Please verify the URL format and backend status.');
    } finally {
      setLoading(false);
    }
  };

  const activeReport = investigation ? investigation.updated_report || investigation.original_report : null;
  const isHighRiskOrCritical =
    activeReport && (activeReport.verdict === 'HIGH RISK' || activeReport.verdict === 'CRITICAL');

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-slate-100 flex items-center gap-2">
          <Link2 className="w-6 h-6 text-primary" /> URL Safety Scanner & URL AI Copilot
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Multi-source phishing inspection paired with a dedicated, scan-isolated Multi-Agent URL AI Copilot
        </p>
      </div>

      <div className="glass-card overflow-hidden">
        <form onSubmit={analyzeInitial} className="p-5 bg-surface/50 space-y-4">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Paste a suspicious URL (never open suspicious links directly)..."
            className="w-full bg-surface-alt border border-border rounded-xl px-4 py-3 text-sm text-slate-200 font-mono outline-none focus:border-primary/50 transition-colors"
          />

          {parsedPreview && (
            <div className="flex flex-wrap items-center gap-3 text-xs p-3 rounded-xl bg-surface-alt/70 border border-border">
              <span
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded font-mono font-semibold ${
                  parsedPreview.isHttps
                    ? 'bg-success/15 text-success'
                    : 'bg-warning/15 text-warning'
                }`}
              >
                {parsedPreview.isHttps ? <Lock className="w-3 h-3" /> : <Unlock className="w-3 h-3" />}
                {parsedPreview.protocol}
              </span>
              <span className="text-slate-400">
                Domain: <strong className="text-slate-200 font-mono">{parsedPreview.host}</strong>
              </span>
              {parsedPreview.path && parsedPreview.path !== '/' && (
                <span className="text-slate-500 font-mono truncate max-w-md">
                  Path: {parsedPreview.path}
                </span>
              )}
            </div>
          )}

          <div className="flex justify-between items-center flex-wrap gap-3">
            <span className="text-xs text-slate-500 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5 text-warning" />
              Safe inspection mode: URLs are analyzed statically and never opened in your browser
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setUrl('');
                  setInvestigation(null);
                  setError(null);
                }}
                disabled={loading || (!url && !investigation)}
                className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-medium border border-border text-slate-400 hover:text-slate-200 hover:bg-surface-hover disabled:opacity-40 transition-colors cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Clear
              </button>
              <button type="submit" disabled={loading || !url.trim()} className="btn-primary">
                Analyze URL
              </button>
            </div>
          </div>
        </form>

        <div className="border-t border-border bg-surface-alt/40 px-5 py-3">
          <button
            type="button"
            onClick={() => setDemosOpen(!demosOpen)}
            className="w-full flex items-center justify-between text-xs font-semibold text-slate-400 hover:text-slate-200 cursor-pointer"
          >
            <span className="flex items-center gap-2">
              <Sparkles className="w-3.5 h-3.5 text-primary" />
              Try a Demo URL (TEST / DEMO EXAMPLES — do not visit suspicious URLs)
            </span>
            {demosOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>

          {demosOpen && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5 mt-3">
              {DEMO_URLS.map((demo, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => {
                    setUrl(demo.url);
                    setInvestigation(null);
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
                  <p className="text-xs text-slate-500 font-mono truncate">{demo.url}</p>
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
          <p className="text-sm text-slate-400">Running lexical, ML, Threat Intel & Multi-Agent URL Copilot...</p>
        </div>
      )}

      {investigation && activeReport && !loading && (
        <div className="space-y-5">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Shield className="w-3.5 h-3.5 text-primary" />
              Scan ID: <span className="text-slate-400 font-mono">{investigation.scan_id}</span>
            </div>
            <ReportExport report={activeReport} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2">
              <VerdictBanner verdict={activeReport.verdict} category={activeReport.category} riskScore={activeReport.risk_score} />
            </div>
            <div className="lg:col-span-1">
              <RiskGauge score={activeReport.risk_score} confidence={activeReport.confidence} verdict={activeReport.verdict} size={200} />
            </div>
          </div>

          {/* Dedicated Scan-Isolated URL AI Copilot */}
          <ScanCopilotPanel
            title="TRUSTRA URL INVESTIGATOR"
            investigation={investigation}
            onInvestigationUpdated={(nextInv) => setInvestigation(nextInv)}
          />

          <InvestigationFlowchart flowchart={buildFlowchartFromReport(activeReport, investigation.context_answers)} />

          <EvidenceFusionMatrix report={activeReport} contextAnswers={investigation.context_answers} />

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

          {activeReport.threat_intelligence?.length > 0 && <ThreatIntelCards results={activeReport.threat_intelligence} />}

          {activeReport.recommended_actions?.length > 0 && (
            <div className="glass-card p-5">
              <div className="flex items-center gap-2 mb-3">
                <Lightbulb className="w-4 h-4 text-warning" />
                <h3 className="text-sm font-semibold text-slate-300">Recommended Actions</h3>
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
        </div>
      )}
    </div>
  );
}
