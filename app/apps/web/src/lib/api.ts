/**
 * API Client
 * ===========
 * Type-safe HTTP client for the FastAPI backend.
 * Handles authentication, token refresh, and error handling.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ─── Types ──────────────────────────────────────────────────────

export interface ApiError {
  detail: string;
  status: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
  grade: number | null;
  avatar_url: string | null;
  bio: string | null;
  learning_style: string | null;
  created_at: string;
}

export interface Subject {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  grade_level: number | null;
  icon: string | null;
  is_cbse: boolean;
}

export interface Chapter {
  id: string;
  title: string;
  description: string | null;
  subject_id: string;
  order_index: number;
  abstract_overview: string | null;
  created_at: string;
}

export interface TodoItem {
  id: string;
  title: string;
  description: string | null;
  order_index: number;
  is_completed: boolean;
  mastery_level: string;
}

export interface Session {
  id: string;
  mode: string;
  status: string;
  title: string;
  chapter_id: string | null;
  current_todo_index: number;
  total_time_seconds: number;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  role: string;
  content: string;
  agent_type: string | null;
  citations: Record<string, unknown>[];
  created_at: string;
}

export interface StreamChunk {
  type: "token" | "citation" | "agent_switch" | "complete" | "error";
  content: string;
  metadata?: Record<string, unknown>;
}

export interface ProgressSummary {
  total_concepts: number;
  mastery_distribution: Record<string, number>;
  overall_mastery_percentage: number;
  concepts_due_for_review: number;
  average_confidence: number;
  total_study_time_seconds: number;
  subject_breakdown: Record<string, { concept_count: number; avg_confidence: number }>;
}

// ─── Token Management ───────────────────────────────────────────

function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("refresh_token");
}

function setTokens(access: string, refresh: string): void {
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
}

export function clearTokens(): void {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

// ─── Core Fetch ─────────────────────────────────────────────────

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getAccessToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // Attempt token refresh
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      headers["Authorization"] = `Bearer ${getAccessToken()}`;
      const retryResponse = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers,
      });
      if (!retryResponse.ok) {
        const error = await retryResponse.json().catch(() => ({ detail: "Request failed" }));
        throw { detail: error.detail, status: retryResponse.status } as ApiError;
      }
      return retryResponse.json();
    }
    clearTokens();
    if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
    throw { detail: "Authentication required", status: 401 } as ApiError;
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw { detail: error.detail, status: response.status } as ApiError;
  }

  if (response.status === 204) return {} as T;
  return response.json();
}

async function refreshAccessToken(): Promise<boolean> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  try {
    const response = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!response.ok) return false;
    const data: TokenResponse = await response.json();
    setTokens(data.access_token, data.refresh_token);
    return true;
  } catch {
    return false;
  }
}

// ─── Auth API ───────────────────────────────────────────────────

export async function register(
  email: string,
  username: string,
  password: string,
  fullName?: string,
  grade?: number,
): Promise<TokenResponse> {
  const data = await apiFetch<TokenResponse>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({
      email,
      username,
      password,
      full_name: fullName,
      grade,
    }),
  });
  setTokens(data.access_token, data.refresh_token);
  return data;
}

export async function login(
  email: string,
  password: string,
): Promise<TokenResponse> {
  const data = await apiFetch<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setTokens(data.access_token, data.refresh_token);
  return data;
}

export async function getMe(): Promise<User> {
  return apiFetch<User>("/api/v1/auth/me");
}

// ─── Subjects API ───────────────────────────────────────────────

export async function listSubjects(grade?: number): Promise<Subject[]> {
  const params = grade ? `?grade=${grade}` : "";
  return apiFetch<Subject[]>(`/api/v1/subjects${params}`);
}

// ─── Chapters API ───────────────────────────────────────────────

export async function createChapter(
  title: string,
  subjectId: string,
  description?: string,
): Promise<Chapter> {
  return apiFetch<Chapter>("/api/v1/chapters", {
    method: "POST",
    body: JSON.stringify({
      title,
      subject_id: subjectId,
      description,
    }),
  });
}

export async function listChapters(subjectId?: string): Promise<Chapter[]> {
  const params = subjectId ? `?subject_id=${subjectId}` : "";
  return apiFetch<Chapter[]>(`/api/v1/chapters${params}`);
}

// ─── Sessions API ───────────────────────────────────────────────

export async function createSession(
  mode: string,
  title: string,
  chapterId?: string,
): Promise<Session> {
  return apiFetch<Session>("/api/v1/sessions", {
    method: "POST",
    body: JSON.stringify({
      mode,
      title,
      chapter_id: chapterId,
    }),
  });
}

export async function listSessions(status?: string): Promise<Session[]> {
  const params = status ? `?status_filter=${status}` : "";
  return apiFetch<Session[]>(`/api/v1/sessions${params}`);
}

// ─── Chat API (Streaming) ───────────────────────────────────────

export async function sendMessageStream(
  sessionId: string,
  content: string,
  onChunk: (chunk: StreamChunk) => void,
  onError?: (error: string) => void,
): Promise<void> {
  const token = getAccessToken();
  const response = await fetch(
    `${API_BASE}/api/v1/chat/${sessionId}/messages`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ content }),
    },
  );

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: "Stream failed" }));
    onError?.(err.detail);
    return;
  }

  const reader = response.body?.getReader();
  if (!reader) {
    onError?.("No response body");
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try {
          const chunk = JSON.parse(line.slice(6)) as StreamChunk;
          onChunk(chunk);
        } catch {
          // Skip malformed chunks
        }
      }
    }
  }
}

export async function listMessages(
  sessionId: string,
  limit = 50,
): Promise<Message[]> {
  return apiFetch<Message[]>(`/api/v1/chat/${sessionId}/messages?limit=${limit}`);
}

// ─── Progress API ───────────────────────────────────────────────

export async function getProgressSummary(): Promise<ProgressSummary> {
  return apiFetch<ProgressSummary>("/api/v1/progress/summary");
}

// ─── Documents API ──────────────────────────────────────────────

export async function uploadDocument(file: File): Promise<unknown> {
  const token = getAccessToken();
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/api/v1/documents/upload`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: "Upload failed" }));
    throw { detail: err.detail, status: response.status } as ApiError;
  }

  return response.json();
}

export async function listDocuments(): Promise<Document[]> {
  return apiFetch<Document[]>("/api/v1/documents");
}

export async function deleteDocument(docId: string): Promise<void> {
  await apiFetch<void>(`/api/v1/documents/${docId}`, { method: "DELETE" });
}

// ─── Notes API ──────────────────────────────────────────────────

export interface Note {
  id: string;
  title: string;
  content: string;
  note_type: string;
  subject_id: string | null;
  chapter_id: string | null;
  session_id: string | null;
  version: number;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export async function listNotes(chapterId?: string): Promise<Note[]> {
  const params = chapterId ? `?chapter_id=${chapterId}` : "";
  return apiFetch<Note[]>(`/api/v1/notes${params}`);
}

export async function getNote(noteId: string): Promise<Note> {
  return apiFetch<Note>(`/api/v1/notes/${noteId}`);
}

export async function createNote(data: {
  title: string;
  content: string;
  note_type: string;
  chapter_id?: string;
  session_id?: string;
}): Promise<Note> {
  return apiFetch<Note>("/api/v1/notes", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateNote(noteId: string, data: { title?: string; content?: string }): Promise<Note> {
  return apiFetch<Note>(`/api/v1/notes/${noteId}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deleteNote(noteId: string): Promise<void> {
  await apiFetch<void>(`/api/v1/notes/${noteId}`, { method: "DELETE" });
}

export async function autoGenerateNote(sessionId: string, noteType: string): Promise<Note> {
  return apiFetch<Note>("/api/v1/notes/auto-generate", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId, note_type: noteType }),
  });
}

// ─── Practice API ───────────────────────────────────────────────

export interface PracticeProblem {
  id: string;
  question: string;
  options: string[] | null;
  answer: string;
  explanation: string;
  difficulty: string;
  bloom_level: string;
  concept: string;
}

export interface PracticeSet {
  id: string;
  title: string;
  concept: string;
  difficulty: string;
  problems: PracticeProblem[];
  score: number | null;
  total_problems: number;
  completed_at: string | null;
  created_at: string;
}

export async function createPracticeSet(data: {
  concept: string;
  difficulty?: string;
  num_problems?: number;
  session_id?: string;
  chapter_id?: string;
}): Promise<PracticeSet> {
  return apiFetch<PracticeSet>("/api/v1/practice", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function listPracticeSets(): Promise<PracticeSet[]> {
  return apiFetch<PracticeSet[]>("/api/v1/practice");
}

export async function submitPracticeAnswer(
  setId: string,
  problemId: string,
  answer: string,
): Promise<{ correct: boolean; explanation: string; score: number }> {
  return apiFetch(`/api/v1/practice/${setId}/submit`, {
    method: "POST",
    body: JSON.stringify({ problem_id: problemId, answer }),
  });
}

// ─── Progress Extended API ──────────────────────────────────────

export interface ProgressRecord {
  id: string;
  subject: string;
  concept: string;
  mastery_level: string;
  confidence_score: number;
  ease_factor: number;
  review_interval_days: number;
  next_review_at: string | null;
  total_attempts: number;
  correct_attempts: number;
  updated_at: string;
}

export async function listProgressRecords(subject?: string): Promise<ProgressRecord[]> {
  const params = subject ? `?subject=${subject}` : "";
  return apiFetch<ProgressRecord[]>(`/api/v1/progress${params}`);
}

export async function getDueForReview(): Promise<ProgressRecord[]> {
  return apiFetch<ProgressRecord[]>("/api/v1/progress/due");
}

export async function submitReview(recordId: string, quality: number): Promise<ProgressRecord> {
  return apiFetch<ProgressRecord>("/api/v1/progress/review", {
    method: "POST",
    body: JSON.stringify({ record_id: recordId, quality }),
  });
}

// ─── User Settings API ──────────────────────────────────────────

export async function updateProfile(data: {
  full_name?: string;
  bio?: string;
  grade?: number;
  learning_style?: string;
}): Promise<User> {
  return apiFetch<User>("/api/v1/auth/me", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export async function setApiKey(apiKey: string): Promise<void> {
  await apiFetch<void>("/api/v1/users/me/api-key", {
    method: "PUT",
    body: JSON.stringify({ api_key: apiKey }),
  });
}

export async function deleteApiKey(): Promise<void> {
  await apiFetch<void>("/api/v1/users/me/api-key", { method: "DELETE" });
}

export async function updatePreferences(preferences: Record<string, unknown>): Promise<void> {
  await apiFetch<void>("/api/v1/users/me/preferences", {
    method: "PUT",
    body: JSON.stringify(preferences),
  });
}

// ─── Sessions Extended API ──────────────────────────────────────

export async function getSession(sessionId: string): Promise<Session> {
  return apiFetch<Session>(`/api/v1/sessions/${sessionId}`);
}

export async function deleteSession(sessionId: string): Promise<void> {
  await apiFetch<void>(`/api/v1/sessions/${sessionId}`, { method: "DELETE" });
}

// ─── Chapter Extended API ───────────────────────────────────────

export interface ChapterDetail extends Chapter {
  todo_items: TodoItem[];
}

export async function getChapter(chapterId: string): Promise<ChapterDetail> {
  return apiFetch<ChapterDetail>(`/api/v1/chapters/${chapterId}`);
}

export async function deleteChapter(chapterId: string): Promise<void> {
  await apiFetch<void>(`/api/v1/chapters/${chapterId}`, { method: "DELETE" });
}

// ─── Educator API ───────────────────────────────────────────────

export interface LessonPlan {
  lesson_plan: string;
  metadata: Record<string, unknown>;
}

export async function generateLessonPlan(data: {
  topic: string;
  grade: number;
  subject: string;
  duration_minutes?: number;
  objectives?: string[];
}): Promise<LessonPlan> {
  return apiFetch<LessonPlan>("/api/v1/educator/lesson-plan", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function curateContent(data: {
  topic: string;
  grade: number;
  subject: string;
  content_type?: string;
}): Promise<{ curated_content: string }> {
  return apiFetch("/api/v1/educator/curate", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function generateAssessment(data: {
  topic: string;
  grade: number;
  subject: string;
  assessment_type?: string;
  num_questions?: number;
}): Promise<{ assessment: string }> {
  return apiFetch("/api/v1/educator/assessment", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function gradeSubmission(data: {
  question: string;
  student_answer: string;
  rubric?: string;
  max_score?: number;
}): Promise<{ grade_result: string }> {
  return apiFetch("/api/v1/educator/grade", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function getStudentAnalytics(studentId: string): Promise<Record<string, unknown>> {
  return apiFetch(`/api/v1/educator/analytics/${studentId}`);
}

export async function getEducatorDashboard(): Promise<Record<string, unknown>> {
  return apiFetch("/api/v1/educator/dashboard");
}

// ─── Search API ─────────────────────────────────────────────────

export async function searchContent(query: string, types?: string[]): Promise<{
  results: Array<{ type: string; id: string; title: string; snippet: string; score: number }>;
}> {
  const params = new URLSearchParams({ q: query });
  if (types?.length) params.append("types", types.join(","));
  return apiFetch(`/api/v1/search?${params.toString()}`);
}

// ─── Document Types ─────────────────────────────────────────────

export interface Document {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: string;
  subject_id: string | null;
  chapter_id: string | null;
  created_at: string;
}
