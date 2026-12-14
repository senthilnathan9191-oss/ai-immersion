import React, { useEffect, useState } from "react";
import { CheckCircle2, FileText, UploadCloud } from "lucide-react";
import { apiFetch } from "../api/client";

export function FacultyUploadPage() {
  const [subject, setSubject] = useState("Data Structures");
  const [file, setFile] = useState(null);
  const [notes, setNotes] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadNotes() {
    try {
      const res = await apiFetch("/api/guru/notes");
      setNotes(res.notes || []);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadNotes();
  }, []);

  async function handleUpload(e) {
    e.preventDefault();
    if (!file || !subject.trim() || uploading) return;
    setUploading(true);
    setMessage("");
    setError("");
    try {
      const formData = new FormData();
      formData.append("subject", subject.trim());
      formData.append("file", file);
      const res = await apiFetch("/api/guru/upload", {
        method: "POST",
        body: formData,
      });
      setMessage(
        `Indexed "${res.filename}" under ${res.subject} (${res.chunks_indexed} slides/pages added to FAISS).`
      );
      setFile(null);
      e.target.reset();
      await loadNotes();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="bg-white/95 rounded-2xl border border-teal-100 p-6 shadow-sm">
        <div className="flex items-center gap-2.5 mb-2">
          <UploadCloud className="w-5 h-5 text-teal-700" />
          <h1 className="text-base font-bold text-slate-900">
            Upload Lecture Notes for NalVazhi Guru
          </h1>
        </div>
        <p className="text-xs text-slate-600 mb-5">
          Upload the same PDF or PPTX notes you share on Microsoft Teams. NalVazhi Guru will answer
          students strictly from these files and cite exact Slide/Page numbers.
        </p>

        {message && (
          <div className="mb-4 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}
        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleUpload} className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Subject Name</label>
            <input
              type="text"
              required
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g. Data Structures"
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Notes File (.pdf or .pptx)
            </label>
            <input
              type="file"
              accept=".pdf,.pptx"
              required
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-teal-50 file:text-teal-700 hover:file:bg-teal-100"
            />
          </div>

          <button
            type="submit"
            disabled={uploading || !file}
            className="py-2.5 px-4 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-sm font-semibold transition"
          >
            {uploading ? "Indexing Notes..." : "Upload & Index Notes"}
          </button>
        </form>
      </div>

      <div className="bg-white/95 rounded-2xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900 mb-4">
          Uploaded &amp; Indexed Notes ({notes.length})
        </h2>
        <div className="space-y-4">
          {notes.map((n) => (
            <div key={n.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-teal-700" />
                  <span className="text-sm font-semibold text-slate-900">{n.filename}</span>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200 font-medium">
                    {n.subject}
                  </span>
                </div>
                <span className="text-xs text-slate-500">
                  {n.total_pages_or_slides} {n.file_type === "pptx" ? "slides" : "pages"} • By {n.uploaded_by_name}
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5 mt-2">
                {(n.topics || []).map((t, idx) => (
                  <span
                    key={idx}
                    className="text-[11px] px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700"
                  >
                    {n.file_type === "pptx" ? "Slide" : "Page"} {t.page_or_slide}: {t.topic}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
