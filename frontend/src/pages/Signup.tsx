import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";

function strength(p: string): { label: string; color: string; width: string } {
  if (p.length < 6) return { label:"Weak", color:"#FF0055", width:"25%" };
  if (p.length < 10) return { label:"Medium", color:"#FFD700", width:"60%" };
  return { label:"Strong", color:"#00FF9D", width:"100%" };
}

export default function Signup() {
  const [name, setName] = useState(""); const [email, setEmail] = useState("");
  const [pass, setPass] = useState(""); const [confirm, setConfirm] = useState("");
  const [agreed, setAgreed] = useState(false);
  const nav = useNavigate();
  const s = strength(pass);
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (pass === confirm && agreed) nav("/dashboard");
  };
  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12" style={{background:"#050A15"}}>
      <div className="w-full max-w-md">
        <div className="flex justify-center mb-8">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-8 h-8" style={{color:"#00F0FF"}} />
            <span className="text-xl font-bold"><span style={{color:"#00F0FF"}}>SCAM</span><span className="text-white">SHIELD</span></span>
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800/60 p-8" style={{background:"rgba(11,19,43,0.8)"}}>
          <h1 className="text-2xl font-bold text-white mb-1">Create Your Safety Account</h1>
          <p className="text-slate-400 text-sm mb-8">Join thousands protecting themselves from digital scams.</p>
          <form onSubmit={submit} className="space-y-4">
            {[
              { label:"Full Name", val:name, set:setName, type:"text", ph:"Your Name" },
              { label:"Email", val:email, set:setEmail, type:"email", ph:"you@example.com" },
            ].map(f => (
              <div key={f.label}>
                <label className="text-sm text-slate-400 block mb-2">{f.label}</label>
                <input type={f.type} value={f.val} onChange={e=>f.set(e.target.value)} required
                  className="w-full px-4 py-3 rounded-xl text-white text-sm outline-none"
                  style={{background:"rgba(0,0,0,0.3)",border:"1px solid rgba(255,255,255,0.1)"}}
                  placeholder={f.ph} />
              </div>
            ))}
            <div>
              <label className="text-sm text-slate-400 block mb-2">Password</label>
              <input type="password" value={pass} onChange={e=>setPass(e.target.value)} required
                className="w-full px-4 py-3 rounded-xl text-white text-sm outline-none"
                style={{background:"rgba(0,0,0,0.3)",border:"1px solid rgba(255,255,255,0.1)"}}
                placeholder="��������" />
              {pass && (
                <div className="mt-2">
                  <div className="h-1 rounded-full bg-slate-800 overflow-hidden">
                    <div className="h-full rounded-full transition-all duration-500" style={{width:s.width,background:s.color}} />
                  </div>
                  <p className="text-xs mt-1" style={{color:s.color}}>{s.label}</p>
                </div>
              )}
            </div>
            <div>
              <label className="text-sm text-slate-400 block mb-2">Confirm Password</label>
              <input type="password" value={confirm} onChange={e=>setConfirm(e.target.value)} required
                className="w-full px-4 py-3 rounded-xl text-white text-sm outline-none"
                style={{background:"rgba(0,0,0,0.3)",border:"1px solid rgba(255,255,255,0.1)"}}
                placeholder="��������" />
              {confirm && pass !== confirm && <p className="text-xs mt-1" style={{color:"#FF0055"}}>Passwords do not match</p>}
            </div>
            <label className="flex items-start gap-3 cursor-pointer">
              <input type="checkbox" checked={agreed} onChange={e=>setAgreed(e.target.checked)}
                className="mt-0.5 accent-cyan-400"/>
              <span className="text-slate-400 text-xs">I agree to the Terms of Service and Privacy Policy. I understand that results are AI-generated guidance, not absolute proof.</span>
            </label>
            <button type="submit" disabled={!agreed || pass !== confirm}
              className="w-full py-3 rounded-xl font-semibold text-sm transition-all hover:brightness-110 disabled:opacity-40 disabled:cursor-not-allowed"
              style={{background:"linear-gradient(135deg,#00F0FF,#0080ff)",color:"#050A15"}}>
              Create Account
            </button>
          </form>
          <p className="text-center text-slate-500 text-sm mt-6">
            Already have an account?{" "}
            <Link to="/login" style={{color:"#00F0FF"}} className="hover:text-white transition-colors">Sign In</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
