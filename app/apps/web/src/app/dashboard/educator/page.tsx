"use client";

import { useEffect, useState } from "react";
import { getEducatorDashboard } from "@/lib/api";
import Link from "next/link";

export default function EducatorDashboardPage() {
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getEducatorDashboard()
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const tools = [
    {
      href: "/dashboard/educator/lesson-plans",
      icon: "📋",
      title: "Lesson Plan Generator",
      description:
        "AI-generated lesson plans aligned with CBSE/NCERT curriculum. Includes learning objectives, activities, and assessments.",
      agent: "Lesson Plan Agent",
    },
    {
      href: "/dashboard/educator/content",
      icon: "📚",
      title: "Content Curation",
      description:
        "Curate and organize learning materials by topic, grade, and difficulty. AI suggests optimal resources.",
      agent: "Content Curator Agent",
    },
    {
      href: "/dashboard/educator/assessments",
      icon: "📝",
      title: "Assessment Builder",
      description:
        "Generate assessments with varied question types following Bloom's Taxonomy. Auto-aligned to learning objectives.",
      agent: "Assessment Generator Agent",
    },
    {
      href: "/dashboard/educator/grading",
      icon: "✅",
      title: "AI Grading Assistant",
      description:
        "Grade student submissions with AI-powered rubric evaluation, detailed feedback, and score justification.",
      agent: "Grading Agent",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Stats */}
      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 rounded-xl border bg-card animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard icon="📋" value={String(data?.lesson_plans_count ?? 0)} label="Lesson Plans" />
          <StatCard icon="📝" value={String(data?.assessments_count ?? 0)} label="Assessments" />
          <StatCard icon="👤" value={String(data?.students_count ?? 0)} label="Students" />
          <StatCard icon="✅" value={String(data?.submissions_graded ?? 0)} label="Graded" />
        </div>
      )}

      {/* Tools Grid */}
      <div className="grid gap-4 md:grid-cols-2">
        {tools.map((tool) => (
          <Link
            key={tool.href}
            href={tool.href}
            className="rounded-xl border bg-card p-6 hover:border-primary transition-colors group"
          >
            <div className="text-3xl mb-3">{tool.icon}</div>
            <h3 className="font-semibold text-lg mb-1 group-hover:text-primary transition-colors">
              {tool.title}
            </h3>
            <p className="text-sm text-muted-foreground mb-3">
              {tool.description}
            </p>
            <p className="text-xs text-primary/60">Powered by {tool.agent}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}

function StatCard({
  icon,
  value,
  label,
}: {
  icon: string;
  value: string;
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
