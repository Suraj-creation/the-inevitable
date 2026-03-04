"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useChatStore } from "@/lib/store";
import {
  createSession,
  listSessions,
  listMessages,
  sendMessageStream,
  type Session,
  type StreamChunk,
} from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";

export default function ChatPage() {
  const { toast } = useToast();
  const {
    activeSession,
    messages,
    isStreaming,
    streamingContent,
    activeAgent,
    setActiveSession,
    setMessages,
    addMessage,
    setStreaming,
    appendStreamContent,
    clearStreamContent,
    setActiveAgent,
  } = useChatStore();

  const [sessions, setSessions] = useState<Session[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [creatingSession, setCreatingSession] = useState(false);
  const [input, setInput] = useState("");
  const [showSessions, setShowSessions] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Load sessions on mount
  const loadSessions = useCallback(async () => {
    setSessionsLoading(true);
    try {
      const data = await listSessions();
      setSessions(data);
    } catch {
      toast({ title: "Failed to load sessions", variant: "destructive" });
    } finally {
      setSessionsLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  // Auto-scroll on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Focus input when session becomes active
  useEffect(() => {
    if (activeSession && !isStreaming) {
      inputRef.current?.focus();
    }
  }, [activeSession, isStreaming]);

  // Load session messages
  async function loadSession(session: Session) {
    setActiveSession(session);
    setShowSessions(false);
    setMessagesLoading(true);
    setError(null);
    try {
      const msgs = await listMessages(session.id);
      setMessages(msgs);
    } catch {
      setMessages([]);
      toast({ title: "Failed to load messages", variant: "destructive" });
    } finally {
      setMessagesLoading(false);
    }
  }

  // Create new session
  async function handleNewSession(mode: "chapter" | "learn") {
    if (creatingSession) return;
    setCreatingSession(true);
    setError(null);
    try {
      const session = await createSession(
        mode,
        mode === "learn" ? "Explore Mode" : "Chapter Session",
      );
      setActiveSession(session);
      setMessages([]);
      setShowSessions(false);
      setSessions((prev) => [session, ...prev]);
      toast({ title: `${mode === "learn" ? "Learn" : "Chapter"} session created` });
    } catch {
      toast({ title: "Failed to create session", variant: "destructive" });
    } finally {
      setCreatingSession(false);
    }
  }

  // Send message with error handling
  async function handleSend() {
    if (!input.trim() || !activeSession || isStreaming) return;

    const userMessage = input.trim();
    setInput("");
    setStreaming(true);
    clearStreamContent();
    setError(null);

    // Reset textarea height
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
    }

    // Add user message optimistically
    const tempId = `temp-${Date.now()}-${Math.random().toString(36).slice(2)}`;
    addMessage({
      id: tempId,
      role: "user",
      content: userMessage,
      agent_type: null,
      citations: [],
      created_at: new Date().toISOString(),
    });

    let streamFailed = false;

    try {
      await sendMessageStream(
        activeSession.id,
        userMessage,
        (chunk: StreamChunk) => {
          switch (chunk.type) {
            case "token":
              appendStreamContent(chunk.content);
              break;
            case "agent_switch":
              setActiveAgent(chunk.content);
              break;
            case "citation":
              break;
            case "complete":
              break;
            case "error":
              setError(chunk.content);
              break;
          }
        },
        (err) => {
          streamFailed = true;
          setError("Connection lost. Please try again.");
        },
      );
    } catch {
      streamFailed = true;
      setError("Failed to send message. Please try again.");
    }

    // Add complete assistant message
    const finalContent = useChatStore.getState().streamingContent;
    if (finalContent) {
      addMessage({
        id: `resp-${Date.now()}-${Math.random().toString(36).slice(2)}`,
        role: "assistant",
        content: finalContent,
        agent_type: activeAgent,
        citations: [],
        created_at: new Date().toISOString(),
      });
    } else if (streamFailed) {
      addMessage({
        id: `err-${Date.now()}`,
        role: "assistant",
        content: "⚠️ Something went wrong. Please try sending your message again.",
        agent_type: null,
        citations: [],
        created_at: new Date().toISOString(),
      });
    }
    clearStreamContent();
    setStreaming(false);
  }

  // Handle Enter key
  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  // Retry last message
  function handleRetry() {
    const lastUserMsg = [...messages].reverse().find((m) => m.role === "user");
    if (lastUserMsg) {
      const newMessages = messages.filter((m) => !m.id.startsWith("err-"));
      setMessages(newMessages);
      setInput(lastUserMsg.content);
    }
    setError(null);
  }

  return (
    <div className="flex h-[calc(100vh-3.5rem)] lg:h-screen">
      {/* Session List Sidebar */}
      <div
        className={`${
          showSessions ? "flex" : "hidden"
        } w-80 border-r bg-card flex-col transition-all`}
      >
        <div className="border-b p-4">
          <h2 className="font-semibold mb-3">Sessions</h2>
          <div className="flex gap-2">
            <Button
              size="sm"
              disabled={creatingSession}
              onClick={() => handleNewSession("learn")}
              className="flex-1 text-xs"
            >
              {creatingSession ? "Creating..." : "💡 Learn Mode"}
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={creatingSession}
              onClick={() => handleNewSession("chapter")}
              className="flex-1 text-xs"
            >
              📚 Chapter Mode
            </Button>
          </div>
        </div>

        <div className="flex-1 overflow-auto p-2 space-y-1">
          {sessionsLoading ? (
            <div className="space-y-2 p-2">
              {[1, 2, 3, 4, 5].map((i) => (
                <div key={i} className="h-14 rounded-lg bg-muted animate-pulse" />
              ))}
            </div>
          ) : sessions.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-32 text-center p-4">
              <p className="text-sm text-muted-foreground">
                No sessions yet. Create one to start learning!
              </p>
            </div>
          ) : (
            sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => loadSession(s)}
                className={`w-full text-left rounded-lg p-3 text-sm hover:bg-accent transition-colors ${
                  activeSession?.id === s.id
                    ? "bg-accent border border-primary/30"
                    : ""
                }`}
              >
                <p className="font-medium truncate">{s.title}</p>
                <p className="text-xs text-muted-foreground mt-1">
                  {s.mode === "chapter" ? "📚" : "💡"} {s.status} ·{" "}
                  {formatDate(s.updated_at)}
                </p>
              </button>
            ))
          )}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Chat Header */}
        <div className="flex items-center gap-3 border-b px-4 h-14 shrink-0">
          <button
            onClick={() => setShowSessions(!showSessions)}
            className="text-muted-foreground hover:text-foreground p-1 rounded-md hover:bg-accent transition-colors"
            aria-label="Toggle sessions panel"
          >
            {showSessions ? "◀" : "☰"}
          </button>
          {activeSession ? (
            <div className="flex items-center gap-2 min-w-0">
              <h3 className="font-medium truncate">{activeSession.title}</h3>
              {isStreaming && (
                <span className="shrink-0 text-xs rounded-full bg-primary/10 text-primary px-2 py-0.5 animate-pulse">
                  🤖 {activeAgent.replace("_", " ")}
                </span>
              )}
              {!isStreaming && activeAgent !== "supervisor" && (
                <span className="shrink-0 text-xs text-muted-foreground rounded-full bg-muted px-2 py-0.5">
                  🤖 {activeAgent.replace("_", " ")}
                </span>
              )}
            </div>
          ) : (
            <h3 className="text-muted-foreground">
              Select or create a session
            </h3>
          )}
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-auto p-4 space-y-4">
          {!activeSession ? (
            <div className="flex flex-col items-center justify-center h-full gap-6">
              <div className="text-7xl">🧠</div>
              <div className="text-center space-y-2">
                <h2 className="text-2xl font-bold">Ready to learn?</h2>
                <p className="text-muted-foreground max-w-md">
                  Start a Learn Mode session for free exploration, or a
                  Chapter Mode session for structured learning with 19 AI agents.
                </p>
              </div>
              <div className="flex gap-3">
                <Button
                  size="lg"
                  disabled={creatingSession}
                  onClick={() => handleNewSession("learn")}
                >
                  💡 Start Learn Mode
                </Button>
                <Button
                  size="lg"
                  variant="outline"
                  disabled={creatingSession}
                  onClick={() => handleNewSession("chapter")}
                >
                  📚 Start Chapter Mode
                </Button>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-4 text-xs text-muted-foreground max-w-lg">
                {[
                  "Explain quantum physics",
                  "Help me solve this math problem",
                  "Quiz me on the French Revolution",
                  "Summarize photosynthesis",
                  "Write a Python function for...",
                  "Compare mitosis and meiosis",
                ].map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => {
                      handleNewSession("learn");
                      setInput(prompt);
                    }}
                    className="rounded-lg border p-3 text-left hover:bg-accent hover:border-primary/30 transition-colors"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : messagesLoading ? (
            <div className="flex flex-col items-center justify-center h-full gap-3">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
              <p className="text-sm text-muted-foreground">Loading messages...</p>
            </div>
          ) : (
            <>
              {messages.length === 0 && !isStreaming && (
                <div className="flex flex-col items-center justify-center h-full gap-3 text-center">
                  <div className="text-4xl">✨</div>
                  <h3 className="font-semibold">Session started!</h3>
                  <p className="text-sm text-muted-foreground max-w-md">
                    Ask anything to begin your learning journey.
                    Our agents will collaborate to give you the best response.
                  </p>
                </div>
              )}

              {messages
                .filter((m) => m.role !== "system")
                .map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex ${
                      msg.role === "user" ? "justify-end" : "justify-start"
                    }`}
                  >
                    <div
                      className={`max-w-[80%] lg:max-w-[70%] rounded-2xl px-4 py-3 ${
                        msg.role === "user"
                          ? "bg-primary text-primary-foreground"
                          : msg.id.startsWith("err-")
                            ? "bg-destructive/10 border border-destructive/20"
                            : "bg-muted"
                      }`}
                    >
                      {msg.agent_type && msg.role === "assistant" && (
                        <p className="text-xs font-medium text-muted-foreground mb-1">
                          🤖 {msg.agent_type.replace("_", " ")}
                        </p>
                      )}
                      <div className="prose-chat text-sm">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {msg.content}
                        </ReactMarkdown>
                      </div>
                    </div>
                  </div>
                ))}

              {isStreaming && streamingContent && (
                <div className="flex justify-start">
                  <div className="max-w-[80%] lg:max-w-[70%] rounded-2xl px-4 py-3 bg-muted">
                    <p className="text-xs font-medium text-muted-foreground mb-1">
                      🤖 {activeAgent.replace("_", " ")}
                    </p>
                    <div className="prose-chat text-sm">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {streamingContent}
                      </ReactMarkdown>
                      <span className="inline-block w-2 h-4 bg-foreground animate-pulse ml-0.5" />
                    </div>
                  </div>
                </div>
              )}

              {isStreaming && !streamingContent && (
                <div className="flex justify-start">
                  <div className="rounded-2xl px-4 py-3 bg-muted">
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <div className="flex gap-1">
                        <span className="h-2 w-2 rounded-full bg-primary animate-bounce" style={{ animationDelay: "0ms" }} />
                        <span className="h-2 w-2 rounded-full bg-primary animate-bounce" style={{ animationDelay: "150ms" }} />
                        <span className="h-2 w-2 rounded-full bg-primary animate-bounce" style={{ animationDelay: "300ms" }} />
                      </div>
                      <span>{activeAgent === "supervisor" ? "Routing to best agent..." : `${activeAgent.replace("_", " ")} is thinking...`}</span>
                    </div>
                  </div>
                </div>
              )}

              {error && !isStreaming && (
                <div className="flex justify-center">
                  <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm flex items-center gap-3">
                    <span className="text-destructive">⚠️ {error}</span>
                    <Button size="sm" variant="outline" onClick={handleRetry}>
                      Retry
                    </Button>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input Area */}
        {activeSession && (
          <div className="border-t p-4 shrink-0">
            <div className="flex gap-2 items-end max-w-4xl mx-auto">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={1}
                placeholder="Ask anything... (Shift+Enter for new line)"
                disabled={isStreaming}
                className="flex-1 resize-none rounded-xl border bg-background px-4 py-3 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50 transition-colors"
                style={{ maxHeight: "120px" }}
                onInput={(e) => {
                  const target = e.target as HTMLTextAreaElement;
                  target.style.height = "auto";
                  target.style.height = `${Math.min(target.scrollHeight, 120)}px`;
                }}
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || isStreaming}
                className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-all active:scale-95 shrink-0"
                aria-label="Send message"
              >
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M8 14V2M8 2L3 7M8 2L13 7" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </button>
            </div>
            <p className="text-xs text-muted-foreground text-center mt-2">
              AI can make mistakes. Review important information.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
