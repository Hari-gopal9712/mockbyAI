export interface UserProfile {
  profile_id: number;
  target_role: string | null;
  skills: string[];
  experience_level: string | null;
}

export interface User {
  user_id: number;
  name: string;
  email: string;
  created_at: string;
  profile: UserProfile | null;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface CodingTestCase {
  input: string;
  expected_output: string;
  is_sample?: boolean;
}

export interface CodingMetadata {
  title: string;
  language_options: string[];
  constraints: string[];
  examples: Array<{ input: string; output: string; explanation?: string }>;
  starter_code: Record<string, string>;
  test_cases: CodingTestCase[];
}

export interface Question {
  question_id: number;
  interview_id: number;
  question_text: string;
  topic: string;
  difficulty: string;
  sequence_no: number;
  is_follow_up: boolean;
  parent_question_id: number | null;
  question_type: string;
  coding_metadata: CodingMetadata | null;
  created_at: string;
}

export interface Evaluation {
  evaluation_id: number;
  answer_id: number;
  score: number;
  rubric_scores: Record<string, number>;
  feedback: string;
  strengths: string[];
  missing_concepts: string[];
  ideal_answer: string;
  suggestions: string[];
  prompt_version: string;
  created_at: string;
}

export interface CommunicationMetrics {
  word_count: number;
  sentence_count: number;
  filler_word_count: number;
  detected_fillers: string[];
  has_structure_cues: boolean;
  conciseness_label: string;
  delivery_tip: string;
}

export interface Answer {
  answer_id: number;
  question_id: number;
  answer_text: string;
  transcript: string | null;
  submitted_code: string | null;
  code_language: string | null;
  execution_result: CodeExecutionResult | null;
  submitted_at: string;
  evaluation?: Evaluation | null;
  communication_metrics?: CommunicationMetrics | null;
}

export interface CodeTestResult {
  test_case_index: number;
  passed: boolean;
  input: string;
  expected_output: string;
  actual_output: string;
  error?: string | null;
}

export interface CodeExecutionResult {
  language: string;
  compiled: boolean;
  compile_error?: string | null;
  runtime_error?: string | null;
  timed_out: boolean;
  passed_count: number;
  total_count: number;
  results: CodeTestResult[];
}

export interface Interview {
  interview_id: number;
  user_id: number;
  role: string;
  experience_level: string;
  difficulty: string;
  interview_type: string;
  duration: number;
  topics: string[];
  resume_summary: string | null;
  job_description: string | null;
  voice_consent: boolean;
  status: string;
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
  questions?: Array<Question & { answer?: Answer | null }>;
  overall_score?: number | null;
}

export interface Report {
  report_id: number;
  interview_id: number;
  overall_score: number;
  category_scores: Record<string, number>;
  topic_scores: Record<string, number>;
  summary: string;
  recommendations: string[];
  generated_at: string;
  interview?: Interview;
}

export interface EvaluateAnswerResponse {
  evaluation: Evaluation;
  communication_metrics?: CommunicationMetrics | null;
  suggested_follow_up: string | null;
  recommended_difficulty: string;
  used_fallback: boolean;
}

export interface NextQuestionResponse {
  question: Question;
  used_fallback: boolean;
}

export interface DashboardSummary {
  total_interviews: number;
  completed_interviews: number;
  average_score: number;
  best_score: number;
  topic_performance: Array<{ topic: string; average_score: number; count: number }>;
  score_trend: Array<{ interview_id: number; date: string; role: string; score: number }>;
  strengths: string[];
  weaknesses: string[];
  recommended_topics: string[];
  recent_interviews: Interview[];
}
