"use client";
import { BarElement, CategoryScale, Chart as ChartJS, Legend, LinearScale, Tooltip } from "chart.js";
import { Bar } from "react-chartjs-2";
import { TimeseriesPoint } from "@/lib/types";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

export default function RequestTimeseries({ points }: { points: TimeseriesPoint[] }) {
  const series = [
    { label: "Exact hits", key: "exact_hits", color: "#6741e8" },
    { label: "Semantic hits", key: "semantic_hits", color: "#36a482" },
    { label: "Misses", key: "misses", color: "#ffc364" },
  ] as const;
  const datasets = series.map(({ label, key, color }) => ({
    label, data: points.map(point => point[key]), backgroundColor: color, borderRadius: 4,
  }));
  return (
    <div className="h-64 p-4">
      <Bar
        role="img"
        aria-label="Requests over time, grouped by cache outcome"
        data={{ labels: points.map(point => point.timestamp), datasets }}
        options={{
          responsive: true, maintainAspectRatio: false, animation: false,
          plugins: { legend: { position: "bottom", labels: { color: "#514c5c", boxWidth: 10 } } },
          scales: {
            x: { stacked: true, grid: { display: false }, ticks: { color: "#625e6d", maxTicksLimit: 8 } },
            y: { stacked: true, beginAtZero: true, grid: { color: "#eceaf0" }, ticks: { color: "#625e6d", precision: 0 } },
          },
        }}
      />
    </div>
  );
}
