/**
 * Zustand Stores
 * ================
 * Global state management for the application.
 *
 * Stores:
 * - useAuthStore: Authentication state (user, tokens)
 * - useChatStore: Active chat session state
 * - useAppStore: General app state (sidebar, theme)
 */

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type {
  User,
  Session,
  Message,
  StreamChunk,
  Note,
  PracticeSet,
  ProgressRecord,
  Document,
} from "@/lib/api";
import type { Subject, Chapter } from "@/lib/api";

// ─── Auth Store ─────────────────────────────────────────────────

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setUser: (user: User | null) => void;
  setLoading: (loading: boolean) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  isLoading: true,
  setUser: (user) =>
    set({
      user,
      isAuthenticated: !!user,
      isLoading: false,
    }),
  setLoading: (isLoading) => set({ isLoading }),
  logout: () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    }
    set({ user: null, isAuthenticated: false, isLoading: false });
  },
}));

// ─── Chat Store ─────────────────────────────────────────────────

interface ChatState {
  activeSession: Session | null;
  messages: Message[];
  isStreaming: boolean;
  streamingContent: string;
  activeAgent: string;

  setActiveSession: (session: Session | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  setStreaming: (streaming: boolean) => void;
  appendStreamContent: (content: string) => void;
  clearStreamContent: () => void;
  setActiveAgent: (agent: string) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  activeSession: null,
  messages: [],
  isStreaming: false,
  streamingContent: "",
  activeAgent: "supervisor",

  setActiveSession: (session) => set({ activeSession: session }),
  setMessages: (messages) => set({ messages }),
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  setStreaming: (isStreaming) => set({ isStreaming }),
  appendStreamContent: (content) =>
    set((state) => ({
      streamingContent: state.streamingContent + content,
    })),
  clearStreamContent: () => set({ streamingContent: "" }),
  setActiveAgent: (activeAgent) => set({ activeAgent }),
}));

// ─── App Store ──────────────────────────────────────────────────

interface AppState {
  sidebarOpen: boolean;
  theme: "light" | "dark";
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  toggleTheme: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  sidebarOpen: true,
  theme: "dark",
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
  toggleTheme: () =>
    set((state) => {
      const newTheme = state.theme === "dark" ? "light" : "dark";
      if (typeof document !== "undefined") {
        document.documentElement.classList.toggle("dark", newTheme === "dark");
      }
      return { theme: newTheme };
    }),
}));

// ─── Subjects Store ─────────────────────────────────────────────

interface SubjectsState {
  subjects: Subject[];
  activeSubject: Subject | null;
  isLoading: boolean;
  setSubjects: (subjects: Subject[]) => void;
  setActiveSubject: (subject: Subject | null) => void;
  setLoading: (loading: boolean) => void;
}

export const useSubjectsStore = create<SubjectsState>((set) => ({
  subjects: [],
  activeSubject: null,
  isLoading: false,
  setSubjects: (subjects) => set({ subjects }),
  setActiveSubject: (activeSubject) => set({ activeSubject }),
  setLoading: (isLoading) => set({ isLoading }),
}));

// ─── Chapters Store ─────────────────────────────────────────────

interface ChaptersState {
  chapters: Chapter[];
  activeChapter: Chapter | null;
  isLoading: boolean;
  setChapters: (chapters: Chapter[]) => void;
  setActiveChapter: (chapter: Chapter | null) => void;
  setLoading: (loading: boolean) => void;
  addChapter: (chapter: Chapter) => void;
}

export const useChaptersStore = create<ChaptersState>((set) => ({
  chapters: [],
  activeChapter: null,
  isLoading: false,
  setChapters: (chapters) => set({ chapters }),
  setActiveChapter: (activeChapter) => set({ activeChapter }),
  setLoading: (isLoading) => set({ isLoading }),
  addChapter: (chapter) =>
    set((state) => ({ chapters: [...state.chapters, chapter] })),
}));

// ─── Notes Store ────────────────────────────────────────────────

interface NotesState {
  notes: Note[];
  activeNote: Note | null;
  isLoading: boolean;
  isGenerating: boolean;
  setNotes: (notes: Note[]) => void;
  setActiveNote: (note: Note | null) => void;
  addNote: (note: Note) => void;
  updateNote: (noteId: string, updates: Partial<Note>) => void;
  removeNote: (noteId: string) => void;
  setLoading: (loading: boolean) => void;
  setGenerating: (generating: boolean) => void;
}

export const useNotesStore = create<NotesState>((set) => ({
  notes: [],
  activeNote: null,
  isLoading: false,
  isGenerating: false,
  setNotes: (notes) => set({ notes }),
  setActiveNote: (activeNote) => set({ activeNote }),
  addNote: (note) => set((state) => ({ notes: [note, ...state.notes] })),
  updateNote: (noteId, updates) =>
    set((state) => ({
      notes: state.notes.map((n) =>
        n.id === noteId ? { ...n, ...updates } : n,
      ),
      activeNote:
        state.activeNote?.id === noteId
          ? { ...state.activeNote, ...updates }
          : state.activeNote,
    })),
  removeNote: (noteId) =>
    set((state) => ({
      notes: state.notes.filter((n) => n.id !== noteId),
      activeNote: state.activeNote?.id === noteId ? null : state.activeNote,
    })),
  setLoading: (isLoading) => set({ isLoading }),
  setGenerating: (isGenerating) => set({ isGenerating }),
}));

// ─── Practice Store ─────────────────────────────────────────────

interface PracticeState {
  sets: PracticeSet[];
  activeSet: PracticeSet | null;
  currentProblemIndex: number;
  isLoading: boolean;
  isGenerating: boolean;
  setSets: (sets: PracticeSet[]) => void;
  setActiveSet: (set: PracticeSet | null) => void;
  setCurrentProblemIndex: (index: number) => void;
  nextProblem: () => void;
  addSet: (set: PracticeSet) => void;
  setLoading: (loading: boolean) => void;
  setGenerating: (generating: boolean) => void;
}

export const usePracticeStore = create<PracticeState>((set) => ({
  sets: [],
  activeSet: null,
  currentProblemIndex: 0,
  isLoading: false,
  isGenerating: false,
  setSets: (sets) => set({ sets }),
  setActiveSet: (activeSet) => set({ activeSet, currentProblemIndex: 0 }),
  setCurrentProblemIndex: (currentProblemIndex) => set({ currentProblemIndex }),
  nextProblem: () =>
    set((state) => ({
      currentProblemIndex: Math.min(
        state.currentProblemIndex + 1,
        (state.activeSet?.problems.length ?? 1) - 1,
      ),
    })),
  addSet: (newSet) => set((state) => ({ sets: [newSet, ...state.sets] })),
  setLoading: (isLoading) => set({ isLoading }),
  setGenerating: (isGenerating) => set({ isGenerating }),
}));

// ─── Documents Store ────────────────────────────────────────────

interface DocumentsState {
  documents: Document[];
  isLoading: boolean;
  isUploading: boolean;
  setDocuments: (documents: Document[]) => void;
  addDocument: (doc: Document) => void;
  removeDocument: (docId: string) => void;
  setLoading: (loading: boolean) => void;
  setUploading: (uploading: boolean) => void;
}

export const useDocumentsStore = create<DocumentsState>((set) => ({
  documents: [],
  isLoading: false,
  isUploading: false,
  setDocuments: (documents) => set({ documents }),
  addDocument: (doc) =>
    set((state) => ({ documents: [doc, ...state.documents] })),
  removeDocument: (docId) =>
    set((state) => ({
      documents: state.documents.filter((d) => d.id !== docId),
    })),
  setLoading: (isLoading) => set({ isLoading }),
  setUploading: (isUploading) => set({ isUploading }),
}));
