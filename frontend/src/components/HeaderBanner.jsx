import { FileCheck2, RotateCcw, ShieldAlert } from "lucide-react";

export default function HeaderBanner({ hasResult, onReset }) {
  return (
    <header className="no-print border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
            <FileCheck2 className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900 sm:text-xl">
              Notice2Action India
            </h1>
            <p className="text-xs text-slate-600 sm:text-sm">
              Plain-language document clarity, deterministic verification &amp; safe next steps
            </p>
          </div>
        </div>

        {hasResult && (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <RotateCcw className="h-4 w-4" />
            Analyze Another Document
          </button>
        )}
      </div>

      <div className="border-t border-amber-200 bg-amber-50/90 px-4 py-2 text-xs text-amber-950 sm:px-6">
        <div className="mx-auto flex max-w-6xl items-center gap-2">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" />
          <span>
            <strong>Informational aid only — not legal advice.</strong> Uploaded files are processed temporarily and never stored. Always confirm critical deadlines, amounts, and official portals directly.
          </span>
        </div>
      </div>
    </header>
  );
}
