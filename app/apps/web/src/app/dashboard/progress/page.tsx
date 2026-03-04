"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getProgressSummary, type ProgressSummary } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";

export default function ProgressPage() {
  const { toast } = useToast();
  const [progress, setProgress] = useState<ProgressSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  async function loadProgress() {
    setLoading(true);
    setError(false);
    try {
      const data = await getProgressSummary();
      setProgress(data);
    } catch {
      setError(true);
      toast({ title: "Failed to load progress data", variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProgress();
  }, []);

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Learning Progress</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Track your mastery, review schedule, and study analytics
        </p>
      </div>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-xl border bg-card animate-pulse" />
          ))}
        </div>
      ) : progress ? (
        <>
          {/* Stats */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <StatCard
              icon="🧠"
              value={progress.total_concepts}
              label="Concepts Studied"
            />
            <StatCard
              icon="🎯"
              value={`${progress.overall_mastery_percentage}%`}
              label="Overall Mastery"
            />
            <StatCard
              icon="🔄"
              value={progress.concepts_due_for_review}
              label="Due for Review"
            />
            <StatCard
              icon="📊"
              value={`${Math.round(progress.average_confidence * 100)}%`}
              label="Avg Confidence"
            />
          </div>

          {/* Mastery Distribution */}
          <div className="rounded-xl border bg-card p-6">
            <h3 className="font-semibold mb-4">Mastery Distribution</h3>
            <div className="space-y-3">
              {Object.entries(progress.mastery_distribution).map(
                ([level, count]) => (
                  <div key={level} className="flex items-center gap-3">
                    <span className="w-24 text-sm capitalize">
                      {level.replace("_", " ")}
                    </span>
                    <div className="flex-1 h-3 bg-muted rounded-full overflow-hidden">
                      <div
                        className="h-full bg-primary rounded-full transition-all"
                        style={{
                          width: `${
                            progress.total_concepts > 0
                              ? (count / progress.total_concepts) * 100
                              : 0
                          }%`,
                        }}
                      />
                    </div>
                    <span className="w-8 text-right text-sm text-muted-foreground">
                      {count}
                    </span>
                  </div>
                ),
              )}
            </div>
          </div>

          {/* Subject Breakdown */}
          {Object.keys(progress.subject_breakdown).length > 0 && (
            <div className="rounded-xl border bg-card p-6">
              <h3 className="font-semibold mb-4">Subject Breakdown</h3>
              <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                {Object.entries(progress.subject_breakdown).map(
                  ([subject, data]) => (
                    <div key={subject} className="rounded-lg border p-4">
                      <h4 className="font-medium">{subject}</h4>
                      <p className="text-sm text-muted-foreground mt-1">
                        {data.concept_count} concepts ·{" "}
                        {Math.round(data.avg_confidence * 100)}% confidence
                      </p>
                    </div>
                  ),
                )}
              </div>
            </div>
          )}
        </>
      ) : error ? (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">⚠️</div>
          <h3 className="text-lg font-semibold mb-2">Failed to load progress</h3>
          <p className="text-muted-foreground mb-4">
            Something went wrong while loading your progress data.
          </p>
          <Button onClick={loadProgress}>Try Again</Button>
        </div>
      ) : (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">📈</div>
          <h3 className="text-lg font-semibold mb-2">No progress data yet</h3>
          <p className="text-muted-foreground mb-4">
            Complete practice problems and learning sessions to see your
            progress analytics here.
          </p>
          <div className="flex justify-center gap-3">
            <Link href="/dashboard/chat">
              <Button>💬 Start Learning</Button>
            </Link>
            <Link href="/dashboard/practice">
              <Button variant="outline">🎯 Practice</Button>
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({
  icon,
  value,
  label,
}: {
  icon: string;
  value: string | number;
  label: string;
}) {
  return (
    <div className="rounded-xl border bg-card p-5">
      <div className="text-2xl mb-2">{icon}</div>
      <p className="text-2xl font-bold">{value}</p>
      <p className="text-sm text-muted-foreground">{label}</p>
    </div>
  );
}
