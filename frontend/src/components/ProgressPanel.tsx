interface Props {
  progress: number;
  logs: string[];
  status: string;
}

export default function ProgressPanel({ progress, logs, status }: Props) {
  const pct = Math.round(progress * 100);

  return (
    <div className="max-w-2xl mx-auto px-6 py-24 text-center">
      <div className="gradient-border p-10">
        {/* Animated icon */}
        <div className="mb-8 flex justify-center">
          <div className="relative w-24 h-24">
            <svg className="w-24 h-24 animate-spin" style={{ animationDuration: '3s' }} viewBox="0 0 100 100">
              <circle cx="50" cy="50" r="42" fill="none" stroke="#1e2a45" strokeWidth="4" />
              <circle
                cx="50" cy="50" r="42" fill="none"
                stroke="url(#grad)" strokeWidth="4"
                strokeDasharray={`${pct * 2.64} ${264 - pct * 2.64}`}
                strokeLinecap="round"
                transform="rotate(-90 50 50)"
              />
              <defs>
                <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#2dd4bf" />
                  <stop offset="100%" stopColor="#3b82f6" />
                </linearGradient>
              </defs>
            </svg>
            <span className="absolute inset-0 flex items-center justify-center text-2xl font-mono text-white">
              {pct}%
            </span>
          </div>
        </div>

        <h2 className="font-display text-2xl text-white mb-2">
          {status === 'queued' ? 'Queued...' : 'Running Simulation'}
        </h2>
        <p className="text-sm text-slate-400 mb-8">
          {status === 'queued'
            ? 'Your job is in the queue'
            : 'Computing ODE trajectories and sensitivity analysis'
          }
        </p>

        {/* Log stream */}
        {logs.length > 0 && (
          <div className="bg-[#060a14] border border-[#1e2a45] rounded-lg p-4 text-left max-h-48 overflow-y-auto">
            {logs.map((log, i) => (
              <div key={i} className="flex gap-2 text-xs font-mono py-0.5">
                <span className="text-teal-500/60 select-none">&gt;</span>
                <span className="text-slate-400">{log}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
