"use client";

import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useAuthStore, useChatStore } from "@/lib/store";
import {
  createSession,
  listSessions,
  listMessages,
  sendMessageStream,
  type Session,
  type StreamChunk,
} from "@/lib/api";
import { formatDate } from "@/lib/utils";

export default function ChatPage() {
  const user = useAuthStore((s) => s.user);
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
  const [input, setInput] = useState("");
  const [showSessions, setShowSessions] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Load sessions
  useEffect(() => {
    listSessions().then(setSessions).catch(() => {});
  }, []);

  // Auto-scroll on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Load session messages
  async function loadSession(session: Session) {
    setActiveSession(session);
    setShowSessions(false);
    try {
      const msgs = await listMessages(session.id);
      setMessages(msgs);
    } catch {
      setMessages([]);
    }
  }

  // Create new session
  async function handleNewSession(mode: "chapter" | "learn") {
    try {
      const session = await createSession(
        mode,
        mode === "learn" ? "Explore Mode" : "Chapter Session",
      );
      setActiveSession(session);
      setMessages([]);
      setShowSessions(false);
      setSessions((prev) => [session, ...prev]);
    } catch (err: any) {
      console.error("Failed to create session:", err);
    }
  }

  // Send message
  async function handleSend() {
    if (!input.trim() || !activeSession || isStreaming) return;

    const userMessage = input.trim();
    setInput("");
    setStreaming(true);
    clearStreamContent();

    // Add user message optimistically
    addMessage({
      id: `temp-${Date.now()}`,
      role: "user",
      content: userMessage,
      agent_type: null,
      citations: [],
      created_at: new Date().toISOString(),
    });

    // Stream response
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
            // TODO: Display citations in UI
            break;
          case "complete":
            // Finalize — add complete message
            break;
          case "error":
            console.error("Stream error:", chunk.content);
            break;
        }
      },
      (error) => {
        console.error("Stream failed:", error);
      },
    );

    // Add complete assistant message
    const finalContent = useChatStore.getState().streamingContent;
    if (finalContent) {
      addMessage({
        id: `resp-${Date.now()}`,
        role: "assistant",
        content: finalContent,
        agent_type: activeAgent,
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

  return (
    <div className="flex h-[calc(100vh-0px)]">
      {/* Session List Sidebar */}
      {showSessions && (
        <div className="w-80 border-r bg-card flex flex-col">
          <div className="border-b p-4">
            <h2 className="font-semibold mb-3">Sessions</h2>
            <div className="flex gap-2">
              <button
                onClick={() => handleNewSession("learn")}
                className="flex-1 h-9 rounded-md bg-primary text-xs font-medium text-primary-foreground hover:bg-primary/90"
              >
                💡 Learn Mode
              </button>
              <button
                onClick={() => handleNewSession("chapter")}
                className="flex-1 h-9 rounded-md border text-xs font-medium hover:bg-accent"
              >
                📚 Chapter Mode
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-auto p-2 space-y-1">
            {sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => loadSession(s)}
                className={`w-full text-left rounded-lg p-3 text-sm hover:bg-accent transition-colors ${
                  activeSession?.id === s.id ? "bg-accent" : ""
                }`}
              >
                <p className="font-medium truncate">{s.title}</p>
                <p className="text-xs text-muted-foreground mt-1">
                  {s.mode === "chapter" ? "📚" : "💡"} {s.status} ·{" "}
                  {formatDate(s.updated_at)}
                </p>
              </button>
            ))}
            {sessions.length === 0 && (
              <p className="text-center text-sm text-muted-foreground p-4">
                No sessions yet
              </p>
            )}
          </div>
        </div>
      )}

      {/* Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Chat Header */}
        <div className="flex items-center gap-3 border-b px-4 h-14">
          <button
            onClick={() => setShowSessions(!showSessions)}
            className="text-muted-foreground hover:text-foreground lg:hidden"
          >
            ☰
          </button>
          {activeSession ? (
            <>
              <h3 className="font-medium">{activeSession.title}</h3>
              <span className="text-xs text-muted-foreground rounded-full bg-muted px-2 py-0.5">
                {activeAgent !== "supervisor"
                  ? `🤖 ${activeAgent.replace("_", " ")}`
                  : "👑 Supervisor"}
              </span>
            </>
          ) : (
            <h3 className="text-muted-foreground">
              Select or create a session
            </h3>
          )}
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-auto p-4 space-y-4">
          {!activeSession ? (
            <div className="flex flex-col items-center justify-center h-full gap-4">
              <div className="text-6xl">🧠</div>
              <h2 className="text-xl font-semibold">
                Ready to learn?
              </h2>
              <p className="text-muted-foreground text-center max-w-md">
                Start a Learn Mode session for free exploration, or a
                Chapter Mode session for structured learning.
              </p>
              <div className="flex gap-3">
                <button
                  onClick={() => handleNewSession("learn")}
                  className="h-10 rounded-md bg-primary px-6 text-sm font-medium text-primary-foreground"
                >
                  💡 Start Learn Mode
                </button>
                <button
                  onClick={() => handleNewSession("chapter")}
                  className="h-10 rounded-md border px-6 text-sm font-medium hover:bg-accent"
                >
                  📚 Start Chapter Mode
                </button>
              </div>
            </div>
          ) : (
            <>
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
                      className={`max-w-[75%] rounded-2xl px-4 py-3 ${
                        msg.role === "user"
                          ? "bg-primary text-primary-foreground"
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

              {/* Streaming indicator */}
              {isStreaming && streamingContent && (
                <div className="flex justify-start">
                  <div className="max-w-[75%] rounded-2xl px-4 py-3 bg-muted">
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
                        <span className="h-2 w-2 rounded-full bg-foreground animate-bounce" style={{ animationDelay: "0ms" }} />
                        <span className="h-2 w-2 rounded-full bg-foreground animate-bounce" style={{ animationDelay: "150ms" }} />
                        <span className="h-2 w-2 rounded-full bg-foreground animate-bounce" style={{ animationDelay: "300ms" }} />
                      </div>
                      <span>Thinking...</span>
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input Area */}
        {activeSession && (
          <div className="border-t p-4">
            <div className="flex gap-2 items-end max-w-4xl mx-auto">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={1}
                placeholder="Ask anything... (Shift+Enter for new line)"
                disabled={isStreaming}
                className="flex-1 resize-none rounded-xl border bg-background px-4 py-3 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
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
                className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
              >
                ↑
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
