import React, { useEffect, useRef, useState } from "react";
import { Mic, MicOff, Volume2, Square } from "lucide-react";

export function VoiceControls({ lang, onLangChange, onTranscript, disabled = false }) {
  const [listening, setListening] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const recognitionRef = useRef(null);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore cleanup error
        }
      }
    };
  }, []);

  function toggleListening() {
    if (disabled) return;

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      setStatusMsg("Voice input is not supported in this browser (try Chrome or Edge). Please type below.");
      return;
    }

    setStatusMsg("");
    try {
      const rec = new SpeechRec();
      rec.lang = lang;
      rec.interimResults = true;
      rec.maxAlternatives = 1;
      rec.continuous = false;

      rec.onstart = () => {
        setListening(true);
        setStatusMsg("");
      };

      rec.onresult = (event) => {
        let transcript = "";
        for (let i = 0; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        if (transcript.trim()) {
          onTranscript(transcript.trim());
        }
      };

      rec.onerror = (event) => {
        setListening(false);
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          setStatusMsg("Microphone permission denied. Please allow mic access or type your message.");
        } else if (event.error === "no-speech") {
          setStatusMsg("No speech detected. Tap the mic to try again or type below.");
        } else {
          setStatusMsg(`Voice input unavailable (${event.error}). You can type your message below.`);
        }
      };

      rec.onend = () => {
        setListening(false);
      };

      recognitionRef.current = rec;
      rec.start();
    } catch {
      setListening(false);
      setStatusMsg("Could not start voice recognition. Please type your message.");
    }
  }

  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-1.5">
        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-medium">
          <button
            type="button"
            onClick={() => onLangChange("en-IN")}
            className={`px-2 py-1 rounded-md transition ${
              lang === "en-IN" ? "bg-white text-teal-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
            }`}
            title="English (India)"
          >
            EN
          </button>
          <button
            type="button"
            onClick={() => onLangChange("ta-IN")}
            className={`px-2 py-1 rounded-md transition ${
              lang === "ta-IN" ? "bg-white text-teal-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
            }`}
            title="Tamil (India)"
          >
            தமிழ்
          </button>
        </div>

        <button
          type="button"
          onClick={toggleListening}
          disabled={disabled}
          aria-label={listening ? "Stop listening" : "Start voice input"}
          className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition ${
            listening
              ? "bg-rose-50 text-rose-700 border-rose-300 animate-pulse"
              : "bg-teal-50 text-teal-700 border-teal-200 hover:bg-teal-100"
          }`}
          title="Speak your question (never records audio; converts to editable text in browser)"
        >
          {listening ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}
          <span>{listening ? "listening..." : "Mic"}</span>
        </button>
      </div>

      {statusMsg && (
        <p className="text-[11px] text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1">
          {statusMsg}
        </p>
      )}
    </div>
  );
}

export function SpeakButton({ text, lang = "en-IN" }) {
  const [speaking, setSpeaking] = useState(false);

  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    return null;
  }

  function handleSpeak() {
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }

    window.speechSynthesis.cancel();
    const cleanText = text.replace(/\*\*/g, "").replace(/•/g, "");
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.lang = lang;
    const voices = window.speechSynthesis.getVoices();
    const match = voices.find((v) => v.lang.toLowerCase().startsWith(lang.toLowerCase().slice(0, 2)));
    if (match) utterance.voice = match;
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  }

  return (
    <button
      type="button"
      onClick={handleSpeak}
      className="inline-flex items-center gap-1 text-[11px] font-medium text-teal-700 hover:text-teal-900 bg-teal-50 hover:bg-teal-100 border border-teal-200 rounded px-2 py-0.5 transition"
    >
      {speaking ? <Square className="w-3 h-3" /> : <Volume2 className="w-3 h-3" />}
      {speaking ? "Stop audio" : "Read answer aloud"}
    </button>
  );
}
