"use client";

import { useState } from "react";
import { generateLessonPlan, type LessonPlan } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";

export default function LessonPlansPage() {
  const { toast } = useToast();
  const [topic, setTopic] = useState("");
  const [grade, setGrade] = useState("8");
  const [subject, setSubject] = useState("");
  const [duration, setDuration] = useState("45");
  const [objectives, setObjectives] = useState("");
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<LessonPlan | null>(null);
  const [history, setHistory] = useState<
    Array<{ topic: string; plan: LessonPlan }>
  >([]);

  async function handleGenerate() {
    if (!topic.trim() || !subject.trim()) return;
    setGenerating(true);
    try {
      const plan = await generateLessonPlan({
        topic,
        grade: parseInt(grade),
        subject,
        duration_minutes: parseInt(duration),
        objectives: objectives
          ? objectives.split("\n").filter((o) => o.trim())
          : undefined,
      });
      setResult(plan);
      setHistory((h) => [{ topic, plan }, ...h]);
      toast({ title: "Lesson plan generated!" });
    } catch {
      toast({ title: "Failed to generate lesson plan", variant: "destructive" });
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Input Form */}
        <div className="rounded-xl border bg-card p-6 space-y-4">
          <h2 className="font-semibold text-lg">Generate Lesson Plan</h2>
          <div className="space-y-2">
            <Label>Topic</Label>
            <Input
              placeholder="e.g., Quadratic Equations, Photosynthesis"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2">
              <Label>Subject</Label>
              <Input
                placeholder="e.g., Mathematics"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label>Grade</Label>
              <Select value={grade} onValueChange={setGrade}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {Array.from({ length: 12 }, (_, i) => (
                    <SelectItem key={i + 1} value={String(i + 1)}>
                      Class {i + 1}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="space-y-2">
            <Label>Duration (minutes)</Label>
            <Select value={duration} onValueChange={setDuration}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="30">30 min</SelectItem>
                <SelectItem value="45">45 min</SelectItem>
                <SelectItem value="60">60 min</SelectItem>
                <SelectItem value="90">90 min</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>Learning Objectives (one per line, optional)</Label>
            <Textarea
              placeholder="Students will be able to..."
              value={objectives}
              onChange={(e) => setObjectives(e.target.value)}
              rows={3}
            />
          </div>
          <Button
            className="w-full"
            onClick={handleGenerate}
            disabled={!topic.trim() || !subject.trim() || generating}
          >
            {generating ? "Generating..." : "✨ Generate Lesson Plan"}
          </Button>
        </div>

        {/* Result Display */}
        <div className="rounded-xl border bg-card p-6">
          <h2 className="font-semibold text-lg mb-4">Generated Plan</h2>
          {result ? (
            <div className="prose prose-invert max-w-none">
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">
                {result.lesson_plan}
              </pre>
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 text-center">
              <div>
                <div className="text-4xl mb-3">📋</div>
                <p className="text-muted-foreground text-sm">
                  Fill in the details and generate a lesson plan.
                  The AI will create a comprehensive plan aligned with
                  CBSE/NCERT curriculum.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* History */}
      {history.length > 1 && (
        <div className="space-y-3">
          <h3 className="font-semibold">Previous Plans</h3>
          {history.slice(1).map((item, idx) => (
            <button
              key={idx}
              className="w-full rounded-lg border bg-card p-4 text-left hover:border-primary transition-colors"
              onClick={() => setResult(item.plan)}
            >
              <p className="font-medium">{item.topic}</p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
