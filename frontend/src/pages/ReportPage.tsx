import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Download, ArrowLeft, Award, BookOpen, AlertCircle } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { apiDownloadBlob, apiRequest, ApiError } from '../services/api';
import type { Report } from '../types';

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let active = true;
    const load = async () => {
      try {
        const data = await apiRequest<Report>(`/api/interviews/${id}/report`);
        if (active) setReport(data);
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.message : 'Unable to load report.');
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!report) return;
    setDownloading(true);
    try {
      const blob = await apiDownloadBlob(`/api/reports/${report.report_id}/pdf`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `InterviewPro_Report_${report.interview_id}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to download PDF report.');
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
        Generating report view...
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="p-6 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
        <AlertCircle className="w-4 h-4 shrink-0" />
        <span>{error || 'Report not found.'}</span>
      </div>
    );
  }

  const categoryData = Object.entries(report.category_scores).map(([k, v]) => ({
    name: k.replace(/_/g, ' '),
    score: v,
  }));
  const topicData = Object.entries(report.topic_scores).map(([k, v]) => ({
    topic: k,
    score: v,
  }));

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-500 mb-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to History
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">
            Performance Report — {report.interview?.role}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {report.interview?.interview_type} • {report.interview?.difficulty} •{' '}
            {report.interview?.experience_level}
          </p>
        </div>

        <button
          type="button"
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-slate-900 hover:bg-slate-800 disabled:opacity-60 text-white text-sm font-semibold cursor-pointer"
        >
          <Download className="w-4 h-4" />
          {downloading ? 'Preparing PDF...' : 'Download PDF Report'}
        </button>
      </div>

      {/* Overall Score & Summary */}
      <div className="bg-slate-950 text-white rounded-xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-6">
        <div className="space-y-2 max-w-2xl">
          <span className="text-xs uppercase tracking-wider text-indigo-300 font-semibold">
            Practice Estimate Summary
          </span>
          <p className="text-sm text-slate-200 leading-relaxed">{report.summary}</p>
        </div>
        <div className="shrink-0 bg-slate-900 border border-slate-800 rounded-xl px-6 py-4 text-center">
          <Award className="w-6 h-6 text-indigo-400 mx-auto mb-1" />
          <p className="text-3xl font-bold">{report.overall_score.toFixed(1)}</p>
          <p className="text-xs text-slate-400">out of 100</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Rubric Category Scores</h2>
          {categoryData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#475569' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
                  <Tooltip />
                  <Bar dataKey="score" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-400">No evaluated category data.</p>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Topic Performance</h2>
          {topicData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topicData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="topic" tick={{ fontSize: 11, fill: '#475569' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
                  <Tooltip />
                  <Bar dataKey="score" fill="#0f172a" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-400">No evaluated topic data.</p>
          )}
        </div>
      </div>

      {/* Improvement Plan */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900 mb-3 flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-indigo-600" />
          Personalized Improvement Plan
        </h2>
        <ul className="space-y-2 text-sm text-slate-700 list-disc list-inside">
          {report.recommendations.map((rec, i) => (
            <li key={i}>{rec}</li>
          ))}
        </ul>
      </div>

      {/* Question-by-Question Breakdown */}
      <div className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Question-by-Question Feedback</h2>
        {(report.interview?.questions || []).map((q) => (
          <div
            key={q.question_id}
            className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-indigo-600">
                Q{q.sequence_no} • {q.topic} ({q.difficulty})
              </span>
              {q.answer?.evaluation && (
                <span className="px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 text-xs font-semibold">
                  {q.answer.evaluation.score.toFixed(1)} / 10
                </span>
              )}
            </div>

            <p className="text-sm font-semibold text-slate-900">{q.question_text}</p>

            {q.answer ? (
              <div className="space-y-2 text-xs">
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <span className="font-semibold text-slate-700 block mb-1">Your Answer:</span>
                  <p className="text-slate-700 whitespace-pre-wrap">{q.answer.answer_text}</p>
                </div>
                {q.answer.evaluation && (
                  <div className="p-3 rounded-lg bg-indigo-50/50 border border-indigo-100 space-y-1.5">
                    <p className="text-slate-800">
                      <span className="font-semibold">Feedback:</span>{' '}
                      {q.answer.evaluation.feedback}
                    </p>
                    <p className="text-slate-800">
                      <span className="font-semibold">Suggested Answer:</span>{' '}
                      {q.answer.evaluation.ideal_answer}
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-400 italic">Not answered.</p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
