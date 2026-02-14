import { useMemo } from 'react';
import Plot from 'react-plotly.js';

interface Props {
  curves: Record<string, number[]>;
  scenario: string;
  mode: string;
}

const PLOTLY_LAYOUT_BASE: Partial<Plotly.Layout> = {
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(15, 23, 41, 0.8)',
  font: { family: 'DM Sans, system-ui', color: '#94a3b8', size: 11 },
  margin: { l: 55, r: 20, t: 40, b: 50 },
  xaxis: {
    gridcolor: 'rgba(30, 42, 69, 0.5)',
    zerolinecolor: 'rgba(30, 42, 69, 0.8)',
    title: { text: 'Time (s)', font: { size: 11 } },
  },
  yaxis: {
    gridcolor: 'rgba(30, 42, 69, 0.5)',
    zerolinecolor: 'rgba(30, 42, 69, 0.8)',
  },
  legend: {
    bgcolor: 'rgba(0,0,0,0)',
    font: { size: 10 },
    orientation: 'h' as const,
    y: -0.2,
  },
  hovermode: 'x unified' as const,
};

const PLOTLY_CONFIG: Partial<Plotly.Config> = {
  displayModeBar: false,
  responsive: true,
};

function makeBandTrace(
  time: number[],
  upper: number[],
  lower: number[],
  color: string,
  name: string,
): Plotly.Data[] {
  return [
    {
      x: time,
      y: upper,
      type: 'scatter',
      mode: 'lines',
      line: { width: 0 },
      showlegend: false,
      hoverinfo: 'skip',
    } as any,
    {
      x: time,
      y: lower,
      type: 'scatter',
      mode: 'lines',
      line: { width: 0 },
      fill: 'tonexty',
      fillcolor: color.replace(')', ', 0.15)').replace('rgb', 'rgba'),
      showlegend: false,
      hoverinfo: 'skip',
      name: `${name} CI`,
    } as any,
  ];
}

export default function SimulationCharts({ curves, scenario, mode }: Props) {
  const time = curves.time || [];

  const thrombinChart = useMemo(() => {
    if (scenario !== 'thrombosis') return null;
    const traces: Plotly.Data[] = [];

    if (mode === 'deep' && curves.thrombin_p10 && curves.thrombin_p90) {
      traces.push(...makeBandTrace(time, curves.thrombin_p90, curves.thrombin_p10, 'rgb(244, 63, 94)', 'Thrombin'));
    }
    traces.push({
      x: time,
      y: curves.thrombin,
      type: 'scatter',
      mode: 'lines',
      name: 'Thrombin',
      line: { color: '#f43f5e', width: 2.5 },
    } as any);

    if (mode === 'deep' && curves.factor_xa_p10 && curves.factor_xa_p90) {
      traces.push(...makeBandTrace(time, curves.factor_xa_p90, curves.factor_xa_p10, 'rgb(251, 191, 36)', 'Factor Xa'));
    }
    traces.push({
      x: time,
      y: curves.factor_xa,
      type: 'scatter',
      mode: 'lines',
      name: 'Factor Xa',
      line: { color: '#fbbf24', width: 2, dash: 'dot' },
    } as any);

    return (
      <Plot
        data={traces}
        layout={{
          ...PLOTLY_LAYOUT_BASE,
          title: { text: 'Thrombin Generation Curve', font: { size: 13, color: '#e2e8f0' } },
          yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: { text: 'Concentration (a.u.)' } },
        } as any}
        config={PLOTLY_CONFIG}
        style={{ width: '100%', height: 320 }}
      />
    );
  }, [curves, scenario, mode, time]);

  const fibrinChart = useMemo(() => {
    if (scenario !== 'thrombosis') return null;
    const traces: Plotly.Data[] = [];

    if (mode === 'deep' && curves.fibrin_p10 && curves.fibrin_p90) {
      traces.push(...makeBandTrace(time, curves.fibrin_p90, curves.fibrin_p10, 'rgb(45, 212, 191)', 'Fibrin'));
    }
    traces.push({
      x: time,
      y: curves.fibrin,
      type: 'scatter',
      mode: 'lines',
      name: 'Fibrin',
      line: { color: '#2dd4bf', width: 2.5 },
      fill: 'tozeroy',
      fillcolor: 'rgba(45, 212, 191, 0.08)',
    } as any);

    return (
      <Plot
        data={traces}
        layout={{
          ...PLOTLY_LAYOUT_BASE,
          title: { text: 'Fibrin Formation Curve', font: { size: 13, color: '#e2e8f0' } },
          yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: { text: 'Fibrin (a.u.)' } },
        } as any}
        config={PLOTLY_CONFIG}
        style={{ width: '100%', height: 320 }}
      />
    );
  }, [curves, scenario, mode, time]);

  const tgfbChart = useMemo(() => {
    if (scenario !== 'fibrosis') return null;
    const traces: Plotly.Data[] = [];

    if (mode === 'deep' && curves.tgfb_p10 && curves.tgfb_p90) {
      traces.push(...makeBandTrace(time, curves.tgfb_p90, curves.tgfb_p10, 'rgb(59, 130, 246)', 'TGF-β'));
    }
    traces.push({
      x: time,
      y: curves.tgfb,
      type: 'scatter',
      mode: 'lines',
      name: 'TGF-β',
      line: { color: '#3b82f6', width: 2.5 },
    } as any);

    if (mode === 'deep' && curves.smad_p10 && curves.smad_p90) {
      traces.push(...makeBandTrace(time, curves.smad_p90, curves.smad_p10, 'rgb(168, 85, 247)', 'pSMAD'));
    }
    traces.push({
      x: time,
      y: curves.smad,
      type: 'scatter',
      mode: 'lines',
      name: 'pSMAD',
      line: { color: '#a855f7', width: 2, dash: 'dot' },
    } as any);

    return (
      <Plot
        data={traces}
        layout={{
          ...PLOTLY_LAYOUT_BASE,
          title: { text: 'TGF-β / SMAD Activation', font: { size: 13, color: '#e2e8f0' } },
          yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: { text: 'Concentration (a.u.)' } },
        } as any}
        config={PLOTLY_CONFIG}
        style={{ width: '100%', height: 320 }}
      />
    );
  }, [curves, scenario, mode, time]);

  const collagenChart = useMemo(() => {
    if (scenario !== 'fibrosis') return null;
    const traces: Plotly.Data[] = [];

    if (mode === 'deep' && curves.collagen_p10 && curves.collagen_p90) {
      traces.push(...makeBandTrace(time, curves.collagen_p90, curves.collagen_p10, 'rgb(245, 158, 11)', 'Collagen'));
    }
    traces.push({
      x: time,
      y: curves.collagen,
      type: 'scatter',
      mode: 'lines',
      name: 'Collagen/ECM',
      line: { color: '#f59e0b', width: 2.5 },
      fill: 'tozeroy',
      fillcolor: 'rgba(245, 158, 11, 0.08)',
    } as any);

    if (curves.fibroblasts) {
      traces.push({
        x: time,
        y: curves.fibroblasts,
        type: 'scatter',
        mode: 'lines',
        name: 'Fibroblasts',
        line: { color: '#f43f5e', width: 2, dash: 'dot' },
      } as any);
    }

    return (
      <Plot
        data={traces}
        layout={{
          ...PLOTLY_LAYOUT_BASE,
          title: { text: 'Collagen Deposition', font: { size: 13, color: '#e2e8f0' } },
          yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: { text: 'Deposition (a.u.)' } },
        } as any}
        config={PLOTLY_CONFIG}
        style={{ width: '100%', height: 320 }}
      />
    );
  }, [curves, scenario, mode, time]);

  return (
    <div className="space-y-4">
      {scenario === 'thrombosis' ? (
        <>
          <div className="gradient-border p-1">
            <div className="bg-[#0f1729] rounded-xl p-2">{thrombinChart}</div>
          </div>
          <div className="gradient-border p-1">
            <div className="bg-[#0f1729] rounded-xl p-2">{fibrinChart}</div>
          </div>
        </>
      ) : (
        <>
          <div className="gradient-border p-1">
            <div className="bg-[#0f1729] rounded-xl p-2">{tgfbChart}</div>
          </div>
          <div className="gradient-border p-1">
            <div className="bg-[#0f1729] rounded-xl p-2">{collagenChart}</div>
          </div>
        </>
      )}
    </div>
  );
}
