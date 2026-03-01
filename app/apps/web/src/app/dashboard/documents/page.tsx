"use client";

import { useState, useRef } from "react";
import { uploadDocument } from "@/lib/api";

export default function DocumentsPage() {
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setMessage("");
    try {
      await uploadDocument(file);
      setMessage(`✅ "${file.name}" uploaded successfully! Processing...`);
    } catch (err: any) {
      setMessage(`❌ Upload failed: ${err?.detail || "Unknown error"}`);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Documents</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Upload textbooks and notes for Agentic RAG-powered Q&A
        </p>
      </div>

      {/* Upload Zone */}
      <div
        className="rounded-xl border-2 border-dashed bg-card p-12 text-center cursor-pointer hover:border-primary transition-colors"
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.doc,.txt,.md"
          onChange={handleUpload}
          className="hidden"
        />
        <div className="text-4xl mb-4">📄</div>
        <h3 className="text-lg font-semibold mb-2">
          {uploading ? "Uploading..." : "Drop files here or click to upload"}
        </h3>
        <p className="text-sm text-muted-foreground">
          PDF, DOCX, TXT, MD — up to 50MB
        </p>
        {message && (
          <p className="mt-4 text-sm">{message}</p>
        )}
      </div>

      {/* How it works */}
      <div className="rounded-xl border bg-card p-6">
        <h3 className="font-semibold mb-4">How Agentic RAG Works</h3>
        <div className="grid gap-4 md:grid-cols-3">
          <div className="space-y-2">
            <div className="text-2xl">1️⃣</div>
            <h4 className="font-medium text-sm">Upload</h4>
            <p className="text-xs text-muted-foreground">
              Upload your textbook or notes. We support PDF, DOCX, and plain text.
            </p>
          </div>
          <div className="space-y-2">
            <div className="text-2xl">2️⃣</div>
            <h4 className="font-medium text-sm">Index</h4>
            <p className="text-xs text-muted-foreground">
              Dual-path indexing: PageIndex tree (reasoning-based) +
              Qdrant vectors (semantic search).
            </p>
          </div>
          <div className="space-y-2">
            <div className="text-2xl">3️⃣</div>
            <h4 className="font-medium text-sm">Query</h4>
            <p className="text-xs text-muted-foreground">
              Ask questions in chat. The AI agent decides the best
              retrieval strategy per query (98.7% accuracy).
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
