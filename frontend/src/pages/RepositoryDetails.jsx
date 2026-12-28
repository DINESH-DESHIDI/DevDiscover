import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, GitFork, Star } from "lucide-react";

import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import Loading from "../components/Loading";
import { fetchIssues } from "../services/issueService";
import { fetchRepositoryById } from "../services/repositoryService";
import {
  extractApiErrorMessage,
  formatDate,
  getDifficultyBadgeClass,
} from "../utils/formatters";

export default function RepositoryDetails() {
  const { id } = useParams();
  const [repo, setRepo] = useState(null);
  const [issues, setIssues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const repoData = await fetchRepositoryById(id);
        if (!active) return;
        setRepo(repoData);

        const issueRes = await fetchIssues({ limit: 50, offset: 0 });
        if (active) {
          const matching = (issueRes.items || []).filter(
            (i) => i.repository_name === repoData.repository_name
          );
          setIssues(matching);
        }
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

  if (loading) return <Loading message="Loading repository details..." />;
  if (error) return <ErrorMessage message={error} />;
  if (!repo) return null;

  return (
    <div className="detail-container">
      <div>
        <Link to="/opensource" className="btn btn-secondary btn-sm">
          <ArrowLeft size={15} />
          Back to Open Source Hub
        </Link>
      </div>

      <section className="detail-card">
        <div className="card-header" style={{ marginBottom: 10 }}>
          <h1 style={{ margin: 0, fontSize: "1.65rem" }}>{repo.repository_name}</h1>
          <span className="badge badge-primary">{repo.primary_language}</span>
        </div>

        <p style={{ color: "var(--text-muted)", marginTop: 0 }}>{repo.description}</p>

        <div className="tag-list" style={{ marginBottom: 16 }}>
          <span className="badge">
            <Star size={12} /> {repo.stars} stars
          </span>
          <span className="badge">
            <GitFork size={12} /> {repo.forks} forks
          </span>
          <span className="badge">Updated {formatDate(repo.last_updated)}</span>
        </div>

        <div className="source-banner">
          <div>
            <strong>Owner:</strong> {repo.owner}
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            {repo.contribution_guidelines_url && (
              <a
                href={repo.contribution_guidelines_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-secondary btn-sm"
              >
                Contribution Guidelines <ExternalLink size={14} />
              </a>
            )}
            <a
              href={repo.repository_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary btn-sm"
            >
              View on GitHub <ExternalLink size={14} />
            </a>
          </div>
        </div>
      </section>

      {repo.readme_summary && (
        <section className="detail-card ai-section">
          <h2>README Summary</h2>
          <p style={{ marginBottom: 0, whiteSpace: "pre-line" }}>{repo.readme_summary}</p>
        </section>
      )}

      {(repo.languages?.length > 0 || repo.topics?.length > 0) && (
        <section className="detail-card">
          {repo.languages?.length > 0 && (
            <>
              <h3>Programming Languages</h3>
              <div className="tag-list" style={{ marginBottom: 16 }}>
                {repo.languages.map((lang) => (
                  <span key={lang} className="badge badge-primary">
                    {lang}
                  </span>
                ))}
              </div>
            </>
          )}
          {repo.topics?.length > 0 && (
            <>
              <h3>Topics</h3>
              <div className="tag-list">
                {repo.topics.map((topic) => (
                  <span key={topic} className="badge">
                    {topic}
                  </span>
                ))}
              </div>
            </>
          )}
        </section>
      )}

      <section className="detail-card">
        <h2>Open Contribution Issues</h2>
        {issues.length === 0 ? (
          <EmptyState
            title="No stored issues for this repository yet"
            message="Check GitHub directly using the repository link above, or wait for the next issue collection run."
          />
        ) : (
          <div className="cards-grid">
            {issues.map((issue) => (
              <article key={issue.id} className="card">
                <div className="card-header">
                  <h3 className="card-title">
                    <Link to={`/opensource/issues/${issue.id}`}>{issue.issue_title}</Link>
                  </h3>
                  <span className={getDifficultyBadgeClass(issue.difficulty)}>
                    {issue.difficulty}
                  </span>
                </div>
                <p className="card-desc">{issue.issue_description}</p>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
