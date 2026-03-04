"use client";

import { useState } from "react";
import { curateContent } from "@/lib/api";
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

export default function ContentCurationPage() {
  const { toast } = useToast();
  const [topic, setTopic] = useState("");
  const [grade, setGrade] = useState("8");
  const [subject, setSubject] = useState("");
  const [contentType, setContentType] = useState("comprehensive");
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<string | null>(null);

  async function handleCurate() {
    if (!topic.trim() || !subject.trim()) return;
    setGenerating(true);
    try {
      const data = await curateContent({
        topic,
        grade: parseInt(grade),
        subject,
        content_type: contentType,
      });
      setResult(data.curated_content);
      toast({ title: "Content curated!" });
    } catch {
      toast({ title: "Failed to curate content", variant: "destructive" });
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Input */}
        <div className="rounded-xl border bg-card p-6 space-y-4">
          <h2 className="font-semibold text-lg">Curate Learning Content</h2>
          <p className="text-sm text-muted-foreground">
            The Content Curator Agent will organize and structure learning
            materials for your topic.
          </p>
          <div className="space-y-2">
            <Label>Topic</Label>
            <Input
              placeholder="e.g., Chemical Bonding, Indian Freedom Movement"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2">
              <Label>Subject</Label>
              <Input
                placeholder="e.g., Chemistry"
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
            <Label>Content Type</Label>
            <Select value={contentType} onValueChange={setContentType}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="comprehensive">Comprehensive Guide</SelectItem>
                <SelectItem value="quick_reference">Quick Reference</SelectItem>
                <SelectItem value="visual_aids">Visual Aids & Diagrams</SelectItem>
                <SelectItem value="practice_material">Practice Material</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <Button
            className="w-full"
            onClick={handleCurate}
            disabled={!topic.trim() || !subject.trim() || generating}
          >
            {generating ? "Curating..." : "📚 Curate Content"}
          </Button>
        </div>

        {/* Result */}
        <div className="rounded-xl border bg-card p-6">
          <h2 className="font-semibold text-lg mb-4">Curated Content</h2>
          {result ? (
            <div className="prose prose-invert max-w-none">
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">
                {result}
              </pre>
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 text-center">
              <div>
                <div className="text-4xl mb-3">📚</div>
                <p className="text-muted-foreground text-sm">
                  Enter a topic to generate curated learning content with
                  structured explanations, examples, and resources.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
