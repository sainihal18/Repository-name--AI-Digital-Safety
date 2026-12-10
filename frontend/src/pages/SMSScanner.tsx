import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { MessageSquare, ChevronDown, ChevronUp, Loader2, AlertTriangle, User } from "lucide-react";
import { api } from "../services/api";
import type { SMSAnalyzeResponseWithQuestions } from "../types";
import ContextQuestions from "../components/scanner/ContextQuestions";
import { motion, AnimatePresence } from "framer-motion";

const DEMO_CASES = [
  { label: "âœ… Safe OTP", color: "#00FF9D", sender: "HDFCBK", text: "Your HDFC Bank OTP is 847291. Do not share this OTP with anyone. Valid for 5 minutes." },
  { label: "âš ï¸ Phishing KYC", color: "#FFD700", sender: "+919876543210", text: "URGENT! Your SBI account KYC has been suspended. Verify your details immediately at http://secure-bankverify.top/login" },
  { label: "ðŸš¨ Digital Arrest", color: "#FF0055", sender: "TRAI", text: "TRAI Notice: Your number is being used in a narcotics case. You are under digital arrest. Stay on call and do not tell anyone." },
];

export default function SMSScanner() {
  const [text, setText] = useState("");
  const [sender, setSender] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDemo, setShowDemo] = useState(false);
  
  // 2-step state
  const [initialRes, setInitialRes] = useState<SMSAnalyzeResponseWithQuestions | null>(null);
  
  const nav = useNavigate();
  const textRef = useRef<HTMLTextAreaElement>(null);

  const analyzeInitial = async () => {
    if (!text.trim()) return;
    setLoading(true); setError(null);
    try {
      const report = await api.analyzeSmsInitial(text.trim(), sender.trim());
      
      // If no questions generated (e.g. Digital Arrest), skip straight to context
      if (!report.questions || report.questions.length === 0) {
        await submitContext(report, {});
      } else {
        setInitialRes(report);
        setLoading(false);
      }
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Failed to connect to the AI engine.");
      setLoading(false);
    }
  };

  const submitContext = async (report: SMSAnalyzeResponseWithQuestions, answers: Record<string, string>) => {
    setLoading(true); setError(null);
    try {
      const finalReport = await api.analyzeSmsContext({
        analysis_id: report.analysis_id,
        message: report.message,
        sender: report.sender,
        sms_class: report.sms_class,
        extracted_entities: report.extracted_entities,
        safe_signals: report.safe_signals,
        ml_score: report.ml_score,
        rule_score: report.rule_score,
        answers: answers
      });
      nav("/result", { state: { report: finalReport } });
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Failed to process context.");
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto min-h-[70vh]">
      <motion.div initial={{opacity:0, y:20}} animate={{opacity:1, y:0}} className="flex items-center gap-3 mb-8">
        <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{background:"rgba(0,240,255,0.1)", border:"1px solid rgba(0,240,255,0.2)"}}>
          <MessageSquare className="w-5 h-5" style={{color:"#00F0FF"}}/>
        </div>
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Message Scam Scanner</h1>
          <p className="text-slate-400 text-sm mt-1">Advanced Context-Aware Analysis Engine.</p>
        </div>
      </motion.div>

      <AnimatePresence mode="wait">
        {!initialRes ? (
          <motion.div key="input" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0, y:-20}} transition={{duration:0.2}}>
            {/* Input Area */}
            <div className="rounded-2xl border border-slate-800/60 overflow-hidden shadow-2xl" style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
              
              <div className="flex items-center gap-3 p-4 border-b border-slate-800/60 bg-slate-900/40">
                <User className="w-4 h-4 text-slate-500" />
                <input
                  type="text"
                  value={sender}
                  onChange={e => setSender(e.target.value)}
                  placeholder="Sender Header / Number (Optional, e.g. HDFCBK or +91987...)"
                  className="w-full text-sm outline-none bg-transparent text-slate-200 placeholder-slate-600 font-mono"
                />
              </div>

              <textarea
                ref={textRef}
                value={text}
                onChange={e => setText(e.target.value)}
                placeholder="Paste the suspicious message content here..."
                rows={6}
                maxLength={2000}
                className="w-full p-5 text-slate-200 text-base resize-none outline-none placeholder-slate-600 bg-transparent leading-relaxed"
              />
              <div className="flex items-center justify-between px-5 py-4 border-t border-slate-800/60 bg-slate-900/40">
                <span className="text-xs text-slate-500 font-medium">{text.length}/2000 chars</span>
                <div className="flex items-center gap-3">
                  {text && (
                    <button onClick={()=>{setText(""); setSender("");}}
                      className="text-xs text-slate-400 hover:text-white transition-colors px-4 py-2 rounded-xl hover:bg-slate-800/80 font-medium">
                      Clear
                    </button>
                  )}
                  <button onClick={analyzeInitial} disabled={!text.trim() || loading}
                    className="flex items-center gap-2 px-6 py-2.5 rounded-xl text-sm font-bold transition-all hover:brightness-110 hover:shadow-[0_0_20px_rgba(0,240,255,0.3)] disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:shadow-none"
                    style={{background:"linear-gradient(135deg,#00F0FF,#7000FF)",color:"#fff"}}>
                    {loading ? <><Loader2 className="w-4 h-4 animate-spin"/> Analyzing...</> : "Scan Message"}
                  </button>
                </div>
              </div>
            </div>

            {error && (
              <motion.div initial={{opacity:0, height:0}} animate={{opacity:1, height:"auto"}} className="mt-4 flex items-start gap-3 p-4 rounded-xl border" style={{borderColor:"rgba(255,0,85,0.3)",background:"rgba(255,0,85,0.05)"}}>
                <AlertTriangle className="w-5 h-5 mt-0.5 flex-shrink-0" style={{color:"#FF0055"}}/>
                <p className="text-sm" style={{color:"#FF0055"}}>{error}</p>
              </motion.div>
            )}

            {/* Demo cases */}
            <div className="mt-8 rounded-2xl border border-slate-800/40 overflow-hidden" style={{background:"rgba(0,0,0,0.2)"}}>
              <button onClick={()=>setShowDemo(!showDemo)}
                className="w-full flex items-center justify-between px-5 py-4 text-sm text-slate-400 hover:text-slate-200 transition-colors">
                <span className="font-medium flex items-center gap-2">ðŸ“‹ Example Test Cases</span>
                {showDemo ? <ChevronUp className="w-4 h-4"/> : <ChevronDown className="w-4 h-4"/>}
              </button>
              <AnimatePresence>
                {showDemo && (
                  <motion.div initial={{height:0}} animate={{height:"auto"}} exit={{height:0}} className="border-t border-slate-800/40 divide-y divide-slate-800/40 overflow-hidden">
                    {DEMO_CASES.map(c => (
                      <div key={c.label} className="p-4 hover:bg-slate-800/20 transition-colors">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-xs font-bold uppercase tracking-wider px-2 py-1 rounded" style={{color:c.color, background:`${c.color}15`}}>{c.label}</span>
                          <button
                            onClick={()=>{ setText(c.text); setSender(c.sender); setShowDemo(false); textRef.current?.focus(); }}
                            className="text-xs px-4 py-1.5 rounded-lg border border-slate-700 text-slate-300 hover:text-white hover:border-slate-500 hover:bg-slate-800 transition-all font-medium">
                            Use this
                          </button>
                        </div>
                        <p className="text-slate-400 text-sm leading-relaxed"><span className="text-slate-500 font-mono text-xs mr-2">[{c.sender}]</span>{c.text}</p>
                      </div>
                    ))}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </motion.div>
        ) : (
          <motion.div key="questions" initial={{opacity:0, scale:0.95}} animate={{opacity:1, scale:1}} transition={{duration:0.3}}>
            <ContextQuestions 
              questions={initialRes.questions} 
              onComplete={(answers) => submitContext(initialRes, answers)}
            />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
