"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore, useAppStore } from "@/lib/store";
import { updateProfile, setApiKey, deleteApiKey, updatePreferences } from "@/lib/api";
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

export default function SettingsPage() {
  const router = useRouter();
  const { user, setUser, logout } = useAuthStore();
  const { theme, toggleTheme } = useAppStore();
  const { toast } = useToast();

  // Profile form
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [bio, setBio] = useState(user?.bio || "");
  const [grade, setGrade] = useState(String(user?.grade || ""));
  const [learningStyle, setLearningStyle] = useState(user?.learning_style || "");
  const [saving, setSaving] = useState(false);

  // API key
  const [apiKey, setApiKeyValue] = useState("");
  const [showApiKey, setShowApiKey] = useState(false);
  const [savingKey, setSavingKey] = useState(false);

  // Preferences
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);
  const [autoNotes, setAutoNotes] = useState(true);

  async function handleSaveProfile() {
    setSaving(true);
    try {
      const updated = await updateProfile({
        full_name: fullName || undefined,
        bio: bio || undefined,
        grade: grade ? parseInt(grade) : undefined,
        learning_style: learningStyle || undefined,
      });
      setUser(updated);
      toast({ title: "Profile updated" });
    } catch {
      toast({ title: "Failed to update profile", variant: "destructive" });
    } finally {
      setSaving(false);
    }
  }

  async function handleSaveApiKey() {
    if (!apiKey.trim()) return;
    setSavingKey(true);
    try {
      await setApiKey(apiKey);
      setApiKeyValue("");
      setShowApiKey(false);
      toast({ title: "API key saved securely" });
    } catch {
      toast({ title: "Failed to save API key", variant: "destructive" });
    } finally {
      setSavingKey(false);
    }
  }

  async function handleDeleteApiKey() {
    try {
      await deleteApiKey();
      toast({ title: "API key removed" });
    } catch {
      toast({ title: "Failed to remove API key", variant: "destructive" });
    }
  }

  async function handleSavePreferences() {
    try {
      await updatePreferences({
        notifications: notificationsEnabled,
        auto_notes: autoNotes,
        theme,
      });
      toast({ title: "Preferences saved" });
    } catch {
      toast({ title: "Failed to save preferences", variant: "destructive" });
    }
  }

  if (!user) {
    return (
      <div className="p-6 lg:p-8 space-y-8 max-w-3xl">
        <div className="h-8 w-48 bg-muted animate-pulse rounded" />
        <div className="rounded-xl border bg-card p-6 space-y-5">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-10 bg-muted animate-pulse rounded" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 space-y-8 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Manage your profile, preferences, and API keys
        </p>
      </div>

      {/* Profile Section */}
      <section className="rounded-xl border bg-card p-6 space-y-5">
        <h2 className="text-lg font-semibold">Profile</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="username">Username</Label>
            <Input id="username" value={user?.username || ""} disabled />
          </div>
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input id="email" value={user?.email || ""} disabled />
          </div>
          <div className="space-y-2">
            <Label htmlFor="fullName">Full Name</Label>
            <Input
              id="fullName"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Your full name"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="grade">Grade / Class</Label>
            <Select value={grade} onValueChange={setGrade}>
              <SelectTrigger id="grade">
                <SelectValue placeholder="Select grade" />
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
          <div className="space-y-2 sm:col-span-2">
            <Label htmlFor="bio">Bio</Label>
            <Textarea
              id="bio"
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Tell us about yourself..."
              rows={3}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="learningStyle">Learning Style</Label>
            <Select value={learningStyle} onValueChange={setLearningStyle}>
              <SelectTrigger id="learningStyle">
                <SelectValue placeholder="Select style" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="visual">Visual</SelectItem>
                <SelectItem value="auditory">Auditory</SelectItem>
                <SelectItem value="reading_writing">Reading/Writing</SelectItem>
                <SelectItem value="kinesthetic">Kinesthetic</SelectItem>
                <SelectItem value="multimodal">Multimodal</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>
        <div className="flex justify-end">
          <Button onClick={handleSaveProfile} disabled={saving}>
            {saving ? "Saving..." : "Save Profile"}
          </Button>
        </div>
      </section>

      {/* API Key Section */}
      <section className="rounded-xl border bg-card p-6 space-y-5">
        <h2 className="text-lg font-semibold">API Key</h2>
        <p className="text-sm text-muted-foreground">
          Optionally provide your own API key for LLM providers (e.g., Google
          Gemini, OpenAI). Your key is encrypted and stored securely.
        </p>
        {showApiKey ? (
          <div className="space-y-3">
            <Input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKeyValue(e.target.value)}
              placeholder="sk-... or AIza..."
            />
            <div className="flex gap-2">
              <Button
                onClick={handleSaveApiKey}
                disabled={!apiKey.trim() || savingKey}
              >
                {savingKey ? "Saving..." : "Save Key"}
              </Button>
              <Button
                variant="outline"
                onClick={() => {
                  setShowApiKey(false);
                  setApiKeyValue("");
                }}
              >
                Cancel
              </Button>
            </div>
          </div>
        ) : (
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => setShowApiKey(true)}>
              Set API Key
            </Button>
            <Button variant="destructive" onClick={handleDeleteApiKey}>
              Remove Key
            </Button>
          </div>
        )}
      </section>

      {/* Preferences Section */}
      <section className="rounded-xl border bg-card p-6 space-y-5">
        <h2 className="text-lg font-semibold">Preferences</h2>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-sm">Theme</p>
              <p className="text-xs text-muted-foreground">Toggle dark/light mode</p>
            </div>
            <Button variant="outline" size="sm" onClick={toggleTheme}>
              {theme === "dark" ? "☀️ Light" : "🌙 Dark"}
            </Button>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-sm">Auto Note Generation</p>
              <p className="text-xs text-muted-foreground">
                Automatically generate notes after learning sessions
              </p>
            </div>
            <Button
              variant={autoNotes ? "default" : "outline"}
              size="sm"
              onClick={() => setAutoNotes(!autoNotes)}
            >
              {autoNotes ? "Enabled" : "Disabled"}
            </Button>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-sm">Review Reminders</p>
              <p className="text-xs text-muted-foreground">
                Get notified when concepts are due for review
              </p>
            </div>
            <Button
              variant={notificationsEnabled ? "default" : "outline"}
              size="sm"
              onClick={() => setNotificationsEnabled(!notificationsEnabled)}
            >
              {notificationsEnabled ? "Enabled" : "Disabled"}
            </Button>
          </div>
        </div>
        <div className="flex justify-end">
          <Button variant="outline" onClick={handleSavePreferences}>
            Save Preferences
          </Button>
        </div>
      </section>

      {/* Danger Zone */}
      <section className="rounded-xl border border-destructive/30 bg-card p-6 space-y-4">
        <h2 className="text-lg font-semibold text-destructive">Danger Zone</h2>
        <div className="flex items-center justify-between">
          <div>
            <p className="font-medium text-sm">Sign Out</p>
            <p className="text-xs text-muted-foreground">
              Sign out of your account on this device
            </p>
          </div>
          <Button
            variant="destructive"
            onClick={() => {
              if (!confirm("Are you sure you want to sign out?")) return;
              logout();
              router.push("/login");
            }}
          >
            Sign Out
          </Button>
        </div>
      </section>
    </div>
  );
}
