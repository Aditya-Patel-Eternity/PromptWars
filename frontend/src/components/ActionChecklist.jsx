import { useState } from "react";
import { CalendarPlus, Download, ListChecks, Printer } from "lucide-react";

const PRIORITY_STYLES = {
  urgent: "bg-red-100 text-red-900 border-red-200",
  high: "bg-amber-100 text-amber-900 border-amber-200",
  normal: "bg-slate-100 text-slate-800 border-slate-200",
};

export default function ActionChecklist({
  extraction,
  verification,
  onDownloadIcs,
  onDownloadTextReport,
}) {
  const [completed, setCompleted] = useState(() => new Set());
  const validDates = (extraction.dates || []).filter(
    (d) => d.iso_date_guess && /^\d{4}-\d{2}-\d{2}$/.test(d.iso_date_guess)
  );

  function toggleStep(idx) {
    setCompleted((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) next.delete(idx);
      else next.add(idx);
      return next;
    });
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex items-center gap-2 text-base font-semibold text-slate-900">
          <ListChecks className="h-5 w-5 text-indigo-600" />
          Step 3: Prioritised Action Checklist
        </h3>
        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
            verification.scam_signals.length > 0
              ? "bg-red-100 text-red-900"
              : verification.report_ready
              ? "bg-emerald-100 text-emerald-900"
              : "bg-amber-100 text-amber-900"
          }`}
        >
          {verification.scam_signals.length > 0
            ? "Caution: Scam Signals Flagged"
            : verification.report_ready
            ? "Human-Confirmed Plan"
            : "Draft — Confirm Flagged Details First"}
        </span>
      </div>

      {extraction.instructions_and_actions.length === 0 ? (
        <p className="text-sm text-slate-600">No specific action items were extracted.</p>
      ) : (
        <ul className="space-y-2.5">
          {extraction.instructions_and_actions.map((action, idx) => {
            const done = completed.has(idx);
            return (
              <li
                key={idx}
                className={`rounded-xl border p-3.5 transition ${
                  done ? "border-emerald-200 bg-emerald-50/40 opacity-80" : "border-slate-200 bg-slate-50/70"
                }`}
              >
                <label className="flex cursor-pointer items-start gap-3">
                  <input
                    type="checkbox"
                    checked={done}
                    onChange={() => toggleStep(idx)}
                    className="mt-1 h-4 w-4 accent-indigo-600"
                  />
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-bold uppercase ${
                          PRIORITY_STYLES[action.priority] || PRIORITY_STYLES.normal
                        }`}
                      >
                        {action.priority}
                      </span>
                      <span
                        className={`text-sm font-semibold ${
                          done ? "line-through text-slate-500" : "text-slate-900"
                        }`}
                      >
                        {action.title}
                      </span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-slate-700">
                      {action.description}
                    </p>
                  </div>
                </label>
              </li>
            );
          })}
        </ul>
      )}

      <div className="no-print mt-5 flex flex-wrap items-center gap-2.5 border-t border-slate-200 pt-4">
        {validDates.map((d, idx) => (
          <button
            key={`${d.label}-${idx}`}
            type="button"
            onClick={() =>
              onDownloadIcs({
                title: `${d.label}: ${extraction.issuing_organisation.value || "Document Action"}`,
                isoDate: d.iso_date_guess,
                organisation: extraction.issuing_organisation.value,
                description: extraction.plain_language_summary.what_it_is,
              })
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-indigo-900 hover:bg-indigo-100"
          >
            <CalendarPlus className="h-4 w-4" />
            Add {d.label} ({d.iso_date_guess}) to Calendar (.ics)
          </button>
        ))}

        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
        >
          <Printer className="h-4 w-4" />
          Print / Save PDF Report
        </button>

        <button
          type="button"
          onClick={onDownloadTextReport}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
        >
          <Download className="h-4 w-4" />
          Download Report (.txt)
        </button>
      </div>
    </div>
  );
}
