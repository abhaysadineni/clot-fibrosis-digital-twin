import { useState, useRef, FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { submitJob } from '../utils/api';

type Scenario = 'thrombosis' | 'fibrosis';
type Mode = 'fast' | 'deep';

const PRESETS: Record<Scenario, { value: string; label: string; desc: string }[]> = {
  thrombosis: [
    { value: 'arterial', label: 'Arterial', desc: 'High shear, platelet-rich' },
    { value: 'venous', label: 'Venous', desc: 'Low shear, fibrin-rich' },
  ],
  fibrosis: [
    { value: 'liver', label: 'Liver', desc: 'Hepatic stellate cell driven' },
    { value: 'lung', label: 'Lung', desc: 'Pulmonary fibroblast driven' },
    { value: 'kidney', label: 'Kidney', desc: 'Renal interstitial fibrosis' },
  ],
};

export default function LandingPage() {
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);
  const variantRef = useRef<HTMLInputElement>(null);

  const [scenario, setScenario] = useState<Scenario>('thrombosis');
  const [preset, setPreset] = useState('arterial');
  const [mode, setMode] = useState<Mode>('fast');
  const [pdbFile, setPdbFile] = useState<File | null>(null);
  const [variantFile, setVariantFile] = useState<File | null>(null);
  const [mutRes, setMutRes] = useState('');
  const [mutWt, setMutWt] = useState('');
  const [mutMt, setMutMt] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleScenarioChange = (s: Scenario) => {
    setScenario(s);
    setPreset(PRESETS[s][0].value);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!pdbFile) {
      setError('Please upload a PDB file');
      return;
    }
    setError('');
    setSubmitting(true);

    try {
      const fd = new FormData();
      fd.append('pdb_file', pdbFile);
      fd.append('scenario', scenario);
      fd.append('preset', preset);
      fd.append('mode', mode);

      if (variantFile) {
        fd.append('variant_file', variantFile);
      }
      if (mutRes && mutWt && mutMt) {
        fd.append('mutation_residue', mutRes);
        fd.append('mutation_wildtype', mutWt);
        fd.append('mutation_mutant', mutMt);
      }

      const meta = await submitJob(fd);
      navigate(`/results/${meta.job_id}`);
    } catch (err: any) {
      setError(err.message || 'Submission failed');
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-grid">
      <Header />

      {/* Hero */}
      <section className="max-w-4xl mx-auto px-6 pt-16 pb-8 text-center animate-fade-in">
        <div className="inline-block mb-6">
          <span className="text-[11px] font-mono text-teal-400 bg-teal-400/10 border border-teal-400/20 px-3 py-1.5 rounded-full tracking-wider uppercase">
            Mechanistic Simulation Engine
          </span>
        </div>
        <h1 className="font-display text-5xl sm:text-6xl lg:text-7xl text-white mb-6 leading-[1.1]">
          Clot & Fibrosis<br />
          <span className="bg-gradient-to-r from-teal-400 via-blue-400 to-rose-400 bg-clip-text text-transparent">
            Digital Twin
          </span>
        </h1>
        <p className="text-slate-400 text-lg max-w-2xl mx-auto leading-relaxed">
          Upload a protein structure, define mutations, and simulate thrombosis
          or fibrosis cascades with mechanistic ODE models.
          Explore 3D structure, kinetic curves, and sensitivity analysis.
        </p>
      </section>

      {/* Form */}
      <section className="max-w-3xl mx-auto px-6 pb-24">
        <form onSubmit={handleSubmit} className="space-y-8">

          {/* PDB Upload */}
          <div className="gradient-border p-6 animate-fade-in animate-delay-1">
            <label className="block text-sm font-semibold text-slate-300 mb-1">
              Protein Structure (PDB)
            </label>
            <p className="text-xs text-slate-500 mb-4">
              Upload a .pdb file — or use our sample below
            </p>
            <div
              onClick={() => fileRef.current?.click()}
              className="border-2 border-dashed border-[#1e2a45] hover:border-teal-500/50 rounded-xl p-8 text-center cursor-pointer transition-colors group"
            >
              <input
                ref={fileRef}
                type="file"
                accept=".pdb,.ent"
                className="hidden"
                onChange={e => setPdbFile(e.target.files?.[0] || null)}
              />
              {pdbFile ? (
                <div className="flex items-center justify-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-teal-500/20 flex items-center justify-center">
                    <svg width="20" height="20" fill="none" stroke="#2dd4bf" strokeWidth="2" viewBox="0 0 24 24"><path d="M9 12l2 2 4-4"/><circle cx="12" cy="12" r="10"/></svg>
                  </div>
                  <div className="text-left">
                    <p className="text-sm font-medium text-white">{pdbFile.name}</p>
                    <p className="text-xs text-slate-500">{(pdbFile.size / 1024).toFixed(1)} KB</p>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => { e.stopPropagation(); setPdbFile(null); }}
                    className="ml-4 text-slate-500 hover:text-rose-400 text-xs"
                  >
                    Remove
                  </button>
                </div>
              ) : (
                <>
                  <svg className="mx-auto mb-3 text-slate-600 group-hover:text-teal-500/70 transition-colors" width="32" height="32" fill="none" stroke="currentColor" strokeWidth="1.5" viewBox="0 0 24 24">
                    <path d="M12 16V4m0 0l-4 4m4-4l4 4M4 18h16" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                  <p className="text-sm text-slate-400">Click to upload or drag & drop</p>
                  <p className="text-xs text-slate-600 mt-1">.pdb files up to 50 MB</p>
                </>
              )}
            </div>
            <button
              type="button"
              onClick={async () => {
                try {
                  const res = await fetch('/sample_data/sample_helix.pdb');
                  const blob = await res.blob();
                  const file = new File([blob], 'sample_helix.pdb', { type: 'chemical/x-pdb' });
                  setPdbFile(file);
                } catch {
                  setError('Could not load sample file');
                }
              }}
              className="mt-3 text-xs text-teal-400 hover:text-teal-300 underline underline-offset-2"
            >
              Use sample PDB (10-residue helix)
            </button>
          </div>

          {/* Scenario Toggle */}
          <div className="gradient-border p-6 animate-fade-in animate-delay-2">
            <label className="block text-sm font-semibold text-slate-300 mb-4">
              Scenario
            </label>
            <div className="grid grid-cols-2 gap-3">
              {(['thrombosis', 'fibrosis'] as Scenario[]).map(s => (
                <button
                  key={s}
                  type="button"
                  onClick={() => handleScenarioChange(s)}
                  className={`py-3 px-4 rounded-xl border-2 text-sm font-medium transition-all ${
                    scenario === s
                      ? s === 'thrombosis'
                        ? 'border-rose-500/60 bg-rose-500/10 text-rose-300'
                        : 'border-blue-500/60 bg-blue-500/10 text-blue-300'
                      : 'border-[#1e2a45] text-slate-400 hover:border-slate-600'
                  }`}
                >
                  <span className="block text-base capitalize">{s}</span>
                  <span className="block text-[10px] mt-1 opacity-70">
                    {s === 'thrombosis' ? 'Coagulation cascade' : 'TGF-β/SMAD signaling'}
                  </span>
                </button>
              ))}
            </div>

            {/* Preset */}
            <label className="block text-sm font-semibold text-slate-300 mt-6 mb-3">
              Preset
            </label>
            <div className="flex flex-wrap gap-2">
              {PRESETS[scenario].map(p => (
                <button
                  key={p.value}
                  type="button"
                  onClick={() => setPreset(p.value)}
                  className={`px-4 py-2 rounded-lg text-sm transition-all ${
                    preset === p.value
                      ? 'bg-white/10 text-white border border-white/20'
                      : 'bg-[#0f1729] text-slate-400 border border-[#1e2a45] hover:text-white'
                  }`}
                >
                  {p.label}
                  <span className="block text-[10px] opacity-60">{p.desc}</span>
                </button>
              ))}
            </div>

            {/* Mode */}
            <label className="block text-sm font-semibold text-slate-300 mt-6 mb-3">
              Mode
            </label>
            <div className="flex gap-3">
              {([
                { v: 'fast' as Mode, label: 'Fast', desc: 'Single ODE solve (~5s)' },
                { v: 'deep' as Mode, label: 'Deep', desc: 'Monte Carlo ensemble (~30s)' },
              ]).map(m => (
                <button
                  key={m.v}
                  type="button"
                  onClick={() => setMode(m.v)}
                  className={`flex-1 py-3 px-4 rounded-xl border-2 text-sm transition-all ${
                    mode === m.v
                      ? 'border-amber-500/60 bg-amber-500/10 text-amber-300'
                      : 'border-[#1e2a45] text-slate-400 hover:border-slate-600'
                  }`}
                >
                  {m.label}
                  <span className="block text-[10px] mt-1 opacity-70">{m.desc}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Mutations */}
          <div className="gradient-border p-6 animate-fade-in animate-delay-3">
            <label className="block text-sm font-semibold text-slate-300 mb-1">
              Variants / Mutations
              <span className="text-slate-500 font-normal ml-2">(optional)</span>
            </label>
            <p className="text-xs text-slate-500 mb-4">
              Upload a CSV (columns: residue_number, wildtype, mutant) or enter a single mutation
            </p>

            <div
              onClick={() => variantRef.current?.click()}
              className="border border-dashed border-[#1e2a45] hover:border-blue-500/40 rounded-lg p-4 text-center cursor-pointer transition-colors mb-4"
            >
              <input
                ref={variantRef}
                type="file"
                accept=".csv"
                className="hidden"
                onChange={e => setVariantFile(e.target.files?.[0] || null)}
              />
              <p className="text-xs text-slate-400">
                {variantFile ? `${variantFile.name}` : 'Upload variant CSV'}
              </p>
            </div>

            <div className="flex items-center gap-2 text-xs text-slate-500 mb-3">
              <div className="flex-1 h-px bg-[#1e2a45]" />
              <span>or enter manually</span>
              <div className="flex-1 h-px bg-[#1e2a45]" />
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="text-[10px] text-slate-500 block mb-1">Residue #</label>
                <input
                  type="number"
                  min="1"
                  value={mutRes}
                  onChange={e => setMutRes(e.target.value)}
                  placeholder="e.g. 5"
                  className="w-full bg-[#0a0f1e] border border-[#1e2a45] rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-teal-500/50"
                />
              </div>
              <div>
                <label className="text-[10px] text-slate-500 block mb-1">Wildtype</label>
                <input
                  type="text"
                  maxLength={3}
                  value={mutWt}
                  onChange={e => setMutWt(e.target.value.toUpperCase())}
                  placeholder="GLU"
                  className="w-full bg-[#0a0f1e] border border-[#1e2a45] rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-teal-500/50"
                />
              </div>
              <div>
                <label className="text-[10px] text-slate-500 block mb-1">Mutant</label>
                <input
                  type="text"
                  maxLength={3}
                  value={mutMt}
                  onChange={e => setMutMt(e.target.value.toUpperCase())}
                  placeholder="LYS"
                  className="w-full bg-[#0a0f1e] border border-[#1e2a45] rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-teal-500/50"
                />
              </div>
            </div>
          </div>

          {/* Error */}
          {error && (
            <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-sm text-rose-300">
              {error}
            </div>
          )}

          {/* Submit */}
          <button
            type="submit"
            disabled={submitting || !pdbFile}
            className={`w-full py-4 rounded-xl text-base font-semibold transition-all ${
              submitting || !pdbFile
                ? 'bg-slate-700 text-slate-400 cursor-not-allowed'
                : 'bg-gradient-to-r from-teal-500 to-blue-500 hover:from-teal-400 hover:to-blue-400 text-white glow-teal'
            }`}
          >
            {submitting ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" strokeDasharray="60 20"/></svg>
                Submitting...
              </span>
            ) : (
              'Run Simulation'
            )}
          </button>

          <p className="text-center text-[10px] text-slate-600">
            Research/education prototype. Not clinical decision support.
          </p>
        </form>
      </section>
    </div>
  );
}
