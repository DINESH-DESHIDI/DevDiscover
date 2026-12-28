import { Loader2 } from "lucide-react";

export default function Loading({ message = "Loading records..." }) {
  return (
    <div className="state-box" role="status">
      <Loader2 size={28} style={{ animation: "spin 1s linear infinite" }} />
      <p style={{ marginTop: 10, marginBottom: 0 }}>{message}</p>
      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
