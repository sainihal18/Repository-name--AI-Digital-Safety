import { useState, useEffect } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Shield,
  LayoutDashboard,
  MessageSquare,
  Link2,
  Image as ImageIcon,
  History,
  Globe,
  Settings,
  ChevronLeft,
  ChevronRight,
  Activity,
  Menu,
  X,
  Lock,
  Scan,
  Terminal,
  Database,
  QrCode,
  Eye,
  Mail,
  Bot
} from 'lucide-react';
import { api } from '@/services/api';
import CyberBackground from '@/components/CyberBackground';
import cyberThreatPattern from '@/assets/cyber-threat-pattern.png';

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/scan/sms', icon: MessageSquare, label: 'SMS Scanner' },
  { to: '/scan/url', icon: Link2, label: 'URL Scanner' },
  { to: '/scan/image', icon: ImageIcon, label: 'Screenshot Scanner' },
  { to: '/history', icon: History, label: 'History' },
  { to: '/threat-intel', icon: Globe, label: 'Threat Intel' },
  { to: '/password-checker', icon: Lock, label: 'Password Check' },
  { to: '/scanner', icon: Scan, label: 'Port Scanner' },
  { to: '/honeypot', icon: Terminal, label: 'Honeypot Live' },
  { to: '/vault', icon: Database, label: 'Secure Vault' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

const proNavItems = [
  { to: '/analyze/email', icon: Mail, label: 'Email Analyzer' },
  { to: '/analyze/qr', icon: QrCode, label: 'QR Scanner' },
  { to: '/monitor/darkweb', icon: Eye, label: 'Dark Web Monitor' },
  { to: '/copilot', icon: Bot, label: 'Cyber Copilot' },
];

export default function DashboardLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<{ ok: boolean; checked: boolean; waking: boolean }>({
    ok: false,
    checked: false,
    waking: true,
  });
  const location = useLocation();

  // Health heartbeat (handles Render free-tier cold start gracefully before marking offline)
  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    let fails = 0;
    const check = async () => {
      try {
        const res = await api.health();
        if (!cancelled) {
          fails = 0;
          const ok = res.status === 'ok' || res.status === 'degraded';
          setHealth({ ok, checked: true, waking: false });
          timer = setTimeout(check, ok ? 30000 : 3000);
        }
      } catch {
        if (!cancelled) {
          fails += 1;
          const waking = fails <= 4;
          setHealth({ ok: false, checked: true, waking });
          timer = setTimeout(check, 2500);
        }
      }
    };
    check();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, []);

  // Close mobile nav on route change
  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  return (
    <div className="flex h-screen overflow-hidden bg-background/90">
      <CyberBackground />

      {/* Mobile overlay */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/60 z-40 lg:hidden"
            onClick={() => setMobileOpen(false)}
          />
        )}
      </AnimatePresence>

      {/* Sidebar */}
      <aside
        className={`
          fixed lg:relative inset-y-0 left-0 z-50 shrink-0
          flex-col bg-surface/95 backdrop-blur-md border-r border-border
          transition-all duration-200 ease-out
          ${collapsed ? 'w-[72px]' : 'w-[260px]'}
          ${mobileOpen ? 'flex translate-x-0' : 'hidden lg:flex'}
        `}
      >
        <div
          className="absolute inset-0 opacity-10 mix-blend-screen pointer-events-none"
          style={{ backgroundImage: `url(${cyberThreatPattern})`, backgroundSize: '150px' }}
        />
        <div className="relative z-10 flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center gap-3 px-4 h-16 border-b border-border shrink-0">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary to-secondary flex items-center justify-center shrink-0">
              <Shield className="w-5 h-5 text-background" />
            </div>
            {!collapsed && (
              <div className="overflow-hidden">
                <h1 className="text-sm font-bold gradient-text whitespace-nowrap">AI Digital Safety</h1>
                <p className="text-[10px] text-slate-500 whitespace-nowrap">Analyze Before You Trust</p>
              </div>
            )}
          </div>

          {/* Navigation */}
          <nav className="flex-1 py-4 px-2 space-y-1 overflow-y-auto">
            {navItems.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors duration-150 group relative
                  ${isActive
                    ? 'bg-primary/10 text-primary'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-surface-hover'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 bg-primary rounded-r-full" />
                    )}
                    <Icon className={`w-[18px] h-[18px] shrink-0 ${isActive ? 'text-primary' : ''}`} />
                    {!collapsed && <span className="whitespace-nowrap">{label}</span>}
                  </>
                )}
              </NavLink>
            ))}

            {/* PRO LABS Section */}
            {!collapsed && (
              <div className="px-4 py-2 mt-4 text-[10px] font-bold tracking-widest text-[#00FF9D] uppercase flex items-center justify-between border-t border-border pt-4">
                <span>Pro Labs</span>
                <div className="w-2 h-2 rounded-full bg-[#00FF9D]" />
              </div>
            )}
            {collapsed && (
              <div className="mt-4 border-t border-border pt-4 flex justify-center">
                <div className="w-2 h-2 rounded-full bg-[#00FF9D] mt-2 shadow-[0_0_8px_#00FF9D]" title="Pro Labs" />
              </div>
            )}

            {proNavItems.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors duration-150 group relative
                  ${isActive
                    ? 'bg-[#00FF9D]/10 text-[#00FF9D] border border-[#00FF9D]/20 font-semibold'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-surface-hover'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 bg-[#00FF9D] rounded-r-full shadow-[0_0_8px_#00FF9D]" />
                    )}
                    <Icon className={`w-[18px] h-[18px] shrink-0 ${isActive ? 'text-[#00FF9D]' : ''}`} />
                    {!collapsed && <span className="whitespace-nowrap">{label}</span>}
                  </>
                )}
              </NavLink>
            ))}
          </nav>

          {/* Health indicator & collapse */}
          <div className="p-3 border-t border-border space-y-2 shrink-0">
            <div className={`flex items-center gap-2 px-3 py-2 rounded-lg ${collapsed ? 'justify-center' : ''}`}>
              <span className="relative flex h-2.5 w-2.5 shrink-0">
                {health.ok && (
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75" />
                )}
                <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${
                  !health.checked ? 'bg-slate-500' : health.ok ? 'bg-success' : health.waking ? 'bg-warning animate-pulse' : 'bg-danger'
                }`} />
              </span>
              {!collapsed && (
                <span className="text-xs text-slate-500">
                  {!health.checked ? 'Checking...' : health.ok ? 'API Online' : health.waking ? 'Waking API...' : 'API Offline'}
                </span>
              )}
            </div>

            <button
              onClick={() => setCollapsed(!collapsed)}
              className="hidden lg:flex items-center justify-center w-full py-2 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-surface-hover transition-colors"
              aria-label="Toggle sidebar"
            >
              {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="h-14 border-b border-border bg-surface/85 backdrop-blur-md flex items-center justify-between px-4 shrink-0 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-surface-hover"
              aria-label="Open menu"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Activity className="w-3.5 h-3.5 text-primary" />
              <span className="hidden sm:inline">Threat Detection Platform v2.0</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="hidden md:inline-flex items-center gap-1.5 text-[11px] text-slate-500 font-mono px-2.5 py-1 rounded-lg bg-surface-alt border border-border">
              Ctrl+K Quick Jump
            </span>
          </div>
        </header>

        <main style={{ overflowAnchor: 'none' }} className="flex-1 overflow-y-auto p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
