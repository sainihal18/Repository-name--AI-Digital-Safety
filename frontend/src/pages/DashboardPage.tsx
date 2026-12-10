import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Shield,
  AlertTriangle,
  HelpCircle,
  Search,
  TrendingUp,
  Activity,
  Scan,
  MessageSquare,
  Link2,
  Image as ImageIcon,
  RefreshCw,
  Clock,
} from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';
import { api } from '@/services/api';
import type { AnalysisReport, StatisticsResponse } from '@/types';

const CATEGORY_COLORS: Record<string, string> = {
  PHISHING: '#FF0055',
  BANKING_KYC_PHISHING: '#FF0055',
  OTP_CREDENTIAL_PHISHING: '#F97316',
  FINANCIAL_SCAM: '#F97316',
  PAYMENT_SCAM: '#F97316',
  PRIZE_REWARD_SCAM: '#FBBF24',
  ACCOUNT_SUSPENSION_SCAM: '#F97316',
  IMPERSONATION: '#A855F7',
  DELIVERY_SCAM: '#3B82F6',
  MALWARE: '#A855F7',
  SPAM: '#FBBF24',
  GENERAL_SPAM: '#FBBF24',
  SAFE: '#00FF9D',
  UNKNOWN: '#94A3B8',
  UNCATEGORIZED: '#94A3B8',
};

const EMPTY_STATS: StatisticsResponse = {
  total_scans: 0,
  sms_scans: 0,
  url_scans: 0,
  screenshot_scans: 0,
  qr_scans: 0,
  high_risk_count: 0,
  critical_count: 0,
  suspicious_count: 0,
  unknown_count: 0,
  low_risk_count: 0,
  average_risk_score: 0,
  false_positive_feedback: 0,
  false_negative_feedback: 0,
  top_categories: {},
};

const VERDICT_BADGE: Record<string, string> = {
  CRITICAL: 'text-danger bg-danger/15 border-danger/30',
  'HIGH RISK': 'text-orange-400 bg-orange-400/15 border-orange-400/30',
  SUSPICIOUS: 'text-warning bg-warning/15 border-warning/30',
  'LOW RISK': 'text-cyan-400 bg-cyan-400/15 border-cyan-400/30',
  SAFE: 'text-success bg-success/15 border-success/30',
  UNKNOWN: 'text-slate-400 bg-slate-400/15 border-slate-400/30',
};

export default function DashboardPage() {
  const [stats, setStats] = useState<StatisticsResponse>(EMPTY_STATS);
  const [recentScans, setRecentScans] = useState<AnalysisReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [offline, setOffline] = useState(false);
  const navigate = useNavigate();

  const loadDashboard = useCallback(async (isManual = false) => {
    if (isManual) setRefreshing(true);
    try {
      const [statsRes, historyRes] = await Promise.all([
        api.getSystemStats(),
        api.getHistory().catch(() => []),
      ]);
      if (statsRes) setStats({ ...EMPTY_STATS, ...statsRes });
      if (Array.isArray(historyRes)) setRecentScans(historyRes.slice(0, 6));
      setOffline(false);
    } catch {
      setOffline(true);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard(false);
  }, [loadDashboard]);

  const categoryData = stats.top_categories
    ? Object.entries(stats.top_categories).map(([name, value]) => ({
        name: name.replace(/_/g, ' '),
        value,
        color: CATEGORY_COLORS[name] || '#64748B',
      }))
    : [];

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Page header */}
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">TRUSTRA AI Threat Dashboard</h1>
          <p className="text-sm text-slate-500 mt-1">
            Real-time modular threat intelligence across SMS, URL, Screenshot, and QR vectors
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => loadDashboard(true)}
            disabled={refreshing}
            className="flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl text-xs font-medium border border-border bg-surface-alt text-slate-300 hover:border-primary/40 hover:text-primary transition-colors cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={() => navigate('/scan/sms')}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold
              bg-gradient-to-r from-primary to-secondary text-background
              shadow-lg shadow-primary/20 hover:opacity-95 transition-opacity group cursor-pointer"
          >
            <Search className="w-4 h-4 group-hover:-translate-y-0.5 transition-transform" />
            New Analysis
          </button>
        </div>
      </div>

      {offline && (
        <div className="glass-card px-4 py-3 border border-warning/30 bg-warning/5 flex items-center justify-between gap-3">
          <span className="text-xs text-warning">
            Connecting to backend telemetry... Scanners are ready once the API server is online.
          </span>
          <button
            onClick={() => loadDashboard(true)}
            className="text-xs font-semibold text-primary hover:underline shrink-0 cursor-pointer"
          >
            Retry
          </button>
        </div>
      )}

      {/* BENTO GRID LAYOUT */}
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4 auto-rows-min relative">
        {/* Hero Stat */}
        <div className="glass-card md:col-span-2 lg:col-span-2 md:row-span-2 p-7 relative overflow-hidden flex flex-col justify-between min-h-[240px] group border-primary/20">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-slate-400 font-medium mb-1 flex items-center gap-2">
                <Scan className="w-4 h-4 text-primary" /> Total Scanned Vectors
              </h2>
              <div className="text-6xl font-black bg-clip-text text-transparent bg-gradient-to-r from-primary to-secondary tracking-tighter">
                {loading ? '—' : stats.total_scans.toLocaleString()}
              </div>
              {!loading && stats.total_scans === 0 && (
                <p className="text-xs text-slate-500 mt-2">
                  Run your first SMS, URL, or Screenshot scan to populate live threat telemetry.
                </p>
              )}
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 p-4 rounded-xl bg-surface-alt/60">
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold block mb-1">
                SMS
              </span>
              <span className="text-lg font-bold text-slate-200">{stats.sms_scans}</span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold block mb-1">
                URL
              </span>
              <span className="text-lg font-bold text-slate-200">{stats.url_scans}</span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold block mb-1">
                Screenshot
              </span>
              <span className="text-lg font-bold text-slate-200">{stats.screenshot_scans ?? 0}</span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold block mb-1">
                QR Code
              </span>
              <span className="text-lg font-bold text-slate-200">{stats.qr_scans ?? 0}</span>
            </div>
          </div>
        </div>

        {/* Small Stats */}
        <div className="glass-card p-5 relative overflow-hidden">
          <AlertTriangle className="w-6 h-6 text-[#FF0055] mb-4" />
          <div className="text-3xl font-black text-slate-200">{stats.high_risk_count}</div>
          <div className="text-xs text-slate-500 mt-1 uppercase font-semibold tracking-wider">
            High Risk / Critical
          </div>
        </div>

        <div className="glass-card p-5 relative overflow-hidden">
          <Shield className="w-6 h-6 text-[#FBBF24] mb-4" />
          <div className="text-3xl font-black text-slate-200">{stats.suspicious_count}</div>
          <div className="text-xs text-slate-500 mt-1 uppercase font-semibold tracking-wider">
            Suspicious
          </div>
        </div>

        <div className="glass-card p-5 lg:col-span-2 flex flex-row items-center justify-between border-secondary/20 bg-secondary/5 relative overflow-hidden">
          <div>
            <h3 className="text-slate-400 text-sm font-semibold mb-1">Global Fusion Risk Average</h3>
            <div className="text-4xl font-extrabold text-[#A855F7] tracking-tighter drop-shadow-md">
              {stats.average_risk_score.toFixed(1)}{' '}
              <span className="text-lg text-slate-600 font-mono">/ 100</span>
            </div>
          </div>
          <TrendingUp className="w-12 h-12 text-[#A855F7]/30" />
        </div>
      </div>

      {/* Live Recent Scans Feed */}
      <div className="glass-card p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <Clock className="w-4 h-4 text-primary" /> Recent Threat Investigations
          </h3>
          <button
            type="button"
            onClick={() => navigate('/history')}
            className="text-xs font-semibold text-primary hover:underline cursor-pointer"
          >
            View All History →
          </button>
        </div>

        {recentScans.length === 0 ? (
          <div className="py-6 text-center text-xs text-slate-500">
            No scans recorded yet. Run an SMS, URL, or Screenshot scan and it will appear here immediately.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {recentScans.map((scan) => (
              <button
                key={scan.analysis_id}
                type="button"
                onClick={() => navigate('/history')}
                className="p-3.5 rounded-xl bg-surface-alt/60 border border-border hover:border-primary/40 transition-colors text-left cursor-pointer space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-200">{scan.input_type}</span>
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                      VERDICT_BADGE[scan.verdict] || VERDICT_BADGE.UNKNOWN
                    }`}
                  >
                    {scan.verdict} • {scan.risk_score}/100
                  </span>
                </div>
                <div className="text-[11px] text-slate-400 truncate">
                  {String(scan.category || 'UNKNOWN').replace(/_/g, ' ')}
                </div>
                <div className="text-[10px] font-mono text-slate-500 flex justify-between">
                  <span>{scan.analysis_id.slice(0, 12)}</span>
                  <span>{new Date(scan.timestamp).toLocaleTimeString()}</span>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Bottom section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-card p-5 lg:col-span-1 flex flex-col justify-center">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Threat Typology</h3>
          {categoryData.length > 0 ? (
            <>
              <div className="w-full h-[180px]">
                <ResponsiveContainer width="100%" height={180}>
                  <PieChart>
                    <Pie
                      data={categoryData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={75}
                      paddingAngle={3}
                      dataKey="value"
                      stroke="none"
                    >
                      {categoryData.map((entry, i) => (
                        <Cell key={i} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        background: 'rgba(11,19,43,0.95)',
                        border: '1px solid #1E293B',
                        borderRadius: '10px',
                        fontSize: '12px',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2 mt-3">
                {categoryData.map((cat, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between text-xs px-3 py-2 rounded-lg bg-surface-alt/60"
                  >
                    <div className="flex items-center gap-2.5">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: cat.color }} />
                      <span className="text-slate-300 font-medium">{cat.name}</span>
                    </div>
                    <span className="text-slate-200 font-mono">{cat.value}</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="py-10 text-center space-y-2">
              <Shield className="w-8 h-8 text-primary/40 mx-auto" />
              <p className="text-xs text-slate-400">No threat breakdown stored yet.</p>
              <button
                onClick={() => navigate('/scan/sms')}
                className="text-xs font-semibold text-primary hover:underline cursor-pointer"
              >
                Launch SMS Context Scanner →
              </button>
            </div>
          )}
        </div>

        {/* Quick actions */}
        <div className="glass-card p-5 lg:col-span-1">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Quick Actions</h3>
          <div className="space-y-3">
            {[
              { label: 'Analyze SMS + Copilot', desc: 'Detect OTP, KYC, Digital Arrest & UPI scams', icon: MessageSquare, color: '#00F0FF', to: '/scan/sms' },
              { label: 'Analyze URL + Copilot', desc: 'Inspect phishing domains & lexical signals', icon: Link2, color: '#A855F7', to: '/scan/url' },
              { label: 'Scan Screenshot + Copilot', desc: 'Extract text via OCR & investigate threats', icon: ImageIcon, color: '#3B82F6', to: '/scan/image' },
              { label: 'View History', desc: 'Browse past analysis reports', icon: Activity, color: '#00FF9D', to: '/history' },
            ].map(({ label, desc, icon: Icon, color, to }, i) => (
              <button
                key={i}
                onClick={() => navigate(to)}
                className="w-full flex items-center gap-3 p-3 rounded-xl border border-border
                  hover:border-primary/30 hover:bg-surface-hover/60 transition-colors text-left group cursor-pointer"
              >
                <div
                  className="w-9 h-9 rounded-lg flex items-center justify-center shrink-0 transition-transform group-hover:scale-105"
                  style={{ backgroundColor: `${color}15` }}
                >
                  <Icon className="w-4 h-4" style={{ color }} />
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-medium text-slate-300">{label}</p>
                  <p className="text-xs text-slate-500">{desc}</p>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* System status */}
        <div className="glass-card p-5 lg:col-span-1">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">System Info</h3>
          <div className="space-y-3">
            {[
              { label: 'Platform Brand', value: 'TRUSTRA AI / Digital Safety', color: '#00F0FF' },
              { label: 'Multi-Agent Core', value: '5 Specialists + Guardrails', color: '#A855F7' },
              { label: 'SMS Pipeline', value: 'TF-IDF + Context AI', color: '#00FF9D' },
              { label: 'URL Model', value: 'Random Forest + TI', color: '#FBBF24' },
              { label: 'Scam DNA', value: '12 dimensions', color: '#FF0055' },
            ].map(({ label, value, color }, i) => (
              <div key={i} className="flex items-center justify-between py-2 border-b border-border last:border-0">
                <span className="text-xs text-slate-500">{label}</span>
                <span className="text-xs font-mono font-medium" style={{ color }}>{value}</span>
              </div>
            ))}
          </div>

          <div className="mt-4 p-3 rounded-xl bg-surface-alt">
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-2">
              <HelpCircle className="w-3 h-3" />
              Feedback Summary
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div>
                <span className="text-slate-500">False Positive</span>
                <p className="text-warning font-mono font-semibold">{stats.false_positive_feedback}</p>
              </div>
              <div>
                <span className="text-slate-500">False Negative</span>
                <p className="text-danger font-mono font-semibold">{stats.false_negative_feedback}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
