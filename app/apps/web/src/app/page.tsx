import Link from "next/link";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/80 backdrop-blur-md">
        <div className="container flex h-16 items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-primary to-blue-400 flex items-center justify-center shadow-md">
              <span className="text-white font-bold text-sm">TI</span>
            </div>
            <span className="text-xl font-bold bg-gradient-to-r from-foreground to-foreground/70 bg-clip-text">The Inevitable</span>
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
              className="inline-flex h-9 items-center justify-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground shadow hover:bg-primary/90 transition-all hover:shadow-md active:scale-[0.98]"
            >
              Get Started
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1">
        <section className="relative overflow-hidden">
          {/* Background gradient orbs */}
          <div className="absolute inset-0 overflow-hidden pointer-events-none">
            <div className="absolute -top-40 -right-40 w-80 h-80 rounded-full bg-primary/5 blur-3xl" />
            <div className="absolute -bottom-40 -left-40 w-80 h-80 rounded-full bg-blue-500/5 blur-3xl" />
            <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 rounded-full bg-primary/3 blur-3xl" />
          </div>

          <div className="container relative flex flex-col items-center justify-center gap-8 py-24 text-center md:py-32 lg:py-40">
            <div className="animate-fade-in inline-flex items-center rounded-full border border-primary/20 bg-primary/5 px-4 py-1.5 text-sm">
              <span className="mr-2">🚀</span>
              <span className="text-muted-foreground">
                Built by Suraj Kumar — For Indian Students
              </span>
            </div>

            <h1 className="animate-fade-in-up max-w-4xl text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl lg:text-7xl" style={{ animationDelay: "100ms" }}>
              Education is about to become{" "}
              <span className="bg-gradient-to-r from-primary via-blue-400 to-primary bg-clip-text text-transparent animate-gradient">
                Inevitable
              </span>
            </h1>

            <p className="animate-fade-in-up max-w-2xl text-lg text-muted-foreground sm:text-xl" style={{ animationDelay: "200ms" }}>
              AI-powered learning that adapts to you. 19 specialized agents
              working together to make you master any subject — from Class 1
              to 12, CBSE and beyond.
            </p>

            <div className="animate-fade-in-up flex flex-col gap-4 sm:flex-row" style={{ animationDelay: "300ms" }}>
              <Link
                href="/register"
                className="group inline-flex h-12 items-center justify-center rounded-lg bg-primary px-8 text-base font-medium text-primary-foreground shadow-lg hover:bg-primary/90 transition-all hover:shadow-xl hover:shadow-primary/20 active:scale-[0.98]"
              >
                Start Learning for Free
                <span className="ml-2 transition-transform group-hover:translate-x-1">→</span>
              </Link>
              <Link
                href="#features"
                className="inline-flex h-12 items-center justify-center rounded-lg border bg-background/50 backdrop-blur-sm px-8 text-base font-medium hover:bg-accent transition-all"
              >
                See How It Works
              </Link>
            </div>

            {/* Stats bar */}
            <div className="animate-fade-in-up mt-8 flex flex-wrap items-center justify-center gap-8 text-sm text-muted-foreground" style={{ animationDelay: "400ms" }}>
              <div className="flex items-center gap-2">
                <span className="font-bold text-foreground text-2xl">19</span>
                <span>AI Agents</span>
              </div>
              <div className="h-8 w-px bg-border" />
              <div className="flex items-center gap-2">
                <span className="font-bold text-foreground text-2xl">12</span>
                <span>Class Levels</span>
              </div>
              <div className="h-8 w-px bg-border" />
              <div className="flex items-center gap-2">
                <span className="font-bold text-foreground text-2xl">98.7%</span>
                <span>RAG Accuracy</span>
              </div>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="border-t py-20 lg:py-28">
          <div className="container">
            <div className="text-center mb-16">
              <h2 className="text-3xl font-bold lg:text-4xl">
                What Makes The Inevitable Different
              </h2>
              <p className="mt-3 text-muted-foreground max-w-2xl mx-auto">
                Not another generic AI chatbot. A complete learning ecosystem built for mastery.
              </p>
            </div>

            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 stagger-children">
              {features.map((feature) => (
                <div
                  key={feature.title}
                  className="group rounded-xl border bg-card p-6 shadow-sm hover:shadow-lg hover:border-primary/30 transition-all duration-300"
                >
                  <div className="mb-4 text-3xl group-hover:scale-110 transition-transform duration-300">
                    {feature.icon}
                  </div>
                  <h3 className="mb-2 text-lg font-semibold">{feature.title}</h3>
                  <p className="text-sm text-muted-foreground leading-relaxed">
                    {feature.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Agent Showcase */}
        <section className="border-t bg-muted/30 py-20 lg:py-28">
          <div className="container">
            <div className="text-center mb-16">
              <h2 className="text-3xl font-bold lg:text-4xl">
                19 AI Agents, One Mission
              </h2>
              <p className="mt-3 text-muted-foreground max-w-2xl mx-auto">
                Each agent is a specialist. Together, they create the most
                comprehensive learning experience ever built.
              </p>
            </div>

            <div className="grid gap-4 grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 stagger-children">
              {agents.map((agent) => (
                <div
                  key={agent.name}
                  className="group rounded-xl border bg-card p-4 text-center hover:border-primary/40 hover:shadow-md transition-all duration-300"
                >
                  <div className="text-2xl mb-2 group-hover:scale-125 transition-transform duration-300">
                    {agent.icon}
                  </div>
                  <h4 className="font-medium text-sm">{agent.name}</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    {agent.role}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="border-t py-20 lg:py-28">
          <div className="container text-center">
            <div className="mx-auto max-w-2xl space-y-6">
              <h2 className="text-3xl font-bold lg:text-4xl">
                Ready to make learning{" "}
                <span className="text-primary">inevitable</span>?
              </h2>
              <p className="text-muted-foreground text-lg">
                Join thousands of students who are already learning smarter with
                The Inevitable. It&apos;s free to start.
              </p>
              <Link
                href="/register"
                className="group inline-flex h-12 items-center justify-center rounded-lg bg-primary px-8 text-base font-medium text-primary-foreground shadow-lg hover:bg-primary/90 transition-all hover:shadow-xl hover:shadow-primary/20 active:scale-[0.98]"
              >
                Get Started — It&apos;s Free
                <span className="ml-2 transition-transform group-hover:translate-x-1">→</span>
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t py-8 bg-card/50">
        <div className="container flex flex-col items-center justify-between gap-4 sm:flex-row">
          <div className="flex items-center gap-2">
            <div className="h-6 w-6 rounded-md bg-primary flex items-center justify-center">
              <span className="text-primary-foreground font-bold text-xs">TI</span>
            </div>
            <p className="text-sm text-muted-foreground">
              © 2025 The Inevitable by Suraj Kumar
            </p>
          </div>
          <div className="flex gap-6 text-sm text-muted-foreground">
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
