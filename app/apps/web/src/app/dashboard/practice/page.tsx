"use client";

import { useEffect, useState, useCallback } from "react";
import {
  createPracticeSet,
  listPracticeSets,
  submitPracticeAnswer,
  type PracticeSet,
  type PracticeProblem,
} from "@/lib/api";
import { usePracticeStore } from "@/lib/store";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";

export default function PracticePage() {
  const {
    sets,
    activeSet,
    currentProblemIndex,
    isLoading,
    isGenerating,
    setSets,
    setActiveSet,
    setCurrentProblemIndex,
    nextProblem,
    addSet,
    setLoading,
    setGenerating,
  } = usePracticeStore();
  const { toast } = useToast();

  const [createOpen, setCreateOpen] = useState(false);
  const [concept, setConcept] = useState("");
  const [difficulty, setDifficulty] = useState("medium");
  const [numProblems, setNumProblems] = useState("5");

  // Answer state
  const [selectedAnswer, setSelectedAnswer] = useState("");
  const [freeAnswer, setFreeAnswer] = useState("");
  const [feedback, setFeedback] = useState<{
    correct: boolean;
    explanation: string;
  } | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadSets = useCallback(async () => {
    setLoading(true);
    try {
      const data = await listPracticeSets();
      setSets(data);
    } catch {
      toast({ title: "Failed to load practice sets", variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }, [setSets, setLoading, toast]);

  useEffect(() => {
    loadSets();
  }, [loadSets]);

  async function handleCreate() {
    if (!concept.trim()) return;
    setGenerating(true);
    try {
      const newSet = await createPracticeSet({
        concept,
        difficulty,
        num_problems: parseInt(numProblems),
      });
      addSet(newSet);
      setActiveSet(newSet);
      setCreateOpen(false);
      setConcept("");
      toast({ title: "Practice set generated!" });
    } catch {
      toast({ title: "Failed to generate practice", variant: "destructive" });
    } finally {
      setGenerating(false);
    }
  }

  async function handleSubmit() {
    if (!activeSet) return;
    const problem = activeSet.problems[currentProblemIndex];
    if (!problem) return;
    const answer = selectedAnswer || freeAnswer;
    if (!answer.trim()) return;

    setSubmitting(true);
    try {
      const result = await submitPracticeAnswer(
        activeSet.id,
        problem.id,
        answer,
      );
      setFeedback({ correct: result.correct, explanation: result.explanation });
    } catch {
      toast({ title: "Failed to submit answer", variant: "destructive" });
    } finally {
      setSubmitting(false);
    }
  }

  function handleNext() {
    setFeedback(null);
    setSelectedAnswer("");
    setFreeAnswer("");
    if (currentProblemIndex < (activeSet?.problems.length ?? 1) - 1) {
      nextProblem();
    } else {
      // Finished set
      setActiveSet(null);
      loadSets();
      toast({ title: "Practice set completed! 🎉" });
    }
  }

  const difficultyColors: Record<string, string> = {
    easy: "bg-green-500/10 text-green-500 border-green-500/20",
    medium: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    hard: "bg-red-500/10 text-red-500 border-red-500/20",
  };

  // ─── Active Practice Session ──────────────────────────────────
  if (activeSet) {
    const problem = activeSet.problems[currentProblemIndex];
    const progress =
      ((currentProblemIndex + (feedback ? 1 : 0)) / activeSet.problems.length) *
      100;

    return (
      <div className="p-6 lg:p-8 max-w-3xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setActiveSet(null);
              setFeedback(null);
              setSelectedAnswer("");
              setFreeAnswer("");
            }}
          >
            ← Exit
          </Button>
          <div className="flex items-center gap-3">
            <Badge variant="outline" className={difficultyColors[activeSet.difficulty] || ""}>
              {activeSet.difficulty}
            </Badge>
            <span className="text-sm text-muted-foreground">
              {currentProblemIndex + 1} / {activeSet.problems.length}
            </span>
          </div>
        </div>

        {/* Progress Bar */}
        <Progress value={progress} className="h-2" />

        {/* Problem Card */}
        {problem && (
          <div className="rounded-xl border bg-card p-6 space-y-6">
            <div className="flex items-center gap-2 mb-2">
              <Badge variant="outline" className="text-xs">
                {problem.bloom_level}
              </Badge>
              <span className="text-xs text-muted-foreground">
                {problem.concept}
              </span>
            </div>

            <h2 className="text-lg font-medium leading-relaxed">
              {problem.question}
            </h2>

            {/* MCQ Options */}
            {problem.options && problem.options.length > 0 ? (
              <div className="space-y-2">
                {problem.options.map((option, idx) => (
                  <button
                    key={idx}
                    disabled={!!feedback}
                    className={`w-full rounded-lg border p-3 text-left text-sm transition-colors ${
                      selectedAnswer === option
                        ? feedback
                          ? feedback.correct
                            ? "border-green-500 bg-green-500/10"
                            : "border-red-500 bg-red-500/10"
                          : "border-primary bg-primary/5"
                        : feedback && option === problem.answer
                          ? "border-green-500 bg-green-500/10"
                          : "hover:border-muted-foreground/50"
                    }`}
                    onClick={() => setSelectedAnswer(option)}
                  >
                    <span className="font-medium mr-2">
                      {String.fromCharCode(65 + idx)}.
                    </span>
                    {option}
                  </button>
                ))}
              </div>
            ) : (
              /* Free-form Answer */
              <Input
                placeholder="Type your answer..."
                value={freeAnswer}
                onChange={(e) => setFreeAnswer(e.target.value)}
                disabled={!!feedback}
                onKeyDown={(e) => e.key === "Enter" && !feedback && handleSubmit()}
              />
            )}

            {/* Feedback */}
            {feedback && (
              <div
                className={`rounded-lg border p-4 ${
                  feedback.correct
                    ? "border-green-500/30 bg-green-500/5"
                    : "border-red-500/30 bg-red-500/5"
                }`}
              >
                <p className="font-semibold mb-1">
                  {feedback.correct ? "✅ Correct!" : "❌ Incorrect"}
                </p>
                <p className="text-sm text-muted-foreground">
                  {feedback.explanation}
                </p>
              </div>
            )}

            {/* Actions */}
            <div className="flex justify-end gap-2">
              {!feedback ? (
                <Button
                  onClick={handleSubmit}
                  disabled={
                    submitting || (!selectedAnswer && !freeAnswer.trim())
                  }
                >
                  {submitting ? "Checking..." : "Submit Answer"}
                </Button>
              ) : (
                <Button onClick={handleNext}>
                  {currentProblemIndex < activeSet.problems.length - 1
                    ? "Next Question →"
                    : "Finish Set 🎉"}
                </Button>
              )}
            </div>
          </div>
        )}
      </div>
    );
  }

  // ─── Sets List View ───────────────────────────────────────────
  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Practice</h1>
          <p className="text-muted-foreground text-sm mt-1">
            AI-generated practice problems calibrated to your mastery level
          </p>
        </div>
        <Button onClick={() => setCreateOpen(true)}>+ New Practice Set</Button>
      </div>

      {/* Feature Cards */}
      <div className="grid gap-3 md:grid-cols-3">
        <div className="rounded-lg border bg-card p-4">
          <h4 className="font-medium text-sm mb-1">📊 Adaptive</h4>
          <p className="text-xs text-muted-foreground">
            Difficulty calibrated to your mastery level using SM-2
          </p>
        </div>
        <div className="rounded-lg border bg-card p-4">
          <h4 className="font-medium text-sm mb-1">🧮 Multi-format</h4>
          <p className="text-xs text-muted-foreground">
            MCQ, fill-in, short answer, numerical problems
          </p>
        </div>
        <div className="rounded-lg border bg-card p-4">
          <h4 className="font-medium text-sm mb-1">🔄 Bloom&apos;s Taxonomy</h4>
          <p className="text-xs text-muted-foreground">
            Questions span Remember to Create levels
          </p>
        </div>
      </div>

      {/* Practice Sets */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-20 rounded-xl border bg-card animate-pulse" />
          ))}
        </div>
      ) : sets.length === 0 ? (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">🎯</div>
          <h3 className="text-lg font-semibold mb-2">No practice sets yet</h3>
          <p className="text-muted-foreground max-w-md mx-auto mb-4">
            Generate a practice set to test your knowledge on any concept.
            The AI will create problems matched to your level.
          </p>
          <Button onClick={() => setCreateOpen(true)}>
            Generate Practice Set
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {sets.map((set) => (
            <button
              key={set.id}
              className="w-full flex items-center justify-between rounded-xl border bg-card p-4 hover:border-primary transition-colors text-left"
              onClick={() => setActiveSet(set)}
            >
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <p className="font-medium">{set.title || set.concept}</p>
                  <Badge
                    variant="outline"
                    className={`text-xs ${difficultyColors[set.difficulty] || ""}`}
                  >
                    {set.difficulty}
                  </Badge>
                </div>
                <p className="text-sm text-muted-foreground">
                  {set.total_problems} problems
                  {set.score !== null && ` · Score: ${set.score}%`}
                </p>
              </div>
              <div className="text-right">
                {set.completed_at ? (
                  <Badge variant="outline" className="bg-green-500/10 text-green-500">
                    Completed
                  </Badge>
                ) : (
                  <Badge variant="outline">In Progress</Badge>
                )}
                <p className="text-xs text-muted-foreground mt-1">
                  {formatDate(set.created_at)}
                </p>
              </div>
            </button>
          ))}
        </div>
      )}

      {/* Create Practice Set Dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Generate Practice Set</DialogTitle>
          </DialogHeader>
          <p className="text-sm text-muted-foreground">
            The Practice Mode Agent will generate problems based on Bloom&apos;s
            Taxonomy and your mastery level.
          </p>
          <div className="space-y-4 py-2">
            <Input
              placeholder="Concept (e.g., Quadratic Equations, Photosynthesis)"
              value={concept}
              onChange={(e) => setConcept(e.target.value)}
            />
            <div className="grid grid-cols-2 gap-3">
              <Select value={difficulty} onValueChange={setDifficulty}>
                <SelectTrigger>
                  <SelectValue placeholder="Difficulty" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="easy">Easy</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="hard">Hard</SelectItem>
                </SelectContent>
              </Select>
              <Select value={numProblems} onValueChange={setNumProblems}>
                <SelectTrigger>
                  <SelectValue placeholder="# Problems" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="3">3 problems</SelectItem>
                  <SelectItem value="5">5 problems</SelectItem>
                  <SelectItem value="10">10 problems</SelectItem>
                  <SelectItem value="15">15 problems</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreate}
              disabled={!concept.trim() || isGenerating}
            >
              {isGenerating ? "Generating..." : "Generate"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
