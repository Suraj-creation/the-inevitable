"use client";

import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { getMe } from "@/lib/api";
import { useAuthStore, useAppStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetTrigger,
  SheetClose,
} from "@/components/ui/sheet";

const navLinks = [
  { href: "/dashboard", icon: "📊", label: "Dashboard" },
  { href: "/dashboard/chat", icon: "💬", label: "Learn (Chat)" },
  { href: "/dashboard/chapters", icon: "📚", label: "Chapters" },
  { href: "/dashboard/documents", icon: "📄", label: "Documents" },
  { href: "/dashboard/notes", icon: "📝", label: "Notes" },
  { href: "/dashboard/practice", icon: "🎯", label: "Practice" },
  { href: "/dashboard/revision", icon: "🔄", label: "Revision" },
  { href: "/dashboard/progress", icon: "📈", label: "Progress" },
  { href: "/dashboard/educator", icon: "👩‍🏫", label: "Educator" },
  { href: "/dashboard/settings", icon: "⚙️", label: "Settings" },
];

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
  const pathname = usePathname();
  const { user, isLoading, setUser, setLoading, logout } = useAuthStore();
  const { theme, toggleTheme, sidebarOpen, toggleSidebar } = useAppStore();
  const [mobileOpen, setMobileOpen] = useState(false);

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

  const sidebarContent = (
    <>
      {/* Logo */}
      <div className="flex h-16 items-center gap-2 border-b px-6">
        <div className="h-8 w-8 rounded-lg bg-primary flex items-center justify-center">
          <span className="text-primary-foreground font-bold text-sm">TI</span>
        </div>
        <span className="font-bold">The Inevitable</span>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 p-4 overflow-y-auto">
        {navLinks.map((link) => {
          const isActive =
            link.href === "/dashboard"
              ? pathname === "/dashboard"
              : pathname.startsWith(link.href) && link.href !== "/dashboard";
          return (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                isActive
                  ? "bg-primary/10 text-primary font-medium"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground"
              }`}
            >
              <span>{link.icon}</span>
              <span>{link.label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Theme Toggle + User Info */}
      <div className="border-t p-4 space-y-3">
        <Button
          variant="ghost"
          size="sm"
          className="w-full justify-start gap-2 text-muted-foreground"
          onClick={toggleTheme}
        >
          {theme === "dark" ? "☀️" : "🌙"}
          <span>{theme === "dark" ? "Light Mode" : "Dark Mode"}</span>
        </Button>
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
    </>
  );

  return (
    <div className="flex min-h-screen">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex w-64 flex-col border-r bg-card transition-all ${
          !sidebarOpen ? "lg:w-0 lg:overflow-hidden lg:border-0" : ""
        }`}
      >
        {sidebarContent}
      </aside>

      {/* Mobile Header + Sheet */}
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center gap-3 border-b px-4 lg:hidden">
          <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
            <SheetTrigger asChild>
              <Button variant="ghost" size="sm" className="px-2">
                <span className="text-lg">☰</span>
              </Button>
            </SheetTrigger>
            <SheetContent side="left" className="w-64 p-0 flex flex-col">
              {sidebarContent}
            </SheetContent>
          </Sheet>
          <div className="flex items-center gap-2">
            <div className="h-7 w-7 rounded-md bg-primary flex items-center justify-center">
              <span className="text-primary-foreground font-bold text-xs">TI</span>
            </div>
            <span className="font-semibold text-sm">The Inevitable</span>
          </div>
        </header>

        {/* Sidebar toggle for desktop */}
        <div className="hidden lg:flex h-0 relative">
          <button
            className="absolute left-2 top-3 z-10 rounded-md border bg-card px-1.5 py-0.5 text-xs text-muted-foreground hover:text-foreground"
            onClick={toggleSidebar}
          >
            {sidebarOpen ? "◀" : "▶"}
          </button>
        </div>

        {/* Main Content */}
        <main className="flex-1 overflow-auto">{children}</main>
      </div>
    </div>
  );
}
