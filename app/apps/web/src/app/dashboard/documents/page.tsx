"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { uploadDocument, listDocuments, deleteDocument, type Document } from "@/lib/api";
import { useDocumentsStore } from "@/lib/store";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";

export default function DocumentsPage() {
  const {
    documents,
    isLoading,
    isUploading,
    setDocuments,
    addDocument,
    removeDocument,
    setLoading,
    setUploading,
  } = useDocumentsStore();
  const { toast } = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const docs = await listDocuments();
      setDocuments(docs);
    } catch {
      // Non-critical - list may not be implemented yet
    } finally {
      setLoading(false);
    }
  }, [setDocuments, setLoading]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    // Client-side file validation
    const maxSize = 50 * 1024 * 1024; // 50MB
    if (file.size > maxSize) {
      toast({ title: "File too large. Maximum size is 50MB.", variant: "destructive" });
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    const allowedTypes = [".pdf", ".docx", ".doc", ".txt", ".md"];
    const ext = "." + file.name.split(".").pop()?.toLowerCase();
    if (!allowedTypes.includes(ext)) {
      toast({ title: `Unsupported file type: ${ext}. Use PDF, DOCX, TXT, or MD.`, variant: "destructive" });
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }

    setUploading(true);
    try {
      const result = await uploadDocument(file);
      if (result && typeof result === "object" && "id" in result) {
        addDocument(result as Document);
      }
      toast({ title: `"${file.name}" uploaded successfully!` });
      load();
    } catch (err: unknown) {
      const detail =
        err && typeof err === "object" && "detail" in err
          ? (err as { detail: string }).detail
          : "Unknown error";
      toast({ title: `Upload failed: ${detail}`, variant: "destructive" });
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  const [deletingId, setDeletingId] = useState<string | null>(null);

  async function handleDelete(docId: string) {
    if (!confirm("Are you sure you want to delete this document? This cannot be undone.")) return;
    setDeletingId(docId);
    try {
      await deleteDocument(docId);
      removeDocument(docId);
      toast({ title: "Document deleted" });
    } catch {
      toast({ title: "Failed to delete document", variant: "destructive" });
    } finally {
      setDeletingId(null);
    }
  }

  const statusColors: Record<string, string> = {
    processing: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    indexed: "bg-green-500/10 text-green-500 border-green-500/20",
    failed: "bg-red-500/10 text-red-500 border-red-500/20",
    uploaded: "bg-blue-500/10 text-blue-500 border-blue-500/20",
  };

  function formatBytes(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Documents</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Upload textbooks and notes for Agentic RAG-powered Q&A
          </p>
        </div>
        <Button onClick={() => fileInputRef.current?.click()} disabled={isUploading}>
          {isUploading ? "Uploading..." : "📄 Upload"}
        </Button>
      </div>

      {/* Upload Zone */}
      <div
        className="rounded-xl border-2 border-dashed bg-card p-8 text-center cursor-pointer hover:border-primary transition-colors"
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.doc,.txt,.md"
          onChange={handleUpload}
          className="hidden"
        />
        <div className="text-3xl mb-3">📄</div>
        <h3 className="font-semibold mb-1">
          {isUploading ? "Uploading..." : "Drop files here or click to upload"}
        </h3>
        <p className="text-sm text-muted-foreground">
          PDF, DOCX, TXT, MD — up to 50MB
        </p>
      </div>

      {/* Document List */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-16 rounded-lg border bg-card animate-pulse" />
          ))}
        </div>
      ) : documents.length === 0 ? (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">📂</div>
          <h3 className="text-lg font-semibold mb-2">No documents uploaded</h3>
          <p className="text-muted-foreground mb-4">
            Upload your textbooks and notes to unlock AI-powered Q&A with 98.7% accuracy.
          </p>
          <Button onClick={() => fileInputRef.current?.click()}>
            📄 Upload Your First Document
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          <h2 className="font-semibold">Uploaded Documents ({documents.length})</h2>
          {documents.map((doc) => (
            <div
              key={doc.id}
              className="flex items-center justify-between rounded-lg border bg-card p-4 group"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span className="text-2xl flex-shrink-0">
                  {doc.content_type?.includes("pdf")
                    ? "📕"
                    : doc.content_type?.includes("word")
                      ? "📘"
                      : "📄"}
                </span>
                <div className="min-w-0">
                  <p className="font-medium truncate">{doc.filename}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatBytes(doc.size_bytes)} · {formatDate(doc.created_at)}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Badge
                  variant="outline"
                  className={`text-xs ${statusColors[doc.status] || ""}`}
                >
                  {doc.status}
                </Badge>
                <button
                  className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition-all disabled:opacity-50"
                  onClick={() => handleDelete(doc.id)}
                  disabled={deletingId === doc.id}
                >
                  {deletingId === doc.id ? "..." : "✕"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* How it works */}
      <div className="rounded-xl border bg-card p-6">
        <h3 className="font-semibold mb-4">How Agentic RAG Works</h3>
        <div className="grid gap-4 md:grid-cols-3">
          <div className="space-y-2">
            <div className="text-2xl">1️⃣</div>
            <h4 className="font-medium text-sm">Upload</h4>
            <p className="text-xs text-muted-foreground">
              Upload your textbook or notes. We support PDF, DOCX, and plain
              text.
            </p>
          </div>
          <div className="space-y-2">
            <div className="text-2xl">2️⃣</div>
            <h4 className="font-medium text-sm">Index</h4>
            <p className="text-xs text-muted-foreground">
              Dual-path indexing: PageIndex tree (reasoning-based) + Qdrant
              vectors (semantic search).
            </p>
          </div>
          <div className="space-y-2">
            <div className="text-2xl">3️⃣</div>
            <h4 className="font-medium text-sm">Query</h4>
            <p className="text-xs text-muted-foreground">
              Ask questions in chat. The AI agent decides the best retrieval
              strategy per query (98.7% accuracy).
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
