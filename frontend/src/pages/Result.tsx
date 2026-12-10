import { useLocation, Navigate, useNavigate } from "react-router-dom";
import { ArrowLeft, Shield, AlertTriangle, ShieldAlert, AlertCircle, Info, CheckCircle2, ChevronRight } from "lucide-react";
import { motion } from "framer-motion";
import type { AnalysisReport } from "../types";
import EmergencyActions from "../components/result/EmergencyActions";
import UnexpectedOTPAlert from "../components/result/UnexpectedOTPAlert";

const VERDICT_CONFIG = {
  "LOW RISK": { color: "#00FF9D", icon: Shield, bg: "rgba(0,255,157,0.1)" },
  "UNKNOWN": { color: "#A0aec0", icon: Info, bg: "rgba(160,174,192,0.1)" },
  "SUSPICIOUS": { color: "#FFD700", icon: AlertTriangle, bg: "rgba(255,215,0,0.1)" },
  "HIGH RISK": { color: "#FF7B00", icon: ShieldAlert, bg: "rgba(255,123,0,0.1)" },
  "CRITICAL": { color: "#FF0055", icon: AlertCircle, bg: "rgba(255,0,85,0.1)" }
};

export default function Result() {
  const loc = useLocation();
  const nav = useNavigate();
  const report = loc.state?.report as AnalysisReport;

  if (!report) return <Navigate to="/" replace />;

  const vConfig = VERDICT_CONFIG[(report.verdict as keyof typeof VERDICT_CONFIG) || "UNKNOWN"];
  const Icon = vConfig.icon;
  const isHighRisk = report.verdict === "HIGH RISK" || report.verdict === "CRITICAL";

  // Check if unexpected OTP condition is met (it's in evidence or flagged_reasons)
  // Let's assume if "user_denied_initiated" is in flagged_reasons and it's OTP.
  // We can just check flagged_reasons for "user_denied_initiated" and if it was an OTP.
  // Actually, the backend sets this as evidence.
  const hasUnexpectedOTP = report.explainability?.flagged_reasons.includes("user_denied_initiated") 
                           && (report.category.includes("OTP") || report.category.includes("AUTH"));

  return (
    <div className="max-w-4xl mx-auto min-h-screen pb-20">
      <button onClick={() => nav(-1)} className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors mb-8 font-medium">
        <ArrowLeft className="w-4 h-4" /> Back to Scanner
      </button>

      {/* Hero Section - Verdict & Risk */}
      <motion.div initial={{opacity:0, scale:0.95}} animate={{opacity:1, scale:1}} className="rounded-3xl p-8 border border-slate-800/60 shadow-2xl relative overflow-hidden flex flex-col md:flex-row items-center gap-8 mb-8" style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
        
        {/* Glow effect */}
        <div className="absolute top-1/2 left-1/4 -translate-y-1/2 w-64 h-64 rounded-full blur-[100px] opacity-20 pointer-events-none" style={{background:vConfig.color}} />

        <div className="w-48 h-48 relative flex-shrink-0 flex items-center justify-center">
          <svg viewBox="0 0 100 100" className="w-full h-full transform -rotate-90">
            <circle cx="50" cy="50" r="45" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="8" />
            <motion.circle cx="50" cy="50" r="45" fill="none" stroke={vConfig.color} strokeWidth="8" strokeDasharray={283} strokeDashoffset={283 - (283 * report.risk_score) / 100} strokeLinecap="round" initial={{strokeDashoffset:283}} animate={{strokeDashoffset:283 - (283 * report.risk_score) / 100}} transition={{duration:1.5, ease:"easeOut"}} />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-4xl font-black text-white">{report.risk_score}</span>
            <span className="text-xs font-bold text-slate-400 uppercase tracking-widest mt-1">Score</span>
          </div>
        </div>

        <div className="flex-1 text-center md:text-left z-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full mb-4 border border-white/10" style={{background:vConfig.bg}}>
            <Icon className="w-4 h-4" style={{color:vConfig.color}} />
            <span className="text-sm font-bold tracking-widest" style={{color:vConfig.color}}>{report.verdict}</span>
          </div>
          <h2 className="text-2xl font-bold text-white mb-2">Confidence: {report.confidence}%</h2>
          <p className="text-slate-400 text-sm leading-relaxed max-w-lg">
            This verdict is based on our multi-layer context-aware analysis combining structural signals, AI interpretation, and your contextual answers.
          </p>
        </div>
      </motion.div>

      {hasUnexpectedOTP && <UnexpectedOTPAlert />}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* Why this verdict */}
        <motion.div initial={{opacity:0, y:20}} animate={{opacity:1, y:0}} transition={{delay:0.1}}>
          <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2"><Info className="w-5 h-5 text-cyan-400"/> Why This Verdict</h3>
          <div className="rounded-2xl p-6 border border-slate-800/60 space-y-4" style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
            {report.explainability?.flagged_reasons.length ? (
              report.explainability.flagged_reasons.map((r, i) => (
                <div key={i} className="flex items-start gap-3">
                  {r.includes("safe") || r.includes("confirmed") ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-400 flex-shrink-0" />
                  ) : (
                    <AlertTriangle className="w-5 h-5 text-rose-400 flex-shrink-0" />
                  )}
                  <span className="text-slate-300 text-sm">{r.replace(/_/g, " ").toUpperCase()}</span>
                </div>
              ))
            ) : (
              <p className="text-slate-400 text-sm">No significant threat indicators found.</p>
            )}
            {report.limitations.map((lim, i) => (
              <div key={i} className="flex items-start gap-3">
                <Info className="w-5 h-5 text-slate-500 flex-shrink-0" />
                <span className="text-slate-400 text-sm">{lim}</span>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Context Provided */}
        <motion.div initial={{opacity:0, y:20}} animate={{opacity:1, y:0}} transition={{delay:0.2}}>
          <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2"><CheckCircle2 className="w-5 h-5 text-purple-400"/> Context You Provided</h3>
          <div className="rounded-2xl p-6 border border-slate-800/60" style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
            <p className="text-sm text-slate-400 mb-4">You indicated that:</p>
            <ul className="space-y-3">
              {report.explainability?.flagged_reasons.filter(r => r.startsWith("user_")).map((r, i) => (
                <li key={i} className="flex items-start gap-3">
                  <ChevronRight className="w-4 h-4 text-purple-400 mt-0.5 flex-shrink-0" />
                  <span className="text-slate-300 text-sm">{r.replace(/_/g, " ")}</span>
                </li>
              ))}
              {!report.explainability?.flagged_reasons.some(r => r.startsWith("user_")) && (
                <li className="text-slate-500 text-sm italic">No specific context provided.</li>
              )}
            </ul>
          </div>
        </motion.div>
      </div>

      {isHighRisk && <EmergencyActions />}

      <motion.div initial={{opacity:0, y:20}} animate={{opacity:1, y:0}} transition={{delay:0.3}} className="mt-8">
         <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2"><Shield className="w-5 h-5 text-cyan-400"/> Recommended Actions</h3>
         <div className="rounded-2xl p-6 border border-slate-800/60" style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
           <ul className="space-y-3">
             {report.recommended_actions.map((rec, i) => (
               <li key={i} className="flex items-start gap-3">
                 <div className="w-1.5 h-1.5 rounded-full bg-cyan-400 mt-2 flex-shrink-0" />
                 <span className="text-slate-300 text-sm leading-relaxed">{rec}</span>
               </li>
             ))}
           </ul>
         </div>
      </motion.div>

    </div>
  );
}
