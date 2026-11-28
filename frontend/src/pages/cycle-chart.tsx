import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function CycleChart({ rows }: {
  rows: { label: string; knownLength: number | null }[];
}) {
  return <div className="chart"><ResponsiveContainer width="100%" height={250}>
    <LineChart data={rows}>
      <CartesianGrid strokeDasharray="4 4" stroke="#eadfe9" />
      <XAxis dataKey="label" minTickGap={12} />
      <YAxis allowDecimals={false} width={38} unit="d" />
      <Tooltip />
      <Line name="Interval (days)" dataKey="knownLength" stroke="#a13d64" strokeWidth={2}
        isAnimationActive={false} dot={{ r: 3 }} />
    </LineChart>
  </ResponsiveContainer></div>;
}
