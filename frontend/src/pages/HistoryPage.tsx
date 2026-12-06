import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { GitCompare, History as HistoryIcon, AlertCircle } from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { apiRequest, ApiError } from '../services/api';
import type { Interview } from '../types';

export default function HistoryPage() {
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await apiRequest<Interview[]>('/api/interviews');
        if (active) setInterviews(data);
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.message : 'Unable to load history.');
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, []);

  const toggleCompare = (interviewId: number) => {
    setSelectedIds((prev) => {
      if (prev.includes(interviewId)) return prev.filter((id) => id !== interviewId);
      if (prev.length >= 2) return [prev[1], interviewId];
      return [...prev, interviewId];
    });
  };

  const trendData = useMemo(
    () =>
      interviews
        .filter((i) => i.status === 'completed' && i.overall_score != null)
        .slice()
        .reverse()
        .map((i, idx) => ({
          attempt: `#${idx + 1} (${i.role.split(' ')[0]})`,
          score: i.overall_score,
        })),
    [interviews]
  );

  const compared = interviews.filter((i) => selectedIds.includes(i.interview_id));

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
        Loading interview history...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <HistoryIcon className="w-6 h-6 text-indigo-600" />
            Interview History & Progress
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Review past attempts, track score trends, and select up to two completed sessions to compare.
          </p>
        </div>

        <Link
          to="/interview/setup"
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold"
        >
          New Interview
        </Link>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {trendData.length > 1 && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Score Progression</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="attempt" tick={{ fontSize: 11, fill: '#475569' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="score"
                  stroke="#4f46e5"
                  strokeWidth={2.5}
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {compared.length === 2 && (
        <div className="bg-indigo-50/70 border border-indigo-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-indigo-950 mb-3 flex items-center gap-2">
            <GitCompare className="w-4 h-4 text-indigo-600" />
            Attempt Comparison
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {compared.map((c) => (
              <div key={c.interview_id} className="bg-white rounded-lg border border-indigo-100 p-4 text-sm">
                <p className="font-semibold text-slate-900">
                  {c.role} ({c.difficulty} • {c.interview_type})
                </p>
                <p className="text-xs text-slate-500 mt-0.5">
                  {new Date(c.created_at).toLocaleDateString()}
                </p>
                <p className="text-xl font-bold text-indigo-600 mt-2">
                  {c.overall_score != null ? `${c.overall_score.toFixed(1)} / 100` : '—'}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        {interviews.length === 0 ? (
          <p className="text-sm text-slate-500">No mock interviews yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2.5 pr-3">Compare</th>
                  <th className="py-2.5 pr-4">Role</th>
                  <th className="py-2.5 pr-4">Type</th>
                  <th className="py-2.5 pr-4">Difficulty</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Score</th>
                  <th className="py-2.5 pr-4">Date</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {interviews.map((iv) => (
                  <tr key={iv.interview_id}>
                    <td className="py-3 pr-3">
                      <input
                        type="checkbox"
                        disabled={iv.status !== 'completed'}
                        checked={selectedIds.includes(iv.interview_id)}
                        onChange={() => toggleCompare(iv.interview_id)}
                        className="accent-indigo-600 cursor-pointer"
                      />
                    </td>
                    <td className="py-3 pr-4 font-medium text-slate-900">{iv.role}</td>
                    <td className="py-3 pr-4 text-slate-600">{iv.interview_type}</td>
                    <td className="py-3 pr-4 text-slate-600">{iv.difficulty}</td>
                    <td className="py-3 pr-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                          iv.status === 'completed'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-indigo-50 text-indigo-700'
                        }`}
                      >
                        {iv.status}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-medium text-slate-900">
                      {iv.overall_score != null ? `${iv.overall_score.toFixed(1)}%` : '—'}
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-500">
                      {new Date(iv.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 text-right">
                      {iv.status === 'completed' ? (
                        <Link
                          to={`/interview/${iv.interview_id}/report`}
                          className="text-indigo-600 hover:text-indigo-500 font-semibold text-xs"
                        >
                          View Report
                        </Link>
                      ) : (
                        <Link
                          to={`/interview/${iv.interview_id}/room`}
                          className="text-indigo-600 hover:text-indigo-500 font-semibold text-xs"
                        >
                          Resume Room
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
