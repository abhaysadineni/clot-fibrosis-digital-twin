import { Link } from 'react-router-dom';

export default function Header() {
  return (
    <header className="border-b border-[#1e2a45] bg-[#060a14]/80 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-3 no-underline">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-teal-400 to-blue-500 flex items-center justify-center">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 2L2 7l10 5 10-5-10-5z"/>
              <path d="M2 17l10 5 10-5"/>
              <path d="M2 12l10 5 10-5"/>
            </svg>
          </div>
          <div>
            <span className="font-display text-xl text-white tracking-tight">
              Digital Twin
            </span>
            <span className="hidden sm:inline text-xs text-slate-500 ml-2 font-mono">
              clot · fibrosis
            </span>
          </div>
        </Link>
        <div className="flex items-center gap-4">
          <span className="hidden md:inline text-[10px] font-mono text-amber-400/70 bg-amber-400/10 px-2 py-1 rounded">
            RESEARCH PROTOTYPE
          </span>
        </div>
      </div>
    </header>
  );
}
