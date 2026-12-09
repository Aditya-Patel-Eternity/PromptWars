import { AlertOctagon, CheckCircle2, Info, ShieldCheck, ShieldAlert } from "lucide-react";

const STATUS_CONFIG = {
  verified_consistent: {
    container: "border-emerald-300 bg-emerald-50",
    titleColor: "text-emerald-950",
    badge: "bg-emerald-100 text-emerald-900",
    label: "Deterministic Checks Passed",
  },
  needs_confirmation: {
    container: "border-amber-300 bg-amber-50",
    titleColor: "text-amber-950",
    badge: "bg-amber-100 text-amber-900",
    label: "Needs Human Confirmation",
  },
  warning_detected: {
    container: "border-red-300 bg-red-50",
    titleColor: "text-red-950",
    badge: "bg-red-100 text-red-900",
    label: "Verification Warning / Red Flags",
  },
};

const CHECK_ICON = {
  pass: <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />,
  warning: <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />,
  alert: <AlertOctagon className="h-4 w-4 shrink-0 text-red-600" />,
  info: <Info className="h-4 w-4 shrink-0 text-sky-600" />,
};

export default function VerificationPanel({ verification }) {
  const config = STATUS_CONFIG[verification.overall_status] || STATUS_CONFIG.needs_confirmation;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-emerald-700" />
          <h3 className="text-base font-semibold text-slate-900">
            Deterministic Verification Layer
          </h3>
        </div>
        <span className="rounded-full bg-slate-900 px-2.5 py-0.5 text-xs font-semibold text-white">
          Rule-Based Check (0 AI Guessing)
        </span>
      </div>

      <div className={`mb-4 rounded-xl border p-3.5 ${config.container}`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className={`text-sm font-bold ${config.titleColor}`}>{config.label}</span>
          <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${config.badge}`}>
            {verification.report_ready ? "Ready for Action Report" : "Review Required Below"}
          </span>
        </div>
        <p className="mt-1 text-xs text-slate-700">{verification.trust_notice}</p>
      </div>

      {verification.scam_signals.length > 0 && (
        <div className="mb-4 rounded-xl border-2 border-red-300 bg-red-50 p-4">
          <h4 className="flex items-center gap-2 text-sm font-bold text-red-950">
            <AlertOctagon className="h-4 w-4 text-red-700" />
            High-Risk Scam / Pressure Signals Detected
          </h4>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs font-medium text-red-900">
            {verification.scam_signals.map((signal, idx) => (
              <li key={idx}>{signal}</li>
            ))}
          </ul>
          <p className="mt-2.5 text-xs font-semibold text-red-950">
            Safety Tip: Do NOT pay via personal UPI, click shortened links, or install screen-sharing apps. Report cyber fraud on cybercrime.gov.in or helpline 1930.
          </p>
        </div>
      )}

      {verification.official_domains_found.length > 0 && (
        <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950">
          <strong>Recognized Indian Official Domain Pattern(s):</strong>{" "}
          {verification.official_domains_found.join(", ")}.{" "}
          <span className="text-emerald-800">
            (Still verify exact spelling in your browser before entering credentials.)
          </span>
        </div>
      )}

      <ul className="space-y-2">
        {verification.checks.map((check) => (
          <li
            key={check.rule_id}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs"
          >
            {CHECK_ICON[check.status] || CHECK_ICON.info}
            <div>
              <p className="font-semibold text-slate-900">{check.label}</p>
              <p className="mt-0.5 text-slate-700">{check.detail}</p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
