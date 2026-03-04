import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Toaster } from "@/components/ui/toaster";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "The Inevitable — AI-Powered Learning Revolution",
  description:
    "A revolutionary AI-powered education platform for Indian students (Class 1-12, CBSE). " +
    "Featuring agentic AI tutoring, structured learning, and adaptive assessments.",
  keywords: [
    "education",
    "AI tutor",
    "CBSE",
    "Indian education",
    "agentic AI",
    "learning platform",
  ],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans antialiased`}>
        {children}
        <Toaster />
      </body>
    </html>
  );
}
