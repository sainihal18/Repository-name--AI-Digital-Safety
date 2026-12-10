import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck,
  MousePointerClick,
  KeyRound,
  CreditCard,
  PhoneCall,
  Bot,
  ExternalLink,
} from 'lucide-react';
import type { AnalysisReport } from '@/types';

type ScenarioKey = 'prevention' | 'clicked' | 'shared_otp' | 'paid';

const SCENARIOS: Array<{
  key: ScenarioKey;
  label: string;
  icon: typeof ShieldCheck;
  urgency: string;
  steps: string[];
}> = [
  {
    key: 'prevention',
    label: "Haven't Clicked Yet",
    icon: ShieldCheck,
    urgency: 'Prevention Mode',
    steps: [
      'Do not click any links, scan unverified QR codes, or reply to the sender.',
      'Open the official bank/service app directly (or type the official domain manually) to verify.',
      'Block and report the sender number/handle inside your messaging app.',
    ],
  },
  {
    key: 'clicked',
    label: 'Already Clicked Link',
    icon: MousePointerClick,
    urgency: 'Containment Mode',
    steps: [
      'Close the browser tab immediately and clear site data/cookies for that domain.',
      'Check your Downloads folder: if any .apk, .exe, or .dmg downloaded, delete it without opening.',
      'If you typed any login details on the page, switch to the "Shared OTP / Password" steps immediately.',
    ],
  },
  {
    key: 'shared_otp',
    label: 'Shared OTP / Password',
    icon: KeyRound,
    urgency: 'Urgent Account Lockout',
    steps: [
      'Open your official banking/service app right now and change your password, MPIN, and UPI PIN.',
      'Sign out of all active sessions and temporarily disable online/international card transactions.',
      'Ignore any follow-up callers pretending to "help cancel" a transaction — never share a second OTP.',
      'Call 1930 immediately if banking credentials or OTPs were compromised.',
    ],
  },
  {
    key: 'paid',
    label: 'Sent Money / UPI',
    icon: CreditCard,
    urgency: 'Golden Hour Fraud Recovery',
    steps: [
      'Call 1930 (National Cyber Crime Helpline) IMMEDIATELY — reporting within 1 hour maximizes account freeze chances.',
      'Keep your UTR / Transaction Reference ID, amount, timestamp, and recipient UPI ID ready.',
      'File a formal financial fraud report at cybercrime.gov.in and notify your bank fraud desk to place a lien freeze.',
      'Preserve screenshots of the SMS, chat, caller ID, and receipt as evidence.',
    ],
  },
];

interface Props {
  report: AnalysisReport;
}

export default function IncidentPlaybook({ report }: Props) {
  const [active, setActive] = useState<ScenarioKey>('prevention');
  const navigate = useNavigate();

  const current = SCENARIOS.find((s) => s.key === active) || SCENARIOS[0];
  const isActionUrgent = active === 'shared_otp' || active === 'paid';

  const openInCopilot = () => {
    try {
      sessionStorage.setItem('scamshield_active_scan', JSON.stringify(report));
    } catch {
      // ignore storage errors
    }
    navigate('/copilot');
  };

  return (
    <div className="glass-card p-5 space-y-4 border border-primary/20">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            Action-Oriented Protection Playbook
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Select what already happened so ScamShield gives your exact recovery steps
          </p>
        </div>

        <button
          type="button"
          onClick={openInCopilot}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold bg-[#00FF9D]/15 text-[#00FF9D] border border-[#00FF9D]/30 hover:bg-[#00FF9D]/25 transition-colors cursor-pointer"
        >
          <Bot className="w-4 h-4" />
          Investigate with AI Copilot
        </button>
      </div>

      {/* Scenario Selector */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-2">
        {SCENARIOS.map(({ key, label, icon: Icon }) => {
          const selected = active === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setActive(key)}
              className={`flex items-center gap-2 px-3 py-2.5 rounded-xl text-xs font-medium border transition-colors cursor-pointer text-left ${
                selected
                  ? key === 'paid' || key === 'shared_otp'
                    ? 'bg-danger/15 border-danger/50 text-rose-300'
                    : 'bg-primary/15 border-primary/50 text-primary'
                  : 'bg-surface-alt/60 border-border text-slate-400 hover:text-slate-200 hover:border-slate-600'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{label}</span>
            </button>
          );
        })}
      </div>

      {/* Active Playbook Steps */}
      <div
        className={`p-4 rounded-xl border space-y-3 ${
          isActionUrgent
            ? 'bg-danger/5 border-danger/30'
            : 'bg-surface-alt/60 border-border'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-xs font-bold uppercase tracking-wider ${
              isActionUrgent ? 'text-rose-400' : 'text-primary'
            }`}
          >
            {current.urgency}
          </span>
          {isActionUrgent && (
            <div className="flex items-center gap-2">
              <a
                href="tel:1930"
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-500 text-white text-[11px] font-bold hover:bg-rose-600 transition-colors"
              >
                <PhoneCall className="w-3 h-3" /> Call 1930
              </a>
              <a
                href="https://cybercrime.gov.in"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-rose-500/40 text-rose-300 text-[11px] font-semibold hover:bg-rose-500/10 transition-colors"
              >
                cybercrime.gov.in <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          )}
        </div>

        <ol className="space-y-2">
          {current.steps.map((step, i) => (
            <li key={i} className="flex items-start gap-2.5 text-xs text-slate-300 leading-relaxed">
              <span className="w-5 h-5 rounded-full bg-surface border border-border flex items-center justify-center text-[10px] font-mono text-primary shrink-0 mt-0.5">
                {i + 1}
              </span>
              <span>{step}</span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
