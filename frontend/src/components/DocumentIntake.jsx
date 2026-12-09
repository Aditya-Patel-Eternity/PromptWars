import { useRef, useState } from "react";
import { FileText, FileUp, Loader2, Sparkles, Type } from "lucide-react";

const MAX_BYTES = 5 * 1024 * 1024;
const MAX_TEXT_CHARS = 15000;

export default function DocumentIntake({ samples, isLoading, error, onAnalyze }) {
  const [mode, setMode] = useState("file");
  const [selectedFile, setSelectedFile] = useState(null);
  const [rawText, setRawText] = useState("");
  const [language, setLanguage] = useState("en");
  const [localError, setLocalError] = useState("");
  const fileInputRef = useRef(null);

  function handleFileChange(event) {
    setLocalError("");
    const file = event.target.files?.[0];
    if (!file) return;

    if (file.size > MAX_BYTES) {
      setLocalError("File exceeds the 5 MB limit. Please upload a smaller image or PDF.");
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  }

  function handleLoadSample(sample) {
    setLocalError("");
    setSelectedFile(null);
    setMode("text");
    setRawText(sample.text);
  }

  function handleSubmit(event) {
    event.preventDefault();
    setLocalError("");

    if (mode === "file") {
      if (!selectedFile) {
        setLocalError("Please choose an image (JPG, PNG, WEBP) or PDF file first.");
        return;
      }
      onAnalyze({ file: selectedFile, rawText: "", language });
      return;
    }

    const trimmed = rawText.trim();
    if (!trimmed) {
      setLocalError("Please paste document text or load one of the Indian demo notices.");
      return;
    }
    if (trimmed.length > MAX_TEXT_CHARS) {
      setLocalError(`Text exceeds ${MAX_TEXT_CHARS.toLocaleString()} characters.`);
      return;
    }
    onAnalyze({ file: null, rawText: trimmed, language });
  }

  const combinedError = localError || error;

  return (
    <section className="mx-auto max-w-4xl rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Step 1: Upload or Paste Your Document
          </h2>
          <p className="text-sm text-slate-600">
            Bills, municipal notices, traffic challans, bank alerts, or suspicious messages.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5">
          <label htmlFor="lang-select" className="text-xs font-medium text-slate-700">
            Explanation:
          </label>
          <select
            id="lang-select"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="bg-transparent text-sm font-semibold text-slate-900 focus:outline-none"
          >
            <option value="en">Simple English</option>
            <option value="hi">Simple Hindi (सरल हिंदी)</option>
          </select>
        </div>
      </div>

      {samples.length > 0 && (
        <div className="mb-5 rounded-xl border border-indigo-100 bg-indigo-50/70 p-3.5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-indigo-900">
            <Sparkles className="h-3.5 w-3.5" />
            Try Built-In Indian Demo Notices (No Personal Data Needed)
          </div>
          <div className="flex flex-wrap gap-2">
            {samples.map((sample) => (
              <button
                key={sample.id}
                type="button"
                onClick={() => handleLoadSample(sample)}
                className="rounded-lg border border-indigo-200 bg-white px-3 py-1.5 text-left text-xs font-medium text-indigo-900 transition hover:border-indigo-400 hover:bg-indigo-50"
              >
                <span className="font-semibold">{sample.category}:</span> {sample.title}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="mb-4 flex gap-2 border-b border-slate-200 pb-3">
        <button
          type="button"
          onClick={() => setMode("file")}
          className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
            mode === "file"
              ? "bg-indigo-600 text-white shadow-sm"
              : "bg-slate-100 text-slate-700 hover:bg-slate-200"
          }`}
        >
          <FileUp className="h-4 w-4" />
          Upload Image or PDF
        </button>
        <button
          type="button"
          onClick={() => setMode("text")}
          className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
            mode === "text"
              ? "bg-indigo-600 text-white shadow-sm"
              : "bg-slate-100 text-slate-700 hover:bg-slate-200"
          }`}
        >
          <Type className="h-4 w-4" />
          Paste Notice Text
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === "file" ? (
          <div
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click();
            }}
            className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-6 py-10 text-center transition hover:border-indigo-400 hover:bg-indigo-50/30"
          >
            <FileText className="mb-3 h-10 w-10 text-indigo-600" />
            <p className="text-sm font-semibold text-slate-800">
              {selectedFile ? selectedFile.name : "Click to choose a photo or PDF of your document"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {selectedFile
                ? `${(selectedFile.size / 1024).toFixed(1)} KB • Ready to analyze`
                : "Supports JPG, PNG, WEBP, or PDF (max 5 MB). Never permanently stored."}
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp,application/pdf"
              onChange={handleFileChange}
              className="hidden"
            />
          </div>
        ) : (
          <div>
            <textarea
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              rows={8}
              placeholder="Paste the text from an SMS, email, bill, or notice here..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 p-3.5 text-sm text-slate-900 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
            <div className="mt-1 flex justify-between text-xs text-slate-500">
              <span>Tip: Include the full header, dates, amounts, and links if present.</span>
              <span>
                {rawText.length.toLocaleString()} / {MAX_TEXT_CHARS.toLocaleString()} chars
              </span>
            </div>
          </div>
        )}

        {combinedError && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {combinedError}
          </div>
        )}

        <div className="flex items-center justify-end">
          <button
            type="submit"
            disabled={isLoading}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing &amp; Running Verification Rules...
              </>
            ) : (
              "Analyze & Verify Document"
            )}
          </button>
        </div>
      </form>
    </section>
  );
}
