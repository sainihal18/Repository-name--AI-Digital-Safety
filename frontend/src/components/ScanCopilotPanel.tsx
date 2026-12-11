import { useEffect, useRef, useState } from 'react';
import {
  Bot,
  Send,
  Copy,
  Check,
  RotateCcw,
  Square,
  RefreshCw,
  ShieldCheck,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Sparkles,
  User,
  HelpCircle,
} from 'lucide-react';
import { api } from '@/services/api';
import InvestigationFlowchart from '@/components/InvestigationFlowchart';
import type {
  AgentChatResponse,
  AgentQuestion,
  ScanInvestigationResponse,
} from '@/types';

interface CopilotTurn {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  data?: AgentChatResponse;
  error?: boolean;
}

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
          className="px-1.5 py-0.5 rounded bg-surface-alt border border-border text-primary font-mono text-[11px]"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

function FormattedReply({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div className="space-y-1.5 text-xs sm:text-sm leading-relaxed text-slate-200">
      {lines.map((raw, i) => {
        const line = raw.trim();
        if (!line) return <div key={i} className="h-1" />;
        if (line.startsWith('### ')) {
          return (
            <h4 key={i} className="text-sm sm:text-base font-bold text-primary pt-1">
              {formatInline(line.slice(4))}
            </h4>
          );
        }
        if (line.startsWith('#### ')) {
          return (
            <h5 key={i} className="text-[11px] font-bold uppercase tracking-wider text-[#00FF9D] pt-1.5">
              {formatInline(line.slice(5))}
            </h5>
          );
        }
        if (line.startsWith('- ')) {
          return (
            <div key={i} className="flex items-start gap-2 pl-1">
              <span className="text-primary mt-0.5">•</span>
              <span>{formatInline(line.slice(2))}</span>
            </div>
          );
        }
        const m = line.match(/^(\d+)\.\s+(.*)$/);
        if (m) {
          return (
            <div key={i} className="flex items-start gap-2 pl-1">
              <span className="w-4 h-4 rounded-full bg-primary/15 text-primary text-[10px] font-mono flex items-center justify-center shrink-0 mt-0.5">
                {m[1]}
              </span>
              <span>{formatInline(m[2])}</span>
            </div>
          );
        }
        return <p key={i}>{formatInline(line)}</p>;
      })}
    </div>
  );
}

interface Props {
  title: string;
  investigation: ScanInvestigationResponse;
  onInvestigationUpdated?: (updated: ScanInvestigationResponse) => void;
}

export default function ScanCopilotPanel({
  title,
  investigation,
  onInvestigationUpdated,
}: Props) {
  const [turns, setTurns] = useState<CopilotTurn[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [answering, setAnswering] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [openSpecialistsId, setOpenSpecialistsId] = useState<string | null>(null);
  const [lastFailedPrompt, setLastFailedPrompt] = useState<string | null>(null);
  const [customAnswerText, setCustomAnswerText] = useState('');
  const [pendingAnswers, setPendingAnswers] = useState<Record<string, string>>(
    investigation.context_answers || {}
  );
  const abortRef = useRef<AbortController | null>(null);
  const chatListRef = useRef<HTMLDivElement>(null);
  const shouldScrollChatRef = useRef(false);

  // Sync when a new scan_id arrives
  useEffect(() => {
    shouldScrollChatRef.current = false;
    setPendingAnswers(investigation.context_answers || {});
    setCustomAnswerText('');
    if (investigation.initial_copilot_message) {
      setTurns([
        {
          id: `init-${investigation.scan_id}`,
          role: 'assistant',
          content: investigation.initial_copilot_message.reply,
          data: investigation.initial_copilot_message,
        },
      ]);
    } else {
      setTurns([]);
    }
  }, [investigation.scan_id]);

  // Only scroll inside the inner chat list when user sends a follow-up chat message;
  // never call scrollIntoView so the outer page never jumps on scan load or question answers.
  useEffect(() => {
    if (!shouldScrollChatRef.current) return;
    shouldScrollChatRef.current = false;
    const container = chatListRef.current;
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [turns]);

  const sendChat = async (promptText?: string) => {
    const text = (promptText ?? input).trim();
    if (!text || loading) return;

    shouldScrollChatRef.current = true;
    setLastFailedPrompt(null);
    const userTurn: CopilotTurn = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: text,
    };
    setTurns((prev) => [...prev, userTurn]);
    if (!promptText) setInput('');
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const resp = await api.scanAgentChat(investigation.scan_id, text, controller.signal);
      shouldScrollChatRef.current = true;
      setTurns((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: resp.reply,
          data: resp,
        },
      ]);
    } catch (err: any) {
      if (err?.name === 'CanceledError' || err?.message === 'canceled') {
        setTurns((prev) => [
          ...prev,
          {
            id: `stop-${Date.now()}`,
            role: 'assistant',
            content: 'Generation stopped by user.',
          },
        ]);
      } else {
        setLastFailedPrompt(text);
        setTurns((prev) => [
          ...prev,
          {
            id: `err-${Date.now()}`,
            role: 'assistant',
            content: `Temporary error reaching ${title}: ${err?.message || 'Network error'}`,
            error: true,
          },
        ]);
      }
    } finally {
      abortRef.current = null;
      setLoading(false);
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
  };

  const handleReset = async () => {
    try {
      await api.resetScanAgentHistory(investigation.scan_id);
      setTurns([]);
      setLastFailedPrompt(null);
    } catch {
      // ignore
    }
  };

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // ignore
    }
  };

  const handleSelectQuestionOption = async (q: AgentQuestion, option: string) => {
    const trimmed = option.trim();
    if (!trimmed) return;
    const nextAnswers = { ...pendingAnswers, [q.id]: trimmed };
    setPendingAnswers(nextAnswers);
    setCustomAnswerText('');
    setAnswering(true);
    try {
      const updatedInv = await api.submitScanAnswers(investigation.scan_id, { [q.id]: trimmed });
      onInvestigationUpdated?.(updatedInv);
      if (updatedInv.initial_copilot_message) {
        setTurns((prev) => [
          ...prev,
          {
            id: `ctx-u-${Date.now()}`,
            role: 'user',
            content: `${q.text} → **${trimmed}**`,
          },
          {
            id: `ctx-a-${Date.now()}`,
            role: 'assistant',
            content: updatedInv.initial_copilot_message!.reply,
            data: updatedInv.initial_copilot_message!,
          },
        ]);
      }
    } catch (err: any) {
      setTurns((prev) => [
        ...prev,
        {
          id: `ctx-err-${Date.now()}`,
          role: 'assistant',
          content: `Could not submit context answer: ${err?.message || 'Error'}`,
          error: true,
        },
      ]);
    } finally {
      setAnswering(false);
    }
  };

  const original = investigation.original_report;
  const updated = investigation.updated_report;
  const activeReport = updated || original;
  const remainingQuestions = (investigation.questions || []).filter(
    (q) => !pendingAnswers[q.id]
  );
  const answeredCount = Object.keys(pendingAnswers).length;
  const totalQuestionCount = answeredCount + remainingQuestions.length;
  const currentQuestion = remainingQuestions[0] || null;
  const latestAssistantData =
    [...turns].reverse().find((t) => t.role === 'assistant' && t.data)?.data ||
    investigation.initial_copilot_message;
  const investigatorTitle =
    title || `TRUSTRA ${investigation.scan_type} INVESTIGATOR`;

  return (
    <div className="glass-card border border-[#00FF9D]/25 overflow-hidden flex flex-col">
      {/* Header */}
      <div className="px-5 py-3.5 bg-surface/80 border-b border-border flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-[#00FF9D]/15 border border-[#00FF9D]/30 flex items-center justify-center shrink-0">
            <Bot className="w-5 h-5 text-[#00FF9D]" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-bold text-slate-100">{investigatorTitle}</h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-primary/15 text-primary border border-primary/25">
                {investigation.state.replace(/_/g, ' ')}
              </span>
            </div>
            <p className="text-[11px] text-slate-500 font-mono">
              Scan: {investigation.scan_id.slice(0, 10)} • Conv: {investigation.conversation_id.slice(0, 10)}
              {latestAssistantData?.investigation_status ? ` • ${latestAssistantData.investigation_status.replace(/_/g, ' ')}` : ''}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {updated && (
            <span className="text-[11px] font-mono px-2.5 py-1 rounded-lg bg-surface-alt border border-border text-slate-300">
              Orig: {original.verdict} ({original.risk_score}) → Updated: {updated.verdict} ({updated.risk_score})
            </span>
          )}
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs border border-border text-slate-400 hover:text-slate-200 hover:bg-surface-hover cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Clear Chat
          </button>
        </div>
      </div>

      {/* Investigation Summary Strip */}
      {latestAssistantData?.investigation_summary && (
        <div className="px-5 py-2.5 bg-surface-alt/60 border-b border-border text-xs text-slate-300 flex items-start gap-2">
          <ShieldCheck className="w-4 h-4 text-[#00FF9D] shrink-0 mt-0.5" />
          <span>{latestAssistantData.investigation_summary}</span>
        </div>
      )}

      {/* Conversational One-at-a-Time Context Question */}
      {currentQuestion && (
        <div className="p-4 bg-primary/5 border-b border-primary/20 space-y-3">
          <div className="flex items-center justify-between text-xs gap-2 flex-wrap">
            <span className="font-semibold text-primary flex items-center gap-1.5">
              <HelpCircle className="w-4 h-4" />
              Question {answeredCount + 1} of {totalQuestionCount}
              {currentQuestion.priority && (
                <span className="ml-1 text-[10px] font-mono uppercase px-1.5 py-0.5 rounded bg-primary/15 text-primary border border-primary/25">
                  {currentQuestion.priority} priority
                </span>
              )}
            </span>
            <span className="text-[11px] text-slate-400">
              {remainingQuestions.length - 1 > 0
                ? `${remainingQuestions.length - 1} follow-up question${remainingQuestions.length - 1 > 1 ? 's' : ''} queued`
                : 'Final clarification question'}
            </span>
          </div>

          <div className="p-3.5 rounded-xl bg-surface-alt/85 border border-primary/25 space-y-2.5">
            <p className="text-xs sm:text-sm font-semibold text-slate-100 leading-snug">
              {currentQuestion.text}
            </p>
            {(currentQuestion.reason || currentQuestion.why_asked) && (
              <p className="text-[11px] text-slate-400 leading-relaxed">
                <span className="text-slate-300 font-medium">Why this matters:</span>{' '}
                {currentQuestion.reason || currentQuestion.why_asked}
              </p>
            )}
            {currentQuestion.related_evidence_ids && currentQuestion.related_evidence_ids.length > 0 && (
              <div className="flex items-center flex-wrap gap-1.5">
                <span className="text-[10px] font-mono uppercase text-slate-500">Evidence:</span>
                {currentQuestion.related_evidence_ids.map((evId) => (
                  <span
                    key={evId}
                    className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-surface border border-border text-[#00FF9D]"
                  >
                    {evId}
                  </span>
                ))}
              </div>
            )}

            {currentQuestion.options && currentQuestion.options.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {currentQuestion.options.map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    disabled={answering}
                    onClick={() => handleSelectQuestionOption(currentQuestion, opt)}
                    className="px-3 py-1.5 rounded-lg text-xs font-medium border border-primary/35 bg-surface text-slate-100 hover:bg-primary/20 hover:border-primary transition-colors cursor-pointer disabled:opacity-50"
                  >
                    {opt}
                  </button>
                ))}
              </div>
            )}

            {(currentQuestion.answer_type === 'text' || !currentQuestion.options?.length) && (
              <div className="flex gap-2 pt-1">
                <input
                  type="text"
                  value={customAnswerText}
                  onChange={(e) => setCustomAnswerText(e.target.value)}
                  onKeyDown={(e) =>
                    e.key === 'Enter' &&
                    customAnswerText.trim() &&
                    handleSelectQuestionOption(currentQuestion, customAnswerText)
                  }
                  placeholder="Type your answer..."
                  className="flex-1 bg-surface border border-border rounded-lg px-3 py-1.5 text-xs text-slate-200 outline-none focus:border-primary"
                />
                <button
                  type="button"
                  disabled={answering || !customAnswerText.trim()}
                  onClick={() => handleSelectQuestionOption(currentQuestion, customAnswerText)}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-primary/20 text-primary border border-primary/35 hover:bg-primary/30 disabled:opacity-45 cursor-pointer"
                >
                  Submit
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Suggested Questions Strip */}
      <div className="px-4 py-2.5 border-b border-border bg-surface-alt/40 flex items-center flex-wrap gap-1.5">
        <Sparkles className="w-3.5 h-3.5 text-[#00FF9D] shrink-0 mr-1" />
        {(investigation.suggested_questions || []).map((sq) => (
          <button
            key={sq}
            type="button"
            disabled={loading}
            onClick={() => sendChat(sq)}
            className="px-2.5 py-1 rounded-lg bg-surface border border-border text-[11px] text-slate-300 hover:border-[#00FF9D]/50 hover:text-[#00FF9D] transition-colors cursor-pointer"
          >
            {sq}
          </button>
        ))}
      </div>

      {/* Chat Messages */}
      <div
        ref={chatListRef}
        style={{ overflowAnchor: 'none' }}
        className="p-4 space-y-4 max-h-[520px] overflow-y-auto"
      >
        {turns.length === 0 && (
          <div className="py-6 text-center text-xs text-slate-500">
            Conversation cleared. Ask any follow-up question about this {investigation.scan_type} scan ({activeReport.verdict}, {activeReport.risk_score}/100).
          </div>
        )}

        {turns.map((turn) => (
          <div
            key={turn.id}
            className={`flex gap-3 ${turn.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
          >
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
                turn.role === 'user'
                  ? 'bg-primary/20 text-primary'
                  : 'bg-[#00FF9D]/15 text-[#00FF9D] border border-[#00FF9D]/30'
              }`}
            >
              {turn.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            <div
              className={`max-w-[90%] space-y-2.5 ${
                turn.role === 'user'
                  ? 'bg-primary/15 border border-primary/30 px-3.5 py-2.5 rounded-2xl rounded-tr-none text-xs sm:text-sm text-slate-100'
                  : 'flex-1 min-w-0'
              }`}
            >
              {turn.role === 'user' ? (
                <p>{turn.content}</p>
              ) : (
                <div className="space-y-2.5">
                  <div className="p-3.5 rounded-2xl rounded-tl-none bg-surface-alt/80 border border-border space-y-2">
                    <div className="flex items-center justify-between gap-2 border-b border-border/70 pb-1.5">
                      <div className="flex items-center gap-2 text-[10px] font-mono">
                        <span className="px-1.5 py-0.5 rounded bg-[#00FF9D]/15 text-[#00FF9D]">
                          {turn.data?.used_openai ? 'OpenAI + Grounded Evidence' : 'Verified Multi-Agent Engine'}
                        </span>
                        {turn.data?.verification?.prompt_injection_detected && (
                          <span className="px-1.5 py-0.5 rounded bg-danger/15 text-danger">
                            Injection Blocked
                          </span>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => handleCopy(turn.id, turn.content)}
                        className="text-slate-400 hover:text-primary inline-flex items-center gap-1 text-[11px] cursor-pointer"
                      >
                        {copiedId === turn.id ? <Check className="w-3 h-3 text-success" /> : <Copy className="w-3 h-3" />}
                        {copiedId === turn.id ? 'Copied' : 'Copy'}
                      </button>
                    </div>

                    <FormattedReply content={turn.content} />

                    {turn.error && lastFailedPrompt && (
                      <button
                        type="button"
                        onClick={() => sendChat(lastFailedPrompt)}
                        className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-primary/15 text-primary text-xs font-semibold cursor-pointer"
                      >
                        <RefreshCw className="w-3 h-3" /> Retry
                      </button>
                    )}
                  </div>

                  {/* Verified Evidence vs Unverified Gaps */}
                  {turn.data && (
                    ((turn.data.confirmed_findings?.length || turn.data.verified_evidence_summary.length) > 0 ||
                      (turn.data.unverified_information?.length || turn.data.unverified_items.length) > 0)
                  ) && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px]">
                      {(turn.data.confirmed_findings?.length || turn.data.verified_evidence_summary.length) > 0 && (
                        <div className="p-2.5 rounded-xl bg-surface/70 border border-border">
                          <div className="font-semibold text-success flex items-center gap-1 mb-1">
                            <ShieldCheck className="w-3.5 h-3.5" /> Confirmed Findings & Evidence
                          </div>
                          <ul className="space-y-0.5 text-slate-400">
                            {(turn.data.confirmed_findings?.length
                              ? turn.data.confirmed_findings
                              : turn.data.verified_evidence_summary
                            )
                              .slice(0, 4)
                              .map((ev, idx) => (
                                <li key={idx}>• {ev}</li>
                              ))}
                          </ul>
                        </div>
                      )}
                      {(turn.data.unverified_information?.length || turn.data.unverified_items.length) > 0 && (
                        <div className="p-2.5 rounded-xl bg-warning/5 border border-warning/25">
                          <div className="font-semibold text-warning flex items-center gap-1 mb-1">
                            <AlertTriangle className="w-3.5 h-3.5" /> Could Not Be Verified
                          </div>
                          <ul className="space-y-0.5 text-slate-400">
                            {(turn.data.unverified_information?.length
                              ? turn.data.unverified_information
                              : turn.data.unverified_items
                            )
                              .slice(0, 4)
                              .map((u, idx) => (
                                <li key={idx}>• {u}</li>
                              ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Specialist Agents Trace */}
                  {turn.data?.specialists && turn.data.specialists.length > 0 && (
                    <div className="rounded-xl border border-border bg-surface/60 overflow-hidden">
                      <button
                        type="button"
                        onClick={() => setOpenSpecialistsId(openSpecialistsId === turn.id ? null : turn.id)}
                        className="w-full px-3 py-1.5 flex items-center justify-between text-[11px] text-slate-400 hover:text-slate-200 cursor-pointer"
                      >
                        <span className="font-mono">
                          Specialist Multi-Agent Review ({turn.data.specialists.length} agents verified)
                        </span>
                        {openSpecialistsId === turn.id ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      </button>
                      {openSpecialistsId === turn.id && (
                        <div className="px-3 pb-2.5 pt-1 border-t border-border space-y-1.5 text-[11px]">
                          {turn.data.specialists.map((sp) => (
                            <div key={sp.agent_name} className="flex items-start justify-between gap-2">
                              <div>
                                <span className="font-mono font-semibold text-primary">{sp.agent_name}: </span>
                                <span className="text-slate-300">{sp.summary}</span>
                              </div>
                              <span className="text-slate-500 font-mono shrink-0">{sp.latency_ms}ms</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {turn.data?.flowchart && (
                    <InvestigationFlowchart flowchart={turn.data.flowchart} compact />
                  )}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-3 text-xs text-[#00FF9D] font-mono">
            <Bot className="w-4 h-4 animate-pulse" />
            <span>Specialists verifying evidence & crafting response...</span>
            <button
              type="button"
              onClick={handleStop}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-danger/15 text-danger border border-danger/30 cursor-pointer"
            >
              <Square className="w-3 h-3" /> Stop
            </button>
          </div>
        )}
      </div>

      {/* Input Box */}
      <div className="p-3.5 bg-surface/80 border-t border-border">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendChat()}
            placeholder={`Ask ${title} about this specific ${investigation.scan_type} scan...`}
            className="flex-1 bg-surface-alt border border-border rounded-xl px-3.5 py-2.5 text-xs sm:text-sm text-slate-200 outline-none focus:border-[#00FF9D]/50"
          />
          <button
            type="button"
            disabled={loading || !input.trim()}
            onClick={() => sendChat()}
            className="px-4 rounded-xl bg-[#00FF9D]/20 text-[#00FF9D] border border-[#00FF9D]/40 hover:bg-[#00FF9D]/30 disabled:opacity-45 cursor-pointer flex items-center justify-center"
            aria-label="Send message"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-[10px] text-slate-500 mt-1.5">
          AI explanations clarify verified scan evidence. Detection verdicts & scores remain controlled by deterministic rules and ML models.
        </p>
      </div>
    </div>
  );
}
