"use client";

import { useEffect, useState, useCallback } from "react";
import {
  getDueForReview,
  listProgressRecords,
  submitReview,
  type ProgressRecord,
} from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import Link from "next/link";
import { useToast } from "@/hooks/use-toast";

export default function RevisionPage() {
  const { toast } = useToast();
  const [dueItems, setDueItems] = useState<ProgressRecord[]>([]);
  const [allRecords, setAllRecords] = useState<ProgressRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState<"due" | "all">("due");
  const [currentIndex, setCurrentIndex] = useState(0);
  const [showAnswer, setShowAnswer] = useState(false);
  const [sessionActive, setSessionActive] = useState(false);
  const [rating, setRating] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [due, all] = await Promise.all([
        getDueForReview().catch(() => []),
        listProgressRecords().catch(() => []),
      ]);
      setDueItems(due);
      setAllRecords(all);
    } catch {
      toast({ title: "Failed to load revision data", variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    load();
  }, [load]);

  function startSession() {
    if (dueItems.length === 0) return;
    setCurrentIndex(0);
    setShowAnswer(false);
    setSessionActive(true);
  }

  async function handleRate(quality: number) {
    if (rating) return;
    const item = dueItems[currentIndex];
    if (!item) return;

    setRating(true);
    try {
      await submitReview(item.id, quality);
    } catch {
      toast({ title: "Failed to record review", variant: "destructive" });
    } finally {
      setRating(false);
    }

    // Move to next card
    setShowAnswer(false);
    if (currentIndex < dueItems.length - 1) {
      setCurrentIndex((i) => i + 1);
    } else {
      setSessionActive(false);
      toast({ title: "Revision session complete! 🎉" });
      load();
    }
  }

  const masteryColors: Record<string, string> = {
    not_started: "bg-zinc-500/10 text-zinc-400 border-zinc-500/20",
    beginner: "bg-red-500/10 text-red-500 border-red-500/20",
    developing: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    proficient: "bg-blue-500/10 text-blue-500 border-blue-500/20",
    mastered: "bg-green-500/10 text-green-500 border-green-500/20",
  };

  // ─── Active Revision Session ──────────────────────────────────
  if (sessionActive && dueItems[currentIndex]) {
    const item = dueItems[currentIndex];
    const progress = ((currentIndex + 1) / dueItems.length) * 100;

    return (
      <div className="p-6 lg:p-8 max-w-2xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setSessionActive(false)}
          >
            ← Exit
          </Button>
          <span className="text-sm text-muted-foreground">
            {currentIndex + 1} / {dueItems.length}
          </span>
        </div>

        <Progress value={progress} className="h-2" />

        <div className="rounded-xl border bg-card p-8 text-center space-y-6 min-h-[300px] flex flex-col justify-center">
          <Badge
            variant="outline"
            className={`mx-auto ${masteryColors[item.mastery_level] || ""}`}
          >
            {item.mastery_level.replace("_", " ")}
          </Badge>
          <div>
            <p className="text-sm text-muted-foreground mb-2">
              {item.subject}
            </p>
            <h2 className="text-2xl font-bold">{item.concept}</h2>
          </div>

          {!showAnswer ? (
            <div className="space-y-3">
              <p className="text-sm text-muted-foreground">
                Confidence: {Math.round(item.confidence_score * 100)}% ·
                Attempts: {item.total_attempts} ·
                Accuracy: {item.total_attempts > 0 ? Math.round((item.correct_attempts / item.total_attempts) * 100) : 0}%
              </p>
              <Button size="lg" onClick={() => setShowAnswer(true)}>
                Show Review
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-lg border bg-muted/50 p-4 text-sm text-left">
                <p className="font-medium mb-1">Review this concept:</p>
                <p className="text-muted-foreground">
                  You&apos;ve studied &quot;{item.concept}&quot; in {item.subject}.
                  Your current mastery is &quot;{item.mastery_level.replace("_", " ")}&quot;
                  with {Math.round(item.confidence_score * 100)}% confidence.
                  Next review interval: {item.review_interval_days} days.
                </p>
              </div>

              <p className="text-sm text-muted-foreground">
                How well do you remember this?
              </p>
              <div className="flex gap-2 justify-center">
                <Button
                  variant="outline"
                  className="border-red-500/30 hover:bg-red-500/10"
                  onClick={() => handleRate(1)}
                >
                  Again
                </Button>
                <Button
                  variant="outline"
                  className="border-amber-500/30 hover:bg-amber-500/10"
                  onClick={() => handleRate(3)}
                >
                  Hard
                </Button>
                <Button
                  variant="outline"
                  className="border-blue-500/30 hover:bg-blue-500/10"
                  onClick={() => handleRate(4)}
                >
                  Good
                </Button>
                <Button
                  variant="outline"
                  className="border-green-500/30 hover:bg-green-500/10"
                  onClick={() => handleRate(5)}
                >
                  Easy
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  // ─── Overview ─────────────────────────────────────────────────
  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Revision</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Spaced repetition powered by SM-2 algorithm
          </p>
        </div>
        {dueItems.length > 0 && (
          <Button onClick={startSession}>
            Start Review ({dueItems.length} due)
          </Button>
        )}
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border bg-card p-5">
          <div className="text-2xl mb-2">🔄</div>
          <p className="text-2xl font-bold">{dueItems.length}</p>
          <p className="text-sm text-muted-foreground">Due for Review</p>
        </div>
        <div className="rounded-xl border bg-card p-5">
          <div className="text-2xl mb-2">📚</div>
          <p className="text-2xl font-bold">{allRecords.length}</p>
          <p className="text-sm text-muted-foreground">Total Concepts</p>
        </div>
        <div className="rounded-xl border bg-card p-5">
          <div className="text-2xl mb-2">✅</div>
          <p className="text-2xl font-bold">
            {allRecords.filter((r) => r.mastery_level === "mastered").length}
          </p>
          <p className="text-sm text-muted-foreground">Mastered</p>
        </div>
        <div className="rounded-xl border bg-card p-5">
          <div className="text-2xl mb-2">📊</div>
          <p className="text-2xl font-bold">
            {allRecords.length > 0
              ? Math.round(
                  (allRecords.reduce((sum, r) => sum + r.confidence_score, 0) /
                    allRecords.length) *
                    100,
                )
              : 0}
            %
          </p>
          <p className="text-sm text-muted-foreground">Avg Confidence</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b pb-2">
        <button
          className={`px-3 py-1.5 text-sm rounded-md ${
            view === "due"
              ? "bg-primary text-primary-foreground"
              : "text-muted-foreground hover:text-foreground"
          }`}
          onClick={() => setView("due")}
        >
          Due ({dueItems.length})
        </button>
        <button
          className={`px-3 py-1.5 text-sm rounded-md ${
            view === "all"
              ? "bg-primary text-primary-foreground"
              : "text-muted-foreground hover:text-foreground"
          }`}
          onClick={() => setView("all")}
        >
          All Concepts ({allRecords.length})
        </button>
      </div>

      {/* List */}
      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-16 rounded-lg border bg-card animate-pulse" />
          ))}
        </div>
      ) : (view === "due" ? dueItems : allRecords).length === 0 ? (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">{view === "due" ? "✅" : "📚"}</div>
          <h3 className="text-lg font-semibold mb-2">
            {view === "due"
              ? "All caught up!"
              : "No concepts tracked yet"}
          </h3>
          <p className="text-muted-foreground max-w-md mx-auto">
            {view === "due"
              ? "You have no concepts due for review. Great job!"
              : "Complete practice problems and learning sessions to start tracking concepts."}
          </p>
          {view === "due" && allRecords.length > 0 && (
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => setView("all")}
            >
              View All Concepts
            </Button>
          )}
        </div>
      ) : (
        <div className="space-y-2">
          {(view === "due" ? dueItems : allRecords).map((record) => (
            <div
              key={record.id}
              className="flex items-center justify-between rounded-lg border bg-card p-4"
            >
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <p className="font-medium">{record.concept}</p>
                  <Badge
                    variant="outline"
                    className={`text-xs ${masteryColors[record.mastery_level] || ""}`}
                  >
                    {record.mastery_level.replace("_", " ")}
                  </Badge>
                </div>
                <p className="text-sm text-muted-foreground">
                  {record.subject} · {Math.round(record.confidence_score * 100)}%
                  confidence · {record.total_attempts} attempts
                </p>
              </div>
              <div className="text-right text-sm">
                {record.next_review_at && (
                  <p className="text-muted-foreground">
                    {new Date(record.next_review_at) <= new Date()
                      ? "Due now"
                      : `Due ${formatDate(record.next_review_at)}`}
                  </p>
                )}
                <p className="text-xs text-muted-foreground">
                  Interval: {record.review_interval_days}d
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
