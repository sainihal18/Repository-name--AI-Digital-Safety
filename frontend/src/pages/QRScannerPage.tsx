import { useRef, useState } from 'react';
import {
  QrCode,
  Upload,
  Scan,
  Sparkles,
  Lightbulb,
  CheckCircle,
  Shield,
  AlertTriangle,
} from 'lucide-react';
import jsQR from 'jsqr';
import QRCode from 'qrcode';
import { api } from '@/services/api';
import type { AnalysisReport } from '@/types';
import VerdictBanner from '@/components/VerdictBanner';
import RiskGauge from '@/components/RiskGauge';
import ScamDNARadar from '@/components/ScamDNARadar';
import AttackChainFlow from '@/components/AttackChainFlow';
import EvidencePanel from '@/components/EvidencePanel';
import ExplainabilityBreakdown from '@/components/ExplainabilityBreakdown';
import ThreatIntelCards from '@/components/ThreatIntelCards';
import ReportExport from '@/components/ReportExport';
import InvestigationFlowchart, { buildFlowchartFromReport } from '@/components/InvestigationFlowchart';
import EvidenceFusionMatrix from '@/components/EvidenceFusionMatrix';
import IncidentPlaybook from '@/components/result/IncidentPlaybook';
import EmergencyActions from '@/components/result/EmergencyActions';

const DEMO_QR_PAYLOADS = [
  {
    label: 'Malicious Phishing QR (Demo)',
    badge: 'Critical',
    payload: 'http://sbi-kyc-verify-account-update.xyz/login.php?ref=qr',
  },
  {
    label: 'Suspicious UPI Collect QR (Demo)',
    badge: 'Payment Trap',
    payload: 'upi://pay?pa=rewardclaim99@ybl&pn=CashbackPrize&am=4999&tn=PayProcessingFeeToReceivePrize',
  },
  {
    label: 'Official Bank Portal QR (Demo)',
    badge: 'Low Risk',
    payload: 'https://www.hdfcbank.com/personal/ways-to-bank/online-banking',
  },
];

async function decodeQrFromImageSource(src: string): Promise<string | null> {
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = img.naturalWidth || img.width;
      canvas.height = img.naturalHeight || img.height;
      const ctx = canvas.getContext('2d');
      if (!ctx) return resolve(null);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const code = jsQR(imageData.data, imageData.width, imageData.height, {
        inversionAttempts: 'attemptBoth',
      });
      resolve(code ? code.data : null);
    };
    img.onerror = () => resolve(null);
    img.src = src;
  });
}

export default function QRScannerPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [decodedPayload, setDecodedPayload] = useState<string>('');
  const [whereFound, setWhereFound] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFile = (selected: File) => {
    setFile(selected);
    const url = URL.createObjectURL(selected);
    setPreview(url);
    setDecodedPayload('');
    setReport(null);
    setError(null);
  };

  const handleLoadDemoQR = async (payload: string) => {
    setError(null);
    setReport(null);
    setFile(null);
    setDecodedPayload(payload);
    try {
      const dataUrl = await QRCode.toDataURL(payload, {
        width: 260,
        margin: 2,
        color: { dark: '#050A15', light: '#FFFFFF' },
      });
      setPreview(dataUrl);
    } catch {
      setPreview(null);
    }
  };

  const scanQr = async () => {
    setLoading(true);
    setError(null);
    setReport(null);
    try {
      let payload = decodedPayload.trim();

      if (!payload && preview) {
        const decoded = await decodeQrFromImageSource(preview);
        if (decoded) {
          payload = decoded;
          setDecodedPayload(decoded);
        }
      }

      if (payload) {
        const res = await api.analyzeQrPayload(payload);
        setReport(res);
      } else if (file) {
        const fallback = await api.analyzeQR(file);
        if (fallback.decoded_url) {
          setDecodedPayload(fallback.decoded_url);
          const res = await api.analyzeQrPayload(fallback.decoded_url);
          setReport(res);
        } else {
          setError(fallback.message || 'No QR code could be decoded from this image.');
        }
      } else {
        setError('Upload a QR image or choose a demo QR code first.');
      }
    } catch (e: any) {
      setError(e.message || 'Failed to analyze QR payload.');
    } finally {
      setLoading(false);
    }
  };

  const isHighRiskOrCritical =
    report && (report.verdict === 'HIGH RISK' || report.verdict === 'CRITICAL');

  const qrContext: Record<string, string> = {};
  if (whereFound) qrContext['qr_source'] = whereFound;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-10">
      <div>
        <h1 className="text-2xl font-bold text-slate-100 flex items-center gap-2">
          <QrCode className="w-6 h-6 text-primary" /> QR Code Threat Scanner
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Decode QR images locally in your browser via jsQR and inspect embedded URLs or UPI payment traps before scanning with your phone
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Upload / Preview */}
        <div className="glass-card p-5 flex flex-col space-y-4">
          <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <Upload className="w-4 h-4 text-primary" /> Upload or Generate Test QR
          </h2>

          <div
            className={`flex-1 min-h-[240px] border-2 border-dashed rounded-xl flex flex-col items-center justify-center p-6 text-center cursor-pointer transition-colors ${
              preview ? 'border-primary/50 bg-primary/5' : 'border-border hover:border-primary/40'
            }`}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (e.dataTransfer.files?.[0]) handleFile(e.dataTransfer.files[0]);
            }}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              type="file"
              ref={fileInputRef}
              className="hidden"
              accept="image/png,image/jpeg,image/jpg,image/webp"
              onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
            />
            {preview ? (
              <img src={preview} alt="QR Preview" className="max-h-52 rounded-lg bg-white p-2 shadow-lg" />
            ) : (
              <div className="text-slate-500 space-y-2">
                <QrCode className="w-12 h-12 mx-auto opacity-50" />
                <p className="text-sm font-medium text-slate-300">Click or Drag & Drop QR Image</p>
                <p className="text-xs">PNG, JPG, WEBP</p>
              </div>
            )}
          </div>

          {/* Demo QR Generator Buttons */}
          <div className="space-y-2">
            <span className="text-xs font-semibold text-slate-400 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-primary" />
              Generate Real Scannable Demo QR (Test Cases)
            </span>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              {DEMO_QR_PAYLOADS.map((d) => (
                <button
                  key={d.label}
                  type="button"
                  onClick={() => handleLoadDemoQR(d.payload)}
                  className="text-left p-2.5 rounded-xl border border-border bg-surface-alt/60 hover:border-primary/40 transition-colors cursor-pointer"
                >
                  <div className="text-[11px] font-semibold text-slate-200">{d.label}</div>
                  <div className="text-[10px] font-mono text-primary mt-0.5">{d.badge}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Context & Decoded Payload */}
        <div className="glass-card p-5 flex flex-col justify-between space-y-4">
          <div className="space-y-4">
            <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
              <Scan className="w-4 h-4 text-primary" /> Context & Payload Inspection
            </h2>

            <div className="p-3.5 rounded-xl bg-surface-alt/70 border border-border space-y-2">
              <span className="text-xs font-medium text-slate-400 block">
                Where did you find this QR code?
              </span>
              <div className="flex flex-wrap gap-1.5 text-xs">
                {['WhatsApp / SMS', 'Public Poster / Parking', 'Email Invoice', 'Unknown Caller Request'].map(
                  (src) => (
                    <button
                      key={src}
                      type="button"
                      onClick={() => setWhereFound(whereFound === src ? '' : src)}
                      className={`px-2.5 py-1 rounded-lg border transition-colors cursor-pointer ${
                        whereFound === src
                          ? 'bg-primary/15 border-primary/50 text-primary'
                          : 'border-border text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {src}
                    </button>
                  )
                )}
              </div>
            </div>

            <div>
              <label className="text-xs font-medium text-slate-400 block mb-1.5">
                Decoded QR Payload (auto-filled when scanned or enter manually)
              </label>
              <textarea
                value={decodedPayload}
                onChange={(e) => setDecodedPayload(e.target.value)}
                placeholder="QR payload (URL or upi://...) will appear here..."
                className="w-full h-28 bg-surface-alt border border-border rounded-xl p-3 text-xs font-mono text-primary outline-none focus:border-primary/50 resize-none"
              />
            </div>

            <div className="p-3 rounded-xl bg-warning/5 border border-warning/25 flex items-start gap-2.5 text-xs text-slate-300">
              <AlertTriangle className="w-4 h-4 text-warning shrink-0 mt-0.5" />
              <span>
                <strong>UPI QR Safety Rule:</strong> Entering your UPI PIN after scanning a QR code{' '}
                <em>always sends money</em> — you never scan a QR or enter a PIN to receive cashback or refunds.
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={scanQr}
            disabled={loading || (!preview && !decodedPayload.trim())}
            className="btn-primary w-full py-3"
          >
            <Scan className="w-4 h-4" />
            {loading ? 'Analyzing QR Payload...' : 'Decode & Run Full Threat Analysis'}
          </button>
        </div>
      </div>

      {error && (
        <div className="glass-card p-5 border border-danger/30 bg-danger/5">
          <p className="text-sm text-danger">{error}</p>
        </div>
      )}

      {report && !loading && (
        <div className="space-y-5">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Shield className="w-3.5 h-3.5 text-primary" />
              Analysis ID: <span className="text-slate-400 font-mono">{report.analysis_id}</span>
            </div>
            <ReportExport report={report} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2">
              <VerdictBanner verdict={report.verdict} category={report.category} riskScore={report.risk_score} />
            </div>
            <div className="lg:col-span-1">
              <RiskGauge score={report.risk_score} confidence={report.confidence} verdict={report.verdict} size={200} />
            </div>
          </div>

          <InvestigationFlowchart flowchart={buildFlowchartFromReport(report, qrContext)} />

          <EvidenceFusionMatrix report={report} contextAnswers={qrContext} />

          <IncidentPlaybook report={report} />

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ScamDNARadar dna={report.scam_dna} />
            {report.attack_chain && report.attack_chain.length > 0 && (
              <AttackChainFlow steps={report.attack_chain} />
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <EvidencePanel
              evidence={report.evidence}
              suspiciousTerms={report.suspicious_terms}
              extractedUrls={report.extracted_urls}
            />
            {report.explainability && <ExplainabilityBreakdown data={report.explainability} />}
          </div>

          {report.threat_intelligence?.length > 0 && <ThreatIntelCards results={report.threat_intelligence} />}

          {report.recommended_actions?.length > 0 && (
            <div className="glass-card p-5">
              <div className="flex items-center gap-2 mb-3">
                <Lightbulb className="w-4 h-4 text-warning" />
                <h3 className="text-sm font-semibold text-slate-300">Recommended Actions</h3>
              </div>
              <div className="space-y-2">
                {report.recommended_actions.map((action, i) => (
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
