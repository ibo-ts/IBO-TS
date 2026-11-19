import React, { useEffect, useRef } from 'react';
import {
  Chart as ChartJS,
  registerables,
  ChartOptions,
  ChartData,
} from 'chart.js';

// Register all Chart.js controllers, scales, elements, and plugins
ChartJS.register(...registerables);

interface RealChartProps {
  type: 'line' | 'bar' | 'doughnut' | 'radar';
  data: ChartData<any>;
  options?: ChartOptions<any>;
  height?: number | string;
  canvasId?: string;
}

export const RealChart: React.FC<RealChartProps> = ({
  type,
  data,
  options,
  height = '100%',
  canvasId,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const chartInstanceRef = useRef<ChartJS | null>(null);

  useEffect(() => {
    if (!canvasRef.current) return;

    if (chartInstanceRef.current) {
      chartInstanceRef.current.destroy();
      chartInstanceRef.current = null;
    }

    const defaultFont = {
      family: "'JetBrains Mono', 'Amiri', 'Amiri2', 'Vazir', 'Vazirmatn', 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif",
      size: 11,
      weight: 600 as const,
    };

    const mergedOptions: ChartOptions<any> = {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 600 },
      plugins: {
        legend: {
          display: type === 'doughnut',
          position: 'bottom',
          labels: {
            boxWidth: 12,
            padding: 10,
            font: defaultFont,
            color: '#475569',
          },
        },
        tooltip: {
          titleFont: defaultFont,
          bodyFont: defaultFont,
          padding: 8,
          cornerRadius: 8,
        },
      },
      ...options,
    };

    try {
      chartInstanceRef.current = new ChartJS(canvasRef.current, {
        type,
        data,
        options: mergedOptions,
      });
    } catch (err) {
      console.error('[RealChart] Error initializing chart:', err);
    }

    return () => {
      if (chartInstanceRef.current) {
        chartInstanceRef.current.destroy();
        chartInstanceRef.current = null;
      }
    };
  }, [type, data, options]);

  return (
    <div style={{ position: 'relative', width: '100%', height }}>
      <canvas id={canvasId} ref={canvasRef} />
    </div>
  );
};
