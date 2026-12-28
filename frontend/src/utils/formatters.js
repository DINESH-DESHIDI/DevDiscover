/**
 * Formatting helpers and safe parsers for API data.
 */

export function formatDate(isoString) {
  if (!isoString) return "Unknown date";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function getDifficultyBadgeClass(difficulty) {
  const value = (difficulty || "").toLowerCase();
  if (value === "beginner") return "badge badge-beginner";
  if (value === "advanced") return "badge badge-advanced";
  return "badge badge-intermediate";
}

export function parseIssueExplanation(rawExplanation) {
  if (!rawExplanation) return null;
  if (typeof rawExplanation === "object") return rawExplanation;
  try {
    const parsed = JSON.parse(rawExplanation);
    if (parsed && typeof parsed === "object") return parsed;
  } catch {
    return { raw_text: rawExplanation };
  }
  return null;
}

export function extractApiErrorMessage(err) {
  if (err?.response?.data?.detail) {
    return typeof err.response.data.detail === "string"
      ? err.response.data.detail
      : "The server could not process this request.";
  }
  if (err?.code === "ERR_NETWORK") {
    return "Cannot connect to the backend API. Make sure the FastAPI server is running on " +
      (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000") + ".";
  }
  return err?.message || "An unexpected error occurred.";
}
