import { AlertCircle, PhoneCall } from "lucide-react";

export default function EmergencyActions() {
  return (
    <div className="mt-6 rounded-2xl p-6 border-l-4" style={{borderColor:"#FF0055", background:"rgba(255,0,85,0.05)"}}>
      <div className="flex items-start gap-4">
        <div className="p-3 rounded-full bg-rose-500/10">
          <AlertCircle className="w-6 h-6 text-rose-500" />
        </div>
        <div>
          <h3 className="text-rose-500 font-bold text-lg mb-2">Immediate Action Required</h3>
          <p className="text-slate-300 text-sm mb-4 leading-relaxed">
            This message has been identified as a critical threat. Do NOT engage, click any links, or call any numbers provided in the message.
          </p>
          
          <div className="flex flex-col sm:flex-row gap-3">
            <a href="tel:1930" className="flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-rose-500 hover:bg-rose-600 text-white font-bold transition-colors">
              <PhoneCall className="w-4 h-4" /> Call 1930 Helpline
            </a>
            <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" className="flex items-center justify-center px-5 py-2.5 rounded-xl border border-rose-500/50 text-rose-400 hover:bg-rose-500/10 font-bold transition-colors">
              Report to Cybercrime
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
