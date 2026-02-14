import { useRef, useEffect, useState, useCallback } from 'react';

interface Props {
  curves: Record<string, number[]>;
  scenario: string;
  animationParams: {
    growth_rate: number;
    saturation: number;
    scenario: string;
  };
}

export default function AnimationPanel({ curves, scenario, animationParams }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [playing, setPlaying] = useState(false);
  const [frame, setFrame] = useState(0);
  const rafRef = useRef<number>(0);

  const time = curves.time || [];
  const signal = scenario === 'thrombosis'
    ? (curves.fibrin || [])
    : (curves.collagen || []);
  const maxSignal = Math.max(...signal, 0.01);
  const totalFrames = time.length;

  const draw = useCallback((currentFrame: number) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    const gridSize = 12;
    const cols = Math.floor(w / gridSize);
    const rows = Math.floor(h / gridSize);

    // Clear
    ctx.fillStyle = '#0a0f1e';
    ctx.fillRect(0, 0, w, h);

    const progress = currentFrame / Math.max(totalFrames - 1, 1);
    const signalVal = signal[Math.min(currentFrame, signal.length - 1)] || 0;
    const intensity = signalVal / maxSignal;

    // Draw heatmap
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        // Radial gradient from center with some noise
        const cx = cols / 2;
        const cy = rows / 2;
        const dist = Math.sqrt((c - cx) ** 2 + (r - cy) ** 2) / (Math.max(cols, rows) / 2);
        const noise = Math.sin(c * 0.7 + r * 0.5 + currentFrame * 0.05) * 0.15;
        const localIntensity = Math.max(0, intensity * (1 - dist * 0.8) + noise * intensity);

        if (localIntensity > 0.05) {
          if (scenario === 'thrombosis') {
            const red = Math.floor(200 * localIntensity);
            const green = Math.floor(40 * localIntensity);
            const blue = Math.floor(60 * localIntensity);
            ctx.fillStyle = `rgba(${red}, ${green}, ${blue}, ${localIntensity * 0.7})`;
          } else {
            const red = Math.floor(60 * localIntensity);
            const green = Math.floor(80 * localIntensity);
            const blue = Math.floor(200 * localIntensity);
            ctx.fillStyle = `rgba(${red}, ${green}, ${blue}, ${localIntensity * 0.7})`;
          }
          ctx.fillRect(c * gridSize, r * gridSize, gridSize - 1, gridSize - 1);
        }
      }
    }

    // Draw particles (fibrin strands or collagen fibers)
    const numParticles = Math.floor(intensity * 60);
    for (let i = 0; i < numParticles; i++) {
      const seed = i * 1337 + currentFrame * 7;
      const px = ((Math.sin(seed) * 0.5 + 0.5) * w * 0.6) + w * 0.2;
      const py = ((Math.cos(seed * 1.3) * 0.5 + 0.5) * h * 0.6) + h * 0.2;
      const size = 1 + Math.sin(seed * 0.1) * 1.5;

      if (scenario === 'thrombosis') {
        ctx.fillStyle = `rgba(244, 63, 94, ${0.4 + intensity * 0.5})`;
      } else {
        ctx.fillStyle = `rgba(59, 130, 246, ${0.4 + intensity * 0.5})`;
      }
      ctx.beginPath();
      ctx.arc(px, py, Math.abs(size), 0, Math.PI * 2);
      ctx.fill();

      // Fiber lines
      if (i % 3 === 0 && intensity > 0.2) {
        const angle = seed * 0.01;
        const len = 8 + intensity * 15;
        ctx.strokeStyle = scenario === 'thrombosis'
          ? `rgba(251, 191, 36, ${intensity * 0.3})`
          : `rgba(168, 85, 247, ${intensity * 0.3})`;
        ctx.lineWidth = 0.5;
        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.lineTo(px + Math.cos(angle) * len, py + Math.sin(angle) * len);
        ctx.stroke();
      }
    }

    // Overlay text
    ctx.fillStyle = 'rgba(226, 232, 240, 0.5)';
    ctx.font = '10px "JetBrains Mono", monospace';
    ctx.fillText(`t = ${(time[currentFrame] || 0).toFixed(0)}s`, 8, 16);
    ctx.fillText(`signal = ${signalVal.toFixed(2)}`, 8, 30);

    // Progress bar
    ctx.fillStyle = 'rgba(30, 42, 69, 0.5)';
    ctx.fillRect(0, h - 3, w, 3);
    ctx.fillStyle = scenario === 'thrombosis' ? '#f43f5e' : '#3b82f6';
    ctx.fillRect(0, h - 3, w * progress, 3);
  }, [signal, maxSignal, totalFrames, scenario, time]);

  useEffect(() => {
    if (!playing) return;

    let f = frame;
    const step = () => {
      f = (f + 1) % totalFrames;
      setFrame(f);
      draw(f);
      rafRef.current = requestAnimationFrame(step);
    };
    rafRef.current = requestAnimationFrame(step);

    return () => cancelAnimationFrame(rafRef.current);
  }, [playing, totalFrames, draw]);

  useEffect(() => {
    draw(frame);
  }, [frame, draw]);

  return (
    <div className="gradient-border p-1">
      <div className="flex items-center justify-between px-4 py-3 bg-[#0f1729] rounded-t-xl">
        <h3 className="text-sm font-semibold text-slate-300 flex items-center gap-2">
          <svg width="16" height="16" fill="none" stroke={scenario === 'thrombosis' ? '#f43f5e' : '#3b82f6'} strokeWidth="2" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10"/>
            <path d="M12 6v6l4 2"/>
          </svg>
          {scenario === 'thrombosis' ? 'Clot Formation' : 'Fibrosis Progression'}
        </h3>
        <div className="flex items-center gap-2">
          <button
            onClick={() => { setPlaying(!playing); }}
            className="text-xs font-mono px-3 py-1 rounded bg-white/5 border border-[#1e2a45] text-slate-300 hover:bg-white/10 transition-colors"
          >
            {playing ? '⏸ Pause' : '▶ Play'}
          </button>
          <button
            onClick={() => { setFrame(0); setPlaying(false); draw(0); }}
            className="text-xs font-mono px-3 py-1 rounded bg-white/5 border border-[#1e2a45] text-slate-300 hover:bg-white/10 transition-colors"
          >
            ↺ Reset
          </button>
        </div>
      </div>
      <div className="bg-[#0a0f1e] rounded-b-xl p-2">
        <canvas
          ref={canvasRef}
          width={560}
          height={280}
          className="w-full rounded-lg"
          style={{ imageRendering: 'pixelated' }}
        />
      </div>
    </div>
  );
}
