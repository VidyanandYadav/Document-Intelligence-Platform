"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Brain, MessageSquare, Target, BarChart3, Shield } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [error, setError]       = useState("");
  const [loading, setLoading]   = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) { setError("Both fields are required."); return; }
    setLoading(true); setError("");
    try {
      const { access_token } = await api.login(email, password);
      localStorage.setItem("ekis_token", access_token);
      router.push("/dashboard/chat");
    } catch (err: any) {
      setError(err.message || "Invalid credentials.");
    } finally {
      setLoading(false);
    }
  };

  const features = [
    { icon: MessageSquare, color: "from-indigo-500 to-indigo-700", label: "Multi-Document Q&A",    desc: "Ask questions across all your documents at once" },
    { icon: Target,        color: "from-emerald-500 to-emerald-700", label: "Cited Answers",        desc: "Every answer references the exact page number" },
    { icon: BarChart3,     color: "from-amber-500 to-amber-700",     label: "Document Comparison",  desc: "Compare findings across research papers" },
    { icon: Shield,        color: "from-purple-500 to-purple-700",   label: "Role-Based Security",  desc: "Admin, Manager, and Viewer access levels" },
  ];

  return (
    <div className="min-h-screen flex" style={{ background: "radial-gradient(ellipse at 20% 50%, #1e1b4b 0%, #0a0e1a 60%)" }}>

      {/* ── LEFT panel ── */}
      <div className="hidden lg:flex flex-col justify-center w-1/2 px-16 py-12 border-r border-indigo-500/10 relative overflow-hidden">
        {/* Background glow */}
        <div className="absolute top-1/4 -left-20 w-72 h-72 bg-indigo-600/20 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-1/4 left-1/3 w-48 h-48 bg-purple-600/15 rounded-full blur-3xl pointer-events-none" />

        {/* Logo */}
        <div className="flex items-center gap-4 mb-12">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center shadow-2xl shadow-indigo-500/40">
            <Brain className="w-7 h-7 text-white" />
          </div>
          <div>
            <h1 className="text-3xl font-black text-white tracking-tight leading-none">EKIS</h1>
            <p className="text-xs text-indigo-400 font-bold tracking-[0.2em] uppercase mt-1">
              Knowledge Intelligence
            </p>
          </div>
        </div>

        {/* Headline */}
        <h2 className="text-5xl font-black text-white leading-tight mb-4 tracking-tight">
          Your Documents.<br />
          <span className="bg-gradient-to-r from-indigo-400 via-purple-400 to-emerald-400 bg-clip-text text-transparent">
            Your Intelligence.
          </span>
        </h2>
        <p className="text-gray-400 text-lg leading-relaxed mb-12 max-w-sm">
          Upload documents, ask questions in natural language, and receive AI-generated answers with exact page citations.
        </p>

        {/* Features */}
        <div className="grid grid-cols-2 gap-3">
          {features.map(({ icon: Icon, color, label, desc }) => (
            <div
              key={label}
              className="p-4 rounded-2xl bg-white/3 border border-white/6 hover:border-indigo-500/20 transition-colors"
            >
              <div className={`w-9 h-9 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center mb-3 shadow-lg`}>
                <Icon className="w-4 h-4 text-white" />
              </div>
              <div className="text-sm font-semibold text-gray-200 mb-1">{label}</div>
              <div className="text-xs text-gray-500 leading-relaxed">{desc}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ── RIGHT panel ── */}
      <div className="flex-1 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md">
          {/* Mobile logo */}
          <div className="lg:hidden flex items-center gap-3 mb-8">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center">
              <Brain className="w-5 h-5 text-white" />
            </div>
            <span className="text-2xl font-black text-white">EKIS</span>
          </div>

          {/* Card */}
          <div className="bg-gray-900/80 backdrop-blur-xl border border-gray-800 rounded-3xl p-8 shadow-2xl shadow-black/50">
            <div className="mb-8">
              <h3 className="text-2xl font-bold text-white mb-1">Welcome back</h3>
              <p className="text-gray-500 text-sm">Sign in to access your knowledge base</p>
            </div>

            <form onSubmit={handleLogin} className="space-y-5">
              <Input
                label="Email Address"
                type="email"
                placeholder="you@company.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
              />
              <Input
                label="Password"
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={e => setPassword(e.target.value)}
              />
              {error && (
                <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3">
                  {error}
                </div>
              )}
              <Button type="submit" size="lg" loading={loading} className="w-full mt-2">
                Sign In →
              </Button>
            </form>

            <div className="mt-6 pt-6 border-t border-gray-800 text-center">
              <p className="text-sm text-gray-500 mb-3">Don&apos;t have an account?</p>
              <Button
                variant="secondary"
                className="w-full"
                onClick={() => router.push("/register")}
              >
                Create Account
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
