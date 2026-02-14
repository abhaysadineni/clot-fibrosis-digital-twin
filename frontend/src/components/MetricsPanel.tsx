interface Props {
  metrics: Record<string, number>;
  scenario: string;
}

interface MetricDef {
  key: string;
  label: string;
  unit: string;
  color: string;
  format?: (v: number) => string;
}

const THROMBOSIS_METRICS: MetricDef[] = [
  { key: 'peak_thrombin', label: 'Peak Thrombin', unit: 'nM eq.', color: 'rose' },
  { key: 'peak_thrombin_time_s', label: 'Time to Peak', unit: 's', color: 'amber' },
  { key: 'time_to_threshold_s', label: 'Time to Threshold', unit: 's', color: 'blue' },
  { key: 'occlusion_index', label: 'Occlusion Index', unit: '', color: 'teal', format: (v) => v.toFixed(4) },
];

const FIBROSIS_METRICS: MetricDef[] = [
  { key: 'peak_tgfb', label: 'Peak TGF-β', unit: 'a.u.', color: 'blue' },
  { key: 'peak_smad', label: 'Peak pSMAD', unit: 'a.u.', color: 'purple' },
  { key: 'final_collagen', label: 'Final Collagen', unit: 'a.u.', color: 'amber' },
  { key: 'fibrotic_burden_index', label: 'Fibrotic Burden', unit: '', color: 'rose', format: (v) => v.toFixed(4) },
];

const COLOR_MAP: Record<string, { bg: string; text: string; border: string }> = {
  rose: { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/20' },
  amber: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/20' },
  blue: { bg: 'bg-blue-500/10', text: 'text-blue-400', border: 'border-blue-500/20' },
  teal: { bg: 'bg-teal-500/10', text: 'text-teal-400', border: 'border-teal-500/20' },
  purple: { bg: 'bg-purple-500/10', text: 'text-purple-400', border: 'border-purple-500/20' },
};

export default function MetricsPanel({ metrics, scenario }: Props) {
  const defs = scenario === 'thrombosis' ? THROMBOSIS_METRICS : FIBROSIS_METRICS;

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {defs.map((d) => {
        const val = metrics[d.key];
        const ci_lo = metrics[`${d.key}_p10`];
        const ci_hi = metrics[`${d.key}_p90`];
        const c = COLOR_MAP[d.color] || COLOR_MAP.teal;
        const formatted = d.format ? d.format(val ?? 0) : (val ?? 0).toFixed(2);

        return (
          <div
            key={d.key}
            className={`${c.bg} border ${c.border} rounded-xl p-4`}
          >
            <p className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">
              {d.label}
            </p>
            <p className={`text-2xl font-mono font-semibold ${c.text}`}>
              {formatted}
            </p>
            {d.unit && <p className="text-[10px] text-slate-600 mt-0.5">{d.unit}</p>}
            {ci_lo !== undefined && ci_hi !== undefined && (
              <p className="text-[9px] text-slate-600 mt-1 font-mono">
                CI: [{ci_lo.toFixed(3)} – {ci_hi.toFixed(3)}]
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
