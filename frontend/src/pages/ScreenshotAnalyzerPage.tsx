import { useEffect, useState } from 'react';
import {
  Shield,
  Image as ImageIcon,
  UploadCloud,
  Trash2,
  FileText,
  Lightbulb,
  CheckCircle,
} from 'lucide-react';
import RiskGauge from '@/components/RiskGauge';
import VerdictBanner from '@/components/VerdictBanner';
import ScamDNARadar from '@/components/ScamDNARadar';
import AttackChainFlow from '@/components/AttackChainFlow';
import EvidencePanel from '@/components/EvidencePanel';
import ExplainabilityBreakdown from '@/components/ExplainabilityBreakdown';
import ReportExport from '@/components/ReportExport';
import EmergencyActions from '@/components/result/EmergencyActions';
import InvestigationFlowchart, { buildFlowchartFromReport } from '@/components/InvestigationFlowchart';
import EvidenceFusionMatrix from '@/components/EvidenceFusionMatrix';
import IncidentPlaybook from '@/components/result/IncidentPlaybook';
import ScanCopilotPanel from '@/components/ScanCopilotPanel';
import { api } from '@/services/api';
import type { ScanInvestigationResponse } from '@/types';

export default function ScreenshotAnalyzerPage() {
  const [loading, setLoading] = useState(false);
  const [stageLabel, setStageLabel] = useState('');
  const [extractedText, setExtractedText] = useState('');
  const [manualOcrText, setManualOcrText] = useState('');
  const [ocrConfidence, setOcrConfidence] = useState<number | undefined>(undefined);
  const [investigation, setInvestigation] = useState<ScanInvestigationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null);
      return;
    }
    const objUrl = URL.createObjectURL(file);
    setPreviewUrl(objUrl);
    return () => URL.revokeObjectURL(objUrl);
  }, [file]);

  const handleSelectFile = (selected: File | null) => {
    setFile(selected);
    setInvestigation(null);
    setExtractedText('');
    setOcrConfidence(undefined);
    setError(null);
  };

  const analyzeScreenshot = async (e: React.FormEvent) => {
    e.preventDefault();
    const typedText = manualOcrText.trim();
    if (!file && !typedText) return;
    setLoading(true);
    setError(null);
    setInvestigation(null);
    setExtractedText('');
    setOcrConfidence(undefined);

    try {
      let ocrText = typedText;
      let conf: number | undefined = typedText ? 100 : undefined;

      if (!ocrText && file) {
        setStageLabel('Reading image & extracting visible text via OCR...');
        try {
          const Tesseract = (await import('tesseract.js')).default;
          const result = await Tesseract.recognize(file, 'eng');
          ocrText = (result.data?.text || '').trim();
          if (typeof result.data?.confidence === 'number') {
            conf = Math.round(result.data.confidence);
          }
        } catch {
          ocrText = '';
        }
      }

      if (ocrText.length >= 1) {
        setExtractedText(ocrText);
        setOcrConfidence(conf);
      }

      setStageLabel('Initializing Screenshot AI Copilot & multi-agent analysis...');
      const inv = await api.createScreenshotScan(
        ocrText.length >= 5 ? null : file,
        ocrText.length >= 1 ? ocrText : undefined,
        conf
      );
      setInvestigation(inv);
    } catch (err: any) {
      setError(err.message || 'Analysis failed. Is the backend running?');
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
          <ImageIcon className="w-6 h-6 text-primary" /> Screenshot Scam Scanner & Screenshot AI Copilot
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Extract visible text locally via OCR and investigate with a dedicated Multi-Agent Screenshot AI Copilot
        </p>
      </div>

      <div className="glass-card overflow-hidden">
        <form onSubmit={analyzeScreenshot} className="p-5 bg-surface/50 space-y-4">
          <label
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              const dropped = e.dataTransfer.files?.[0];
              if (dropped) handleSelectFile(dropped);
            }}
            className={`border-2 border-dashed rounded-xl p-8 flex flex-col items-center justify-center cursor-pointer transition-colors group ${
              dragOver
                ? 'border-primary bg-primary/10'
                : 'border-border hover:border-primary/50 hover:bg-surface-alt'
            }`}
          >
            <input
              type="file"
              className="hidden"
              accept="image/png,image/jpeg,image/jpg,image/webp"
              onChange={(e) => handleSelectFile(e.target.files?.[0] || null)}
            />
            {previewUrl ? (
              <img
                src={previewUrl}
                alt="Screenshot preview"
                className="max-h-64 rounded-lg border border-border object-contain mb-3"
              />
            ) : (
              <UploadCloud className="w-10 h-10 text-slate-500 group-hover:text-primary mb-3" />
            )}
            <p className="text-sm text-slate-300 font-medium">
              {file ? file.name : 'Drop your screenshot here or Browse Files'}
            </p>
            <p className="text-xs text-slate-500 mt-1">Accepted formats: PNG, JPG, JPEG, WEBP</p>
          </label>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Optional Screenshot OCR / Visible Text (paste if screenshot text is Hindi/Telugu or blurry)
            </label>
            <textarea
              value={manualOcrText}
              onChange={(e) => setManualOcrText(e.target.value)}
              rows={2}
              placeholder="e.g. Payment successful - ₹15,000 or visible text from the screenshot..."
              className="w-full bg-surface-alt border border-border rounded-xl p-3 text-xs text-slate-200 resize-none outline-none focus:border-primary/50 transition-colors"
            />
          </div>

          <div className="flex justify-end items-center gap-2">
            {(file || manualOcrText) && (
              <button
                type="button"
                onClick={() => {
                  handleSelectFile(null);
                  setManualOcrText('');
                }}
                className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-medium border border-border text-slate-400 hover:text-danger hover:border-danger/40 transition-colors cursor-pointer"
              >
                <Trash2 className="w-3.5 h-3.5" /> Remove
              </button>
            )}
            <button type="submit" disabled={loading || (!file && !manualOcrText.trim())} className="btn-primary">
              Analyze Screenshot
            </button>
          </div>
        </form>
      </div>

      {extractedText && (
        <div className="glass-card p-4 border border-primary/20">
          <div className="flex items-center justify-between gap-2 text-xs font-semibold text-primary mb-2">
            <span className="flex items-center gap-2">
              <FileText className="w-4 h-4" /> Extracted Text from Screenshot (OCR)
            </span>
            {ocrConfidence !== undefined && (
              <span className="font-mono text-slate-400">OCR Confidence: {ocrConfidence}%</span>
            )}
          </div>
          <p className="text-xs text-slate-300 font-mono whitespace-pre-wrap bg-surface-alt/70 p-3 rounded-lg">
            {extractedText}
          </p>
        </div>
      )}

      {error && (
        <div className="glass-card p-5 border border-danger/30 bg-danger/5">
          <p className="text-sm text-danger">{error}</p>
        </div>
      )}

      {loading && (
        <div className="glass-card p-10 flex flex-col items-center justify-center">
          <div className="w-12 h-12 rounded-full border-2 border-primary/20 border-t-primary animate-spin mb-4" />
          <p className="text-sm text-slate-300 font-medium">{stageLabel || 'Processing screenshot...'}</p>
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

          {/* Dedicated Scan-Isolated Screenshot AI Copilot */}
          <ScanCopilotPanel
            title="TRUSTRA SCREENSHOT INVESTIGATOR"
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
