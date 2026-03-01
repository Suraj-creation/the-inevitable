"use client";

export default function PracticePage() {
  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Practice</h1>
        <p className="text-muted-foreground text-sm mt-1">
          AI-generated practice problems calibrated to your mastery level
        </p>
      </div>

      <div className="rounded-xl border bg-card p-12 text-center">
        <div className="text-4xl mb-4">🎯</div>
        <h3 className="text-lg font-semibold mb-2">Ready to practice?</h3>
        <p className="text-muted-foreground max-w-md mx-auto mb-4">
          The Practice Mode Agent generates problems based on Bloom&apos;s
          Taxonomy, your current mastery level, and spaced-repetition scheduling.
          Ask for practice in any chat session to get started.
        </p>
        <div className="grid gap-3 md:grid-cols-3 max-w-xl mx-auto text-left">
          <div className="rounded-lg border p-3">
            <h4 className="font-medium text-sm">📊 Adaptive</h4>
            <p className="text-xs text-muted-foreground mt-1">
              Difficulty calibrated to your level
            </p>
          </div>
          <div className="rounded-lg border p-3">
            <h4 className="font-medium text-sm">🧮 Multi-format</h4>
            <p className="text-xs text-muted-foreground mt-1">
              MCQ, fill-in, short answer, numerical
            </p>
          </div>
          <div className="rounded-lg border p-3">
            <h4 className="font-medium text-sm">🔄 Targeted</h4>
            <p className="text-xs text-muted-foreground mt-1">
              Focuses on weak areas for remediation
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
