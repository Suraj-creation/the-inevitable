/**
 * Shared Type Definitions — The Inevitable
 * ==========================================
 * TypeScript types shared between frontend packages.
 * These mirror the backend Pydantic schemas.
 */

// ── Auth Types ──────────────────────────────────────────────

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: 'student' | 'educator' | 'admin';
  grade?: number;
  learning_style?: string;
  bio?: string;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
}

export interface RegisterInput {
  email: string;
  username: string;
  password: string;
  full_name: string;
}

export interface LoginInput {
  email: string;
  password: string;
}

// ── Subject & Chapter Types ─────────────────────────────────

export interface Subject {
  id: string;
  name: string;
  description?: string;
  created_at: string;
}

export interface Chapter {
  id: string;
  title: string;
  description?: string;
  subject_id: string;
  abstract_overview?: string;
  created_at: string;
  updated_at: string;
}

export interface ChapterDetail extends Chapter {
  todo_items: TodoItem[];
}

export interface TodoItem {
  id: string;
  chapter_id: string;
  title: string;
  description?: string;
  is_completed: boolean;
  order_index: number;
  content?: string;
}

// ── Session & Chat Types ────────────────────────────────────

export interface Session {
  id: string;
  title: string;
  mode: 'learn' | 'chapter' | 'practice' | 'revision';
  status: 'active' | 'paused' | 'completed';
  chapter_id?: string;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  session_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  agent_type?: string;
  citations?: Record<string, unknown>;
  created_at: string;
}

export interface StreamChunk {
  type: 'token' | 'agent_switch' | 'tool_call' | 'done' | 'error';
  content?: string;
  agent?: string;
  tool?: string;
  metadata?: Record<string, unknown>;
}

// ── Note Types ──────────────────────────────────────────────

export interface Note {
  id: string;
  title: string;
  content: string;
  note_type: 'short' | 'detailed' | 'summary' | 'flashcard' | 'concept_map' | 'manual';
  subject?: string;
  session_id?: string;
  tags: string[];
  version: number;
  is_latest: boolean;
  created_at: string;
  updated_at: string;
}

export interface NoteCreate {
  title: string;
  content?: string;
  note_type?: string;
  subject?: string;
  session_id?: string;
  tags?: string[];
  auto_generate?: boolean;
}

// ── Practice Types ──────────────────────────────────────────

export interface PracticeProblem {
  index: number;
  question: string;
  type: 'multiple_choice' | 'free_response' | 'true_false';
  options?: string[];
  correct_answer: string;
  explanation?: string;
  difficulty: number;
  bloom_level: string;
  concept: string;
  user_answer?: string;
  user_answered_correctly?: boolean;
}

export interface PracticeSet {
  id: string;
  title: string;
  subject?: string;
  difficulty_level: number;
  total_problems: number;
  completed_problems: number;
  score: number;
  problems: PracticeProblem[];
  created_at: string;
}

export interface AnswerResult {
  is_correct: boolean;
  correct_answer: string;
  explanation: string;
  mastery_delta: number;
}

// ── Progress Types ──────────────────────────────────────────

export interface ProgressRecord {
  id: string;
  subject: string;
  concept: string;
  mastery_level: 'not_started' | 'beginner' | 'developing' | 'proficient' | 'mastered';
  confidence_score: number;
  practice_count: number;
  error_count: number;
  ease_factor: number;
  review_interval_days: number;
  next_review_at?: string;
  created_at: string;
  updated_at: string;
}

export interface ProgressSummary {
  total_concepts: number;
  mastered: number;
  proficient: number;
  developing: number;
  beginner: number;
  not_started: number;
  average_confidence: number;
  due_for_review: number;
  subjects: SubjectSummary[];
}

export interface SubjectSummary {
  subject: string;
  concept_count: number;
  average_confidence: number;
  mastery_distribution: Record<string, number>;
}

// ── Document Types ──────────────────────────────────────────

export interface Document {
  id: string;
  title: string;
  content_type: string;
  file_path: string;
  file_size_bytes: number;
  is_processed: boolean;
  metadata?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

// ── Educator Types ──────────────────────────────────────────

export interface LessonPlan {
  lesson_plan: string;
  topic: string;
  grade: number;
}

export interface Assessment {
  assessment: string;
  total_marks: number;
}

export interface GradingResult {
  grading_report: string;
}

export interface ContentCuration {
  curation: string;
}

// ── API Response Types ──────────────────────────────────────

export interface ApiError {
  detail: string;
  status_code?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}
