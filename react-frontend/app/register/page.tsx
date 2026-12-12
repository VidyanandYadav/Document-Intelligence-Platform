"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Brain } from "lucide-react";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirm: "" });
  const [error, setError]   = useState("");
  const [loading, setLoading] = useState(false);

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [k]: e.target.value }));

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.full_name || !form.email || !form.password) { setError("All fields are required."); return; }
    if (form.password !== form.confirm) { setError("Passwords do not match."); return; }
    if (form.password.length < 8) { setError("Password must be at least 8 characters."); return; }
    setLoading(true); setError("");
    try {
      await api.register(form.email, form.full_name, form.password);
      router.push("/login?registered=1");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-6 py-12"
         style={{ background: "radial-gradient(ellipse at 20% 50%, #1e1b4b 0%, #0a0e1a 60%)" }}>
      <div className="w-full max-w-md">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <Brain className="w-5 h-5 text-white" />
          </div>
          <span className="text-2xl font-black text-white">EKIS</span>
        </div>

        <div className="bg-gray-900/80 backdrop-blur-xl border border-gray-800 rounded-3xl p-8 shadow-2xl shadow-black/50">
          <div className="mb-8">
            <h3 className="text-2xl font-bold text-white mb-1">Create Account</h3>
            <p className="text-gray-500 text-sm">Join EKIS to manage your documents intelligently</p>
          </div>

          <form onSubmit={handleRegister} className="space-y-4">
            <Input label="Full Name"        type="text"     placeholder="John Smith"          value={form.full_name} onChange={set("full_name")} />
            <Input label="Email Address"    type="email"    placeholder="you@company.com"     value={form.email}     onChange={set("email")} />
            <Input label="Password"         type="password" placeholder="Min. 8 characters"   value={form.password}  onChange={set("password")} />
            <Input label="Confirm Password" type="password" placeholder="Re-enter password"   value={form.confirm}   onChange={set("confirm")} />

            {error && (
              <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3">
                {error}
              </div>
            )}
            <Button type="submit" size="lg" loading={loading} className="w-full mt-2">
              Create Account →
            </Button>
          </form>

          <div className="mt-6 pt-6 border-t border-gray-800 text-center">
            <p className="text-sm text-gray-500 mb-3">Already have an account?</p>
            <Button variant="secondary" className="w-full" onClick={() => router.push("/login")}>
              Sign In
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
