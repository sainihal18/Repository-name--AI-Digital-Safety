import { Outlet, Link, useLocation, useNavigate } from "react-router-dom";
import { useState } from "react";
import {
  ShieldCheck, LayoutDashboard, MessageSquare, Globe, Clock,
  BookOpen, ChevronLeft, ChevronRight, LogOut, Scan
} from "lucide-react";

const navItems = [
  { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/scan", icon: Scan, label: "Scan Center" },
  { to: "/scan/sms", icon: MessageSquare, label: "SMS Scanner" },
  { to: "/scan/url", icon: Globe, label: "URL Scanner" },
  { to: "/history", icon: Clock, label: "History" },
  { to: "/security-center", icon: BookOpen, label: "Safety Center" },
];

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const loc = useLocation();
  const nav = useNavigate();
  return (
    <div className="min-h-screen flex" style={{background:"#050A15"}}>
      {/* Sidebar */}
      <aside className={`flex flex-col border-r border-slate-800/60 transition-all duration-300 ${collapsed?"w-16":"w-56"}`}
        style={{background:"#0B132B",minHeight:"100vh"}}>
        <div className="flex items-center justify-between p-4 border-b border-slate-800/60 h-16">
          {!collapsed && (
            <Link to="/" className="flex items-center gap-2">
              <ShieldCheck className="w-6 h-6 flex-shrink-0" style={{color:"#00F0FF"}}/>
              <span className="font-bold text-sm"><span style={{color:"#00F0FF"}}>SCAM</span><span className="text-white">SHIELD</span></span>
            </Link>
          )}
          {collapsed && <ShieldCheck className="w-6 h-6 mx-auto" style={{color:"#00F0FF"}}/>}
          <button onClick={()=>setCollapsed(!collapsed)} className="ml-auto text-slate-500 hover:text-slate-300 transition-colors p-1">
            {collapsed ? <ChevronRight className="w-4 h-4"/> : <ChevronLeft className="w-4 h-4"/>}
          </button>
        </div>
        <nav className="flex-1 py-4 flex flex-col gap-1 px-2">
          {navItems.map(item => {
            const active = loc.pathname === item.to || (item.to !== "/scan" && loc.pathname.startsWith(item.to));
            return (
              <Link key={item.to} to={item.to}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  active
                    ? "text-cyan-400 bg-cyan-400/10 border border-cyan-400/20"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
                }`}>
                <item.icon className="w-4 h-4 flex-shrink-0"/>
                {!collapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>
        <div className="p-2 border-t border-slate-800/60">
          <button onClick={()=>nav("/")}
            className="flex items-center gap-3 w-full px-3 py-2.5 rounded-lg text-sm text-slate-500 hover:text-red-400 hover:bg-red-400/10 transition-all">
            <LogOut className="w-4 h-4 flex-shrink-0"/>
            {!collapsed && <span>Exit App</span>}
          </button>
        </div>
      </aside>
      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-slate-800/60 flex items-center px-6 gap-4" style={{background:"rgba(11,19,43,0.9)"}}>
          <h1 className="text-sm font-medium text-slate-300">
            {navItems.find(n=>loc.pathname===n.to||loc.pathname.startsWith(n.to+"?"))?.label ?? "ScamShield AI"}
          </h1>
          <div className="ml-auto flex items-center gap-2">
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium border"
              style={{borderColor:"rgba(0,240,255,0.3)",color:"#00F0FF",background:"rgba(0,240,255,0.05)"}}>
              <span className="w-1.5 h-1.5 rounded-full animate-pulse" style={{background:"#00FF9D"}}></span>
              AI Engine Online
            </div>
          </div>
        </header>
        <main className="flex-1 p-6 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
