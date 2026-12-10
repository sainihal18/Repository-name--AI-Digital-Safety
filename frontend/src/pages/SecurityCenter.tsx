import { BookOpen, ShieldCheck, Key, QrCode, CreditCard, Users, ShoppingCart } from "lucide-react";
const tips = [
  { icon: ShieldCheck, title:"Phishing Awareness", color:"#00F0FF", desc:"Phishing messages create urgency and impersonate trusted brands. Always verify through official channels before clicking any link or sharing personal information." },
  { icon: Key, title:"OTP & Password Safety", color:"#7000FF", desc:"No legitimate bank, government body, or company will ever ask for your OTP, password, PIN or CVV via SMS, call or message. Never share these." },
  { icon: QrCode, title:"QR Code Scams", color:"#FFD700", desc:"Malicious QR codes can redirect you to phishing sites. Only scan QR codes from verified physical sources. Preview the URL before opening." },
  { icon: CreditCard, title:"Payment Scam Awareness", color:"#FF6B35", desc:"If you receive an unexpected payment or prize notification, treat it as suspicious. Scammers use fake payments to build trust before stealing money." },
  { icon: Users, title:"Social Engineering", color:"#00FF9D", desc:"Scammers exploit trust, authority, and urgency. If someone pressures you to act immediately - pause, verify, and never act out of panic." },
  { icon: ShoppingCart, title:"Online Shopping Scams", color:"#FF0055", desc:"Only shop from verified sellers. Check for HTTPS, real reviews, and avoid deals that seem too good to be true." },
];
export default function SecurityCenter() {
  return (
    <div className="max-w-5xl mx-auto">
      <div className="flex items-center gap-3 mb-8">
        <BookOpen className="w-6 h-6" style={{color:"#00F0FF"}}/>
        <div>
          <h1 className="text-2xl font-bold text-white">Your Digital Safety Center</h1>
          <p className="text-slate-400 text-sm">Learn to identify and protect yourself from common digital threats.</p>
        </div>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {tips.map(t => (
          <div key={t.title} className="p-5 rounded-2xl border border-slate-800/60 hover:border-opacity-80 transition-all" style={{background:"rgba(11,19,43,0.7)"}}>
            <div className="w-10 h-10 rounded-xl flex items-center justify-center mb-4" style={{background:`${t.color}15`,border:`1px solid ${t.color}30`}}>
              <t.icon className="w-5 h-5" style={{color:t.color}}/>
            </div>
            <h3 className="font-semibold text-white text-sm mb-2">{t.title}</h3>
            <p className="text-slate-400 text-xs leading-relaxed">{t.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}