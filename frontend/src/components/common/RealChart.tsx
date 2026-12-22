import React, { useEffect, useRef } from 'react';
import { Chart as ChartJS, registerables, ChartOptions, ChartData } from 'chart.js';

ChartJS.register(...registerables);

interface RealChartProps { type: 'line' | 'bar' | 'doughnut' | 'radar'; data: ChartData<any>; options?: ChartOptions<any>; height?: number | string; canvasId?: string; title?: string; emptyLabel?: string; }

export const RealChart: React.FC<RealChartProps> = ({ type, data, options, height = '100%', canvasId, title, emptyLabel = 'No chart data available' }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const chartInstanceRef = useRef<ChartJS | null>(null);
  const hasData = Boolean(data?.datasets?.some((dataset: any) => Array.isArray(dataset.data) && dataset.data.length > 0));

  useEffect(() => {
    if (!canvasRef.current || !hasData) return;
    chartInstanceRef.current?.destroy();
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const defaultFont = { family: "'JetBrains Mono', 'Vazirmatn', 'Inter', sans-serif", size: 11, weight: 600 as const };
    const mergedOptions: ChartOptions<any> = {
      responsive: true,
      maintainAspectRatio: false,
      animation: reducedMotion ? false : { duration: 180 },
      plugins: {
        legend: { display: type === 'doughnut', position: 'bottom', labels: { boxWidth: 10, padding: 10, font: defaultFont, color: '#94A3B8' } },
        tooltip: { titleFont: defaultFont, bodyFont: defaultFont, padding: 8, cornerRadius: 8, displayColors: true },
      },
      scales: type === 'doughnut' ? undefined : { x: { grid: { color: '#1E2834' }, ticks: { color: '#94A3B8', font: defaultFont } }, y: { grid: { color: '#1E2834' }, ticks: { color: '#94A3B8', font: defaultFont } } },
      ...options,
    };
    try {
      chartInstanceRef.current = new ChartJS(canvasRef.current, { type, data, options: mergedOptions });
    } catch (error) {
      console.error('[RealChart] Error initializing chart:', error);
    }
    return () => { chartInstanceRef.current?.destroy(); chartInstanceRef.current = null; };
  }, [type, data, options, hasData]);

  return (
    <div className="relative w-full" style={{ height }}>
      {title && <h3 className="sr-only" id={`${canvasId || 'chart'}-title`}>{title}</h3>}
      {hasData ? <canvas id={canvasId} ref={canvasRef} role="img" aria-labelledby={title ? `${canvasId || 'chart'}-title` : undefined} /> : <div role="status" className="flex h-full min-h-24 items-center justify-center rounded-[10px] border border-dashed border-line bg-elevated/40 px-4 text-center text-xs text-secondary">{emptyLabel}</div>}
      {hasData && <p className="sr-only">{title || 'Chart'}: data visualization. Use the surrounding values for exact figures.</p>}
    </div>
  );
};
