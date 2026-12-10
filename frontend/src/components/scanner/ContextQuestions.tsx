import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Check, X, HelpCircle } from "lucide-react";
import type { ContextQuestion } from "../../types";

interface Props {
  questions: ContextQuestion[];
  onComplete: (answers: Record<string, string>) => void;
}

export default function ContextQuestions({ questions, onComplete }: Props) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});

  const handleAnswer = (answer: string) => {
    const currentQ = questions[currentIndex];
    const newAnswers = { ...answers, [currentQ.id]: answer };
    setAnswers(newAnswers);
    
    if (currentIndex < questions.length - 1) {
      setCurrentIndex(prev => prev + 1);
    } else {
      onComplete(newAnswers);
    }
  };

  if (!questions || questions.length === 0) return null;

  const currentQ = questions[currentIndex];
  const progress = ((currentIndex) / questions.length) * 100;

  return (
    <div className="rounded-2xl border border-slate-800/60 p-6 overflow-hidden relative" style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
      {/* Progress bar */}
      <div className="absolute top-0 left-0 w-full h-1 bg-slate-800">
        <motion.div 
          className="h-full bg-cyan-400"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.3 }}
        />
      </div>

      <div className="mb-6 flex items-center justify-between">
        <h3 className="text-lg font-bold text-white flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
          Context Check Required
        </h3>
        <span className="text-xs text-slate-400">Question {currentIndex + 1} of {questions.length}</span>
      </div>

      <div className="min-h-[120px] relative">
        <AnimatePresence mode="wait">
          <motion.div
            key={currentQ.id}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.2 }}
            className="absolute w-full"
          >
            <p className="text-lg text-slate-200 mb-6 font-medium leading-relaxed">
              {currentQ.text}
            </p>

            <div className="grid grid-cols-2 gap-3 sm:flex sm:flex-wrap">
              <button
                onClick={() => handleAnswer("YES")}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-xl border border-slate-700 bg-slate-800/50 text-white hover:bg-emerald-500/20 hover:border-emerald-500/50 transition-all font-medium"
              >
                <Check className="w-4 h-4 text-emerald-400" /> Yes
              </button>
              <button
                onClick={() => handleAnswer("NO")}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-xl border border-slate-700 bg-slate-800/50 text-white hover:bg-rose-500/20 hover:border-rose-500/50 transition-all font-medium"
              >
                <X className="w-4 h-4 text-rose-400" /> No
              </button>
              {currentQ.type.includes("NOTSURE") && (
                <button
                  onClick={() => handleAnswer("NOT SURE")}
                  className="col-span-2 sm:flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-xl border border-slate-700 bg-slate-800/50 text-white hover:bg-slate-700 transition-all font-medium"
                >
                  <HelpCircle className="w-4 h-4 text-slate-400" /> Not Sure
                </button>
              )}
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
