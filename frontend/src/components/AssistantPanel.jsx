import React, { useState } from "react";
import { Send, Sparkles } from "lucide-react";
import { apiFetch } from "../api/client";
import { SpeakButton, VoiceControls } from "./VoiceControls";

export function AssistantPanel({
  endpoint,
  title,
  subtitle,
  suggestions = [],
  placeholder = "Ask a question...",
}) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: subtitle,
    },
  ]);
  const [input, setInput] = useState("");
  const [lang, setLang] = useState("en-IN");
  const [loading, setLoading] = useState(false);

  async function sendQuestion(textToSend) {
    const q = (textToSend ?? input).trim();
    if (!q || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await apiFetch(endpoint, {
        method: "POST",
        body: JSON.stringify({ question: q }),
      });
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: res.answer, llmMode: res.llm_mode },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Unable to respond right now: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    sendQuestion();
  }

  return (
    <div className="bg-white/95 rounded-2xl border border-teal-100 shadow-sm flex flex-col h-full">
      <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-teal-50 text-teal-700 flex items-center justify-center">
            <Sparkles className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
            <p className="text-[11px] text-slate-500">Scoped strictly to your role & data</p>
          </div>
        </div>
        <VoiceControls
          lang={lang}
          onLangChange={setLang}
          onTranscript={(t) => setInput(t)}
          disabled={loading}
        />
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 max-h-[380px] min-h-[240px]">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
          >
            <div
              className={`max-w-[90%] rounded-xl px-3.5 py-2.5 text-sm whitespace-pre-wrap leading-relaxed ${
                m.role === "user"
                  ? "bg-teal-600 text-white"
                  : "bg-slate-100 text-slate-800 border border-slate-200/60"
              }`}
            >
              {m.text}
            </div>
            {m.role === "assistant" && idx > 0 && (
              <div className="mt-1 flex items-center gap-2">
                <SpeakButton text={m.text} lang={lang} />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="text-xs text-slate-500 italic">Thinking from your scoped data...</div>
        )}
      </div>

      {suggestions.length > 0 && (
        <div className="px-4 pb-2 flex flex-wrap gap-1.5">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => sendQuestion(s)}
              className="text-[11px] px-2.5 py-1 rounded-full bg-teal-50 text-teal-800 border border-teal-200 hover:bg-teal-100 transition text-left"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <form onSubmit={handleSubmit} className="p-3 border-t border-slate-100 flex items-center gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={placeholder}
          className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-sm font-medium transition"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
