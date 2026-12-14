import React, { useEffect, useState } from "react";
import { BookOpen, Lock, Send, Sparkles } from "lucide-react";
import { apiFetch } from "../api/client";
import { SpeakButton, VoiceControls } from "../components/VoiceControls";

const SAMPLE_QUESTIONS = [
  "How do AVL tree rotations and balance factor work?",
  "Explain 1NF, 2NF, and 3NF normalization steps",
  "How does Banker's algorithm check for Safe State?",
  "Who won the 2011 Cricket World Cup?",
];

export function StudentChatPage() {
  const [subjects, setSubjects] = useState([]);
  const [notes, setNotes] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState("All");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text:
        "Vanakkam! I am NalVazhi Guru, your 24/7 private study companion. Ask any doubt from your faculty's uploaded notes — I follow your teacher's exact method and always cite the slide or page number.",
      citations: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [lang, setLang] = useState("en-IN");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    Promise.all([apiFetch("/api/guru/subjects"), apiFetch("/api/guru/notes")])
      .then(([subjRes, notesRes]) => {
        setSubjects(subjRes.subjects || []);
        setNotes(notesRes.notes || []);
      })
      .catch(() => {});
  }, []);

  async function askQuestion(questionOverride) {
    const q = (questionOverride ?? input).trim();
    if (!q || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await apiFetch("/api/guru/ask", {
        method: "POST",
        body: JSON.stringify({
          question: q,
          subject: selectedSubject === "All" ? null : selectedSubject,
        }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          citations: res.citations || [],
          found: res.found,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Error: ${err.message}`, citations: [] },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    askQuestion();
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
      {/* Left Sidebar: Privacy Promise & Available Notes */}
      <div className="lg:col-span-1 space-y-4">
        <div className="bg-teal-50/95 border border-teal-200 rounded-2xl p-4 shadow-sm">
          <div className="flex items-center gap-2 text-teal-800 font-semibold text-xs mb-1.5">
            <Lock className="w-4 h-4" />
            <span>100% Private Doubt Chat</span>
          </div>
          <p className="text-xs text-teal-900 leading-relaxed">
            Your questions are never visible to mentors or faculty and never affect your Radar status.
            Only anonymous topic counts help teachers decide what to revise.
          </p>
        </div>

        <div className="bg-white/95 border border-slate-200 rounded-2xl p-4 shadow-sm">
          <div className="flex items-center gap-2 text-slate-900 font-semibold text-xs mb-3">
            <BookOpen className="w-4 h-4 text-teal-700" />
            <span>Faculty Notes Indexed ({notes.length})</span>
          </div>
          <div className="space-y-2.5 max-h-[360px] overflow-y-auto">
            {notes.map((n) => (
              <div key={n.id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
                <div className="text-[11px] font-semibold text-teal-700">{n.subject}</div>
                <div className="text-xs font-medium text-slate-800 truncate">{n.filename}</div>
                <div className="text-[11px] text-slate-500">
                  {n.total_pages_or_slides} {n.file_type === "pptx" ? "slides" : "pages"}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Main Guru Chat Area */}
      <div className="lg:col-span-3 bg-white/95 rounded-2xl border border-teal-100 shadow-sm flex flex-col min-h-[560px]">
        <div className="px-5 py-3.5 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-teal-600 text-white flex items-center justify-center">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-sm sm:text-base font-bold text-slate-900">NalVazhi Guru</h1>
              <p className="text-[11px] text-slate-500">
                Answers strictly from uploaded notes • Always cites Slide/Page
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <select
              value={selectedSubject}
              onChange={(e) => setSelectedSubject(e.target.value)}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <option value="All">All Subjects</option>
              {subjects.map((subj) => (
                <option key={subj} value={subj}>
                  {subj}
                </option>
              ))}
            </select>
            <VoiceControls
              lang={lang}
              onLangChange={setLang}
              onTranscript={(t) => setInput(t)}
              disabled={loading}
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-4 max-h-[420px]">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed ${
                  m.role === "user"
                    ? "bg-gradient-to-r from-sky-600 to-teal-600 text-white"
                    : "bg-slate-100 text-slate-800 border border-slate-200/70"
                }`}
              >
                {m.text}
              </div>

              {m.citations && m.citations.length > 0 && (
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {m.citations.map((c, ci) => (
                    <span
                      key={ci}
                      className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-sky-50 text-sky-800 border border-sky-200"
                    >
                      {c.subject}: {c.label}
                    </span>
                  ))}
                </div>
              )}

              {m.role === "assistant" && idx > 0 && (
                <div className="mt-1.5">
                  <SpeakButton text={m.text} lang={lang} />
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="text-xs text-slate-500 italic">Searching faculty notes...</div>
          )}
        </div>

        <div className="px-5 pb-2.5 flex flex-wrap gap-1.5">
          {SAMPLE_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => askQuestion(q)}
              className="text-[11px] px-2.5 py-1 rounded-full bg-teal-50 text-teal-800 border border-teal-200 hover:bg-teal-100 transition"
            >
              {q}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="p-4 border-t border-slate-100 flex items-center gap-2.5">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a doubt from your notes (or tap Mic to speak & edit before sending)..."
            className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-sm font-medium transition"
          >
            <Send className="w-4 h-4" />
            <span>Ask</span>
          </button>
        </form>
      </div>
    </div>
  );
}
