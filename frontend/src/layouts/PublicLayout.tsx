import { Outlet, Link, useLocation } from "react-router-dom";
import { ShieldCheck, Menu, X } from "lucide-react";
import { useState } from "react";

export default function PublicLayout() {
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const nav = [
    { to: "/", label: "Home" },
    { to: "/scan", label: "Scan" },
    { to: "/security-center", label: "Safety Center" },
  ];
  return (
    <div className="min-h-screen flex flex-col" style={{background:"#050A15"}}>
      <header className="border-b border-slate-800/60 sticky top-0 z-50 backdrop-blur-md" style={{background:"rgba(5,10,21,0.85)"}}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-2 group">
            <ShieldCheck className="w-7 h-7" style={{color:"#00F0FF"}} />
            <span className="font-bold text-lg tracking-tight">
              <span style={{color:"#00F0FF"}}>SCAM</span>
              <span className="text-white">SHIELD</span>
              <span className="text-slate-400 font-light text-sm ml-1">AI</span>
            </span>
          </Link>
          <nav className="hidden md:flex items-center gap-6">
            {nav.map(n => (
              <Link key={n.to} to={n.to}
                className={`text-sm transition-colors ${loc.pathname===n.to?"text-cyan-400":"text-slate-400 hover:text-slate-200"}`}>
                {n.label}
              </Link>
            ))}
          </nav>
          <div className="hidden md:flex items-center gap-3">
            <Link to="/login" className="text-sm text-slate-400 hover:text-white transition-colors px-4 py-2">Log In</Link>
            <Link to="/scan" className="text-sm font-medium px-4 py-2 rounded-lg transition-all hover:brightness-110"
              style={{background:"#00F0FF",color:"#050A15"}}>
              Analyze a Scam
            </Link>
          </div>
          <button onClick={()=>setOpen(!open)} className="md:hidden text-slate-400 hover:text-white">
            {open ? <X className="w-5 h-5"/> : <Menu className="w-5 h-5"/>}
          </button>
        </div>
        {open && (
          <div className="md:hidden border-t border-slate-800 px-4 py-4 flex flex-col gap-3">
            {nav.map(n => <Link key={n.to} to={n.to} onClick={()=>setOpen(false)}
              className="text-sm text-slate-300 hover:text-white">{n.label}</Link>)}
            <Link to="/scan" onClick={()=>setOpen(false)}
              className="text-sm font-medium px-4 py-2 rounded-lg text-center mt-2"
              style={{background:"#00F0FF",color:"#050A15"}}>
              Analyze a Scam
            </Link>
          </div>
        )}
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-slate-800/60 py-8" style={{background:"#050A15"}}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 text-center">
          <div className="flex items-center justify-center gap-2 mb-3">
            <ShieldCheck className="w-5 h-5" style={{color:"#00F0FF"}}/>
            <span className="font-bold text-sm"><span style={{color:"#00F0FF"}}>SCAM</span><span className="text-white">SHIELD</span><span className="text-slate-500 ml-1 font-light">AI</span></span>
          </div>
          <p className="text-slate-500 text-xs max-w-lg mx-auto">
            AI-generated results should be treated as guidance, not absolute proof.
            ScamShield AI cannot guarantee 100% accuracy. Always verify through official channels.
          </p>
          <p className="text-slate-600 text-xs mt-3">� 2026 ScamShield AI � Detect. Understand. Protect.</p>
        </div>
      </footer>
    </div>
  );
}
