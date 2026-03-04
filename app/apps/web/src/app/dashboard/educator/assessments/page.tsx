"use client";

import { useState } from "react";
import { generateAssessment } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";

export default function AssessmentsPage() {
  const { toast } = useToast();
  const [topic, setTopic] = useState("");
  const [grade, setGrade] = useState("8");
  const [subject, setSubject] = useState("");
  const [assessmentType, setAssessmentType] = useState("mixed");
  const [numQuestions, setNumQuestions] = useState("10");
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<string | null>(null);

  async function handleGenerate() {
    if (!topic.trim() || !subject.trim()) return;
    setGenerating(true);
    try {
      const data = await generateAssessment({
        topic,
        grade: parseInt(grade),
        subject,
        assessment_type: assessmentType,
        num_questions: parseInt(numQuestions),
      });
      setResult(data.assessment);
      toast({ title: "Assessment generated!" });
    } catch {
      toast({
        title: "Failed to generate assessment",
        variant: "destructive",
      });
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Input */}
        <div className="rounded-xl border bg-card p-6 space-y-4">
          <h2 className="font-semibold text-lg">Generate Assessment</h2>
          <p className="text-sm text-muted-foreground">
            Create comprehensive assessments with questions across all levels of
            Bloom&apos;s Taxonomy.
          </p>
          <div className="space-y-2">
            <Label>Topic</Label>
            <Input
              placeholder="e.g., Linear Equations, Heredity"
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
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2">
              <Label>Assessment Type</Label>
              <Select
                value={assessmentType}
                onValueChange={setAssessmentType}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="mixed">Mixed (MCQ + Short + Long)</SelectItem>
                  <SelectItem value="mcq">MCQ Only</SelectItem>
                  <SelectItem value="short_answer">Short Answer</SelectItem>
                  <SelectItem value="long_answer">Long Answer</SelectItem>
                  <SelectItem value="case_study">Case Study Based</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label># Questions</Label>
              <Select value={numQuestions} onValueChange={setNumQuestions}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="5">5</SelectItem>
                  <SelectItem value="10">10</SelectItem>
                  <SelectItem value="15">15</SelectItem>
                  <SelectItem value="20">20</SelectItem>
                  <SelectItem value="30">30</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <Button
            className="w-full"
            onClick={handleGenerate}
            disabled={!topic.trim() || !subject.trim() || generating}
          >
            {generating ? "Generating..." : "📝 Generate Assessment"}
          </Button>
        </div>

        {/* Result */}
        <div className="rounded-xl border bg-card p-6">
          <h2 className="font-semibold text-lg mb-4">Generated Assessment</h2>
          {result ? (
            <div className="prose prose-invert max-w-none">
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">
                {result}
              </pre>
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 text-center">
              <div>
                <div className="text-4xl mb-3">📝</div>
                <p className="text-muted-foreground text-sm">
                  Configure assessment parameters and generate.
                  Questions will span multiple Bloom&apos;s levels and
                  include answer keys.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
