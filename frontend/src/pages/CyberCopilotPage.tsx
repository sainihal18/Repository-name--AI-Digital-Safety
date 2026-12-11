import { useState, useRef, useEffect } from 'react';
import {
  Bot,
  User,
  Send,
  Activity,
  Shield,
  Sparkles,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  Trash2,
  FileSearch,
  MessageSquarePlus,
} from 'lucide-react';
import { api } from '@/services/api';
import InvestigationFlowchart from '@/components/InvestigationFlowchart';
import type { AnalysisReport, ChatMessage } from '@/types';

const STARTER_PROMPTS = [
  {
    label: 'Test KYC Scam SMS',
    prompt: 'Analyze this SMS: URGENT your SBI KYC is pending verify at http://sbi-kyc-update.xyz',
  },
  {
    label: 'Test Safe Bank OTP',
    prompt: 'Analyze this SMS: Your HDFC OTP is 847291. Valid for 5 minutes. Do not share this OTP.',
  },
  {
    label: 'AI Pipeline Flowchart',
    prompt: 'Show me ScamShield AI investigation pipeline flowchart',
  },
  {
    label: 'Shared OTP Emergency',
    prompt: 'I already clicked a phishing link and shared my OTP — what should I do?',
  },
  {
    label: 'Scam Attack Chain',
    prompt: 'How do phishing and Digital Arrest scams work? Show attack chain',
  },
];

function formatInline(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={idx}
          className="px-1.5 py-0.5 rounded bg-surface-alt border border-border text-primary font-mono text-[12px]"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

function FormattedMarkdown({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div className="space-y-2 text-sm leading-relaxed text-slate-200">
      {lines.map((raw, i) => {
        const line = raw.trim();
        if (!line) return <div key={i} className="h-1" />;
        if (line.startsWith('### ')) {
          return (
            <h3 key={i} className="text-base font-bold text-primary pt-1">
              {formatInline(line.slice(4))}
            </h3>
          );
        }
        if (line.startsWith('#### ')) {
          return (
            <h4 key={i} className="text-xs font-bold uppercase tracking-wider text-[#00FF9D] pt-2">
              {formatInline(line.slice(5))}
            </h4>
          );
        }
        if (line.startsWith('> ')) {
          return (
            <div
              key={i}
              className="border-l-2 border-warning pl-3 py-1 bg-warning/5 rounded-r-lg text-xs text-slate-200"
            >
              {formatInline(line.slice(2))}
            </div>
          );
        }
        if (line.startsWith('- ')) {
          return (
            <div key={i} className="flex items-start gap-2 pl-1">
              <span className="text-primary mt-1 text-xs">•</span>
              <span>{formatInline(line.slice(2))}</span>
            </div>
          );
        }
        const numMatch = line.match(/^(\d+)\.\s+(.*)$/);
        if (numMatch) {
          return (
            <div key={i} className="flex items-start gap-2.5 pl-1">
              <span className="w-5 h-5 rounded-full bg-primary/15 text-primary text-[11px] font-mono flex items-center justify-center shrink-0 mt-0.5">
                {numMatch[1]}
              </span>
              <span>{formatInline(numMatch[2])}</span>
            </div>
          );
        }
        return <p key={i}>{formatInline(line)}</p>;
      })}
    </div>
  );
}

const INITIAL_MESSAGE: ChatMessage = {
  role: 'assistant',
  content:
    '### Welcome to ScamShield AI Cyber Copilot\n\nI am your interactive forensic security investigator. Paste any **suspicious SMS, URL, or UPI message** directly here, ask about an **active scan**, or tell me if you **clicked a link, shared an OTP, or sent money**.\n\nI will show my **live tool reasoning**, render an **interactive visual flowchart**, ask clarifying **context questions**, and give you exact **next steps**.',
  follow_up_questions: [
    'Show me ScamShield AI investigation pipeline flowchart',
    'Analyze this SMS: URGENT your SBI KYC is pending verify at http://sbi-kyc-update.xyz',
    'I already shared my OTP — what should I do?',
  ],
};

export default function CyberCopilotPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([INITIAL_MESSAGE]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [openTraceIdx, setOpenTraceIdx] = useState<number | null>(null);
  const [attachedScan, setAttachedScan] = useState<AnalysisReport | null>(null);
  const messagesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    try {
      const raw = sessionStorage.getItem('scamshield_active_scan');
      if (raw) {
        const parsed = JSON.parse(raw) as AnalysisReport;
        setAttachedScan(parsed);
      }
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    if (messages.length <= 1 && !loading) return;
    const el = messagesRef.current;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  }, [messages, loading]);

  const sendMessage = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = { role: 'user', content: text };
    const nextHistory = [...messages, userMsg];
    setMessages(nextHistory);
    if (!overrideText) setInput('');
    setLoading(true);

    try {
      const contextStr = attachedScan ? JSON.stringify(attachedScan) : undefined;
      const res = await api.copilotChat(
        text,
        nextHistory.map((m) => ({ role: m.role, content: m.content })),
        contextStr
      );

      const assistantMsg: ChatMessage = {
        role: 'assistant',
        content: res.reply,
        reasoning_steps: res.reasoning_steps,
        flowchart: res.flowchart,
        follow_up_questions: res.follow_up_questions,
        suggested_actions: res.suggested_actions,
        detected_analysis: res.detected_analysis,
      };
      setMessages([...nextHistory, assistantMsg]);
    } catch (e: any) {
      setMessages([
        ...nextHistory,
        {
          role: 'assistant',
          content: `Connection error: ${e?.message || 'Unable to reach the Copilot backend.'}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto h-[calc(100vh-115px)] flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#00FF9D]/15 border border-[#00FF9D]/30 flex items-center justify-center">
            <Bot className="w-6 h-6 text-[#00FF9D]" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-100">AI Cyber Copilot</h1>
            <p className="text-xs text-slate-400">
              Live tool-calling forensic investigator with visual flowcharts, context questions & incident playbooks
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setMessages([INITIAL_MESSAGE])}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border border-border text-slate-400 hover:text-slate-200 hover:bg-surface-hover cursor-pointer"
        >
          <MessageSquarePlus className="w-3.5 h-3.5" /> New Investigation
        </button>
      </div>

      {/* Attached Scan Context Banner */}
      {attachedScan && (
        <div className="glass-card px-4 py-2.5 border border-primary/30 flex items-center justify-between gap-3 flex-wrap">
          <div className="flex items-center gap-2 text-xs">
            <FileSearch className="w-4 h-4 text-primary shrink-0" />
            <span className="text-slate-300">
              Attached Scan: <strong className="text-primary">{attachedScan.input_type}</strong> •{' '}
              <span className="font-mono">{attachedScan.verdict}</span> ({attachedScan.risk_score}/100)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => sendMessage('Explain why my attached scan got this result and what I should do next')}
              className="px-3 py-1 rounded-lg bg-primary/15 text-primary text-xs font-semibold hover:bg-primary/25 cursor-pointer"
            >
              Investigate This Scan
            </button>
            <button
              type="button"
              onClick={() => {
                setAttachedScan(null);
                sessionStorage.removeItem('scamshield_active_scan');
              }}
              className="p-1 text-slate-500 hover:text-danger cursor-pointer"
              aria-label="Detach scan"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Main Chat Window */}
      <div className="flex-1 glass-card border-[#00FF9D]/20 overflow-hidden flex flex-col">
        {/* Quick Prompts Strip */}
        <div className="px-4 py-2.5 border-b border-border bg-surface/60 flex items-center flex-wrap gap-2 shrink-0">
          <Sparkles className="w-3.5 h-3.5 text-[#00FF9D] shrink-0" />
          {STARTER_PROMPTS.map((item) => (
            <button
              key={item.label}
              type="button"
              onClick={() => sendMessage(item.prompt)}
              disabled={loading}
              className="whitespace-nowrap px-2.5 py-1 rounded-lg bg-surface-alt border border-border text-[11px] text-slate-300 hover:border-[#00FF9D]/40 hover:text-[#00FF9D] transition-colors cursor-pointer"
            >
              {item.label}
            </button>
          ))}
        </div>

        {/* Messages */}
        <div ref={messagesRef} style={{ overflowAnchor: 'none' }} className="flex-1 overflow-y-auto p-5 space-y-6">
          {messages.map((msg, i) => (
            <div
              key={i}
              className={`flex gap-3.5 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
            >
              <div
                className={`w-9 h-9 rounded-full flex items-center justify-center shrink-0 ${
                  msg.role === 'user'
                    ? 'bg-primary/20 text-primary'
                    : 'bg-[#00FF9D]/15 text-[#00FF9D] border border-[#00FF9D]/30'
                }`}
              >
                {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              <div
                className={`max-w-[88%] space-y-3 ${
                  msg.role === 'user'
                    ? 'bg-primary/15 border border-primary/30 text-white px-4 py-3 rounded-2xl rounded-tr-none text-sm'
                    : 'flex-1 min-w-0'
                }`}
              >
                {msg.role === 'user' ? (
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                ) : (
                  <div className="space-y-3">
                    {/* Optional Live Scan Badge */}
                    {msg.detected_analysis && (
                      <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-surface-alt border border-primary/30 text-xs font-mono">
                        <Shield className="w-3.5 h-3.5 text-primary" />
                        <span className="text-slate-300">{msg.detected_analysis.type} SCAN:</span>
                        <span className="font-bold text-primary">{msg.detected_analysis.verdict}</span>
                        <span className="text-slate-400">({msg.detected_analysis.risk_score}/100)</span>
                      </div>
                    )}

                    {/* Collapsible Agent Tool Reasoning Trace */}
                    {msg.reasoning_steps && msg.reasoning_steps.length > 0 && (
                      <div className="rounded-xl border border-border bg-surface-alt/50 overflow-hidden">
                        <button
                          type="button"
                          onClick={() => setOpenTraceIdx(openTraceIdx === i ? null : i)}
                          className="w-full px-3.5 py-2 flex items-center justify-between text-xs text-slate-400 hover:text-slate-200 cursor-pointer"
                        >
                          <span className="flex items-center gap-2 font-mono">
                            <CheckCircle2 className="w-3.5 h-3.5 text-[#00FF9D]" />
                            AI Investigation Trace ({msg.reasoning_steps.length} tool steps executed)
                          </span>
                          {openTraceIdx === i ? (
                            <ChevronUp className="w-3.5 h-3.5" />
                          ) : (
                            <ChevronDown className="w-3.5 h-3.5" />
                          )}
                        </button>
                        {openTraceIdx === i && (
                          <div className="px-3.5 pb-2.5 pt-1 border-t border-border space-y-1">
                            {msg.reasoning_steps.map((step, sIdx) => (
                              <div key={sIdx} className="text-[11px] font-mono text-slate-400">
                                {sIdx + 1}. {step}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Formatted Markdown Reply */}
                    <div className="glass-card border-[#00FF9D]/20 p-4 rounded-2xl rounded-tl-none">
                      <FormattedMarkdown content={msg.content} />
                    </div>

                    {/* Visual Flowchart inside Chat */}
                    {msg.flowchart && <InvestigationFlowchart flowchart={msg.flowchart} compact />}

                    {/* Interactive Follow-Up Context Chips */}
                    {msg.follow_up_questions && msg.follow_up_questions.length > 0 && (
                      <div className="space-y-1.5">
                        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                          Context & Next-Step Questions (Click to respond)
                        </span>
                        <div className="flex flex-wrap gap-2">
                          {msg.follow_up_questions.map((q) => (
                            <button
                              key={q}
                              type="button"
                              disabled={loading}
                              onClick={() => sendMessage(q)}
                              className="px-3 py-1.5 rounded-xl bg-surface-alt border border-primary/25 text-xs text-slate-200 hover:bg-primary/15 hover:border-primary transition-colors cursor-pointer text-left"
                            >
                              {q}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex gap-3.5 flex-row">
              <div className="w-9 h-9 rounded-full bg-[#00FF9D]/15 text-[#00FF9D] border border-[#00FF9D]/30 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
              <div className="glass-card border-[#00FF9D]/20 px-4 py-3 rounded-2xl rounded-tl-none flex items-center gap-2.5">
                <Activity className="w-4 h-4 animate-spin text-[#00FF9D]" />
                <span className="text-xs font-mono text-[#00FF9D]">
                  Running ML, Rules, Entity Extraction & Building Flowchart...
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Input */}
        <div className="p-4 bg-black/35 border-t border-[#00FF9D]/20">
          <div className="flex gap-3 relative max-w-4xl mx-auto">
            <Shield className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 pointer-events-none" />
            <input
              type="text"
              className="flex-1 bg-surface/60 border border-slate-700 focus:border-[#00FF9D]/50 rounded-xl pl-11 pr-4 py-3 text-slate-200 outline-none placeholder-slate-500 text-sm transition-colors"
              placeholder="Paste a suspicious SMS/URL, ask why a scan was flagged, or tell me if you clicked/paid..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
            />
            <button
              type="button"
              onClick={() => sendMessage()}
              disabled={loading || !input.trim()}
              className="px-4 rounded-xl bg-[#00FF9D]/20 text-[#00FF9D] border border-[#00FF9D]/40 hover:bg-[#00FF9D]/30 disabled:opacity-45 transition-colors flex items-center justify-center shrink-0 cursor-pointer"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
