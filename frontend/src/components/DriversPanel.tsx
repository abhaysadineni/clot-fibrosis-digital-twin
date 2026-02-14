interface Driver {
  parameter: string;
  sensitivity: number;
  direction: string;
  description: string;
}

interface Props {
  drivers: Driver[];
}

export default function DriversPanel({ drivers }: Props) {
  if (!drivers.length) return null;

  const maxSens = Math.max(...drivers.map(d => d.sensitivity), 0.01);

  return (
    <div className="gradient-border p-6">
      <h3 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
        <svg width="16" height="16" fill="none" stroke="#f59e0b" strokeWidth="2" viewBox="0 0 24 24">
          <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>
        </svg>
        Top 5 Risk Drivers
      </h3>
      <div className="space-y-3">
        {drivers.map((d, i) => {
          const pct = (d.sensitivity / maxSens) * 100;
          return (
            <div key={d.parameter}>
              <div className="flex items-center justify-between mb-1">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono text-slate-600 w-4">{i + 1}</span>
                  <span className="text-xs text-slate-300">{d.description}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] font-mono ${d.direction === 'increases' ? 'text-rose-400' : 'text-teal-400'}`}>
                    {d.direction === 'increases' ? '↑' : '↓'} risk
                  </span>
                  <span className="text-[10px] font-mono text-slate-500">
                    {d.sensitivity.toFixed(3)}
                  </span>
                </div>
              </div>
              <div className="h-1.5 bg-[#0a0f1e] rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-700 ${
                    d.direction === 'increases'
                      ? 'bg-gradient-to-r from-rose-500 to-rose-400'
                      : 'bg-gradient-to-r from-teal-500 to-teal-400'
                  }`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
