export default function ReportPrintView({ extraction, verification, confirmedKeys, disclaimer }) {
  return (
    <div className="print-only hidden space-y-5 p-4 text-slate-900">
      <div className="border-b-2 border-slate-900 pb-3">
        <h1 className="text-2xl font-bold">Notice2Action India — Verified Action Report</h1>
        <p className="text-xs text-slate-600">
          Status:{" "}
          {verification.scam_signals.length > 0
            ? "Warning / Potential Scam Signals Detected"
            : verification.report_ready
            ? "Human-Confirmed Action Plan"
            : "Draft (Pending Confirmation of Uncertain Details)"}
        </p>
      </div>

      <div>
        <h2 className="text-sm font-bold uppercase text-slate-700">Summary</h2>
        <p className="mt-1 text-sm">{extraction.plain_language_summary.what_it_is}</p>
        <p className="mt-1 text-xs text-slate-700">
          Sender: {extraction.issuing_organisation.value || "Missing / Unreadable"}{" "}
          {confirmedKeys.includes("issuing_organisation") ? "[Human Confirmed]" : "[AI-Extracted]"}
        </p>
      </div>

      {verification.scam_signals.length > 0 && (
        <div className="border border-red-400 p-3">
          <h2 className="text-sm font-bold text-red-900">Scam / Safety Warnings</h2>
          <ul className="mt-1 list-disc pl-5 text-xs">
            {verification.scam_signals.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 text-xs">
        <div>
          <h2 className="font-bold uppercase text-slate-700">Dates</h2>
          <ul className="mt-1 space-y-1">
            {extraction.dates.map((d, idx) => (
              <li key={idx}>
                {d.label}: {d.iso_date_guess || d.raw_text}{" "}
                {confirmedKeys.includes(`date_${idx}`) ? "[Human Confirmed]" : "[Unconfirmed]"}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="font-bold uppercase text-slate-700">Amounts</h2>
          <ul className="mt-1 space-y-1">
            {extraction.amounts.map((a, idx) => (
              <li key={idx}>
                {a.label}:{" "}
                {a.numeric_value !== null && a.numeric_value !== undefined
                  ? `INR ${a.numeric_value}`
                  : a.raw_text}{" "}
                {confirmedKeys.includes(`amount_${idx}`) ? "[Human Confirmed]" : "[Unconfirmed]"}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div>
        <h2 className="text-sm font-bold uppercase text-slate-700">Action Checklist</h2>
        <ol className="mt-1 list-decimal space-y-1 pl-5 text-xs">
          {extraction.instructions_and_actions.map((item, idx) => (
            <li key={idx}>
              <strong>[{item.priority.toUpperCase()}] {item.title}:</strong> {item.description}
            </li>
          ))}
        </ol>
      </div>

      <p className="border-t border-slate-300 pt-2 text-[11px] text-slate-600">{disclaimer}</p>
    </div>
  );
}
