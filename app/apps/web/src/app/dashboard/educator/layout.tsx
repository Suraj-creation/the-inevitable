"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const educatorLinks = [
  { href: "/dashboard/educator", icon: "📊", label: "Dashboard" },
  { href: "/dashboard/educator/lesson-plans", icon: "📋", label: "Lesson Plans" },
  { href: "/dashboard/educator/content", icon: "📚", label: "Content Curation" },
  { href: "/dashboard/educator/assessments", icon: "📝", label: "Assessments" },
  { href: "/dashboard/educator/grading", icon: "✅", label: "Grading" },
];

export default function EducatorLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Educator Mode</h1>
        <p className="text-muted-foreground text-sm mt-1">
          AI-powered tools for teachers and content creators
        </p>
      </div>

      {/* Sub-nav */}
      <div className="flex gap-2 overflow-x-auto pb-2 border-b">
        {educatorLinks.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className={`flex items-center gap-1.5 whitespace-nowrap rounded-md px-3 py-1.5 text-sm transition-colors ${
              pathname === link.href
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground hover:bg-accent"
            }`}
          >
            <span>{link.icon}</span>
            <span>{link.label}</span>
          </Link>
        ))}
      </div>

      {children}
    </div>
  );
}
