import { useEffect, useState } from "react";

import ActionChecklist from "../components/ActionChecklist";
import DocumentIntake from "../components/DocumentIntake";
import HeaderBanner from "../components/HeaderBanner";
import HumanConfirmForm from "../components/HumanConfirmForm";
import OriginalPreview from "../components/OriginalPreview";
import ReportPrintView from "../components/ReportPrintView";
import SummaryAndHighlights from "../components/SummaryAndHighlights";
import VerificationPanel from "../components/VerificationPanel";
import {
  analyzeDocument,
  downloadIcsReminder,
  fetchSamples,
  reverifyDocument,
} from "../services/api";

function buildTextReport({ extraction, verification, confirmedKeys, disclaimer }) {
  const lines = [
    "NOTICE2ACTION INDIA - ACTION REPORT",
    "===================================",
    `Document Type: ${extraction.document_type}`,
    `Issuing Organisation: ${extraction.issuing_organisation.value || "Missing/Unreadable"}`,
    `Verification Status: ${verification.overall_status}`,
    `Report Ready (Confirmed): ${verification.report_ready ? "Yes" : "No"}`,
    "",
    "PLAIN-LANGUAGE SUMMARY",
    `- What it is: ${extraction.plain_language_summary.what_it_is}`,
    `- Why received: ${extraction.plain_language_summary.why_received}`,
    `- If ignored: ${extraction.plain_language_summary.if_ignored}`,
    "",
    "DATES & DEADLINES",
    ...(extraction.dates.length
      ? extraction.dates.map(
          (d, i) =>
            `- ${d.label}: ${d.iso_date_guess || d.raw_text} ${
              confirmedKeys.includes(`date_${i}`) ? "[Human Confirmed]" : "[AI-Extracted]"
            }`
        )
      : ["- None extracted"]),
    "",
    "AMOUNTS",
    ...(extraction.amounts.length
      ? extraction.amounts.map(
          (a, i) =>
            `- ${a.label}: ${a.numeric_value ?? a.raw_text} (${a.raw_text}) ${
              confirmedKeys.includes(`amount_${i}`) ? "[Human Confirmed]" : "[AI-Extracted]"
            }`
        )
      : ["- None extracted"]),
    "",
  ];

  if (verification.scam_signals.length > 0) {
    lines.push("SCAM / SAFETY WARNINGS", ...verification.scam_signals.map((s) => `- ${s}`), "");
  }

  lines.push(
    "PRIORITISED ACTION CHECKLIST",
    ...extraction.instructions_and_actions.map(
      (a, idx) => `${idx + 1}. [${a.priority.toUpperCase()}] ${a.title} - ${a.description}`
    ),
    "",
    `DISCLAIMER: ${disclaimer}`
  );
  return lines.join("\n");
}

export default function HomePage() {
  const [samples, setSamples] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isReverifying, setIsReverifying] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [confirmedKeys, setConfirmedKeys] = useState([]);
  const [rawTextUsed, setRawTextUsed] = useState(null);
  const [previewFile, setPreviewFile] = useState({ url: null, mime: null });

  useEffect(() => {
    fetchSamples()
      .then(setSamples)
      .catch(() => setSamples([]));
  }, []);

  useEffect(() => {
    return () => {
      if (previewFile.url) URL.revokeObjectURL(previewFile.url);
    };
  }, [previewFile.url]);

  async function handleAnalyze({ file, rawText, language }) {
    setError("");
    setIsLoading(true);
    try {
      if (previewFile.url) URL.revokeObjectURL(previewFile.url);
      if (file) {
        setPreviewFile({ url: URL.createObjectURL(file), mime: file.type });
        setRawTextUsed(null);
      } else {
        setPreviewFile({ url: null, mime: null });
        setRawTextUsed(rawText);
      }

      const data = await analyzeDocument({ file, rawText, language });
      setResult(data);
      setConfirmedKeys([]);
    } catch (err) {
      setError(err.message || "Failed to analyze document.");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleConfirmAndReverify(updatedExtraction, keys) {
    setError("");
    setIsReverifying(true);
    try {
      const updated = await reverifyDocument({
        extraction: updatedExtraction,
        confirmedFieldKeys: keys,
        rawText: rawTextUsed,
      });
      setResult((prev) => ({
        ...prev,
        extraction: updated.extraction,
        verification: updated.verification,
      }));
      setConfirmedKeys(keys);
    } catch (err) {
      setError(err.message || "Re-verification failed.");
    } finally {
      setIsReverifying(false);
    }
  }

  function handleDownloadTextReport() {
    if (!result) return;
    const text = buildTextReport({
      extraction: result.extraction,
      verification: result.verification,
      confirmedKeys,
      disclaimer: result.safety_disclaimer,
    });
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "notice2action-report.txt";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function handleReset() {
    if (previewFile.url) URL.revokeObjectURL(previewFile.url);
    setPreviewFile({ url: null, mime: null });
    setRawTextUsed(null);
    setResult(null);
    setConfirmedKeys([]);
    setError("");
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <HeaderBanner hasResult={Boolean(result)} onReset={handleReset} />

      <main className="no-print mx-auto max-w-6xl px-4 py-6 sm:px-6">
        {!result ? (
          <DocumentIntake
            samples={samples}
            isLoading={isLoading}
            error={error}
            onAnalyze={handleAnalyze}
          />
        ) : (
          <div className="space-y-6">
            {error && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                {error}
              </div>
            )}

            <div className="grid gap-6 lg:grid-cols-12">
              <div className="space-y-6 lg:col-span-5">
                <OriginalPreview
                  previewUrl={previewFile.url}
                  fileMime={previewFile.mime}
                  sourceTextPreview={result.source_text_preview}
                />
                <VerificationPanel verification={result.verification} />
              </div>

              <div className="space-y-6 lg:col-span-7">
                <SummaryAndHighlights
                  extraction={result.extraction}
                  confirmedKeys={confirmedKeys}
                />
                <HumanConfirmForm
                  extraction={result.extraction}
                  verification={result.verification}
                  confirmedKeys={confirmedKeys}
                  isReverifying={isReverifying}
                  onConfirmAndReverify={handleConfirmAndReverify}
                />
                <ActionChecklist
                  extraction={result.extraction}
                  verification={result.verification}
                  onDownloadIcs={downloadIcsReminder}
                  onDownloadTextReport={handleDownloadTextReport}
                />
              </div>
            </div>
          </div>
        )}
      </main>

      {result && (
        <ReportPrintView
          extraction={result.extraction}
          verification={result.verification}
          confirmedKeys={confirmedKeys}
          disclaimer={result.safety_disclaimer}
        />
      )}
    </div>
  );
}
