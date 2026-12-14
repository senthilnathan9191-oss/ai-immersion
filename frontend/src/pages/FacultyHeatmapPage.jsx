import React, { useEffect, useState } from "react";
import { Flame, RefreshCw, ShieldCheck } from "lucide-react";
import { apiFetch } from "../api/client";
import { AssistantPanel } from "../components/AssistantPanel";

function cellColor(count) {
  if (count === 0) return "bg-slate-50 text-slate-400 border-slate-100";
  if (count <= 4) return "bg-sky-50 text-sky-800 border-sky-200";
  if (count <= 9) return "bg-teal-100 text-teal-900 border-teal-200";
  if (count <= 13) return "bg-amber-100 text-amber-900 border-amber-300";
  return "bg-rose-100 text-rose-900 border-rose-300 font-bold";
}

export function FacultyHeatmapPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadHeatmap() {
    setLoading(true);
    try {
      const res = await apiFetch("/api/heatmap");
      setData(res);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadHeatmap();
  }, []);

  return (
    <div className="space-y-6">
      <div className="bg-teal-50/90 border border-teal-200 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <ShieldCheck className="w-5 h-5 text-teal-700 shrink-0 mt-0.5" />
          <div>
            <h1 className="text-base font-bold text-slate-900">
              Weekly Anonymous Confusion Heatmap
            </h1>
            <p className="text-xs sm:text-sm text-teal-800 mt-0.5">
              {data?.privacy_note || "100% anonymous topic-level counts only. No student names or raw questions are stored."}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={loadHeatmap}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white border border-teal-200 text-xs font-medium text-teal-800 hover:bg-teal-50 transition"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        <div className="lg:col-span-2 space-y-6">
          {/* Heatmap Table */}
          <div className="bg-white/95 rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">
                Topics vs Anonymous Doubt Count (Weekly)
              </h2>
              <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
                <span className="px-1.5 py-0.5 rounded bg-sky-50 border border-sky-200">Low</span>
                <span className="px-1.5 py-0.5 rounded bg-teal-100 border border-teal-200">Moderate</span>
                <span className="px-1.5 py-0.5 rounded bg-amber-100 border border-amber-300">High</span>
                <span className="px-1.5 py-0.5 rounded bg-rose-100 border border-rose-300">Spike</span>
              </div>
            </div>

            {loading ? (
              <div className="p-8 text-center text-sm text-slate-500">Loading heatmap...</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-slate-100 text-[11px] uppercase tracking-wider text-slate-500 bg-slate-50/70">
                      <th className="py-3 px-4">Subject &amp; Topic</th>
                      {(data?.weeks || []).map((w) => (
                        <th key={w} className="py-3 px-3 text-center">
                          {w}
                        </th>
                      ))}
                      <th className="py-3 px-4 text-center">Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 text-sm">
                    {(data?.rows || []).map((row, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/60">
                        <td className="py-3 px-4">
                          <div className="text-[11px] font-semibold text-teal-700">{row.subject}</div>
                          <div className="font-medium text-slate-900 text-xs sm:text-sm">{row.topic}</div>
                        </td>
                        {(data?.weeks || []).map((w) => {
                          const cnt = row.weeks[w] || 0;
                          return (
                            <td key={w} className="py-2.5 px-2 text-center">
                              <span
                                className={`inline-block min-w-[36px] py-1 px-2 rounded-lg border text-xs ${cellColor(
                                  cnt
                                )}`}
                              >
                                {cnt}
                              </span>
                            </td>
                          );
                        })}
                        <td className="py-3 px-4 text-center font-bold text-slate-900">
                          {row.total}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Topics to Re-teach */}
          <div className="bg-white/95 rounded-2xl border border-slate-200 p-5 shadow-sm">
            <div className="flex items-center gap-2 mb-3">
              <Flame className="w-5 h-5 text-amber-600" />
              <h2 className="text-sm font-bold text-slate-900">Topics to Re-teach</h2>
            </div>
            <div className="space-y-2.5">
              {(data?.reteach_topics || []).map((item, i) => (
                <div
                  key={i}
                  className="p-3.5 rounded-xl bg-amber-50/60 border border-amber-200 flex flex-wrap items-center justify-between gap-2"
                >
                  <div>
                    <div className="text-xs font-semibold text-teal-800">{item.subject}</div>
                    <div className="text-sm font-bold text-slate-900">{item.topic}</div>
                    <div className="text-xs text-slate-600 mt-0.5">{item.recommendation}</div>
                  </div>
                  <div className="text-right">
                    <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-white border border-amber-300 text-amber-900">
                      {item.total_doubts} doubts
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Faculty Assistant */}
        <div className="lg:col-span-1 lg:sticky lg:top-24">
          <AssistantPanel
            endpoint="/api/assistants/faculty"
            title="Faculty AI Assistant"
            subtitle="Ask me to explain this week's anonymous heatmap or suggest how to re-teach top confused topics."
            placeholder="e.g. Which topic should I re-teach first?"
            suggestions={[
              "Explain this week's confusion heatmap",
              "Which topic should I re-teach first and how?",
            ]}
          />
        </div>
      </div>
    </div>
  );
}
