/** API client for Notice2Action India FastAPI endpoints. */

async function parseErrorResponse(response) {
  try {
    const data = await response.json();
    if (data?.detail) return String(data.detail);
  } catch {
    // Ignore JSON parse fallback
  }
  return `Request failed with status ${response.status}`;
}

export async function fetchSamples() {
  const response = await fetch("/api/samples");
  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }
  const data = await response.json();
  return data.samples || [];
}

export async function analyzeDocument({ file, rawText, language }) {
  const formData = new FormData();
  if (file) {
    formData.append("file", file);
  } else {
    formData.append("raw_text", rawText || "");
  }
  formData.append("language", language || "en");

  const response = await fetch("/api/analyze", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }
  return response.json();
}

export async function reverifyDocument({ extraction, confirmedFieldKeys, rawText }) {
  const response = await fetch("/api/reverify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      extraction,
      confirmed_field_keys: confirmedFieldKeys,
      raw_text: rawText || null,
    }),
  });

  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }
  return response.json();
}

export async function downloadIcsReminder({ title, isoDate, organisation, description }) {
  const response = await fetch("/api/export-ics", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title,
      iso_date: isoDate,
      organisation: organisation || null,
      description: description || null,
    }),
  });

  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `notice-deadline-${isoDate}.ics`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
