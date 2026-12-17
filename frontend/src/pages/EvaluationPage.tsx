import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { fetchEvaluationResults } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';

export const EvaluationPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['evaluation-results'],
    queryFn: fetchEvaluationResults,
  });

  if (isLoading) {
    return <div className="pp-card p-10 text-center text-sm text-[#64748B]">Loading benchmark results...</div>;
  }

  if (!data?.evaluated || data.models.length === 0) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-[#111827]">Evaluation Benchmarks</h1>
        <div className="pp-card p-8 space-y-2">
          <div className="inline-block px-3 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-200 text-xs font-semibold">
            Not Evaluated
          </div>
          <p className="text-sm text-[#64748B]">
            {data?.message || 'Run scripts/evaluate.py to record real benchmark metrics.'}
          </p>
        </div>
      </div>
    );
  }

  const chartData = data.models
    .filter((m) => m.status === 'completed')
    .map((m) => ({
      name: m.model_name.split(':')[0],
      'Top-1': Number(((m.metrics.top1_accuracy || 0) * 100).toFixed(1)),
      'Recall@3': Number(((m.metrics.recall_at_3 || 0) * 100).toFixed(1)),
      'Cross-Lang': Number(((m.metrics.cross_language_top1_accuracy || 0) * 100).toFixed(1)),
    }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#111827]">Evaluation Benchmarks</h1>
        <p className="text-sm text-[#64748B]">
          Run ID: <code>{data.run_id}</code> — Actual measured performance across English, Telugu, Hindi, and code-mixed queries.
        </p>
      </div>

      {/* Metrics Table */}
      <div className="pp-card overflow-x-auto">
        <table className="w-full text-xs sm:text-sm text-left">
          <thead className="bg-slate-50 border-b border-[#E2E8F0] text-xs text-[#64748B] uppercase">
            <tr>
              <th className="p-3.5">Model</th>
              <th className="p-3.5">Status</th>
              <th className="p-3.5">Top-1</th>
              <th className="p-3.5">Recall@3</th>
              <th className="p-3.5">MRR</th>
              <th className="p-3.5">Cross-Lang</th>
              <th className="p-3.5">No-Match</th>
              <th className="p-3.5">Avg Latency</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E8F0]">
            {data.models.map((m, idx) => (
              <tr key={idx}>
                <td className="p-3.5 font-semibold text-[#111827]">{m.model_name}</td>
                <td className="p-3.5">
                  <StatusBadge status={m.status} />
                </td>
                <td className="p-3.5">
                  {m.status === 'completed' ? `${(m.metrics.top1_accuracy * 100).toFixed(1)}%` : '—'}
                </td>
                <td className="p-3.5">
                  {m.status === 'completed' ? `${(m.metrics.recall_at_3 * 100).toFixed(1)}%` : '—'}
                </td>
                <td className="p-3.5">{m.status === 'completed' ? m.metrics.mrr.toFixed(3) : '—'}</td>
                <td className="p-3.5">
                  {m.status === 'completed' ? `${(m.metrics.cross_language_top1_accuracy * 100).toFixed(1)}%` : '—'}
                </td>
                <td className="p-3.5">
                  {m.status === 'completed' ? `${(m.metrics.no_match_accuracy * 100).toFixed(1)}%` : '—'}
                </td>
                <td className="p-3.5">
                  {m.status === 'completed' ? `${m.metrics.avg_latency_ms} ms` : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Comparison Chart */}
      {chartData.length > 0 && (
        <div className="pp-card p-5 space-y-3">
          <h2 className="font-bold text-sm text-[#111827]">Measured Retrieval Accuracy (%)</h2>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Top-1" fill="#4F46E5" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Recall@3" fill="#059669" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Cross-Lang" fill="#D97706" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};
