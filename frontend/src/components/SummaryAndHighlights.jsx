import { AlertTriangle, Building2, Calendar, IndianRupee, Sparkles } from "lucide-react";

const DOC_TYPE_LABELS = {
  electricity_bill: "Electricity Bill / Notice",
  water_gas_bill: "Water / Gas Utility Bill",
  municipal_tax: "Municipal / Property Tax",
  traffic_challan: "Traffic E-Challan",
  bank_or_kyc_notice: "Bank / KYC Notice",
  government_benefit: "Government Benefit / Scheme",
  legal_or_court_notice: "Legal / Court Notice",
  housing_society: "Housing Society Notice",
  suspected_scam: "Suspected Scam / Phishing",
  other: "Other Document",
};

function ConfidenceBadge({ confidence, missing }) {
  if (missing) {
    return (
      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
        Missing / Unreadable
      </span>
    );
  }
  const styles = {
    high: "bg-sky-100 text-sky-900",
    medium: "bg-amber-100 text-amber-900",
    low: "bg-red-100 text-red-900",
  };
  return (
    <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${styles[confidence] || styles.low}`}>
      AI Confidence: {confidence}
    </span>
  );
}

export default function SummaryAndHighlights({ extraction, confirmedKeys }) {
  const summary = extraction.plain_language_summary;
  const org = extraction.issuing_organisation;

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-sky-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-sky-600" />
            <h3 className="text-base font-semibold text-slate-900">Plain-Language Explanation</h3>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-xs font-semibold text-sky-900">
              AI-Extracted Summary
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
              {DOC_TYPE_LABELS[extraction.document_type] || extraction.document_type}
            </span>
          </div>
        </div>

        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          <div className="rounded-xl bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              What this is
            </dt>
            <dd className="mt-1 text-slate-900">{summary.what_it_is}</dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Who appears to have sent it
            </dt>
            <dd className="mt-1 text-slate-900">{summary.who_sent_it}</dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Why you received it
            </dt>
            <dd className="mt-1 text-slate-900">{summary.why_received}</dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              What happens if ignored
            </dt>
            <dd className="mt-1 text-slate-900">{summary.if_ignored}</dd>
          </div>
        </dl>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-slate-900">
            Highlighted Key Details
          </h3>
          <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-xs font-medium text-sky-800">
            Verify quotes against original document
          </span>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-200 p-3.5">
            <div className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-600">
                <Building2 className="h-3.5 w-3.5" />
                Issuing Organisation
              </span>
              {confirmedKeys.includes("issuing_organisation") ? (
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-900">
                  Human Confirmed
                </span>
              ) : (
                <ConfidenceBadge
                  confidence={org.confidence}
                  missing={org.is_missing_or_unreadable || !org.value}
                />
              )}
            </div>
            <p className="mt-2 text-sm font-semibold text-slate-900">
              {org.value || "Not readable / missing"}
            </p>
            {org.source_quote && (
              <p className="mt-1 text-xs text-slate-500">Quote: “{org.source_quote}”</p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 p-3.5">
            <span className="text-xs font-semibold uppercase text-slate-600">
              Reference / Consumer IDs
            </span>
            {extraction.reference_numbers.length === 0 ? (
              <p className="mt-2 text-sm font-medium text-amber-800">
                No reference number extracted
              </p>
            ) : (
              <ul className="mt-2 space-y-2">
                {extraction.reference_numbers.map((ref, idx) => (
                  <li key={`${ref.label}-${idx}`} className="text-sm">
                    <div className="flex flex-wrap items-center justify-between gap-1">
                      <span className="font-medium text-slate-700">{ref.label}:</span>
                      {confirmedKeys.includes(`reference_${idx}`) ? (
                        <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-900">
                          Human Confirmed
                        </span>
                      ) : (
                        <ConfidenceBadge
                          confidence={ref.confidence}
                          missing={ref.is_missing_or_unreadable || !ref.value}
                        />
                      )}
                    </div>
                    <p className="font-mono text-sm font-semibold text-slate-900">
                      {ref.value || "Missing / Unreadable"}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-3.5">
            <span className="flex items-center gap-1.5 text-xs font-semibold uppercase text-amber-900">
              <Calendar className="h-3.5 w-3.5" />
              Important Dates &amp; Deadlines
            </span>
            {extraction.dates.length === 0 ? (
              <p className="mt-2 text-sm text-slate-600">No dates found in document.</p>
            ) : (
              <ul className="mt-2 space-y-2.5">
                {extraction.dates.map((item, idx) => (
                  <li key={`${item.label}-${idx}`} className="rounded-lg bg-white p-2.5 shadow-2xs">
                    <div className="flex flex-wrap items-center justify-between gap-1">
                      <span className="text-xs font-semibold text-slate-700">{item.label}</span>
                      {confirmedKeys.includes(`date_${idx}`) ? (
                        <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-900">
                          Human Confirmed
                        </span>
                      ) : item.is_ambiguous_format ? (
                        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                          Ambiguous DD/MM
                        </span>
                      ) : (
                        <ConfidenceBadge confidence={item.confidence} missing={!item.iso_date_guess} />
                      )}
                    </div>
                    <p className="mt-1 text-sm font-bold text-slate-900">
                      {item.iso_date_guess || item.raw_text}
                      {item.iso_date_guess && item.raw_text !== item.iso_date_guess && (
                        <span className="ml-2 text-xs font-normal text-slate-500">
                          (Printed: {item.raw_text})
                        </span>
                      )}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-3.5">
            <span className="flex items-center gap-1.5 text-xs font-semibold uppercase text-indigo-900">
              <IndianRupee className="h-3.5 w-3.5" />
              Monetary Amounts
            </span>
            {extraction.amounts.length === 0 ? (
              <p className="mt-2 text-sm text-slate-600">No monetary amounts found.</p>
            ) : (
              <ul className="mt-2 space-y-2.5">
                {extraction.amounts.map((amt, idx) => (
                  <li key={`${amt.label}-${idx}`} className="rounded-lg bg-white p-2.5 shadow-2xs">
                    <div className="flex flex-wrap items-center justify-between gap-1">
                      <span className="text-xs font-semibold text-slate-700">{amt.label}</span>
                      {confirmedKeys.includes(`amount_${idx}`) ? (
                        <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-900">
                          Human Confirmed
                        </span>
                      ) : (
                        <ConfidenceBadge
                          confidence={amt.confidence}
                          missing={amt.numeric_value === null || amt.numeric_value === undefined}
                        />
                      )}
                    </div>
                    <p className="mt-1 text-sm font-bold text-slate-900">
                      {amt.numeric_value !== null && amt.numeric_value !== undefined
                        ? `₹${amt.numeric_value.toLocaleString("en-IN")}`
                        : amt.raw_text}
                      <span className="ml-2 text-xs font-normal text-slate-500">
                        (Printed: {amt.raw_text})
                      </span>
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {extraction.uncertainties_and_gaps.length > 0 && (
          <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-3.5">
            <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-amber-950">
              <AlertTriangle className="h-4 w-4 text-amber-700" />
              Uncertain, Missing, or Unreadable Information Noted by AI
            </h4>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-amber-950">
              {extraction.uncertainties_and_gaps.map((gap, idx) => (
                <li key={idx}>{gap}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
