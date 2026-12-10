import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Globe, ChevronDown, ChevronUp, Loader2, AlertTriangle, ShieldAlert } from "lucide-react";
import { api } from "../services/api";

const DEMO_CASES = [
  { label:"? Safe", color:"#00FF9D", url:"https://www.google.com" },
  { label:"?? Suspicious", color:"#FFD700", url:"http://secure-sbi-verify.click/kyc/update" },
  { label:"?? Phishing", color:"#FF0055", url:"http://paypa1-secure-login.top/signin/verify" },
  { label:"?? Malware Download", color:"#FF0055", url:"http://192.168.44.19/bank/login.php" },
];

export default function URLScanner() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDemo, setShowDemo] = useState(false);
  const nav = useNavigate();

  const analyze = async () => {
    if (!url.trim()) return;
    setLoading(true); setError(null);
    try {
      const report = await api.analyzeUrl(url.trim());
      nav("/result", { state: { report } });
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Failed to connect to the AI engine. Please ensure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  let parsedHost = "";
  let parsedScheme = "";
  try {
    if (url.includes("://")) {
      const p = new URL(url);
      parsedHost = p.hostname; parsedScheme = p.protocol.replace(":","");
    }
  } catch {}

  return (
    <div className="max-w-3xl mx-auto">
      <div className="flex items-center gap-3 mb-8">
        <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{background:"rgba(112,0,255,0.1)", border:"1px solid rgba(112,0,255,0.2)"}}>
          <Globe className="w-5 h-5" style={{color:"#7000FF"}}/>
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">URL Safety Scanner</h1>
          <p className="text-slate-400 text-sm">Analyze suspicious links before opening them.</p>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800/60 overflow-hidden" style={{background:"rgba(11,19,43,0.7)"}}>
        <div className="flex items-center px-5 py-4 gap-3">
          <Globe className="w-4 h-4 text-slate-500 flex-shrink-0" />
          <input
            type="text"
            value={url}
            onChange={e => setUrl(e.target.value)}
            onKeyDown={e => e.key === "Enter" && analyze()}
            placeholder="Paste a suspicious URL here... e.g. http://bank-secure-verify.top/login"
            className="flex-1 text-white text-sm outline-none bg-transparent placeholder-slate-600"
          />
          {url && (
            <button onClick={()=>setUrl("")} className="text-slate-600 hover:text-slate-400 text-xs">?</button>
          )}
        </div>

        {/* URL breakdown preview */}
        {parsedHost && (
          <div className="flex items-center gap-4 px-5 py-2.5 border-t border-slate-800/40 text-xs">
            <span className="text-slate-600">Protocol:</span>
            <span className={parsedScheme === "https" ? "text-green-400" : "text-yellow-400"}>
              {parsedScheme === "https" ? "?? HTTPS" : "?? HTTP (Not Encrypted)"}
            </span>
            <span className="text-slate-600">Domain:</span>
            <span className="text-slate-300 font-mono">{parsedHost}</span>
          </div>
        )}

        <div className="flex items-center justify-end gap-3 px-5 py-3 border-t border-slate-800/60">
          <button onClick={analyze} disabled={!url.trim() || loading}
            className="flex items-center gap-2 px-5 py-2 rounded-xl text-sm font-semibold transition-all hover:brightness-110 disabled:opacity-40 disabled:cursor-not-allowed"
            style={{background:"linear-gradient(135deg,#7000FF,#00F0FF)",color:"#fff"}}>
            {loading ? <><Loader2 className="w-4 h-4 animate-spin"/> Analyzing...</> : "Analyze URL"}
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-4 flex items-start gap-3 p-4 rounded-xl border" style={{borderColor:"rgba(255,0,85,0.3)",background:"rgba(255,0,85,0.05)"}}>
          <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" style={{color:"#FF0055"}}/>
          <p className="text-sm" style={{color:"#FF0055"}}>{error}</p>
        </div>
      )}

      <div className="mt-4 flex items-start gap-2 p-4 rounded-xl border border-yellow-900/30 text-xs text-yellow-700"
        style={{background:"rgba(255,215,0,0.03)"}}>
        <ShieldAlert className="w-3.5 h-3.5 mt-0.5 flex-shrink-0"/>
        <span>Never open suspicious URLs to "test" them. This scanner analyzes the URL string without visiting the destination page.</span>
      </div>

      {/* Demo */}
      <div className="mt-6 rounded-2xl border border-slate-800/40 overflow-hidden" style={{background:"rgba(0,0,0,0.2)"}}>
        <button onClick={()=>setShowDemo(!showDemo)}
          className="w-full flex items-center justify-between px-5 py-4 text-sm text-slate-400 hover:text-slate-200 transition-colors">
          <span className="font-medium">?? Try Demo URLs (clearly marked as test cases)</span>
          {showDemo ? <ChevronUp className="w-4 h-4"/> : <ChevronDown className="w-4 h-4"/>}
        </button>
        {showDemo && (
          <div className="border-t border-slate-800/40 divide-y divide-slate-800/40">
            {DEMO_CASES.map(c => (
              <div key={c.url} className="flex items-center justify-between p-4 gap-4">
                <div>
                  <span className="text-xs font-semibold block mb-1" style={{color:c.color}}>{c.label}</span>
                  <span className="text-slate-400 text-sm font-mono">{c.url}</span>
                </div>
                <button
                  onClick={()=>{ setUrl(c.url); setShowDemo(false); }}
                  className="text-xs px-3 py-1.5 rounded-lg border border-slate-700 text-slate-400 hover:text-white hover:border-slate-500 transition-all flex-shrink-0">
                  Use this
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
