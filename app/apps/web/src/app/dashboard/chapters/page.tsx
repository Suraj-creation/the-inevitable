"use client";

import { useEffect, useState } from "react";
import { listChapters, type Chapter } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import Link from "next/link";

export default function ChaptersPage() {
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listChapters()
      .then(setChapters)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">My Chapters</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Structured learning with AI-generated roadmaps
          </p>
        </div>
        <Link
          href="/dashboard/chat"
          className="inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground"
        >
          + New Chapter
        </Link>
      </div>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 rounded-xl border bg-card animate-pulse" />
          ))}
        </div>
      ) : chapters.length === 0 ? (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">📚</div>
          <h3 className="text-lg font-semibold mb-2">No chapters yet</h3>
          <p className="text-muted-foreground mb-4">
            Create your first chapter and the To-Do List Agent will
            generate a structured learning roadmap for you.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {chapters.map((chapter) => (
            <div
              key={chapter.id}
              className="rounded-xl border bg-card p-5 hover:border-primary transition-colors"
            >
              <h3 className="font-semibold mb-2">{chapter.title}</h3>
              {chapter.description && (
                <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
                  {chapter.description}
                </p>
              )}
              {chapter.abstract_overview && (
                <p className="text-xs text-muted-foreground mb-3 line-clamp-3 italic">
                  {chapter.abstract_overview}
                </p>
              )}
              <div className="flex items-center justify-between text-xs text-muted-foreground">
                <span>{formatDate(chapter.created_at)}</span>
                <Link
                  href={`/dashboard/chat?chapter=${chapter.id}`}
                  className="text-primary hover:underline"
                >
                  Continue →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
