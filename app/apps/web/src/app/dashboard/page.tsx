"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuthStore } from "@/lib/store";
import { listSessions, getProgressSummary, type Session, type ProgressSummary } from "@/lib/api";
import { formatDuration, formatDate } from "@/lib/utils";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [progress, setProgress] = useState<ProgressSummary | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      listSessions().catch(() => []),
      getProgressSummary().catch(() => null),
    ]).then(([s, p]) => {
      setSessions(s);
      setProgress(p);
      setLoading(false);
    });
  }, []);

  return (
    <div className="p-6 lg:p-8 space-y-8">
      {/* Welcome Header */}
      <div>
        <h1 className="text-3xl font-bold">
          Welcome back, {user?.full_name?.split(" ")[0] || user?.username} 👋
        </h1>
        <p className="mt-1 text-muted-foreground">
          {user?.grade
            ? `Class ${user.grade} — Let's continue your learning journey`
            : "Ready to learn something new today?"}
        </p>
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <QuickAction
          href="/dashboard/chat"
          icon="💬"
          title="Start Learning"
          description="Open a new AI-powered session"
          primary
        />
        <QuickAction
          href="/dashboard/chapters"
          icon="📚"
          title="My Chapters"
          description="Continue structured learning"
        />
        <QuickAction
          href="/dashboard/documents"
          icon="📄"
          title="Upload Document"
          description="Add textbooks and notes"
        />
        <QuickAction
          href="/dashboard/practice"
          icon="🎯"
          title="Practice"
          description="Test your knowledge"
        />
      </div>

      {/* Stats Grid */}
      {progress && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Concepts Studied"
            value={progress.total_concepts}
            icon="🧠"
          />
          <StatCard
            label="Overall Mastery"
            value={`${progress.overall_mastery_percentage}%`}
            icon="🎯"
          />
          <StatCard
            label="Due for Review"
            value={progress.concepts_due_for_review}
            icon="🔄"
            alert={progress.concepts_due_for_review > 0}
          />
          <StatCard
            label="Study Time"
            value={formatDuration(progress.total_study_time_seconds)}
            icon="⏱️"
          />
        </div>
      )}

      {/* Recent Sessions */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">Recent Sessions</h2>
          <Link
            href="/dashboard/chat"
            className="text-sm text-primary hover:underline"
          >
            View all →
          </Link>
        </div>

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-20 rounded-lg border bg-card animate-pulse"
              />
            ))}
          </div>
        ) : sessions.length === 0 ? (
          <div className="rounded-lg border bg-card p-8 text-center">
            <p className="text-muted-foreground">
              No sessions yet. Start your first AI-powered learning session!
            </p>
            <Link
              href="/dashboard/chat"
              className="mt-4 inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground"
            >
              Start Learning
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {sessions.slice(0, 5).map((session) => (
              <Link
                key={session.id}
                href={`/dashboard/chat?session=${session.id}`}
                className="flex items-center justify-between rounded-lg border bg-card p-4 hover:border-primary transition-colors"
              >
                <div>
                  <p className="font-medium">{session.title}</p>
                  <p className="text-sm text-muted-foreground">
                    {session.mode === "chapter" ? "📚 Chapter Mode" : "💡 Learn Mode"}
                    {" · "}
                    {session.status}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-sm text-muted-foreground">
                    {formatDate(session.updated_at)}
                  </p>
                  {session.total_time_seconds > 0 && (
                    <p className="text-xs text-muted-foreground">
                      {formatDuration(session.total_time_seconds)}
                    </p>
                  )}
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function QuickAction({
  href,
  icon,
  title,
  description,
  primary,
}: {
  href: string;
  icon: string;
  title: string;
  description: string;
  primary?: boolean;
}) {
  return (
    <Link
      href={href}
      className={`rounded-xl border p-5 transition-all hover:shadow-md ${
        primary
          ? "border-primary bg-primary/5 hover:bg-primary/10"
          : "bg-card hover:border-primary"
      }`}
    >
      <div className="text-2xl mb-2">{icon}</div>
      <h3 className="font-semibold">{title}</h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </Link>
  );
}

function StatCard({
  label,
  value,
  icon,
  alert,
}: {
  label: string;
  value: string | number;
  icon: string;
  alert?: boolean;
}) {
  return (
    <div className="rounded-xl border bg-card p-5">
      <div className="flex items-center justify-between">
        <span className="text-2xl">{icon}</span>
        {alert && (
          <span className="flex h-2 w-2 rounded-full bg-destructive animate-pulse-soft" />
        )}
      </div>
      <p className="mt-3 text-2xl font-bold">{value}</p>
      <p className="text-sm text-muted-foreground">{label}</p>
    </div>
  );
}
