import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, Sparkles } from "lucide-react";

import ErrorMessage from "../components/ErrorMessage";
import Loading from "../components/Loading";
import { fetchIssueById } from "../services/issueService";
import {
  extractApiErrorMessage,
  formatDate,
  getDifficultyBadgeClass,
  parseIssueExplanation,
} from "../utils/formatters";

export default function IssueDetails() {
  const { id } = useParams();
  const [issue, setIssue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await fetchIssueById(id);
        if (active) setIssue(data);
      } catch (err) {
        if (active) setError(extractApiErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) return <Loading message="Loading issue details..." />;
  if (error) return <ErrorMessage message={error} />;
  if (!issue) return null;

  const explanation = parseIssueExplanation(issue.ai_explanation);

  return (
    <div className="detail-container">
      <div>
        <Link to="/opensource?tab=issues" className="btn btn-secondary btn-sm">
          <ArrowLeft size={15} />
          Back to Open Source Issues
        </Link>
      </div>

      <section className="detail-card">
        <div className="card-header" style={{ marginBottom: 12 }}>
          <h1 style={{ margin: 0, fontSize: "1.6rem" }}>{issue.issue_title}</h1>
          <span className={getDifficultyBadgeClass(issue.difficulty)}>
            {issue.difficulty}
          </span>
        </div>

        <div className="tag-list" style={{ marginBottom: 14 }}>
          <span className="badge badge-primary">{issue.status}</span>
          {(issue.labels || []).map((lbl) => (
            <span key={lbl} className="badge">
              {lbl}
            </span>
          ))}
        </div>

        <div className="source-banner">
          <div>
            <strong>Repository:</strong> {issue.repository_name} •{" "}
            <span>Created {formatDate(issue.created_at)}</span>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            {issue.repository_url && (
              <a
                href={issue.repository_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-secondary btn-sm"
              >
                Repository <ExternalLink size={14} />
              </a>
            )}
            <a
              href={issue.issue_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary btn-sm"
            >
              Original GitHub Issue <ExternalLink size={14} />
            </a>
          </div>
        </div>
      </section>

      <section className="detail-card">
        <h2>Original GitHub Issue</h2>
        <p style={{ marginBottom: 0, color: "var(--text-muted)", whiteSpace: "pre-line" }}>
          {issue.issue_description || "No issue description provided on GitHub."}
        </p>
      </section>

      <section className="detail-card ai-section">
        <div className="tag-list" style={{ marginBottom: 10 }}>
          <span className="badge badge-primary">
            <Sparkles size={12} /> AI Explanation (Guidance, not official maintainer instructions)
          </span>
        </div>

        {!explanation ? (
          <p style={{ marginBottom: 0, color: "var(--text-muted)" }}>
            An AI-generated guide is not available for this issue yet. Use the Original
            GitHub Issue link above to review the repository directly.
          </p>
        ) : explanation.raw_text ? (
          <p style={{ marginBottom: 0, whiteSpace: "pre-line" }}>{explanation.raw_text}</p>
        ) : (
          <>
            {explanation.what_repository_does && (
              <>
                <h3>What the Repository Does</h3>
                <p>{explanation.what_repository_does}</p>
              </>
            )}

            {explanation.what_issue_asks_for && (
              <>
                <h3>What This Issue Is Asking For</h3>
                <p>{explanation.what_issue_asks_for}</p>
              </>
            )}

            {explanation.why_issue_matters && (
              <>
                <h3>Why This Issue Matters</h3>
                <p>{explanation.why_issue_matters}</p>
              </>
            )}

            {(explanation.required_concepts?.length > 0 ||
              explanation.skills_needed?.length > 0 ||
              issue.skills_required?.length > 0) && (
              <>
                <h3>Skills & Concepts Required</h3>
                <div className="tag-list" style={{ marginBottom: 14 }}>
                  {[
                    ...(explanation.required_concepts || []),
                    ...(explanation.skills_needed || issue.skills_required || []),
                  ].map((item, idx) => (
                    <span key={idx} className="badge">
                      {item}
                    </span>
                  ))}
                </div>
              </>
            )}

            {explanation.how_to_investigate?.length > 0 && (
              <>
                <h3>How to Start & Investigate</h3>
                <ol className="detail-list">
                  {explanation.how_to_investigate.map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ol>
              </>
            )}

            {explanation.implementation_direction?.length > 0 && (
              <>
                <h3 style={{ marginTop: 18 }}>Possible Implementation Direction</h3>
                <ol className="detail-list">
                  {explanation.implementation_direction.map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ol>
              </>
            )}

            {explanation.testing_considerations?.length > 0 && (
              <>
                <h3 style={{ marginTop: 18 }}>Testing Considerations</h3>
                <ul className="detail-list">
                  {explanation.testing_considerations.map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ul>
              </>
            )}
          </>
        )}
      </section>
    </div>
  );
}
