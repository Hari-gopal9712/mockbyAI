import { useState } from 'react';
import { Play, CheckCircle2, XCircle, Terminal, AlertTriangle } from 'lucide-react';
import { apiRequest, ApiError } from '../services/api';
import type { CodeExecutionResult, CodingMetadata } from '../types';

interface CodingWorkspaceProps {
  questionId: number;
  metadata: CodingMetadata;
  language: 'python' | 'java';
  code: string;
  onLanguageChange: (lang: 'python' | 'java') => void;
  onCodeChange: (code: string) => void;
  onExecutionComplete: (result: CodeExecutionResult) => void;
  executionResult: CodeExecutionResult | null;
}

export default function CodingWorkspace({
  questionId,
  metadata,
  language,
  code,
  onLanguageChange,
  onCodeChange,
  onExecutionComplete,
  executionResult,
}: CodingWorkspaceProps) {
  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const handleRunCode = async () => {
    setRunning(true);
    setRunError(null);
    try {
      const res = await apiRequest<CodeExecutionResult>('/api/code/execute', {
        method: 'POST',
        body: JSON.stringify({
          language,
          code,
          question_id: questionId,
        }),
      });
      onExecutionComplete(res);
    } catch (err) {
      setRunError(err instanceof ApiError ? err.message : 'Failed to execute code in sandbox.');
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-4 border border-slate-200 rounded-xl bg-slate-50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
            <Terminal className="w-4 h-4 text-indigo-600" />
            Coding Workspace — {metadata.title}
          </h3>
          <p className="text-xs text-slate-500">
            Executes in an isolated sandbox with timeout, filesystem, and network restrictions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={language}
            onChange={(e) => onLanguageChange(e.target.value as 'python' | 'java')}
            className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-medium text-slate-800"
          >
            <option value="python">Python 3</option>
            <option value="java">Java</option>
          </select>

          <button
            type="button"
            onClick={handleRunCode}
            disabled={running}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 disabled:opacity-60 text-white text-xs font-semibold cursor-pointer"
          >
            <Play className="w-3.5 h-3.5" />
            {running ? 'Running...' : 'Run Test Cases'}
          </button>
        </div>
      </div>

      {/* Constraints & Examples */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
        {metadata.constraints.length > 0 && (
          <div className="bg-white rounded-lg border border-slate-200 p-3">
            <p className="font-semibold text-slate-700 mb-1">Constraints</p>
            <ul className="list-disc list-inside space-y-0.5 text-slate-600">
              {metadata.constraints.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          </div>
        )}
        {metadata.examples.length > 0 && (
          <div className="bg-white rounded-lg border border-slate-200 p-3">
            <p className="font-semibold text-slate-700 mb-1">Sample I/O</p>
            {metadata.examples.slice(0, 2).map((ex, i) => (
              <div key={i} className="mb-1.5 last:mb-0 font-mono text-[11px] bg-slate-50 p-1.5 rounded">
                <div>In: {ex.input.replace(/\n/g, ' | ')}</div>
                <div>Out: {ex.output}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Code Editor */}
      <div>
        <textarea
          value={code}
          onChange={(e) => onCodeChange(e.target.value)}
          rows={11}
          spellCheck={false}
          className="w-full font-mono text-xs leading-relaxed bg-slate-950 text-slate-100 rounded-lg border border-slate-800 p-4 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          placeholder="Write your solution here..."
        />
      </div>

      {runError && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{runError}</span>
        </div>
      )}

      {/* Execution Results */}
      {executionResult && (
        <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-800">
              Sandbox Execution Result ({executionResult.language.toUpperCase()})
            </span>
            <span
              className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                executionResult.compiled &&
                executionResult.passed_count === executionResult.total_count
                  ? 'bg-emerald-50 text-emerald-700'
                  : 'bg-amber-50 text-amber-700'
              }`}
            >
              {executionResult.passed_count} / {executionResult.total_count} Passed
            </span>
          </div>

          {!executionResult.compiled && executionResult.compile_error && (
            <pre className="p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs font-mono whitespace-pre-wrap">
              {executionResult.compile_error}
            </pre>
          )}

          {executionResult.results.length > 0 && (
            <div className="space-y-2">
              {executionResult.results.map((tc) => (
                <div
                  key={tc.test_case_index}
                  className={`p-2.5 rounded-lg border text-xs ${
                    tc.passed
                      ? 'bg-emerald-50/50 border-emerald-200'
                      : 'bg-red-50/50 border-red-200'
                  }`}
                >
                  <div className="flex items-center justify-between font-medium mb-1">
                    <span className="flex items-center gap-1.5">
                      {tc.passed ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                      ) : (
                        <XCircle className="w-3.5 h-3.5 text-red-600" />
                      )}
                      Test Case #{tc.test_case_index}
                    </span>
                    <span className={tc.passed ? 'text-emerald-700' : 'text-red-700'}>
                      {tc.passed ? 'Passed' : 'Failed'}
                    </span>
                  </div>
                  <div className="font-mono text-[11px] text-slate-700 space-y-0.5">
                    <div>Expected: {tc.expected_output}</div>
                    <div>Actual: {tc.actual_output || '(empty)'}</div>
                    {tc.error && <div className="text-red-600">Error: {tc.error}</div>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
