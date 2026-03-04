"use client";

import { useState } from "react";
import { gradeSubmission } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useToast } from "@/hooks/use-toast";

export default function GradingPage() {
  const { toast } = useToast();
  const [question, setQuestion] = useState("");
  const [studentAnswer, setStudentAnswer] = useState("");
  const [rubric, setRubric] = useState("");
  const [maxScore, setMaxScore] = useState("10");
  const [grading, setGrading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [history, setHistory] = useState<
    Array<{ question: string; result: string }>
  >([]);

  async function handleGrade() {
    if (!question.trim() || !studentAnswer.trim()) return;
    setGrading(true);
    try {
      const data = await gradeSubmission({
        question,
        student_answer: studentAnswer,
        rubric: rubric || undefined,
        max_score: parseInt(maxScore),
      });
      setResult(data.grade_result);
      setHistory((h) => [{ question, result: data.grade_result }, ...h]);
      toast({ title: "Submission graded!" });
    } catch {
      toast({ title: "Failed to grade submission", variant: "destructive" });
    } finally {
      setGrading(false);
    }
  }

  function handleClear() {
    setQuestion("");
    setStudentAnswer("");
    setRubric("");
    setResult(null);
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Input */}
        <div className="rounded-xl border bg-card p-6 space-y-4">
          <h2 className="font-semibold text-lg">Grade Student Submission</h2>
          <p className="text-sm text-muted-foreground">
            The AI Grading Agent evaluates student answers against rubrics,
            provides detailed feedback, and suggests improvement areas.
          </p>
          <div className="space-y-2">
            <Label>Question</Label>
            <Textarea
              placeholder="Enter the question the student answered..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              rows={3}
            />
          </div>
          <div className="space-y-2">
            <Label>Student&apos;s Answer</Label>
            <Textarea
              placeholder="Paste the student's answer here..."
              value={studentAnswer}
              onChange={(e) => setStudentAnswer(e.target.value)}
              rows={6}
            />
          </div>
          <div className="space-y-2">
            <Label>Rubric (optional)</Label>
            <Textarea
              placeholder="Grading criteria or rubric..."
              value={rubric}
              onChange={(e) => setRubric(e.target.value)}
              rows={3}
            />
          </div>
          <div className="space-y-2">
            <Label>Maximum Score</Label>
            <Input
              type="number"
              value={maxScore}
              onChange={(e) => setMaxScore(e.target.value)}
              min="1"
              max="100"
            />
          </div>
          <div className="flex gap-2">
            <Button
              className="flex-1"
              onClick={handleGrade}
              disabled={
                !question.trim() || !studentAnswer.trim() || grading
              }
            >
              {grading ? "Grading..." : "✅ Grade Submission"}
            </Button>
            <Button variant="outline" onClick={handleClear}>
              Clear
            </Button>
          </div>
        </div>

        {/* Result */}
        <div className="rounded-xl border bg-card p-6">
          <h2 className="font-semibold text-lg mb-4">Grade Result</h2>
          {result ? (
            <div className="prose prose-invert max-w-none">
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">
                {result}
              </pre>
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 text-center">
              <div>
                <div className="text-4xl mb-3">✅</div>
                <p className="text-muted-foreground text-sm">
                  Enter a question and student answer to get AI-powered
                  grading with detailed feedback, scores, and improvement
                  suggestions.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* History */}
      {history.length > 1 && (
        <div className="space-y-3">
          <h3 className="font-semibold">Grading History</h3>
          {history.slice(1).map((item, idx) => (
            <button
              key={idx}
              className="w-full rounded-lg border bg-card p-4 text-left hover:border-primary transition-colors"
              onClick={() => setResult(item.result)}
            >
              <p className="font-medium text-sm line-clamp-1">
                {item.question}
              </p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
