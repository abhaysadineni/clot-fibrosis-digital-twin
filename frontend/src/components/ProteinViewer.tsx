import { useEffect, useRef, useState } from 'react';

interface Props {
  pdbUrl: string;
  mutationResidues?: number[];
}

export default function ProteinViewer({ pdbUrl, mutationResidues = [] }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState('');
  const [colorMode, setColorMode] = useState<'secondary-structure' | 'chain' | 'hydrophobicity' | 'bfactor'>('secondary-structure');
  const pluginRef = useRef<any>(null);

  useEffect(() => {
    if (!containerRef.current || !pdbUrl) return;

    let cancelled = false;

    async function initViewer() {
      try {
        const molstar = await import('molstar/lib/mol-plugin-ui');
        const { PluginUIContext } = molstar;
        const { DefaultPluginUISpec } = await import('molstar/lib/mol-plugin-ui/spec');
        const { PluginCommands } = await import('molstar/lib/mol-plugin/commands');

        if (cancelled) return;

        // Create plugin
        const spec = DefaultPluginUISpec();
        spec.layout = {
          initial: {
            isExpanded: false,
            showControls: false,
            controlsDisplay: 'reactive' as any,
          },
        };

        const plugin = new PluginUIContext(spec);
        await plugin.init();

        if (cancelled) { plugin.dispose(); return; }

        if (containerRef.current) {
          containerRef.current.innerHTML = '';
          plugin.mount(containerRef.current);
        }

        pluginRef.current = plugin;

        // Load PDB
        const data = await plugin.builders.data.download(
          { url: pdbUrl, isBinary: false },
          { state: { isGhost: true } }
        );
        const trajectory = await plugin.builders.structure.parseTrajectory(data, 'pdb');
        await plugin.builders.structure.hierarchy.applyPreset(trajectory, 'default', {
          structure: { },
          showUnitcell: false,
          representationPreset: 'auto',
        });

        setLoaded(true);
      } catch (e: any) {
        console.error('Molstar init error:', e);
        setError('3D viewer failed to load. The structure may still be viewable in downloaded PDB.');
      }
    }

    initViewer();

    return () => {
      cancelled = true;
      if (pluginRef.current) {
        try { pluginRef.current.dispose(); } catch {}
        pluginRef.current = null;
      }
    };
  }, [pdbUrl]);

  return (
    <div className="gradient-border p-1">
      <div className="flex items-center justify-between px-4 py-3 bg-[#0f1729] rounded-t-xl">
        <h3 className="text-sm font-semibold text-slate-300 flex items-center gap-2">
          <svg width="16" height="16" fill="none" stroke="#2dd4bf" strokeWidth="2" viewBox="0 0 24 24">
            <path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/>
          </svg>
          3D Structure
        </h3>
        {mutationResidues.length > 0 && (
          <span className="text-[10px] font-mono text-rose-400 bg-rose-400/10 px-2 py-0.5 rounded">
            {mutationResidues.length} mutation{mutationResidues.length > 1 ? 's' : ''} marked
          </span>
        )}
      </div>

      {error ? (
        <div className="bg-[#0a0f1e] rounded-b-xl p-8 text-center">
          <p className="text-sm text-slate-400">{error}</p>
        </div>
      ) : (
        <div
          ref={containerRef}
          className="bg-[#0a0f1e] rounded-b-xl"
          style={{ height: 420, position: 'relative' }}
        >
          {!loaded && (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="flex flex-col items-center gap-3">
                <div className="w-8 h-8 border-2 border-teal-500 border-t-transparent rounded-full animate-spin" />
                <span className="text-xs text-slate-500">Loading 3D viewer...</span>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
