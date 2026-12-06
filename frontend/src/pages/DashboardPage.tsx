import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  PlayCircle,
  Trophy,
  BarChart3,
  Clock,
  TrendingUp,
  AlertCircle,
  BookOpen,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../services/api';
import type { DashboardSummary } from '../types';

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const loadDashboard = async () => {
      try {
        const data = await apiRequest<DashboardSummary>('/api/interviews/dashboard');
        if (active) setSummary(data);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : 'Could not load dashboard metrics.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void loadDashboard();
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-64 bg-slate-200 rounded" />
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-28 bg-white rounded-xl border border-slate-200" />
          ))}
        </div>
        <div className="h-64 bg-white rounded-xl border border-slate-200" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome back, {user?.name?.split(' ')[0] || 'Candidate'}
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Target Role:{' '}
            <span className="font-medium text-slate-700">
              {user?.profile?.target_role || 'Software Engineer'}
            </span>{' '}
            • Experience:{' '}
            <span className="font-medium text-slate-700">
              {user?.profile?.experience_level || 'Fresher'}
            </span>
          </p>
        </div>

        <Link
          to="/interview/setup"
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm shadow-sm transition-colors"
        >
          <PlayCircle className="w-4 h-4" />
          Start New Interview
        </Link>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm flex items-center gap-2.5">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Summary Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-sm font-medium">
            <span>Total Interviews</span>
            <Clock className="w-4 h-4 text-indigo-600" />
          </div>
          <p className="text-3xl font-bold text-slate-900 mt-2">
            {summary?.total_interviews ?? 0}
          </p>
          <p className="text-xs text-slate-400 mt-1">
            {summary?.completed_interviews ?? 0} completed reports
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-sm font-medium">
            <span>Average Score</span>
            <BarChart3 className="w-4 h-4 text-indigo-600" />
          </div>
          <p className="text-3xl font-bold text-slate-900 mt-2">
            {summary ? `${summary.average_score.toFixed(1)} / 100` : '—'}
          </p>
          <p className="text-xs text-slate-400 mt-1">Weighted rubric estimate</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-sm font-medium">
            <span>Best Score</span>
            <Trophy className="w-4 h-4 text-indigo-600" />
          </div>
          <p className="text-3xl font-bold text-slate-900 mt-2">
            {summary ? `${summary.best_score.toFixed(1)} / 100` : '—'}
          </p>
          <p className="text-xs text-slate-400 mt-1">Personal practice peak</p>
        </div>
      </div>

      {/* Topic Chart & Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-indigo-600" />
              Topic-wise Performance
            </h2>
          </div>

          {summary && summary.topic_performance.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.topic_performance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="topic" tick={{ fontSize: 12, fill: '#475569' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#475569' }} />
                  <Tooltip />
                  <Bar dataKey="average_score" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-56 flex flex-col items-center justify-center text-center border border-dashed border-slate-200 rounded-lg p-6">
              <p className="text-sm font-medium text-slate-700">No topic data yet</p>
              <p className="text-xs text-slate-500 mt-1 max-w-sm">
                Complete your first mock interview to see topic-wise strengths and areas for improvement.
              </p>
              <Link
                to="/interview/setup"
                className="mt-4 text-xs font-semibold text-indigo-600 hover:text-indigo-500"
              >
                Configure your first interview →
              </Link>
            </div>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
          <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-indigo-600" />
            Recommended Practice
          </h2>

          <div className="space-y-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-700 mb-1.5">
                Strengths
              </p>
              {summary && summary.strengths.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {summary.strengths.map((s) => (
                    <span
                      key={s}
                      className="px-2.5 py-1 rounded-md bg-emerald-50 text-emerald-700 text-xs font-medium"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-400">Appears after your first evaluated session.</p>
              )}
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-amber-700 mb-1.5">
                Focus Topics
              </p>
              {summary && summary.recommended_topics.length > 0 ? (
                <ul className="space-y-1.5">
                  {summary.recommended_topics.map((topic) => (
                    <li
                      key={topic}
                      className="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-md px-3 py-2"
                    >
                      {topic}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-slate-400">
                  Start with Core Concepts, Problem Solving, and Role Fundamentals.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Recent Attempts */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-slate-900">Recent Interview Attempts</h2>
          <Link to="/history" className="text-xs font-semibold text-indigo-600 hover:text-indigo-500">
            View all →
          </Link>
        </div>

        {summary && summary.recent_interviews.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2.5 pr-4">Role</th>
                  <th className="py-2.5 pr-4">Type</th>
                  <th className="py-2.5 pr-4">Difficulty</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Score</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {summary.recent_interviews.map((item) => (
                  <tr key={item.interview_id}>
                    <td className="py-3 pr-4 font-medium text-slate-900">{item.role}</td>
                    <td className="py-3 pr-4 text-slate-600">{item.interview_type}</td>
                    <td className="py-3 pr-4 text-slate-600">{item.difficulty}</td>
                    <td className="py-3 pr-4">
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${
                          item.status === 'completed'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-indigo-50 text-indigo-700'
                        }`}
                      >
                        {item.status}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-medium text-slate-900">
                      {item.overall_score != null ? `${item.overall_score.toFixed(1)}%` : '—'}
                    </td>
                    <td className="py-3 text-right">
                      {item.status === 'completed' ? (
                        <Link
                          to={`/interview/${item.interview_id}/report`}
                          className="text-indigo-600 hover:text-indigo-500 font-medium text-xs"
                        >
                          View Report
                        </Link>
                      ) : (
                        <Link
                          to={`/interview/${item.interview_id}/room`}
                          className="text-indigo-600 hover:text-indigo-500 font-medium text-xs"
                        >
                          Resume
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-slate-500">
            No interview attempts recorded yet. Click <span className="font-medium">Start New Interview</span> to begin.
          </p>
        )}
      </div>
    </div>
  );
}
