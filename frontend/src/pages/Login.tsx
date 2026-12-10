import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck, Eye, EyeOff } from "lucide-react";

export default function Login() {
  const [show, setShow] = useState(false);
  const [email, setEmail] = useState("");
  const [pass, setPass] = useState("");
  const nav = useNavigate();
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    // For now, any non-empty credentials go to dashboard (demo)
    if (email && pass) nav("/dashboard");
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
          <h1 className="text-2xl font-bold text-white mb-1">Welcome Back</h1>
          <p className="text-slate-400 text-sm mb-8">Protect your digital world with intelligent scam detection.</p>
          <form onSubmit={submit} className="space-y-5">
            <div>
              <label className="text-sm text-slate-400 block mb-2">Email</label>
              <input type="email" value={email} onChange={e=>setEmail(e.target.value)} required
                className="w-full px-4 py-3 rounded-xl text-white text-sm outline-none focus:ring-2 transition-all"
                style={{background:"rgba(0,0,0,0.3)",border:"1px solid rgba(255,255,255,0.1)"}}
                placeholder="you@example.com" />
            </div>
            <div>
              <label className="text-sm text-slate-400 block mb-2">Password</label>
              <div className="relative">
                <input type={show?"text":"password"} value={pass} onChange={e=>setPass(e.target.value)} required
                  className="w-full px-4 py-3 pr-11 rounded-xl text-white text-sm outline-none transition-all"
                  style={{background:"rgba(0,0,0,0.3)",border:"1px solid rgba(255,255,255,0.1)"}}
                  placeholder="��������" />
                <button type="button" onClick={()=>setShow(!show)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 transition-colors">
                  {show ? <EyeOff className="w-4 h-4"/> : <Eye className="w-4 h-4"/>}
                </button>
              </div>
            </div>
            <button type="submit"
              className="w-full py-3 rounded-xl font-semibold text-sm transition-all hover:brightness-110"
              style={{background:"linear-gradient(135deg,#00F0FF,#0080ff)",color:"#050A15"}}>
              Sign In
            </button>
          </form>
          <p className="text-center text-slate-500 text-sm mt-6">
            Don't have an account?{" "}
            <Link to="/signup" className="hover:text-white transition-colors" style={{color:"#00F0FF"}}>Create Account</Link>
          </p>
          <p className="text-center mt-4">
            <Link to="/scan" className="text-slate-500 text-xs hover:text-slate-400 transition-colors">
              Continue without account ?
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
