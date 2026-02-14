import { useParams, Link } from 'react-router-dom';
import Header from '../components/Header';
import ProgressPanel from '../components/ProgressPanel';
import ProteinViewer from '../components/ProteinViewer';
import SimulationCharts from '../components/SimulationCharts';
import MetricsPanel from '../components/MetricsPanel';
import DriversPanel from '../components/DriversPanel';
import AnimationPanel from '../components/AnimationPanel';
import MechanismPanel from '../components/MechanismPanel';
import { useJob } from '../hooks/useJob';
import { getPdbUrl, getReportUrl } from '../utils/api';

export default function ResultsPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const { status, progress, result, logs, error } = useJob(jobId || null);

  const isLoading = status === 'queued' || status === 'running';
  const isComplete = status === 'completed' && result;
  const isFailed = status === 'failed';

  return (
    <div className="min-h-screen bg-grid">
      <Header />

      {isLoading && (
        <ProgressPanel progress={progress} logs={logs} status={status} />
      )}

      {isFailed && (
        <div className="max-w-2xl mx-auto px-6 py-24 text-center">
          <div className="gradient-border p-10">
            <div className="text-4xl mb-4">⚠</div>
            <h2 className="font-display text-2xl text-white mb-2">Simulation Failed</h2>
            <p className="text-sm text-slate-400 mb-6">{error || 'An unexpected error occurred'}</p>
            <Link
              to="/"
              className="inline-block px-6 py-2 rounded-lg bg-teal-500/20 text-teal-400 text-sm hover:bg-teal-500/30 transition-colors"
            >
              ← Try Again
            </Link>
          </div>
        </div>
      )}

      {isComplete && (
        <div className="max-w-7xl mx-auto px-6 py-8 space-y-8">
          {/* Title bar */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 animate-fade-in">
            <div>
              <div className="flex items-center gap-3 mb-1">
                <span className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded ${
                  result.scenario === 'thrombosis'
                    ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                    : 'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                }`}>
                  {result.scenario}
                </span>
                <span className="text-[10px] font-mono text-slate-500">
                  {result.preset} · {result.mode}
                </span>
                <span className="text-[10px] font-mono text-teal-500/60">
                  {jobId}
                </span>
              </div>
              <h1 className="font-display text-3xl text-white">
                Simulation Results
              </h1>
            </div>
            <div className="flex items-center gap-3">
              <a
                href={getReportUrl(jobId!)}
                className="flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-500/20 text-teal-400 text-sm hover:bg-teal-500/30 transition-colors border border-teal-500/20"
              >
                <svg width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                  <path d="M12 5v14m7-7H5" strokeLinecap="round"/>
                </svg>
                Download Report ZIP
              </a>
              <Link
                to="/"
                className="px-4 py-2 rounded-lg bg-white/5 text-slate-400 text-sm hover:bg-white/10 transition-colors border border-[#1e2a45]"
              >
                New Simulation
              </Link>
            </div>
          </div>

          {/* Metrics */}
          <div className="animate-fade-in animate-delay-1">
            <MetricsPanel metrics={result.metrics} scenario={result.scenario} />
          </div>

          {/* Main content grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Left: Protein viewer + Animation */}
            <div className="space-y-6 animate-fade-in animate-delay-2">
              <ProteinViewer
                pdbUrl={getPdbUrl(jobId!, 'annotated.pdb')}
                mutationResidues={
                  (result.mutation_features || []).map((m: any) => m.residue_number)
                }
              />
              <AnimationPanel
                curves={result.curves}
                scenario={result.scenario}
                animationParams={result.animation_params}
              />
            </div>

            {/* Right: Charts */}
            <div className="space-y-6 animate-fade-in animate-delay-3">
              <SimulationCharts
                curves={result.curves}
                scenario={result.scenario}
                mode={result.mode}
              />
            </div>
          </div>

          {/* Bottom: Drivers + Mechanism */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 animate-fade-in animate-delay-4">
            <DriversPanel drivers={result.drivers} />
            <MechanismPanel text={result.mechanism_text} />
          </div>

          {/* Mutation features table */}
          {result.mutation_features && result.mutation_features.length > 0 && (
            <div className="gradient-border p-6 animate-fade-in">
              <h3 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
                <svg width="16" height="16" fill="none" stroke="#2dd4bf" strokeWidth="2" viewBox="0 0 24 24">
                  <path d="M20.24 12.24a6 6 0 00-8.49-8.49L5 10.5V19h8.5z"/>
                </svg>
                Mutation Feature Analysis
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-[#1e2a45]">
                      <th className="text-left py-2 px-3 text-slate-500 font-medium">Mutation</th>
                      <th className="text-right py-2 px-3 text-slate-500 font-medium">Neighbors</th>
                      <th className="text-right py-2 px-3 text-slate-500 font-medium">Exposure</th>
                      <th className="text-right py-2 px-3 text-slate-500 font-medium">ΔCharge</th>
                      <th className="text-right py-2 px-3 text-slate-500 font-medium">ΔHydro</th>
                      <th className="text-right py-2 px-3 text-slate-500 font-medium">Burial</th>
                      <th className="text-right py-2 px-3 text-slate-500 font-medium">B-factor</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.mutation_features.map((mf: any, i: number) => (
                      <tr key={i} className="border-b border-[#1e2a45]/50 hover:bg-white/[0.02]">
                        <td className="py-2 px-3 font-mono text-white">
                          {mf.wildtype}{mf.residue_number}{mf.mutant}
                        </td>
                        <td className="text-right py-2 px-3 text-slate-400">{mf.neighbor_count}</td>
                        <td className="text-right py-2 px-3 text-slate-400">{mf.solvent_exposure}</td>
                        <td className={`text-right py-2 px-3 font-mono ${mf.charge_change > 0 ? 'text-rose-400' : mf.charge_change < 0 ? 'text-blue-400' : 'text-slate-500'}`}>
                          {mf.charge_change > 0 ? '+' : ''}{mf.charge_change}
                        </td>
                        <td className={`text-right py-2 px-3 font-mono ${mf.hydrophobicity_change > 0 ? 'text-amber-400' : mf.hydrophobicity_change < 0 ? 'text-teal-400' : 'text-slate-500'}`}>
                          {mf.hydrophobicity_change > 0 ? '+' : ''}{mf.hydrophobicity_change}
                        </td>
                        <td className="text-right py-2 px-3 text-slate-400">{mf.burial_score}</td>
                        <td className="text-right py-2 px-3 text-slate-400">{mf.b_factor_avg}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Disclaimer */}
          <div className="text-center py-8">
            <p className="text-[10px] text-slate-600 font-mono">
              Research/education prototype. Not clinical decision support.
              Model parameters are literature-inspired but not clinically calibrated.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
