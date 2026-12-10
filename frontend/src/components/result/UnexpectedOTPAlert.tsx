import { ShieldAlert } from "lucide-react";

export default function UnexpectedOTPAlert() {
  return (
    <div className="rounded-2xl p-6 border-l-4 mb-6" style={{borderColor:"#FFD700", background:"rgba(255,215,0,0.05)"}}>
      <div className="flex items-start gap-4">
        <div className="p-3 rounded-full bg-yellow-500/10">
          <ShieldAlert className="w-6 h-6 text-yellow-500" />
        </div>
        <div>
          <h3 className="text-yellow-500 font-bold text-lg mb-2">SECURITY ALERT — Unexpected OTP</h3>
          <p className="text-slate-300 text-sm mb-4 leading-relaxed">
            This message looks like a real verification code but you did not request it.
          </p>
          
          <h4 className="text-white text-sm font-bold mb-2">What this could mean:</h4>
          <ul className="list-disc list-inside text-slate-400 text-sm mb-4 space-y-1">
            <li>Someone accidentally entered your phone number</li>
            <li>Someone is trying to access an account using your number</li>
            <li>Someone may be attempting account takeover</li>
          </ul>

          <h4 className="text-white text-sm font-bold mb-2">What to do RIGHT NOW:</h4>
          <ol className="list-decimal list-inside text-slate-400 text-sm space-y-1">
            <li><strong className="text-slate-200">Do NOT share this OTP</strong> with anyone</li>
            <li><strong className="text-slate-200">Do NOT read this OTP</strong> to anyone who calls you</li>
            <li>Check your accounts for unauthorized activity</li>
            <li>If this repeats, report to 1930</li>
          </ol>
        </div>
      </div>
    </div>
  );
}
