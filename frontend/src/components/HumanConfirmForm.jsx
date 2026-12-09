import { useEffect, useState } from "react";
import { CheckSquare, Loader2 } from "lucide-react";

export default function HumanConfirmForm({
  extraction,
  verification,
  confirmedKeys,
  isReverifying,
  onConfirmAndReverify,
}) {
  const [draftExtraction, setDraftExtraction] = useState(extraction);
  const [checkedKeys, setCheckedKeys] = useState(() => new Set(confirmedKeys));

  useEffect(() => {
    setDraftExtraction(extraction);
    setCheckedKeys(new Set(confirmedKeys));
  }, [extraction, confirmedKeys]);

  const prompts = verification.confirmation_prompts || [];

  function toggleKey(key) {
    setCheckedKeys((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  function updateOrg(newVal) {
    setDraftExtraction((prev) => ({
      ...prev,
      issuing_organisation: {
        ...prev.issuing_organisation,
        value: newVal,
        is_missing_or_unreadable: !newVal.trim(),
      },
    }));
  }

  function updateDate(index, newIso) {
    setDraftExtraction((prev) => ({
      ...prev,
      dates: prev.dates.map((d, i) =>
        i === index ? { ...d, iso_date_guess: newIso || null } : d
      ),
    }));
  }

  function updateAmount(index, newNumberStr) {
    const parsed = newNumberStr === "" ? null : Number(newNumberStr);
    setDraftExtraction((prev) => ({
      ...prev,
      amounts: prev.amounts.map((a, i) =>
        i === index ? { ...a, numeric_value: Number.isNaN(parsed) ? null : parsed } : a
      ),
    }));
  }

  function updateReference(index, newVal) {
    setDraftExtraction((prev) => ({
      ...prev,
      reference_numbers: prev.reference_numbers.map((r, i) =>
        i === index
          ? { ...r, value: newVal, is_missing_or_unreadable: !newVal.trim() }
          : r
      ),
    }));
  }

  function handleSubmit(event) {
    event.preventDefault();
    onConfirmAndReverify(draftExtraction, Array.from(checkedKeys));
  }

  if (prompts.length === 0) {
    return (
      <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
        <strong>No uncertain fields flagged.</strong> You can still review the extracted values above before using the checklist below.
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border-2 border-amber-300 bg-white p-5 shadow-sm"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <CheckSquare className="h-4 w-4 text-amber-700" />
            Step 2: Review &amp; Confirm Uncertain Details
          </h3>
          <p className="text-xs text-slate-600">
            Edit any ambiguous or missing field against the original document, tick to confirm, and re-run deterministic rules (uses 0 AI tokens).
          </p>
        </div>
        <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
          {checkedKeys.size} / {prompts.length} Confirmed
        </span>
      </div>

      <div className="space-y-3">
        {prompts.map((prompt) => {
          const isChecked = checkedKeys.has(prompt.field_key);
          const dateMatch = prompt.field_key.match(/^date_(\d+)$/);
          const amountMatch = prompt.field_key.match(/^amount_(\d+)$/);
          const refMatch = prompt.field_key.match(/^reference_(\d+)$/);

          return (
            <div
              key={prompt.field_key}
              className={`rounded-xl border p-3.5 transition ${
                isChecked ? "border-emerald-300 bg-emerald-50/50" : "border-amber-200 bg-amber-50/40"
              }`}
            >
              <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                <div className="flex-1">
                  <p className="text-sm font-semibold text-slate-900">{prompt.label}</p>
                  <p className="text-xs text-slate-700">{prompt.reason}</p>

                  {prompt.field_key === "issuing_organisation" && (
                    <input
                      type="text"
                      value={draftExtraction.issuing_organisation.value || ""}
                      onChange={(e) => updateOrg(e.target.value)}
                      placeholder="Enter organisation name from original document"
                      className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                    />
                  )}

                  {dateMatch && (
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <label className="text-xs font-medium text-slate-700">
                        Confirmed Calendar Date (YYYY-MM-DD):
                      </label>
                      <input
                        type="date"
                        value={draftExtraction.dates[Number(dateMatch[1])]?.iso_date_guess || ""}
                        onChange={(e) => updateDate(Number(dateMatch[1]), e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-sm"
                      />
                    </div>
                  )}

                  {amountMatch && (
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <label className="text-xs font-medium text-slate-700">
                        Confirmed Amount (₹):
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        value={draftExtraction.amounts[Number(amountMatch[1])]?.numeric_value ?? ""}
                        onChange={(e) => updateAmount(Number(amountMatch[1]), e.target.value)}
                        className="w-40 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-sm"
                      />
                    </div>
                  )}

                  {refMatch && (
                    <input
                      type="text"
                      value={draftExtraction.reference_numbers[Number(refMatch[1])]?.value || ""}
                      onChange={(e) => updateReference(Number(refMatch[1]), e.target.value)}
                      placeholder="Enter verified reference / consumer number"
                      className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-mono text-sm"
                    />
                  )}
                </div>

                <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50">
                  <input
                    type="checkbox"
                    checked={isChecked}
                    onChange={() => toggleKey(prompt.field_key)}
                    className="h-4 w-4 accent-emerald-600"
                  />
                  Confirm against original
                </label>
              </div>
            </div>
          );
        })}
      </div>

      <div className="mt-4 flex justify-end">
        <button
          type="submit"
          disabled={isReverifying}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
        >
          {isReverifying && <Loader2 className="h-4 w-4 animate-spin" />}
          Save Edits &amp; Re-Verify
        </button>
      </div>
    </form>
  );
}
