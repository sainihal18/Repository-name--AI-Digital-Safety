import { Link } from "react-router-dom";
import { MessageSquare, Globe, ArrowRight, ShieldCheck } from "lucide-react";

const cards = [
  {
    icon: MessageSquare,
    title: "Analyze a Message",
    subtitle: "SMS / WhatsApp / Email",
    desc: "Check suspicious messages, SMS texts or copied content for scam indicators.",
    href: "/scan/sms",
    color: "#00F0FF",
    btn: "Analyze Message",
  },
  {
    icon: Globe,
    title: "Check a URL",
    subtitle: "Link / Domain Safety",
    desc: "Analyze suspicious links before opening them. Domain, keywords, patterns.",
    href: "/scan/url",
    color: "#7000FF",
    btn: "Check URL",
  },
  {
    icon: ShieldCheck,
    title: "Screenshot Scanner",
    subtitle: "Coming Soon",
    desc: "Upload a screenshot and let the AI identify suspicious content via OCR analysis.",
    href: "/scan/sms",
    color: "#00FF9D",
    btn: "Try SMS Scanner Instead",
    soon: true,
  },
];

export default function DetectionCenter() {
  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-10">
        <h1 className="text-3xl font-bold text-white mb-2">AI Scam Detection Center</h1>
        <p className="text-slate-400">Choose what you want to analyze. All results are AI-assisted guidance.</p>
      </div>
      <div className="grid md:grid-cols-3 gap-6">
        {cards.map(card => (
          <div key={card.href+card.title}
            className="relative flex flex-col p-6 rounded-2xl border border-slate-800/60 hover:border-opacity-80 transition-all duration-300 hover:-translate-y-1"
            style={{background:"rgba(11,19,43,0.7)", backdropFilter:"blur(12px)"}}>
            {card.soon && (
              <span className="absolute top-4 right-4 text-xs px-2 py-1 rounded-full border"
                style={{borderColor:"rgba(0,255,157,0.3)", color:"#00FF9D", background:"rgba(0,255,157,0.05)"}}>
                Soon
              </span>
            )}
            <div className="w-14 h-14 rounded-2xl flex items-center justify-center mb-5"
              style={{background:`${card.color}12`, border:`1px solid ${card.color}30`}}>
              <card.icon className="w-6 h-6" style={{color:card.color}} />
            </div>
            <p className="text-xs font-medium mb-1" style={{color:card.color}}>{card.subtitle}</p>
            <h3 className="font-semibold text-white text-lg mb-3">{card.title}</h3>
            <p className="text-slate-400 text-sm flex-1 leading-relaxed">{card.desc}</p>
            <Link to={card.href}
              className="mt-6 flex items-center justify-center gap-2 py-3 px-4 rounded-xl text-sm font-medium transition-all hover:brightness-110"
              style={{background:`${card.color}15`, border:`1px solid ${card.color}30`, color:card.color}}>
              {card.btn} <ArrowRight className="w-4 h-4"/>
            </Link>
          </div>
        ))}
      </div>
      <div className="mt-8 p-4 rounded-xl border border-slate-800/40 text-slate-500 text-xs"
        style={{background:"rgba(0,0,0,0.2)"}}>
        ?? AI-generated results should be treated as guidance, not absolute proof. Always verify through official channels.
      </div>
    </div>
  );
}
