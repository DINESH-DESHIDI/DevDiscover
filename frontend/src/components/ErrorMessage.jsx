import { AlertCircle } from "lucide-react";

export default function ErrorMessage({
  title = "Something went wrong",
  message,
  onRetry,
}) {
  return (
    <div className="state-box error" role="alert">
      <AlertCircle size={30} />
      <h3>{title}</h3>
      <p style={{ margin: "0 auto", maxWidth: 520 }}>{message}</p>
      {onRetry && (
        <div style={{ marginTop: 16 }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
            Try Again
          </button>
        </div>
      )}
    </div>
  );
}
