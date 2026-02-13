"use client";

import { LineChart, Line, ResponsiveContainer, XAxis, YAxis, Tooltip } from "recharts";

interface QualityTrendChartProps {
  data: Array<{ chapter: number; score: number }>;
}

export default function QualityTrendChart({ data }: QualityTrendChartProps) {
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <XAxis dataKey="chapter" tick={{ fill: "#8792a2" }} />
          <YAxis domain={[0, 100]} tick={{ fill: "#8792a2" }} />
          <Tooltip
            contentStyle={{ background: "#151826", border: "1px solid rgba(255,255,255,0.08)" }}
            labelStyle={{ color: "#f4f1ea" }}
          />
          <Line type="monotone" dataKey="score" stroke="#f97316" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
