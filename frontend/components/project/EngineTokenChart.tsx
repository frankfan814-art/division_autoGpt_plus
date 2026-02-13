"use client";

import { BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip } from "recharts";

interface EngineTokenChartProps {
  data: Array<{ engine: string; tokens: number }>; 
}

export default function EngineTokenChart({ data }: EngineTokenChartProps) {
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <XAxis dataKey="engine" tick={{ fill: "#8792a2", fontSize: 10 }} />
          <YAxis tick={{ fill: "#8792a2" }} />
          <Tooltip
            contentStyle={{ background: "#151826", border: "1px solid rgba(255,255,255,0.08)" }}
            labelStyle={{ color: "#f4f1ea" }}
          />
          <Bar dataKey="tokens" fill="#1f7a5c" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
