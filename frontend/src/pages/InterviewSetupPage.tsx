import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  PlayCircle,
  Upload,
  FileText,
  Mic,
  AlertCircle,
  CheckCircle2,
  Plus,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiRequest, ApiError } from '../services/api';
import type { Interview } from '../types';

const ROLES = [
  'Java Developer',
  'Python Developer',
  'Data Analyst',
  'Full Stack Developer',
  'SQL Developer',
  'Software Engineer',
];

const EXPERIENCE_LEVELS = ['Fresher', '1-3 years', '3-5 years'] as const;
const DIFFICULTIES = ['Easy', 'Medium', 'Hard'] as const;
const INTERVIEW_TYPES = [
  'Technical',
  'HR',
  'Communication',
  'Fresher Campus',
  'Coding',
  'SQL',
  'Mixed',
] as const;
const DURATIONS = [15, 30, 45] as const;

const FRESHER_SUGGESTED_TOPICS = [
  'Self-Introduction',
  'STAR Storytelling',
  'Simplifying Technical Concepts',
  'Project Ownership',
  'Handling Feedback',
  'Workplace Communication',
];

interface ParsedResumeResponse {
  filename: string;
  detected_skills: string[];
  education_highlights: string[];
  project_highlights: string[];
  resume_summary: string;
  jd_requirements: string[];
  skill_gaps: string[];
}

export default function InterviewSetupPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [role, setRole] = useState(user?.profile?.target_role || 'Java Developer');
  const [experienceLevel, setExperienceLevel] = useState<(typeof EXPERIENCE_LEVELS)[number]>(
    (user?.profile?.experience_level as (typeof EXPERIENCE_LEVELS)[number]) || 'Fresher'
  );
  const [difficulty, setDifficulty] = useState<(typeof DIFFICULTIES)[number]>('Medium');
  const [interviewType, setInterviewType] = useState<(typeof INTERVIEW_TYPES)[number]>('Technical');
  const [duration, setDuration] = useState<(typeof DURATIONS)[number]>(30);
  const [topics, setTopics] = useState<string[]>(user?.profile?.skills?.slice(0, 4) || []);
  const [topicInput, setTopicInput] = useState('');

  const applyPreset = (preset: string) => {
    if (preset === 'communication') {
      setExperienceLevel('Fresher');
      setInterviewType('Communication');
      setDifficulty('Easy');
      setDuration(15);
      setTopics(['Self-Introduction', 'Simplifying Technical Concepts', 'Workplace Communication']);
    } else if (preset === 'hr') {
      setExperienceLevel('Fresher');
      setInterviewType('HR');
      setDifficulty('Medium');
      setDuration(15);
      setTopics(['STAR Storytelling', 'Handling Feedback', 'Strengths & Growth']);
    } else if (preset === 'fresher') {
      setExperienceLevel('Fresher');
      setInterviewType('Fresher Campus');
      setDifficulty('Easy');
      setDuration(30);
      setTopics(['Self-Introduction', 'Project Ownership', 'Fresher CS Fundamentals']);
    } else if (preset === 'technical') {
      setInterviewType('Mixed');
      setDifficulty('Medium');
      setDuration(30);
    }
  };

  useEffect(() => {
    const preset = searchParams.get('preset');
    if (preset) {
      applyPreset(preset);
    }
  }, [searchParams]);

  const [jobDescription, setJobDescription] = useState('');
  const [resumeData, setResumeData] = useState<ParsedResumeResponse | null>(null);
  const [uploadingResume, setUploadingResume] = useState(false);

  const [voiceMode, setVoiceMode] = useState(false);
  const [voiceConsent, setVoiceConsent] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const addTopic = () => {
    const cleaned = topicInput.trim();
    if (!cleaned) return;
    if (!topics.some((t) => t.toLowerCase() === cleaned.toLowerCase())) {
      setTopics((prev) => [...prev, cleaned]);
    }
    setTopicInput('');
  };

  const handleResumeUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploadingResume(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (jobDescription.trim()) {
        formData.append('job_description', jobDescription.trim());
      }
      const parsed = await apiRequest<ParsedResumeResponse>('/api/resumes', {
        method: 'POST',
        body: formData,
      });
      setResumeData(parsed);
      if (parsed.detected_skills.length > 0 && topics.length === 0) {
        setTopics(parsed.detected_skills.slice(0, 5));
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not parse resume PDF.');
    } finally {
      setUploadingResume(false);
    }
  };

  const handleStartInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (voiceMode && !voiceConsent) {
      setError(
        'Please review and confirm the voice interaction consent checkbox (or disable voice mode).'
      );
      return;
    }

    setSubmitting(true);
    try {
      const created = await apiRequest<Interview>('/api/interviews', {
        method: 'POST',
        body: JSON.stringify({
          role,
          experience_level: experienceLevel,
          difficulty,
          interview_type: interviewType,
          duration,
          topics,
          resume_summary: resumeData?.resume_summary || null,
          job_description: jobDescription.trim() || null,
          voice_consent: voiceMode && voiceConsent,
        }),
      });
      await apiRequest<Interview>(`/api/interviews/${created.interview_id}/start`, {
        method: 'POST',
      });
      navigate(`/interview/${created.interview_id}/room`, {
        state: { enableVoice: voiceMode },
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to start interview session.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Configure Mock Interview</h1>
        <p className="text-sm text-slate-500 mt-1">
          Select your target role, interview format, optional resume/JD context, and input mode.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-start gap-2.5">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleStartInterview} className="space-y-6">
        {/* Quick-Start Presets */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Quick-Start Presets (Fresher & Communication Friendly)
          </p>
          <div className="flex flex-wrap gap-2">
            {[
              { id: 'communication', label: 'Communication & Fluency' },
              { id: 'hr', label: 'Fresher HR & STAR' },
              { id: 'fresher', label: 'Campus Placement Mock' },
              { id: 'technical', label: 'Technical + Coding' },
            ].map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => applyPreset(p.id)}
                className="px-3.5 py-1.5 rounded-lg border border-indigo-200 bg-indigo-50/70 hover:bg-indigo-100 text-indigo-800 text-xs font-semibold cursor-pointer"
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="role" className="block text-sm font-medium text-slate-700 mb-1.5">
                Target Role
              </label>
              <select
                id="role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500"
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="exp" className="block text-sm font-medium text-slate-700 mb-1.5">
                Experience Level
              </label>
              <select
                id="exp"
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value as (typeof EXPERIENCE_LEVELS)[number])}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500"
              >
                {EXPERIENCE_LEVELS.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    {lvl}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label htmlFor="type" className="block text-sm font-medium text-slate-700 mb-1.5">
                Interview Type
              </label>
              <select
                id="type"
                value={interviewType}
                onChange={(e) => setInterviewType(e.target.value as (typeof INTERVIEW_TYPES)[number])}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500"
              >
                {INTERVIEW_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="diff" className="block text-sm font-medium text-slate-700 mb-1.5">
                Difficulty
              </label>
              <select
                id="diff"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value as (typeof DIFFICULTIES)[number])}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500"
              >
                {DIFFICULTIES.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="dur" className="block text-sm font-medium text-slate-700 mb-1.5">
                Duration
              </label>
              <select
                id="dur"
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value) as (typeof DURATIONS)[number])}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 bg-white text-sm focus:ring-2 focus:ring-indigo-500"
              >
                {DURATIONS.map((mins) => (
                  <option key={mins} value={mins}>
                    {mins} minutes
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Topics */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Focus Topics (optional)
            </label>
            <div className="flex gap-2 mb-2.5">
              <input
                type="text"
                value={topicInput}
                onChange={(e) => setTopicInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addTopic();
                  }
                }}
                placeholder="e.g., OOP, Collections, SQL Joins, REST APIs"
                className="flex-1 px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <button
                type="button"
                onClick={addTopic}
                className="px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium flex items-center gap-1 cursor-pointer"
              >
                <Plus className="w-4 h-4" />
                Add
              </button>
            </div>
            {topics.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {topics.map((t) => (
                  <span
                    key={t}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 text-xs font-medium"
                  >
                    {t}
                    <button
                      type="button"
                      onClick={() => setTopics((prev) => prev.filter((item) => item !== t))}
                      className="hover:text-indigo-900 cursor-pointer"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))}
              </div>
            )}

            {(interviewType === 'Communication' ||
              interviewType === 'HR' ||
              interviewType === 'Fresher Campus') && (
              <div className="mt-3 pt-3 border-t border-slate-100">
                <p className="text-xs text-slate-500 mb-2">
                  Suggested Communication & Fresher Topics (click to add):
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {FRESHER_SUGGESTED_TOPICS.map((ft) => (
                    <button
                      key={ft}
                      type="button"
                      onClick={() => {
                        if (!topics.some((t) => t.toLowerCase() === ft.toLowerCase())) {
                          setTopics((prev) => [...prev, ft]);
                        }
                      }}
                      className="px-2.5 py-1 rounded-md border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50 text-slate-700 text-xs cursor-pointer"
                    >
                      + {ft}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Resume & Job Description */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
            <FileText className="w-4 h-4 text-indigo-600" />
            Optional Resume & Job Description Tailoring
          </h2>

          <div>
            <label htmlFor="jd" className="block text-sm font-medium text-slate-700 mb-1.5">
              Job Description (paste role requirements)
            </label>
            <textarea
              id="jd"
              rows={3}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste target job responsibilities or required skills..."
              className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Upload Resume (PDF only, max 5 MB)
            </label>
            <label className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg border border-dashed border-slate-300 hover:border-indigo-400 bg-slate-50 cursor-pointer text-sm text-slate-700">
              <Upload className="w-4 h-4 text-indigo-600" />
              <span>{uploadingResume ? 'Parsing resume PDF...' : 'Choose PDF resume'}</span>
              <input
                type="file"
                accept=".pdf,application/pdf"
                onChange={handleResumeUpload}
                className="hidden"
              />
            </label>

            {resumeData && (
              <div className="mt-3 p-3.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs space-y-1.5">
                <p className="font-semibold text-emerald-800 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" />
                  Parsed {resumeData.filename}
                </p>
                {resumeData.detected_skills.length > 0 && (
                  <p className="text-emerald-900">
                    <span className="font-medium">Detected skills:</span>{' '}
                    {resumeData.detected_skills.join(', ')}
                  </p>
                )}
                {resumeData.skill_gaps.length > 0 && (
                  <p className="text-amber-800">
                    <span className="font-medium">JD Skill Gaps to practice:</span>{' '}
                    {resumeData.skill_gaps.join(', ')}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Voice Mode */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Mic className="w-4 h-4 text-indigo-600" />
                Voice Interview Mode (Optional)
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Uses browser speech recognition & text-to-speech. Typed answers always remain available.
              </p>
            </div>
            <input
              type="checkbox"
              checked={voiceMode}
              onChange={(e) => {
                setVoiceMode(e.target.checked);
                if (!e.target.checked) setVoiceConsent(false);
              }}
              className="w-5 h-5 accent-indigo-600 cursor-pointer"
            />
          </div>

          {voiceMode && (
            <label className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={voiceConsent}
                onChange={(e) => setVoiceConsent(e.target.checked)}
                className="mt-0.5 accent-indigo-600"
              />
              <span>
                I consent to microphone access for live speech-to-text transcription in my browser. No raw audio recordings are stored on the server; only the reviewed text transcript is submitted.
              </span>
            </label>
          )}
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white font-semibold text-sm shadow-sm cursor-pointer"
        >
          <PlayCircle className="w-4 h-4" />
          {submitting ? 'Preparing Interview Room...' : 'Start Interview Session'}
        </button>
      </form>
    </div>
  );
}
