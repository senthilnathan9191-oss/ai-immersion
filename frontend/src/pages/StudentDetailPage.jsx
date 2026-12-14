import React, { useEffect, useState } from "react";
import { ArrowLeft, ClipboardList, Info, PlusCircle } from "lucide-react";
import { apiFetch } from "../api/client";

const OUTCOMES = ["Pending", "Improving", "Follow-up Needed", "Resolved"];

export function StudentDetailPage({ studentId, onBack }) {
  const [student, setStudent] = useState(null);
  const [actionText, setActionText] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function loadDetail() {
    setLoading(true);
    try {
      const res = await apiFetch(`/api/radar/students/${studentId}`);
      setStudent(res);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDetail();
  }, [studentId]);

  async function handleAddAction(e) {
    e.preventDefault();
    if (!actionText.trim() || saving) return;
    setSaving(true);
    try {
      await apiFetch(`/api/radar/students/${studentId}/actions`, {
        method: "POST",
        body: JSON.stringify({ action_text: actionText.trim() }),
      });
      setActionText("");
      await loadDetail();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleOutcomeChange(actionId, outcome) {
    try {
      await apiFetch(`/api/radar/actions/${actionId}`, {
        method: "PATCH",
        body: JSON.stringify({ outcome }),
      });
      await loadDetail();
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading student details...</div>;
  }

  if (!student) {
    return (
      <div className="space-y-4">
        <button onClick={onBack} className="inline-flex items-center gap-1.5 text-sm text-teal-700 font-medium">
          <ArrowLeft className="w-4 h-4" /> Back to My Students
        </button>
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error || "Student not found."}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-700 hover:text-teal-900"
      >
        <ArrowLeft className="w-4 h-4" /> Back to My Students
      </button>

      {/* Header Card */}
      <div className="bg-white/95 rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-xl font-bold text-slate-900">{student.name}</h1>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-600">
              {student.roll_no}
            </span>
            <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-600">
              Semester {student.semester}
            </span>
          </div>
          <div className="mt-2 inline-flex items-center gap-1.5 text-xs text-teal-800 bg-teal-50 border border-teal-200 rounded-lg px-3 py-1">
            <Info className="w-3.5 h-3.5" />
            <span>{student.note}</span>
          </div>
        </div>
        <div className="text-right">
          <span className="inline-block text-xs font-semibold px-3 py-1.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
            {student.tier_label}
          </span>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">{error}</div>
      )}

      {/* SHAP Plain-English Reasons + Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white/95 rounded-2xl border border-teal-100 p-6 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-1">
            Why NalVazhi Radar Flagged This Student (SHAP Reasons)
          </h2>
          <p className="text-xs text-slate-500 mb-4">
            Plain-language academic signals from attendance, marks, submissions, and arrears only.
          </p>
          <ul className="space-y-2.5">
            {(student.top_reasons || []).map((reason, idx) => (
              <li
                key={idx}
                className="p-3 rounded-xl bg-slate-50 border border-slate-200/80 text-sm text-slate-800 flex items-start gap-2.5"
              >
                <span className="w-5 h-5 rounded-full bg-teal-100 text-teal-800 text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
                  {idx + 1}
                </span>
                <span>{reason.text}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Weekly Attendance & Internal Marks */}
        <div className="bg-white/95 rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
          <div>
            <h2 className="text-sm font-bold text-slate-900 mb-3">8-Week Attendance Trend (%)</h2>
            <div className="grid grid-cols-8 gap-2 items-end h-28 pt-2">
              {student.attendance_series.map((val, i) => (
                <div key={i} className="flex flex-col items-center gap-1 h-full justify-end">
                  <span className="text-[10px] font-medium text-slate-600">{Math.round(val)}%</span>
                  <div
                    className={`w-full rounded-t ${val < 75 ? "bg-amber-400" : "bg-teal-500"}`}
                    style={{ height: `${Math.max(12, Math.round(val * 0.75))}%` }}
                  />
                  <span className="text-[10px] text-slate-400">W{i + 1}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3 pt-2 border-t border-slate-100">
            <div className="p-3 rounded-xl bg-slate-50 text-center">
              <div className="text-[11px] text-slate-500">Internal Test 1</div>
              <div className="text-lg font-bold text-slate-900">{student.test1_marks}</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 text-center">
              <div className="text-[11px] text-slate-500">Internal Test 2</div>
              <div className="text-lg font-bold text-slate-900">{student.test2_marks}</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 text-center">
              <div className="text-[11px] text-slate-500">Internal Test 3</div>
              <div className="text-lg font-bold text-slate-900">{student.test3_marks}</div>
            </div>
          </div>

          <div className="flex flex-wrap gap-4 text-xs text-slate-600 pt-1">
            <span>Missed Submissions: <strong>{student.missed_submissions}</strong></span>
            <span>Late Submissions: <strong>{student.late_submissions}</strong></span>
            <span>Previous Arrears: <strong>{student.previous_arrears}</strong></span>
          </div>
        </div>
      </div>

      {/* Mentor Action Log */}
      <div className="bg-white/95 rounded-2xl border border-slate-200 p-6 shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <ClipboardList className="w-5 h-5 text-teal-700" />
          <h2 className="text-sm font-bold text-slate-900">Mentor Support &amp; Outcome Log</h2>
        </div>

        <form onSubmit={handleAddAction} className="flex flex-col sm:flex-row gap-2.5 mb-5">
          <input
            type="text"
            value={actionText}
            onChange={(e) => setActionText(e.target.value)}
            placeholder="Log support action (e.g. Spoke to student, arranged extra DBMS class)"
            className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
          <button
            type="submit"
            disabled={saving || !actionText.trim()}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-sm font-medium transition"
          >
            <PlusCircle className="w-4 h-4" />
            {saving ? "Saving..." : "Log Action"}
          </button>
        </form>

        {(student.actions || []).length === 0 ? (
          <p className="text-xs text-slate-500 italic">No support actions logged yet for this student.</p>
        ) : (
          <div className="space-y-3">
            {student.actions.map((act) => (
              <div
                key={act.id}
                className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 flex flex-wrap items-center justify-between gap-3"
              >
                <div>
                  <p className="text-sm text-slate-800">{act.action_text}</p>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    Logged {new Date(act.created_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <label className="text-[11px] text-slate-500">Outcome:</label>
                  <select
                    value={act.outcome}
                    onChange={(e) => handleOutcomeChange(act.id, e.target.value)}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                  >
                    {OUTCOMES.map((out) => (
                      <option key={out} value={out}>
                        {out}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
