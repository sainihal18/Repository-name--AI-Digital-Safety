import { Link } from "react-router-dom";
import { MessageSquare, Globe, ShieldCheck, Clock, TrendingUp } from "lucide-react";

export default function Dashboard() {
  return (
    <div className="max-w-5xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-1">Your Digital Safety Dashboard</h1>
        <p className="text-slate-400 text-sm">AI-powered scam detection at your fingertips.</p>
      </div>

      {/* Quick stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        {[
          { label:"Total Scans", value:"�", icon:TrendingUp, color:"#00F0FF" },
          { label:"Safe", value:"�", icon:ShieldCheck, color:"#00FF9D" },
          { label:"Suspicious", value:"�", icon:MessageSquare, color:"#FFD700" },
          { label:"High Risk", value:"�", icon:Globe, color:"#FF0055" },
        ].map(s => (
          <div key={s.label} className="p-5 rounded-2xl border border-slate-800/60" style={{background:"rgba(11,19,43,0.7)"}}>
            <s.icon className="w-5 h-5 mb-3" style={{color:s.color}}/>
            <p className="text-2xl font-bold text-white">{s.value}</p>
            <p className="text-slate-500 text-xs mt-1">{s.label}</p>
          </div>
        ))}
      </div>

      {/* Quick Scan */}
      <div className="rounded-2xl border border-slate-800/60 p-6 mb-6" style={{background:"rgba(11,19,43,0.7)"}}>
        <h2 className="text-base font-semibold text-white mb-4">Quick Scan</h2>
        <div className="grid sm:grid-cols-2 gap-4">
          <Link to="/scan/sms" className="flex items-center gap-3 p-4 rounded-xl border border-slate-800/60 hover:border-cyan-400/30 transition-all group" style={{background:"rgba(0,240,255,0.03)"}}>
            <MessageSquare className="w-5 h-5 group-hover:scale-110 transition-transform" style={{color:"#00F0FF"}}/>
            <div>
              <p className="text-white text-sm font-medium">Analyze a Message</p>
              <p className="text-slate-500 text-xs">SMS, WhatsApp, copied text</p>
            </div>
          </Link>
          <Link to="/scan/url" className="flex items-center gap-3 p-4 rounded-xl border border-slate-800/60 hover:border-violet-400/30 transition-all group" style={{background:"rgba(112,0,255,0.03)"}}>
            <Globe className="w-5 h-5 group-hover:scale-110 transition-transform" style={{color:"#7000FF"}}/>
            <div>
              <p className="text-white text-sm font-medium">Check a URL</p>
              <p className="text-slate-500 text-xs">Analyze before clicking</p>
            </div>
          </Link>
        </div>
      </div>

      <div className="p-4 rounded-xl border border-slate-800/40 text-xs text-slate-600" style={{background:"rgba(0,0,0,0.2)"}}>
        ?? Scan history will appear here after you analyze messages and URLs. History is session-based in this demo.
      </div>
    </div>
  );
}
