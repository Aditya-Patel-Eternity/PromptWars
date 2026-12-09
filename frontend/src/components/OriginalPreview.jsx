import { FileText } from "lucide-react";

export default function OriginalPreview({ previewUrl, fileMime, sourceTextPreview }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <FileText className="h-4 w-4 text-slate-600" />
          Original Source Document
        </h3>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
          Reference Copy
        </span>
      </div>

      {previewUrl && fileMime?.startsWith("image/") ? (
        <div className="max-h-96 overflow-auto rounded-xl border border-slate-200 bg-slate-100 p-2">
          <img
            src={previewUrl}
            alt="Uploaded document preview"
            className="mx-auto max-h-88 rounded object-contain"
          />
        </div>
      ) : previewUrl && fileMime === "application/pdf" ? (
        <iframe
          src={previewUrl}
          title="Uploaded PDF preview"
          className="h-96 w-full rounded-xl border border-slate-200 bg-slate-50"
        />
      ) : (
        <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-3.5 font-mono text-xs leading-relaxed text-slate-800">
          {sourceTextPreview || "No text preview available."}
        </pre>
      )}
    </div>
  );
}
