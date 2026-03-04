/**
 * Shared Constants — The Inevitable
 * ==================================
 * Constants shared between frontend and backend.
 */

/** Learning modes for sessions */
export const LEARNING_MODES = {
  LEARN: 'learn',
  CHAPTER: 'chapter',
  PRACTICE: 'practice',
  REVISION: 'revision',
} as const;

/** Mastery levels (matches backend MasteryLevel enum) */
export const MASTERY_LEVELS = {
  NOT_STARTED: 'not_started',
  BEGINNER: 'beginner',
  DEVELOPING: 'developing',
  PROFICIENT: 'proficient',
  MASTERED: 'mastered',
} as const;

/** Note types (matches backend NoteType enum) */
export const NOTE_TYPES = {
  SHORT: 'short',
  DETAILED: 'detailed',
  SUMMARY: 'summary',
  FLASHCARD: 'flashcard',
  CONCEPT_MAP: 'concept_map',
  MANUAL: 'manual',
} as const;

/** Session statuses */
export const SESSION_STATUS = {
  ACTIVE: 'active',
  PAUSED: 'paused',
  COMPLETED: 'completed',
} as const;

/** Document processing statuses */
export const DOC_STATUS = {
  UPLOADED: 'uploaded',
  PROCESSING: 'processing',
  INDEXED: 'indexed',
  FAILED: 'failed',
} as const;

/** User roles */
export const USER_ROLES = {
  STUDENT: 'student',
  EDUCATOR: 'educator',
  ADMIN: 'admin',
} as const;

/** Bloom's Taxonomy levels (for practice problems) */
export const BLOOM_LEVELS = [
  'remember',
  'understand',
  'apply',
  'analyze',
  'evaluate',
  'create',
] as const;

/** Learning styles */
export const LEARNING_STYLES = [
  'visual',
  'auditory',
  'reading_writing',
  'kinesthetic',
  'multimodal',
] as const;

/** Difficulty levels (1-5 scale) */
export const DIFFICULTY_LABELS: Record<number, string> = {
  1: 'Easy',
  2: 'Medium-Easy',
  3: 'Medium',
  4: 'Medium-Hard',
  5: 'Hard',
};

/** Maximum file upload size in bytes (50 MB) */
export const MAX_UPLOAD_SIZE = 50 * 1024 * 1024;

/** Supported upload MIME types */
export const SUPPORTED_MIME_TYPES = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'text/plain',
  'text/markdown',
] as const;

/** API version prefix */
export const API_PREFIX = '/api/v1';
