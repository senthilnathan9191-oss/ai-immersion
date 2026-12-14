import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, ChevronRight, HeartHandshake, Info, Users } from "lucide-react";
import { apiFetch } from "../api/client";
import { AssistantPanel } from "../components/AssistantPanel";
import { StudentDetailPage } from "./StudentDetailPage";

const TIER_STYLES = {
  "Needs Support": "bg-amber-50 text-amber-800 border-amber-200",
  Medium: "bg-sky-50 text-sky-800 border-sky-200",
  Low: "bg-emerald-50 text-emerald-800 border-emerald-200",
};

function SemesterArrearsChart({ data }) {
  if (!data || data.length === 0) return null;
  const maxVal = Math.max(...data.flatMap((d) => [d.avg_arrears_baseline, d.avg_arrears_with_early_support]), 3);

  return (
    <div className="bg-white/95 rounded-2xl border border-slate-200 p-5 shadow-sm">
      <div className="flex items-start justify-between gap-2 mb-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">Arrears per Semester</h3>
          <p className="text-[11px] text-slate-500">Demo institutional data (replaceable with live ERP later)</p>
        </div>
        <div className="flex items-center gap-3 text-[11px]">
          <span className="flex items-center gap-1 text-slate-600">
            <span className="w-2.5 h-2.5 rounded-sm bg-slate-300 inline-block" /> Baseline
          </span>
          <span className="flex items-center gap-1 text-teal-700 font-medium">
            <span className="w-2.5 h-2.5 rounded-sm bg-teal-500 inline-block" /> Early Support
          </span>
        </div>
      </div>

      <div className="grid grid-cols-6 gap-2 items-end h-36 pt-4">
        {data.map((d) => {
          const hBase = Math.round((d.avg_arrears_baseline / maxVal) * 100);
          const hSup = Math.round((d.avg_arrears_with_early_support / maxVal) * 100);
          return (
            <div key={d.semester} className="flex flex-col items-center gap-1.5 h-full justify-end">
              <div className="flex items-end gap-1 h-24 w-full justify-center">
                <div
                  className="w-3 sm:w-4 bg-slate-300 rounded-t transition-all"
                  style={{ height: `${hBase}%` }}
                  title={`Baseline: ${d.avg_arrears_baseline}`}
                />
                <div
                  className="w-3 sm:w-4 bg-teal-500 rounded-t transition-all"
                  style={{ height: `${hSup}%` }}
                  title={`With Early Support: ${d.avg_arrears_with_early_support}`}
                />
              </div>
              <span className="text-[11px] font-medium text-slate-600">{d.semester}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function WeeksToNoticeChart({ data }) {
  if (!data || data.length === 0) return null;

  return (
    <div className="bg-white/95 rounded-2xl border border-slate-200 p-5 shadow-sm">
      <div className="flex items-start justify-between gap-2 mb-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Weeks Between Trouble Starting &amp; Mentor Noticing
          </h3>
          <p className="text-[11px] text-slate-500">Demo comparison: Traditional (~5.5 wks) vs NalVazhi Radar</p>
        </div>
      </div>

      <div className="space-y-2.5 mt-2">
        {data.slice(0, 5).map((item) => {
          const radarPct = Math.min(100, Math.round((item.with_radar_weeks / 6) * 100));
          const tradPct = Math.min(100, Math.round((item.traditional_weeks / 6) * 100));
          return (
            <div key={item.roll_no} className="text-xs">
              <div className="flex justify-between text-slate-700 mb-1">
                <span className="font-medium">
                  {item.label} ({item.roll_no})
                </span>
                <span className="text-teal-700 font-semibold">
                  {item.with_radar_weeks}w vs {item.traditional_weeks}w
                </span>
              </div>
              <div className="relative h-3 bg-slate-100 rounded-full overflow-hidden">
                <div
                  className="absolute inset-y-0 left-0 bg-slate-300/80 rounded-full"
                  style={{ width: `${tradPct}%` }}
                />
                <div
                  className="absolute inset-y-0 left-0 bg-teal-500 rounded-full"
                  style={{ width: `${radarPct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function MentorDashboardPage() {
  const [students, setStudents] = useState([]);
  const [charts, setCharts] = useState(null);
  const [note, setNote] = useState("");
  const [selectedStudentId, setSelectedStudentId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    setLoading(true);
    try {
      const [studRes, chartRes] = await Promise.all([
        apiFetch("/api/radar/students"),
        apiFetch("/api/radar/charts"),
      ]);
      setStudents(studRes.students || []);
      setNote(studRes.note || "Flags mean 'worth a conversation', not a verdict.");
      setCharts(chartRes);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  if (selectedStudentId !== null) {
    return (
      <StudentDetailPage
        studentId={selectedStudentId}
        onBack={() => {
          setSelectedStudentId(null);
          loadDashboard();
        }}
      />
    );
  }

  const needsSupportCount = students.filter((s) => s.predicted_tier === "Needs Support").length;
  const mediumCount = students.filter((s) => s.predicted_tier === "Medium").length;
  const steadyCount = students.filter((s) => s.predicted_tier === "Low").length;

  return (
    <div className="space-y-6">
      {/* Supportive Framing Banner */}
      <div className="bg-teal-50/90 border border-teal-200 rounded-2xl p-4 flex items-start gap-3">
        <Info className="w-5 h-5 text-teal-700 shrink-0 mt-0.5" />
        <div>
          <h1 className="text-base font-bold text-slate-900">NalVazhi Radar — Your Assigned Mentees</h1>
          <p className="text-xs sm:text-sm text-teal-800 mt-0.5">
            {note} Showing only the <strong>{students.length}</strong> students assigned to you, ordered by support priority.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="bg-white/95 rounded-2xl border border-slate-200 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Total Assigned</span>
            <Users className="w-4 h-4 text-sky-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{students.length}</div>
        </div>
        <div className="bg-white/95 rounded-2xl border border-amber-200 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-amber-700 font-medium">
            <span>May Need Support</span>
            <HeartHandshake className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-amber-800 mt-1">{needsSupportCount}</div>
        </div>
        <div className="bg-white/95 rounded-2xl border border-sky-200 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-sky-700 font-medium">
            <span>Check In Soon</span>
            <AlertCircle className="w-4 h-4 text-sky-600" />
          </div>
          <div className="text-2xl font-bold text-sky-800 mt-1">{mediumCount}</div>
        </div>
        <div className="bg-white/95 rounded-2xl border border-emerald-200 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-emerald-700 font-medium">
            <span>Steady Progress</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-800 mt-1">{steadyCount}</div>
        </div>
      </div>

      {/* Main Split: Student List + Mentor Assistant */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        <div className="lg:col-span-2 bg-white/95 rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">
              Students Sorted by Support Priority
            </h2>
            <span className="text-[11px] text-slate-500">Click any student for SHAP reasons &amp; action log</span>
          </div>

          {loading ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading your assigned mentees...</div>
          ) : (
            <div className="divide-y divide-slate-100">
              {students.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setSelectedStudentId(s.id)}
                  className="w-full text-left px-5 py-4 hover:bg-teal-50/40 transition flex items-start justify-between gap-4"
                >
                  <div className="space-y-1.5 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-semibold text-sm text-slate-900">{s.name}</span>
                      <span className="text-xs text-slate-500 font-mono">{s.roll_no}</span>
                      <span
                        className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${
                          TIER_STYLES[s.predicted_tier] || TIER_STYLES.Low
                        }`}
                      >
                        {s.tier_label}
                      </span>
                      {s.action_count > 0 && (
                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
                          {s.action_count} action{s.action_count > 1 ? "s" : ""} logged
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-600 leading-relaxed">{s.summary_reason}</p>
                    <div className="flex flex-wrap gap-3 text-[11px] text-slate-500">
                      <span>Latest Att: {s.latest_attendance}%</span>
                      <span>Tests: {s.test1_marks} / {s.test2_marks} / {s.test3_marks}</span>
                      <span>Missed: {s.missed_submissions}</span>
                      <span>Arrears: {s.previous_arrears}</span>
                    </div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-400 shrink-0 mt-1" />
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-1 lg:sticky lg:top-24">
          <AssistantPanel
            endpoint="/api/assistants/mentor"
            title="Mentor AI Assistant"
            subtitle="Ask about your assigned mentees' attendance, marks, or draft a gentle check-in message."
            placeholder="e.g. Which of my students need support this week?"
            suggestions={[
              "Which of my students need support this week?",
              "Why was Priya flagged?",
              "Draft a gentle message for Priya",
            ]}
          />
        </div>
      </div>

      {/* Charts */}
      {charts && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <SemesterArrearsChart data={charts.arrears_per_semester} />
          <WeeksToNoticeChart data={charts.weeks_to_notice} />
        </div>
      )}
    </div>
  );
}
