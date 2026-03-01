"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { getMe } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

/**
 * Dashboard Layout
 * Wraps all authenticated pages with sidebar navigation.
 * Handles auth check on mount.
 */
export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const { user, isLoading, setUser, setLoading, logout } = useAuthStore();

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      router.push("/login");
      return;
    }

    getMe()
      .then(setUser)
      .catch(() => {
        logout();
        router.push("/login");
      });
  }, [router, setUser, setLoading, logout]);

  if (isLoading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-sm text-muted-foreground">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="hidden w-64 flex-col border-r bg-card lg:flex">
        {/* Logo */}
        <div className="flex h-16 items-center gap-2 border-b px-6">
          <div className="h-8 w-8 rounded-lg bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold text-sm">TI</span>
          </div>
          <span className="font-bold">The Inevitable</span>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 p-4">
          <NavLink href="/dashboard" icon="📊" label="Dashboard" />
          <NavLink href="/dashboard/chat" icon="💬" label="Learn (Chat)" />
          <NavLink href="/dashboard/chapters" icon="📚" label="Chapters" />
          <NavLink href="/dashboard/documents" icon="📄" label="Documents" />
          <NavLink href="/dashboard/notes" icon="📝" label="Notes" />
          <NavLink href="/dashboard/practice" icon="🎯" label="Practice" />
          <NavLink href="/dashboard/progress" icon="📈" label="Progress" />
        </nav>

        {/* User Info */}
        <div className="border-t p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary text-sm font-medium text-primary-foreground">
              {user.full_name?.[0] || user.username[0].toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="truncate text-sm font-medium">
                {user.full_name || user.username}
              </p>
              <p className="truncate text-xs text-muted-foreground">
                {user.grade ? `Class ${user.grade}` : user.role}
              </p>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  );
}

function NavLink({
  href,
  icon,
  label,
}: {
  href: string;
  icon: string;
  label: string;
}) {
  return (
    <a
      href={href}
      className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
    >
      <span>{icon}</span>
      <span>{label}</span>
    </a>
  );
}
