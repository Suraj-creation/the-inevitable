import Link from "next/link";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/80 backdrop-blur-sm">
        <div className="container flex h-16 items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-primary flex items-center justify-center">
              <span className="text-primary-foreground font-bold text-sm">TI</span>
            </div>
            <span className="text-xl font-bold">The Inevitable</span>
          </div>
          <nav className="flex items-center gap-4">
            <Link
              href="/login"
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              Log in
            </Link>
            <Link
              href="/register"
              className="inline-flex h-9 items-center justify-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground shadow hover:bg-primary/90 transition-colors"
            >
              Get Started
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1">
        <section className="container flex flex-col items-center justify-center gap-8 py-24 text-center md:py-32">
          <div className="inline-flex items-center rounded-full border px-3 py-1 text-sm">
            <span className="mr-2">🚀</span>
            <span className="text-muted-foreground">
              Built by Suraj Kumar — For Indian Students
            </span>
          </div>

          <h1 className="max-w-4xl text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl lg:text-7xl">
            Education is about to become{" "}
            <span className="text-primary">Inevitable</span>
          </h1>

          <p className="max-w-2xl text-lg text-muted-foreground sm:text-xl">
            AI-powered learning that adapts to you. 19 specialized agents
            working together to make you master any subject — from Class 1
            to 12, CBSE and beyond.
          </p>

          <div className="flex flex-col gap-4 sm:flex-row">
            <Link
              href="/register"
              className="inline-flex h-12 items-center justify-center rounded-lg bg-primary px-8 text-base font-medium text-primary-foreground shadow-lg hover:bg-primary/90 transition-all hover:shadow-xl"
            >
              Start Learning for Free
            </Link>
            <Link
              href="#features"
              className="inline-flex h-12 items-center justify-center rounded-lg border bg-background px-8 text-base font-medium hover:bg-accent transition-colors"
            >
              See How It Works
            </Link>
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="container py-20">
          <h2 className="mb-12 text-center text-3xl font-bold">
            What Makes The Inevitable Different
          </h2>

          <div className="grid gap-8 md:grid-cols-2 lg:grid-cols-3">
            {features.map((feature) => (
              <div
                key={feature.title}
                className="rounded-xl border bg-card p-6 shadow-sm hover:shadow-md transition-shadow"
              >
                <div className="mb-4 text-3xl">{feature.icon}</div>
                <h3 className="mb-2 text-lg font-semibold">{feature.title}</h3>
                <p className="text-sm text-muted-foreground">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Agent Showcase */}
        <section className="border-t bg-muted/30 py-20">
          <div className="container">
            <h2 className="mb-4 text-center text-3xl font-bold">
              19 AI Agents, One Mission
            </h2>
            <p className="mb-12 text-center text-muted-foreground max-w-2xl mx-auto">
              Each agent is a specialist. Together, they create the most
              comprehensive learning experience ever built.
            </p>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {agents.map((agent) => (
                <div
                  key={agent.name}
                  className="rounded-lg border bg-card p-4 text-center hover:border-primary transition-colors"
                >
                  <div className="text-2xl mb-2">{agent.icon}</div>
                  <h4 className="font-medium text-sm">{agent.name}</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    {agent.role}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t py-8">
        <div className="container flex flex-col items-center justify-between gap-4 sm:flex-row">
          <p className="text-sm text-muted-foreground">
            © 2025 The Inevitable by Suraj Kumar. All rights reserved.
          </p>
          <div className="flex gap-4 text-sm text-muted-foreground">
            <Link href="#" className="hover:text-foreground transition-colors">
              Privacy
            </Link>
            <Link href="#" className="hover:text-foreground transition-colors">
              Terms
            </Link>
            <Link href="#" className="hover:text-foreground transition-colors">
              Contact
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

const features = [
  {
    icon: "🧠",
    title: "Agentic AI Tutoring",
    description:
      "19 specialized AI agents that understand your learning style and adapt in real-time. Not just chatbots — true intelligent tutors.",
  },
  {
    icon: "📋",
    title: "Smart To-Do Lists",
    description:
      "AI generates structured learning roadmaps for every chapter. Follow the path, track your progress, master the concept.",
  },
  {
    icon: "📄",
    title: "Upload & Learn",
    description:
      "Upload your textbooks and notes. Our Agentic RAG pipeline indexes them for intelligent Q&A with 98.7% accuracy.",
  },
  {
    icon: "🔄",
    title: "Spaced Repetition",
    description:
      "SM-2 algorithm ensures you review concepts at the optimal time. Never forget what you've learned.",
  },
  {
    icon: "📝",
    title: "Auto Notes",
    description:
      "AI automatically generates formatted notes from your learning sessions. Short or detailed — your choice.",
  },
  {
    icon: "🎯",
    title: "Adaptive Practice",
    description:
      "Practice problems calibrated to your mastery level using Bloom's Taxonomy. Targeted remediation for weak areas.",
  },
];

const agents = [
  { icon: "👑", name: "Supervisor", role: "Orchestrates everything" },
  { icon: "📋", name: "To-Do List", role: "Learning roadmaps" },
  { icon: "📝", name: "Auto Notes", role: "Note generation" },
  { icon: "🎯", name: "Practice", role: "Problem generation" },
  { icon: "🔄", name: "Revision", role: "Spaced repetition" },
  { icon: "🌍", name: "World Today", role: "Current events" },
  { icon: "💡", name: "Explanation", role: "Deep explanations" },
  { icon: "🤔", name: "Socratic", role: "Guided questioning" },
  { icon: "💻", name: "Code Helper", role: "Programming aid" },
  { icon: "📊", name: "Visualization", role: "Visual learning" },
  { icon: "🔍", name: "Research", role: "Deep research" },
  { icon: "📖", name: "Summary", role: "Concise summaries" },
  { icon: "❓", name: "Quiz", role: "Quick checks" },
  { icon: "🔗", name: "Analogy", role: "Relatable examples" },
  { icon: "💪", name: "Motivator", role: "Encouragement" },
  { icon: "🧮", name: "Math Solver", role: "Step-by-step math" },
];
