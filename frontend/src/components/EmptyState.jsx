import { Inbox } from "lucide-react";

export default function EmptyState({
  title = "No records found",
  message = "Try adjusting your search or filters, or check back after the next collection run.",
  action,
}) {
  return (
    <div className="state-box">
      <Inbox size={32} />
      <h3>{title}</h3>
      <p style={{ margin: "0 auto", maxWidth: 460 }}>{message}</p>
      {action && <div style={{ marginTop: 16 }}>{action}</div>}
    </div>
  );
}
