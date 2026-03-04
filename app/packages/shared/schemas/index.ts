/**
 * Shared Validation Schemas — The Inevitable
 * =============================================
 * Zod schemas for form validation, shared between frontend packages.
 */

import { z } from 'zod';

// ── Auth Schemas ────────────────────────────────────────────

export const registerSchema = z.object({
  email: z.string().email('Invalid email address'),
  username: z
    .string()
    .min(3, 'Username must be at least 3 characters')
    .max(30, 'Username too long')
    .regex(/^[a-zA-Z0-9_]+$/, 'Only letters, numbers, and underscores'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Must contain uppercase letter')
    .regex(/[a-z]/, 'Must contain lowercase letter')
    .regex(/[0-9]/, 'Must contain a number'),
  full_name: z.string().min(1, 'Name is required').max(100),
});

export const loginSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(1, 'Password is required'),
});

// ── Subject & Chapter Schemas ───────────────────────────────

export const subjectSchema = z.object({
  name: z.string().min(1, 'Subject name is required').max(100),
  description: z.string().max(500).optional(),
});

export const chapterSchema = z.object({
  title: z.string().min(1, 'Title is required').max(200),
  description: z.string().max(1000).optional(),
  subject_id: z.string().uuid('Invalid subject'),
});

// ── Note Schemas ────────────────────────────────────────────

export const noteSchema = z.object({
  title: z.string().min(1, 'Title is required').max(200),
  content: z.string().optional(),
  note_type: z.enum(['short', 'detailed', 'summary', 'flashcard', 'concept_map', 'manual']).optional(),
  subject: z.string().max(100).optional(),
  session_id: z.string().uuid().optional(),
  tags: z.array(z.string().max(50)).max(20).optional(),
  auto_generate: z.boolean().optional(),
});

// ── Practice Schemas ────────────────────────────────────────

export const practiceCreateSchema = z.object({
  subject: z.string().min(1, 'Subject is required'),
  difficulty: z.number().int().min(1).max(5).optional().default(3),
  count: z.number().int().min(1).max(20).optional().default(5),
  session_id: z.string().uuid().optional(),
});

export const answerSubmitSchema = z.object({
  problem_index: z.number().int().min(0),
  answer: z.string().min(1, 'Answer is required'),
});

// ── Session Schemas ─────────────────────────────────────────

export const sessionCreateSchema = z.object({
  mode: z.enum(['learn', 'chapter', 'practice', 'revision']),
  title: z.string().min(1, 'Title is required').max(200),
  chapter_id: z.string().uuid().optional(),
});

// ── Chat Schema ─────────────────────────────────────────────

export const chatMessageSchema = z.object({
  session_id: z.string().uuid(),
  message: z.string().min(1, 'Message cannot be empty').max(10000),
});

// ── Settings Schemas ────────────────────────────────────────

export const profileUpdateSchema = z.object({
  full_name: z.string().min(1).max(100).optional(),
  bio: z.string().max(500).optional(),
  grade: z.number().int().min(1).max(12).optional(),
  learning_style: z
    .enum(['visual', 'auditory', 'reading_writing', 'kinesthetic', 'multimodal'])
    .optional(),
});

// ── Educator Schemas ────────────────────────────────────────

export const lessonPlanSchema = z.object({
  topic: z.string().min(1, 'Topic is required'),
  subject: z.string().min(1, 'Subject is required'),
  grade: z.number().int().min(1).max(12),
  duration_minutes: z.number().int().min(15).max(180).default(45),
  additional_context: z.string().max(2000).optional(),
});

export const assessmentSchema = z.object({
  topic: z.string().min(1),
  subject: z.string().min(1),
  grade: z.number().int().min(1).max(12),
  total_marks: z.number().int().min(5).max(100).default(30),
  assessment_type: z.enum(['formative', 'summative']).default('summative'),
});

export const gradingSchema = z.object({
  student_answer: z.string().min(1, 'Student answer is required'),
  model_answer: z.string().optional(),
  subject: z.string().min(1),
  grade: z.number().int().min(1).max(12),
  total_marks: z.number().int().min(1).max(100).default(10),
  question_context: z.string().max(2000).optional(),
});
