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
import type { User, Session, Message, StreamChunk } from "@/lib/api";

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
