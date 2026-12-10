import { Clock } from "lucide-react";
export default function History() {
  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-8">
        <Clock className="w-6 h-6" style={{color:"#00F0FF"}}/>
        <h1 className="text-2xl font-bold text-white">Scan History</h1>
      </div>
      <div className="rounded-2xl border border-slate-800/60 p-12 text-center" style={{background:"rgba(11,19,43,0.7)"}}>
        <Clock className="w-12 h-12 mx-auto mb-4 text-slate-700"/>
        <p className="text-slate-400 text-sm mb-2">No scans yet in this session.</p>
        <p className="text-slate-600 text-xs">History and reports will be stored here in future versions.</p>
      </div>
    </div>
  );
}
