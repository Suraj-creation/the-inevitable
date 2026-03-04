"use client";

import { useEffect, useState, useCallback } from "react";
import {
  listChapters,
  createChapter,
  listSubjects,
  deleteChapter,
  type Chapter,
  type Subject,
} from "@/lib/api";
import { useChaptersStore, useSubjectsStore } from "@/lib/store";
import { formatDate } from "@/lib/utils";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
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
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";

export default function ChaptersPage() {
  const { chapters, isLoading, setChapters, addChapter, setLoading } =
    useChaptersStore();
  const { subjects, setSubjects } = useSubjectsStore();
  const { toast } = useToast();

  const [createOpen, setCreateOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [newSubjectId, setNewSubjectId] = useState("");
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [chaps, subs] = await Promise.all([
        listChapters(),
        listSubjects().catch(() => []),
      ]);
      setChapters(chaps);
      setSubjects(subs);
    } catch {
      toast({ title: "Failed to load chapters", variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }, [setChapters, setSubjects, setLoading, toast]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleCreate() {
    if (!newTitle.trim() || !newSubjectId) return;
    setCreating(true);
    try {
      const chapter = await createChapter(newTitle, newSubjectId, newDescription || undefined);
      addChapter(chapter);
      setCreateOpen(false);
      setNewTitle("");
      setNewDescription("");
      toast({ title: "Chapter created! The To-Do List Agent will generate a roadmap." });
    } catch {
      toast({ title: "Failed to create chapter", variant: "destructive" });
    } finally {
      setCreating(false);
    }
  }

  async function handleDelete(chapterId: string, e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this chapter? This cannot be undone.")) return;
    try {
      await deleteChapter(chapterId);
      setChapters(chapters.filter((c) => c.id !== chapterId));
      toast({ title: "Chapter deleted" });
    } catch {
      toast({ title: "Failed to delete chapter", variant: "destructive" });
    }
  }

  const filteredChapters = chapters.filter(
    (c) =>
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      c.description?.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">My Chapters</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Structured learning with AI-generated roadmaps
          </p>
        </div>
        <Button onClick={() => setCreateOpen(true)}>+ New Chapter</Button>
      </div>

      {/* Search */}
      <Input
        placeholder="Search chapters..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-40 rounded-xl border bg-card animate-pulse"
            />
          ))}
        </div>
      ) : filteredChapters.length === 0 ? (
        <div className="rounded-xl border bg-card p-12 text-center">
          <div className="text-4xl mb-4">📚</div>
          <h3 className="text-lg font-semibold mb-2">
            {search ? "No matching chapters" : "No chapters yet"}
          </h3>
          <p className="text-muted-foreground mb-4">
            {search
              ? "Try a different search term."
              : "Create your first chapter and the To-Do List Agent will generate a structured learning roadmap."}
          </p>
          {!search && (
            <Button onClick={() => setCreateOpen(true)}>
              Create First Chapter
            </Button>
          )}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredChapters.map((chapter) => {
            const subject = subjects.find((s) => s.id === chapter.subject_id);
            return (
              <div
                key={chapter.id}
                className="group rounded-xl border bg-card p-5 hover:border-primary transition-colors relative"
              >
                {/* Delete button */}
                <button
                  className="absolute top-3 right-3 opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition-all text-xs"
                  onClick={(e) => handleDelete(chapter.id, e)}
                >
                  ✕
                </button>

                {subject && (
                  <Badge variant="outline" className="text-xs mb-2">
                    {subject.icon || "📖"} {subject.name}
                  </Badge>
                )}
                <h3 className="font-semibold mb-2">{chapter.title}</h3>
                {chapter.description && (
                  <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
                    {chapter.description}
                  </p>
                )}
                {chapter.abstract_overview && (
                  <p className="text-xs text-muted-foreground mb-3 line-clamp-3 italic">
                    {chapter.abstract_overview}
                  </p>
                )}
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>{formatDate(chapter.created_at)}</span>
                  <Link
                    href={`/dashboard/chat?chapter=${chapter.id}`}
                    className="text-primary hover:underline"
                  >
                    Continue →
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Chapter Dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create New Chapter</DialogTitle>
          </DialogHeader>
          <p className="text-sm text-muted-foreground">
            The To-Do List Agent will automatically generate a structured
            learning roadmap for your chapter.
          </p>
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>Subject</Label>
              <Select value={newSubjectId} onValueChange={setNewSubjectId}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a subject" />
                </SelectTrigger>
                <SelectContent>
                  {subjects.map((s) => (
                    <SelectItem key={s.id} value={s.id}>
                      {s.icon || "📖"} {s.name}
                      {s.grade_level && ` (Class ${s.grade_level})`}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Chapter Title</Label>
              <Input
                placeholder="e.g., Quadratic Equations, Photosynthesis"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label>Description (optional)</Label>
              <Textarea
                placeholder="Brief description of what to learn..."
                value={newDescription}
                onChange={(e) => setNewDescription(e.target.value)}
                rows={3}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreate}
              disabled={!newTitle.trim() || !newSubjectId || creating}
            >
              {creating ? "Creating..." : "Create Chapter"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
