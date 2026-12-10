import { Cpu, BookOpen, ShieldCheck, Globe, UserCheck } from 'lucide-react';
import type { AnalysisReport } from '@/types';

interface Props {
  report: AnalysisReport;
  safeSignalsCount?: number;
  senderSuspicious?: boolean;
  contextAnswers?: Record<string, string>;
}

export default function EvidenceFusionMatrix({
  report,
  safeSignalsCount,
  senderSuspicious,
  contextAnswers,
}: Props) {
  const mlScore = report.explainability?.ml_score ?? 0;
  const ruleScore = report.explainability?.rule_score ?? 0;
  const tiResults = report.threat_intelligence || [];
  const tiOk = tiResults.filter((t) => t.query_status === 'OK');
  const tiMalicious = tiOk.some((t) => t.known_malicious);
  const ctxEntries = contextAnswers ? Object.entries(contextAnswers) : [];

  const sources = [
    {
      name: 'ML Classifier',
      icon: Cpu,
      score: `${mlScore}/100`,
      status: report.model?.name || 'Active',
      tone: mlScore >= 60 ? 'text-danger' : mlScore >= 35 ? 'text-warning' : 'text-cyan-400',
    },
    {
      name: 'Rule Engine',
      icon: BookOpen,
      score: `${ruleScore}/100`,
      status: `${report.evidence?.length || 0} evidence rule(s)`,
      tone: ruleScore >= 60 ? 'text-danger' : ruleScore >= 30 ? 'text-warning' : 'text-success',
    },
    {
      name: 'Safe & Header Check',
      icon: ShieldCheck,
      score:
        safeSignalsCount !== undefined
          ? `${safeSignalsCount} safe`
          : report.extracted_urls?.length
          ? `${report.extracted_urls.length} URL(s)`
          : 'Checked',
      status: senderSuspicious
        ? 'Mobile number spoofing bank'
        : safeSignalsCount && safeSignalsCount > 0
        ? 'Legitimate safety phrases found'
        : 'No header spoofing flagged',
      tone: senderSuspicious ? 'text-danger' : 'text-success',
    },
    {
      name: 'Threat Intelligence',
      icon: Globe,
      score: tiOk.length > 0 ? (tiMalicious ? 'FLAGGED' : 'Clean') : 'Offline / N/A',
      status:
        tiOk.length > 0
          ? `${tiOk.length} feed(s) queried`
          : 'No live TI keys active (fallback safe)',
      tone: tiMalicious ? 'text-danger' : tiOk.length > 0 ? 'text-success' : 'text-slate-400',
    },
    {
      name: 'User Context',
      icon: UserCheck,
      score: ctxEntries.length > 0 ? `${ctxEntries.length} answered` : 'Text/URL only',
      status:
        ctxEntries.length > 0
          ? ctxEntries.map(([k, v]) => `${k}:${v}`).slice(0, 2).join(', ')
          : 'No user answers submitted',
      tone: ctxEntries.length > 0 ? 'text-primary' : 'text-slate-400',
    },
  ];

  return (
    <div className="glass-card p-5 space-y-3">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-sm font-semibold text-slate-200">Multi-Source Evidence Fusion</h3>
        <span className="text-[11px] text-slate-500 font-mono">
          5 independent signals → 1 calibrated verdict
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {sources.map(({ name, icon: Icon, score, status, tone }) => (
          <div
            key={name}
            className="p-3 rounded-xl bg-surface-alt/70 border border-border flex flex-col justify-between gap-1.5"
          >
            <div className="flex items-center justify-between gap-1">
              <span className="text-[11px] font-medium text-slate-400 truncate">{name}</span>
              <Icon className={`w-3.5 h-3.5 shrink-0 ${tone}`} />
            </div>
            <div className={`text-sm font-bold font-mono ${tone}`}>{score}</div>
            <div className="text-[11px] text-slate-500 leading-tight line-clamp-2">{status}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
