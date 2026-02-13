"use client";

import { LineChart, Line, ResponsiveContainer, XAxis, YAxis, Tooltip } from "recharts";

interface EngineLatencyChartProps {
  data: Array<{ time: string; durationMs: number }>; 
}

export default function EngineLatencyChart({ data }: EngineLatencyChartProps) {
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <XAxis dataKey="time" tick={{ fill: "#8792a2", fontSize: 10 }} />
          <YAxis tick={{ fill: "#8792a2" }} />
          <Tooltip
            contentStyle={{ background: "#151826", border: "1px solid rgba(255,255,255,0.08)" }}
            labelStyle={{ color: "#f4f1ea" }}
          />
          <Line type="monotone" dataKey="durationMs" stroke="#f97316" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
