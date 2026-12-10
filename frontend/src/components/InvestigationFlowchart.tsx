import { useState } from 'react';
import { ArrowRight, GitBranch, CheckCircle2, AlertTriangle, ShieldAlert, Info } from 'lucide-react';
import type { AnalysisReport, FlowchartData, FlowchartNode } from '@/types';

const STATUS_STYLE: Record<
  string,
  { border: string; bg: string; badge: string; icon: typeof Info }
> = {
  info: {
    border: 'border-cyan-400/30',
    bg: 'bg-cyan-500/10',
    badge: 'text-cyan-400',
    icon: Info,
  },
  safe: {
    border: 'border-emerald-400/30',
    bg: 'bg-emerald-500/10',
    badge: 'text-emerald-400',
    icon: CheckCircle2,
  },
  warning: {
    border: 'border-amber-400/35',
    bg: 'bg-amber-500/10',
    badge: 'text-amber-400',
    icon: AlertTriangle,
  },
  high: {
    border: 'border-orange-400/40',
    bg: 'bg-orange-500/10',
    badge: 'text-orange-400',
    icon: ShieldAlert,
  },
  critical: {
    border: 'border-rose-500/50',
    bg: 'bg-rose-500/10',
    badge: 'text-rose-400',
    icon: ShieldAlert,
  },
};

export function buildFlowchartFromReport(
  report: AnalysisReport,
  contextAnswers?: Record<string, string>
): FlowchartData {
  const mlScore = report.explainability?.ml_score ?? 0;
  const ruleScore = report.explainability?.rule_score ?? 0;
  const tiChecked = Boolean(report.explainability?.threat_intel_contributed);
  const ctxCount = contextAnswers ? Object.keys(contextAnswers).length : 0;

  const verdictStatus =
    report.risk_score >= 75
      ? 'critical'
      : report.risk_score >= 50
      ? 'high'
      : report.risk_score >= 35
      ? 'warning'
      : 'safe';

  const nodes: FlowchartNode[] = [
    {
      id: 'n1',
      label: `1. Input (${report.input_type})`,
      detail: `${report.extracted_urls?.length || 0} URL(s) & ${report.suspicious_terms?.length || 0} term(s) parsed`,
      status: 'info',
    },
    {
      id: 'n2',
      label: `2. ML Model (${mlScore}/100)`,
      detail: `${report.model?.name || 'Classifier'} (${report.model?.type || 'ml'})`,
      status: mlScore >= 60 ? 'high' : mlScore >= 35 ? 'warning' : 'safe',
    },
    {
      id: 'n3',
      label: `3. Rule Engine (${ruleScore}/100)`,
      detail: `${report.evidence?.length || 0} indicator(s) triggered`,
      status: ruleScore >= 60 ? 'high' : ruleScore >= 30 ? 'warning' : 'safe',
    },
    {
      id: 'n4',
      label: tiChecked ? '4. Threat Intel + Context' : '4. Context Fusion',
      detail:
        ctxCount > 0
          ? `${ctxCount} user context answer(s) fused`
          : tiChecked
          ? 'External reputation feeds consulted'
          : 'Calibrated multi-signal fusion',
      status: ctxCount > 0 || tiChecked ? 'info' : 'warning',
    },
    {
      id: 'n5',
      label: `5. ${report.verdict} (${report.risk_score}/100)`,
      detail: `${report.confidence}% confidence • ${report.category.replace(/_/g, ' ')}`,
      status: verdictStatus,
    },
  ];

  const edges = [
    { from: 'n1', to: 'n2', label: 'Features' },
    { from: 'n2', to: 'n3', label: 'Rules' },
    { from: 'n3', to: 'n4', label: 'Signals' },
    { from: 'n4', to: 'n5', label: 'Verdict' },
  ];

  return {
    title: 'AI Investigation & Decision Flowchart',
    nodes,
    edges,
  };
}

interface Props {
  flowchart: FlowchartData;
  compact?: boolean;
}

export default function InvestigationFlowchart({ flowchart, compact = false }: Props) {
  const [selectedId, setSelectedId] = useState<string | null>(
    flowchart.nodes[flowchart.nodes.length - 1]?.id ?? null
  );

  if (!flowchart?.nodes?.length) return null;

  const selectedNode = flowchart.nodes.find((n) => n.id === selectedId);

  return (
    <div className="glass-card p-5 space-y-4 border border-primary/20">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-2">
          <GitBranch className="w-4 h-4 text-primary" />
          <h3 className="text-sm font-semibold text-slate-200">{flowchart.title}</h3>
        </div>
        <span className="text-[11px] font-mono text-slate-500">
          Click any step to inspect reasoning
        </span>
      </div>

      <div className={`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3 ${compact ? 'text-xs' : ''}`}>
        {flowchart.nodes.map((node, idx) => {
          const style = STATUS_STYLE[node.status] || STATUS_STYLE.info;
          const Icon = style.icon;
          const isSelected = selectedId === node.id;
          const edge = flowchart.edges.find((e) => e.from === node.id);

          return (
            <div key={node.id} className="flex items-stretch gap-2 min-w-0">
              <button
                type="button"
                onClick={() => setSelectedId(node.id)}
                className={`flex-1 text-left p-3 rounded-xl border transition-all cursor-pointer min-w-0 ${style.border} ${style.bg} ${
                  isSelected ? 'ring-1 ring-primary shadow-[0_0_16px_rgba(0,240,255,0.18)]' : 'hover:brightness-110'
                }`}
              >
                <div className="flex items-start gap-1.5 mb-1">
                  <Icon className={`w-3.5 h-3.5 shrink-0 mt-0.5 ${style.badge}`} />
                  <span className={`text-xs font-bold leading-snug ${style.badge}`}>{node.label}</span>
                </div>
                <p className="text-[11px] text-slate-300 leading-snug">{node.detail}</p>
                {edge?.label && idx < flowchart.nodes.length - 1 && (
                  <div className="mt-2 pt-1.5 border-t border-white/10 flex items-center gap-1 text-[10px] font-mono text-slate-400">
                    <span>Next: {edge.label}</span>
                    <ArrowRight className="w-3 h-3 text-primary/70 shrink-0" />
                  </div>
                )}
              </button>
            </div>
          );
        })}
      </div>

      {selectedNode && (
        <div className="px-3.5 py-2.5 rounded-xl bg-surface-alt/80 border border-border text-xs flex items-center justify-between gap-3 flex-wrap">
          <div>
            <span className="text-slate-400 font-semibold">{selectedNode.label}: </span>
            <span className="text-slate-200">{selectedNode.detail}</span>
          </div>
          <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-surface border border-border text-slate-400">
            Status: {selectedNode.status}
          </span>
        </div>
      )}
    </div>
  );
}
