import { Link } from "react-router-dom";
import { ShieldCheck, Zap, Eye, ArrowRight, MessageSquare, Globe, Lock, CheckCircle2 } from "lucide-react";
import { motion } from "framer-motion";

const fade = { hidden:{opacity:0,y:20}, show:{opacity:1,y:0} };

export default function Home() {
  return (
    <div className="overflow-hidden">
      {/* -- Hero ------------------------------------------------------- */}
      <section className="relative min-h-screen flex items-center justify-center px-4 overflow-hidden" style={{background:"#050A15"}}>
        {/* Animated grid bg */}
        <div className="absolute inset-0 pointer-events-none" style={{
          backgroundImage:"linear-gradient(rgba(0,240,255,0.03) 1px,transparent 1px),linear-gradient(90deg,rgba(0,240,255,0.03) 1px,transparent 1px)",
          backgroundSize:"60px 60px"}} />
        <div className="absolute top-40 left-1/2 -translate-x-1/2 w-[600px] h-[600px] rounded-full pointer-events-none"
          style={{background:"radial-gradient(circle,rgba(0,240,255,0.07) 0%,transparent 70%)"}} />

        <div className="relative z-10 max-w-5xl mx-auto text-center">
          {/* Status badge */}
          <motion.div initial="hidden" animate="show" variants={fade} transition={{duration:0.5}}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full border text-xs font-medium mb-8"
            style={{borderColor:"rgba(0,240,255,0.25)",color:"#00F0FF",background:"rgba(0,240,255,0.05)"}}>
            <span className="w-1.5 h-1.5 rounded-full animate-pulse" style={{background:"#00FF9D"}}></span>
            AI Protection Engine � ONLINE
          </motion.div>

          <motion.h1 initial="hidden" animate="show" variants={fade} transition={{duration:0.5,delay:0.1}}
            className="text-5xl md:text-7xl font-bold tracking-tight text-white mb-6 leading-[1.1]">
            Think Before<br />
            <span style={{background:"linear-gradient(90deg,#00F0FF,#7000FF)",WebkitBackgroundClip:"text",WebkitTextFillColor:"transparent"}}>
              You Click.
            </span>
          </motion.h1>

          <motion.p initial="hidden" animate="show" variants={fade} transition={{duration:0.5,delay:0.2}}
            className="text-xl text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed">
            AI-powered protection against digital scams. Analyze suspicious messages,
            URLs and screenshots with intelligent detection designed to help you understand
            threats before they become costly mistakes.
          </motion.p>

          <motion.div initial="hidden" animate="show" variants={fade} transition={{duration:0.5,delay:0.3}}
            className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link to="/scan"
              className="inline-flex items-center gap-2 px-8 py-4 rounded-xl text-base font-semibold transition-all hover:brightness-110 hover:scale-105 shadow-lg"
              style={{background:"linear-gradient(135deg,#00F0FF,#0080ff)",color:"#050A15",boxShadow:"0 0 30px rgba(0,240,255,0.25)"}}>
              Analyze a Scam <ArrowRight className="w-4 h-4"/>
            </Link>
            <Link to="/scan"
              className="inline-flex items-center gap-2 px-8 py-4 rounded-xl text-base font-medium border border-slate-700 text-slate-300 hover:border-slate-500 hover:text-white transition-all">
              See How It Works
            </Link>
          </motion.div>
        </div>
      </section>

      {/* -- Three scanners ----------------------------------------------- */}
      <section className="py-24 px-4 max-w-6xl mx-auto">
        <h2 className="text-3xl font-bold text-white text-center mb-3">Choose What to Analyze</h2>
        <p className="text-slate-400 text-center mb-12">Three detection modes. One intelligent platform.</p>
        <div className="grid md:grid-cols-3 gap-6">
          {[
            { icon: MessageSquare, title:"Analyze a Message", desc:"Check suspicious SMS, WhatsApp messages, emails or copied text for scam indicators.", href:"/scan/sms", color:"#00F0FF" },
            { icon: Globe, title:"Check a URL", desc:"Analyze suspicious links before opening them � domain, keywords, and structural patterns.", href:"/scan/url", color:"#7000FF" },
            { icon: Eye, title:"Scan a Screenshot", desc:"Upload a screenshot and let the AI identify suspicious content in the image.", href:"/scan", color:"#00FF9D" },
          ].map(card => (
            <Link key={card.href} to={card.href}
              className="group relative flex flex-col p-6 rounded-2xl border border-slate-800/60 hover:border-opacity-60 transition-all duration-300 hover:-translate-y-1"
              style={{background:"rgba(11,19,43,0.6)", backdropFilter:"blur(12px)"}}>
              <div className="w-12 h-12 rounded-xl flex items-center justify-center mb-4 transition-transform group-hover:scale-110"
                style={{background:`${card.color}15`, border:`1px solid ${card.color}30`}}>
                <card.icon className="w-5 h-5" style={{color:card.color}} />
              </div>
              <h3 className="font-semibold text-white mb-2">{card.title}</h3>
              <p className="text-slate-400 text-sm flex-1">{card.desc}</p>
              <span className="inline-flex items-center gap-1 mt-4 text-xs font-medium transition-colors"
                style={{color:card.color}}>
                Get Started <ArrowRight className="w-3 h-3"/>
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* -- Why Trust Us ----------------------------------------------- */}
      <section className="py-20 px-4 border-t border-slate-800/40" style={{background:"#050A15"}}>
        <div className="max-w-5xl mx-auto">
          <h2 className="text-3xl font-bold text-white text-center mb-12">Built for Digital Safety</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              { icon: Zap, title:"AI-Assisted Analysis", desc:"Multi-source evidence fusion: ML models + deterministic rules + threat intelligence." },
              { icon: Lock, title:"Privacy-Conscious", desc:"Your text is analyzed, never stored or shared. Results are yours alone." },
              { icon: Eye, title:"Transparent Explanations", desc:"Every verdict comes with a human-readable explanation of what was detected." },
              { icon: CheckCircle2, title:"Honest Confidence", desc:"We report uncertainty rather than forcing false confidence. UNKNOWN is a valid verdict." },
            ].map(f => (
              <div key={f.title} className="p-5 rounded-xl border border-slate-800/60" style={{background:"rgba(11,19,43,0.4)"}}>
                <f.icon className="w-5 h-5 mb-3" style={{color:"#00F0FF"}}/>
                <h4 className="font-medium text-white text-sm mb-1">{f.title}</h4>
                <p className="text-slate-500 text-xs leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
