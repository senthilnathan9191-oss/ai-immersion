import React, { useState } from "react";
import { ShieldCheck, Eye, EyeOff, Mic } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { BrandLayout } from "../components/BrandLayout";

export function PrivacyNoticePage() {
  const { user, acknowledgePrivacy } = useAuth();
  const [checked, setChecked] = useState(false);
  const [saving, setSaving] = useState(false);

  async function handleContinue() {
    if (!checked || saving) return;
    setSaving(true);
    try {
      await acknowledgePrivacy();
    } finally {
      setSaving(false);
    }
  }

  return (
    <BrandLayout>
      <div className="max-w-2xl mx-auto my-6 bg-white/95 rounded-2xl border border-teal-100 shadow-sm p-6 sm:p-8">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-11 h-11 rounded-xl bg-teal-50 text-teal-700 flex items-center justify-center shrink-0">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              What is tracked and who can see it
            </h1>
            <p className="text-xs text-slate-500">
              Welcome, {user?.full_name}. Please review how NalVazhi protects your privacy before continuing.
            </p>
          </div>
        </div>

        <div className="space-y-4 text-sm text-slate-700 leading-relaxed">
          <div className="p-4 rounded-xl bg-teal-50/70 border border-teal-200 flex gap-3">
            <EyeOff className="w-5 h-5 text-teal-700 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-teal-900">Your NalVazhi Guru doubts are 100% private</p>
              <p className="text-xs text-teal-800 mt-1">
                No mentor or faculty member can ever see the questions you ask NalVazhi Guru.
                Only the anonymous topic name (for example, &ldquo;AVL Tree Rotations&rdquo;) is counted
                toward the class Confusion Heatmap so teachers know which concepts to explain again.
                Asking doubts NEVER affects your support priority.
              </p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-sky-50/70 border border-sky-200 flex gap-3">
            <Eye className="w-5 h-5 text-sky-700 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-sky-900">What your assigned mentor sees in NalVazhi Radar</p>
              <p className="text-xs text-sky-800 mt-1">
                Only your assigned mentor can see your attendance trends, internal test marks,
                assignment submission counts, and arrear history — solely to offer timely academic support.
                Other mentors cannot view your record, and no personal background data (gender, caste,
                religion, or family income) is ever used.
              </p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex gap-3">
            <Mic className="w-5 h-5 text-slate-700 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-slate-900">Voice &amp; Microphone Disclosure</p>
              <p className="text-xs text-slate-700 mt-1">
                Voice is converted to text in your browser. Our app never saves audio. Your browser&apos;s speech service may process it.
              </p>
            </div>
          </div>
        </div>

        <label className="mt-6 flex items-start gap-3 p-3.5 rounded-xl border border-slate-200 hover:bg-slate-50 cursor-pointer">
          <input
            type="checkbox"
            checked={checked}
            onChange={(e) => setChecked(e.target.checked)}
            className="mt-0.5 w-4 h-4 text-teal-600 rounded border-slate-300 focus:ring-teal-500"
          />
          <span className="text-xs sm:text-sm text-slate-800">
            I understand what is tracked, who can see it, and that my Guru chat questions remain private.
          </span>
        </label>

        <button
          type="button"
          onClick={handleContinue}
          disabled={!checked || saving}
          className="mt-5 w-full py-2.5 px-4 rounded-xl bg-gradient-to-r from-sky-600 to-teal-600 hover:from-sky-700 hover:to-teal-700 disabled:opacity-50 text-white text-sm font-semibold transition"
        >
          {saving ? "Saving..." : "Acknowledge & Enter NalVazhi Guru"}
        </button>
      </div>
    </BrandLayout>
  );
}
