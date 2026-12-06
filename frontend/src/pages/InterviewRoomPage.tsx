import { useCallback, useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import {
  Clock,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Send,
  ArrowRight,
  Flag,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  MessageSquarePlus,
  Lightbulb,
  MessageSquare,
} from 'lucide-react';
import CodingWorkspace from '../components/CodingWorkspace';
import { useSpeechInterview } from '../hooks/useSpeechInterview';
import { apiRequest, ApiError } from '../services/api';
import type {
  Answer,
  CodeExecutionResult,
  EvaluateAnswerResponse,
  Interview,
  NextQuestionResponse,
} from '../types';

export default function InterviewRoomPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const initialVoice = Boolean((location.state as { enableVoice?: boolean } | null)?.enableVoice);

  const [interview, setInterview] = useState<Interview | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [answerText, setAnswerText] = useState('');
  const [voiceTranscriptUsed, setVoiceTranscriptUsed] = useState(false);

  const [codeLanguage, setCodeLanguage] = useState<'python' | 'java'>('python');
  const [codeValue, setCodeValue] = useState('');
  const [executionResult, setExecutionResult] = useState<CodeExecutionResult | null>(null);

  const [latestEvalMeta, setLatestEvalMeta] = useState<{
    suggestedFollowUp: string | null;
    recommendedDifficulty: string;
    usedFallback: boolean;
  } | null>(null);

  const [secondsLeft, setSecondsLeft] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [submittingAnswer, setSubmittingAnswer] = useState(false);
  const [loadingNext, setLoadingNext] = useState(false);
  const [ending, setEnding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleTranscriptUpdate = useCallback((text: string) => {
    setAnswerText(text);
    setVoiceTranscriptUsed(true);
  }, []);

  const {
    sttSupported,
    ttsSupported,
    listening,
    speaking,
    speechError,
    startListening,
    stopListening,
    speakText,
    stopSpeaking,
  } = useSpeechInterview(handleTranscriptUpdate);

  const loadInterview = useCallback(async () => {
    if (!id) return;
    try {
      const data = await apiRequest<Interview>(`/api/interviews/${id}`);
      setInterview(data);
      const qs = data.questions || [];
      if (qs.length > 0) {
        setActiveIndex(qs.length - 1);
      }
      if (data.started_at) {
        const startedMs = new Date(data.started_at).getTime();
        const endMs = startedMs + data.duration * 60 * 1000;
        setSecondsLeft(Math.max(0, Math.floor((endMs - Date.now()) / 1000)));
      } else {
        setSecondsLeft(data.duration * 60);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load interview session.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void loadInterview();
  }, [loadInterview]);

  useEffect(() => {
    if (!interview || interview.status === 'completed') return;
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [interview]);

  const currentQuestion = useMemo(() => {
    const qs = interview?.questions || [];
    return qs[activeIndex] || null;
  }, [interview, activeIndex]);

  useEffect(() => {
    if (!currentQuestion) return;
    setLatestEvalMeta(null);
    if (currentQuestion.answer) {
      setAnswerText(currentQuestion.answer.answer_text);
      setExecutionResult(currentQuestion.answer.execution_result || null);
      if (currentQuestion.answer.submitted_code) {
        setCodeValue(currentQuestion.answer.submitted_code);
      }
    } else {
      setAnswerText('');
      setVoiceTranscriptUsed(false);
      setExecutionResult(null);
      if (currentQuestion.coding_metadata?.starter_code) {
        setCodeValue(currentQuestion.coding_metadata.starter_code[codeLanguage] || '');
      } else {
        setCodeValue('');
      }
    }
    if ((initialVoice || interview?.voice_consent) && ttsSupported && !currentQuestion.answer) {
      speakText(currentQuestion.question_text);
    }
  }, [currentQuestion?.question_id]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleLanguageSwitch = (lang: 'python' | 'java') => {
    setCodeLanguage(lang);
    if (currentQuestion?.coding_metadata?.starter_code?.[lang]) {
      setCodeValue(currentQuestion.coding_metadata.starter_code[lang]);
    }
    setExecutionResult(null);
  };

  const formattedTime = useMemo(() => {
    const mins = Math.floor(secondsLeft / 60);
    const secs = secondsLeft % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  }, [secondsLeft]);

  const handleSubmitAndEvaluate = async () => {
    if (!currentQuestion || !interview) return;
    stopListening();
    setError(null);

    const trimmed = answerText.trim();
    if (!trimmed && !codeValue.trim()) {
      setError('Please enter your answer (or code explanation) before submitting.');
      return;
    }

    const finalText =
      trimmed || `Submitted ${codeLanguage} solution:\n\n${codeValue.trim()}`;

    setSubmittingAnswer(true);
    try {
      const savedAnswer = await apiRequest<Answer>(
        `/api/questions/${currentQuestion.question_id}/answers`,
        {
          method: 'POST',
          body: JSON.stringify({
            answer_text: finalText,
            transcript: voiceTranscriptUsed ? finalText : null,
            submitted_code: currentQuestion.question_type === 'coding' ? codeValue : null,
            code_language: currentQuestion.question_type === 'coding' ? codeLanguage : null,
            execution_result: executionResult,
          }),
        }
      );

      const evalResp = await apiRequest<EvaluateAnswerResponse>(
        `/api/answers/${savedAnswer.answer_id}/evaluate`,
        { method: 'POST' }
      );

      setLatestEvalMeta({
        suggestedFollowUp: evalResp.suggested_follow_up,
        recommendedDifficulty: evalResp.recommended_difficulty,
        usedFallback: evalResp.used_fallback,
      });

      setInterview((prev) => {
        if (!prev) return prev;
        const updatedQuestions = (prev.questions || []).map((q) =>
          q.question_id === currentQuestion.question_id
            ? {
                ...q,
                answer: {
                  ...savedAnswer,
                  evaluation: evalResp.evaluation,
                  communication_metrics:
                    evalResp.communication_metrics ?? savedAnswer.communication_metrics,
                },
              }
            : q
        );
        return { ...prev, questions: updatedQuestions };
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to submit and evaluate answer.');
    } finally {
      setSubmittingAnswer(false);
    }
  };

  const handleNextQuestion = async (preferFollowUp: boolean) => {
    if (!interview) return;
    setError(null);
    setLoadingNext(true);
    try {
      const resp = await apiRequest<NextQuestionResponse>(
        `/api/interviews/${interview.interview_id}/questions/next`,
        {
          method: 'POST',
          body: JSON.stringify({ prefer_follow_up: preferFollowUp }),
        }
      );
      setInterview((prev) => {
        if (!prev) return prev;
        const nextList = [...(prev.questions || []), resp.question];
        setActiveIndex(nextList.length - 1);
        return { ...prev, questions: nextList };
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not load next question.');
    } finally {
      setLoadingNext(false);
    }
  };

  const handleEndInterview = async () => {
    if (!interview) return;
    stopListening();
    stopSpeaking();
    setEnding(true);
    setError(null);
    try {
      await apiRequest(`/api/interviews/${interview.interview_id}/end`, { method: 'POST' });
      navigate(`/interview/${interview.interview_id}/report`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to end interview.');
      setEnding(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
        Loading interview room...
      </div>
    );
  }

  if (!interview || !currentQuestion) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center space-y-3">
        <p className="text-sm text-red-600">{error || 'Interview session unavailable.'}</p>
        <button
          type="button"
          onClick={() => navigate('/dashboard')}
          className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium cursor-pointer"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  const evaluation = currentQuestion.answer?.evaluation;
  const totalQuestions = interview.questions?.length || 1;

  return (
    <div className="max-w-4xl space-y-6">
      {/* Top Status Bar */}
      <div className="bg-slate-950 text-white rounded-xl p-4 sm:px-6 flex flex-wrap items-center justify-between gap-4 shadow-sm">
        <div>
          <div className="flex items-center gap-2 text-xs text-indigo-300 font-medium">
            <span>{interview.role}</span>
            <span>•</span>
            <span>{interview.interview_type}</span>
            <span>•</span>
            <span>{interview.experience_level}</span>
          </div>
          <p className="text-sm font-semibold mt-0.5">
            Question {activeIndex + 1} of {totalQuestions}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono font-semibold ${
              secondsLeft <= 120 ? 'bg-red-500/20 text-red-200' : 'bg-slate-800 text-slate-200'
            }`}
          >
            <Clock className="w-3.5 h-3.5" />
            {formattedTime}
          </div>

          <button
            type="button"
            onClick={handleEndInterview}
            disabled={ending}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-60 text-white text-xs font-semibold cursor-pointer"
          >
            <Flag className="w-3.5 h-3.5" />
            {ending ? 'Ending...' : 'End Interview'}
          </button>
        </div>
      </div>

      {/* Question Navigation Pills */}
      {totalQuestions > 1 && (
        <div className="flex flex-wrap gap-2">
          {(interview.questions || []).map((q, idx) => (
            <button
              key={q.question_id}
              type="button"
              onClick={() => setActiveIndex(idx)}
              className={`px-3 py-1 rounded-full text-xs font-medium border cursor-pointer ${
                idx === activeIndex
                  ? 'bg-indigo-600 text-white border-indigo-600'
                  : q.answer?.evaluation
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-white text-slate-600 border-slate-200'
              }`}
            >
              Q{q.sequence_no} {q.is_follow_up ? '(Follow-up)' : ''}
            </button>
          ))}
        </div>
      )}

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Question Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-1 rounded-md bg-indigo-50 text-indigo-700 text-xs font-semibold">
              {currentQuestion.topic}
            </span>
            <span className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 text-xs font-medium">
              {currentQuestion.difficulty}
            </span>
            {currentQuestion.is_follow_up && (
              <span className="px-2.5 py-1 rounded-md bg-purple-50 text-purple-700 text-xs font-medium">
                Contextual Follow-up
              </span>
            )}
          </div>

          {ttsSupported && (
            <button
              type="button"
              onClick={() =>
                speaking ? stopSpeaking() : speakText(currentQuestion.question_text)
              }
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 text-xs font-medium text-slate-700 cursor-pointer"
            >
              {speaking ? (
                <>
                  <VolumeX className="w-3.5 h-3.5 text-indigo-600" />
                  Stop Voice
                </>
              ) : (
                <>
                  <Volume2 className="w-3.5 h-3.5 text-indigo-600" />
                  Read Question
                </>
              )}
            </button>
          )}
        </div>

        <h2 className="text-lg font-semibold text-slate-900 leading-relaxed">
          {currentQuestion.question_text}
        </h2>

        {/* Answer Framework Coach for Communication / HR / Fresher */}
        {(currentQuestion.question_type === 'communication' ||
          currentQuestion.question_type === 'hr' ||
          currentQuestion.question_type === 'fresher' ||
          interview.interview_type === 'Communication' ||
          interview.interview_type === 'Fresher Campus') && (
          <div className="p-3.5 rounded-lg bg-indigo-50/70 border border-indigo-200 text-xs text-indigo-950 flex items-start gap-2.5">
            <Lightbulb className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-semibold">Fresher Communication Tip (STAR / PREP Framework)</p>
              <p className="text-indigo-900/90">
                Keep answers crisp (45–110 words). For behavioral stories use{' '}
                <span className="font-semibold">S</span>ituation →{' '}
                <span className="font-semibold">T</span>ask →{' '}
                <span className="font-semibold">A</span>ction →{' '}
                <span className="font-semibold">R</span>esult. For opinion/concept answers use{' '}
                <span className="font-semibold">P</span>oint →{' '}
                <span className="font-semibold">R</span>eason →{' '}
                <span className="font-semibold">E</span>xample →{' '}
                <span className="font-semibold">P</span>oint.
              </p>
            </div>
          </div>
        )}

        {/* Coding Workspace if coding question */}
        {currentQuestion.question_type === 'coding' && currentQuestion.coding_metadata && (
          <CodingWorkspace
            questionId={currentQuestion.question_id}
            metadata={currentQuestion.coding_metadata}
            language={codeLanguage}
            code={codeValue}
            onLanguageChange={handleLanguageSwitch}
            onCodeChange={setCodeValue}
            onExecutionComplete={setExecutionResult}
            executionResult={executionResult}
          />
        )}

        {/* Answer Input + Voice Controls */}
        <div className="space-y-3 pt-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="answerInput" className="text-sm font-medium text-slate-700">
              {currentQuestion.question_type === 'coding'
                ? 'Approach & Complexity Explanation (editable before submission)'
                : 'Your Answer (review & edit transcript before submitting)'}
            </label>

            {interview.voice_consent && (
              <button
                type="button"
                onClick={() =>
                  listening ? stopListening() : startListening(answerText)
                }
                disabled={!sttSupported}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer ${
                  listening
                    ? 'bg-red-600 text-white animate-pulse'
                    : 'bg-slate-900 hover:bg-slate-800 text-white disabled:opacity-50'
                }`}
              >
                {listening ? (
                  <>
                    <MicOff className="w-3.5 h-3.5" />
                    Stop Recording
                  </>
                ) : (
                  <>
                    <Mic className="w-3.5 h-3.5" />
                    {sttSupported ? 'Speak Answer' : 'Speech Unavailable'}
                  </>
                )}
              </button>
            )}
          </div>

          {speechError && (
            <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
              {speechError}
            </p>
          )}

          <textarea
            id="answerInput"
            rows={5}
            value={answerText}
            onChange={(e) => setAnswerText(e.target.value)}
            placeholder="Type your answer clearly, including how/why and concrete examples..."
            className="w-full px-4 py-3 rounded-xl border border-slate-300 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              onClick={handleSubmitAndEvaluate}
              disabled={submittingAnswer || interview.status === 'completed'}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-sm font-semibold cursor-pointer"
            >
              <Send className="w-4 h-4" />
              {submittingAnswer
                ? 'Evaluating Answer...'
                : evaluation
                ? 'Re-submit & Evaluate'
                : 'Submit & Evaluate'}
            </button>

            <div className="flex flex-wrap gap-2">
              {evaluation && !currentQuestion.is_follow_up && (
                <button
                  type="button"
                  onClick={() => handleNextQuestion(true)}
                  disabled={loadingNext || interview.status === 'completed'}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-sm font-semibold cursor-pointer"
                >
                  <MessageSquarePlus className="w-4 h-4" />
                  {loadingNext ? 'Generating...' : 'Ask Follow-up'}
                </button>
              )}

              <button
                type="button"
                onClick={() => handleNextQuestion(false)}
                disabled={loadingNext || interview.status === 'completed'}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-slate-900 hover:bg-slate-800 disabled:opacity-60 text-white text-sm font-semibold cursor-pointer"
              >
                {loadingNext ? 'Generating...' : 'Next Question'}
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Evaluation View */}
      {evaluation && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
            <div>
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-600" />
                AI Answer Evaluation
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Practice estimate ({evaluation.prompt_version})
                {latestEvalMeta?.usedFallback ? ' • Offline rubric engine active' : ''}
              </p>
            </div>
            <div className="text-right">
              <span className="text-2xl font-bold text-indigo-600">
                {evaluation.score.toFixed(1)}
              </span>
              <span className="text-sm text-slate-500"> / 10</span>
            </div>
          </div>

          <p className="text-sm text-slate-700 leading-relaxed">{evaluation.feedback}</p>

          {/* Rubric Bars */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {Object.entries(evaluation.rubric_scores).map(([key, val]) => (
              <div key={key} className="bg-slate-50 rounded-lg border border-slate-200 p-3">
                <p className="text-[11px] font-medium text-slate-500 capitalize">
                  {key.replace(/_/g, ' ')}
                </p>
                <p className="text-base font-bold text-slate-900 mt-0.5">{val.toFixed(1)}/10</p>
                <div className="w-full h-1.5 bg-slate-200 rounded-full mt-1.5 overflow-hidden">
                  <div
                    className="h-full bg-indigo-600 rounded-full"
                    style={{ width: `${Math.min(100, val * 10)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div className="p-4 rounded-lg bg-emerald-50/70 border border-emerald-200">
              <p className="font-semibold text-emerald-900 mb-2 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Strengths
              </p>
              <ul className="list-disc list-inside space-y-1 text-emerald-900 text-xs">
                {evaluation.strengths.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
            </div>

            <div className="p-4 rounded-lg bg-amber-50/70 border border-amber-200">
              <p className="font-semibold text-amber-900 mb-2">Missing Concepts</p>
              <ul className="list-disc list-inside space-y-1 text-amber-900 text-xs">
                {evaluation.missing_concepts.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Suggested Model Answer
            </p>
            <p className="text-sm text-slate-800 leading-relaxed">{evaluation.ideal_answer}</p>
          </div>

          {currentQuestion.answer?.communication_metrics && (
            <div className="p-4 rounded-lg bg-indigo-50/50 border border-indigo-200 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-900 flex items-center gap-1.5">
                  <MessageSquare className="w-4 h-4 text-indigo-600" />
                  Communication & Delivery Coach
                </p>
                <span className="px-2.5 py-0.5 rounded-full bg-white border border-indigo-200 text-[11px] font-semibold text-indigo-800">
                  {currentQuestion.answer.communication_metrics.conciseness_label}
                </span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                <div className="bg-white rounded-md border border-indigo-100 p-2.5">
                  <span className="text-slate-500 block text-[11px]">Words</span>
                  <span className="font-bold text-slate-900">
                    {currentQuestion.answer.communication_metrics.word_count}
                  </span>
                </div>
                <div className="bg-white rounded-md border border-indigo-100 p-2.5">
                  <span className="text-slate-500 block text-[11px]">Sentences</span>
                  <span className="font-bold text-slate-900">
                    {currentQuestion.answer.communication_metrics.sentence_count}
                  </span>
                </div>
                <div className="bg-white rounded-md border border-indigo-100 p-2.5">
                  <span className="text-slate-500 block text-[11px]">Filler Words</span>
                  <span className="font-bold text-slate-900">
                    {currentQuestion.answer.communication_metrics.filler_word_count}
                  </span>
                </div>
                <div className="bg-white rounded-md border border-indigo-100 p-2.5">
                  <span className="text-slate-500 block text-[11px]">Structure Cues</span>
                  <span className="font-bold text-slate-900">
                    {currentQuestion.answer.communication_metrics.has_structure_cues
                      ? 'Detected'
                      : 'Needs Cues'}
                  </span>
                </div>
              </div>
              <p className="text-xs text-indigo-950">
                <span className="font-semibold">Delivery Tip:</span>{' '}
                {currentQuestion.answer.communication_metrics.delivery_tip}
              </p>
            </div>
          )}

          {evaluation.suggestions.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                Actionable Suggestions
              </p>
              <ul className="list-disc list-inside text-xs text-slate-700 space-y-1">
                {evaluation.suggestions.map((tip, i) => (
                  <li key={i}>{tip}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
