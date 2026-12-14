import React, { useState } from "react";
import { Lock, User, ArrowRight } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { BrandBackground } from "../components/BrandLayout";
import { RathinamLogo } from "../components/RathinamLogo";

const DEMO_ACCOUNTS = [
  { label: "Student (Priya)", username: "student1", role: "24/7 Guru Chat" },
  { label: "Mentor 1 (Prof. Kavitha)", username: "mentor1", role: "15 Assigned Mentees" },
  { label: "Mentor 2 (Prof. Rajeshwari)", username: "mentor2", role: "RBAC Isolation Check" },
  { label: "Faculty (Dr. Senthil)", username: "faculty1", role: "Notes & Heatmap" },
];

export function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(username, password);
    } catch (err) {
      setError(err.message || "Sign in failed");
    } finally {
      setSubmitting(false);
    }
  }

  function fillDemo(uname) {
    setUsername(uname);
    setPassword("demo123");
    setError("");
  }

  return (
    <BrandBackground>
      <div className="flex-1 flex flex-col items-center justify-center px-4 py-10">
        {/* Top College Branding at full opacity */}
        <div className="flex flex-col items-center text-center mb-6">
          <div className="bg-white/95 p-3 rounded-2xl shadow-sm border border-teal-100 mb-3">
            <RathinamLogo className="w-16 h-16" />
          </div>
          <p className="text-sm font-bold uppercase tracking-widest text-teal-800">
            Rathinam College
          </p>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 mt-1">
            NalVazhi
          </h1>
          <p className="text-sm sm:text-base text-teal-700 font-medium mt-1">
            Spot early, support always.
          </p>
        </div>

        <div className="w-full max-w-md bg-white/95 backdrop-blur rounded-2xl shadow-lg border border-teal-100 p-6 sm:p-8">
          <h2 className="text-lg font-semibold text-slate-900 mb-1">Sign in to your workspace</h2>
          <p className="text-xs text-slate-500 mb-5">
            One unified login for Students, Mentors, and Faculty.
          </p>

          {error && (
            <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Username</label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. mentor1, student1, faculty1"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="demo123"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-gradient-to-r from-sky-600 to-teal-600 hover:from-sky-700 hover:to-teal-700 text-white text-sm font-semibold shadow-sm transition disabled:opacity-60"
            >
              <span>{submitting ? "Signing in..." : "Sign In"}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-100">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2.5">
              Quick Demo Logins (password: demo123)
            </p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.username}
                  type="button"
                  onClick={() => fillDemo(acc.username)}
                  className="text-left p-2.5 rounded-xl border border-slate-200 hover:border-teal-300 hover:bg-teal-50/60 transition"
                >
                  <div className="text-xs font-semibold text-slate-800">{acc.label}</div>
                  <div className="text-[11px] text-slate-500">{acc.role}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </BrandBackground>
  );
}
