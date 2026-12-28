import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Code2, ExternalLink, GitBranch, Lightbulb, Star } from "lucide-react";

import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import Loading from "../components/Loading";
import { fetchIssues } from "../services/issueService";
import { fetchProblems } from "../services/problemService";
import { fetchRepositories } from "../services/repositoryService";
import {
  extractApiErrorMessage,
  formatDate,
  getDifficultyBadgeClass,
} from "../utils/formatters";

export default function Home() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [problems, setProblems] = useState([]);
  const [repos, setRepos] = useState([]);
  const [issues, setIssues] = useState([]);

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [probRes, repoRes, issueRes] = await Promise.all([
        fetchProblems({ limit: 3, offset: 0 }),
        fetchRepositories({ limit: 3, offset: 0 }),
        fetchIssues({ limit: 3, offset: 0 }),
      ]);
      setProblems(probRes.items || []);
      setRepos(repoRes.items || []);
      setIssues(issueRes.items || []);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div>
      <section className="hero">
        <h1>Discover Problems. Build Projects. Contribute to Open Source.</h1>
        <p>
          Find real-world software engineering challenges, explore meaningful project ideas,
          and discover open-source opportunities to improve your development skills.
        </p>
        <div className="hero-actions">
          <Link to="/problems" className="btn btn-primary">
            Explore Problems
            <ArrowRight size={17} />
          </Link>
          <Link to="/opensource" className="btn btn-secondary">
            Explore Open Source
            <GitBranch size={17} />
          </Link>
        </div>
      </section>

      <section className="overview-grid">
        <div className="overview-card">
          <h2>
            <Lightbulb size={20} color="#2563eb" />
            Problem Discovery
          </h2>
          <p>
            Explore real-world software engineering problems collected from Hacker News and
            Stack Exchange, converted into structured student project challenges.
          </p>
          <Link to="/problems" className="btn btn-secondary btn-sm">
            Browse Challenges
          </Link>
        </div>

        <div className="overview-card">
          <h2>
            <Code2 size={20} color="#2563eb" />
            Open Source Hub
          </h2>
          <p>
            Find genuine GitHub repositories and open contribution issues with AI-powered
            explanations of concepts, investigation steps, and testing considerations.
          </p>
          <Link to="/opensource" className="btn btn-secondary btn-sm">
            Browse Repositories & Issues
          </Link>
        </div>
      </section>

      {loading && <Loading message="Loading recently discovered opportunities..." />}
      {!loading && error && <ErrorMessage message={error} onRetry={loadData} />}

      {!loading && !error && (
        <>
          <div className="section-header">
            <h2>Recently Discovered Challenges</h2>
            <Link to="/problems">View all →</Link>
          </div>
          {problems.length === 0 ? (
            <EmptyState
              title="No problem challenges collected yet"
              message="Discovery data is not available yet. Once the backend collector runs, real challenges will appear here."
            />
          ) : (
            <div className="cards-grid">
              {problems.map((p) => (
                <article key={p.id} className="card">
                  <div className="card-header">
                    <h3 className="card-title">
                      <Link to={`/problems/${p.id}`}>{p.title}</Link>
                    </h3>
                    <span className={getDifficultyBadgeClass(p.difficulty)}>
                      {p.difficulty}
                    </span>
                  </div>
                  <p className="card-desc">
                    {p.generated_problem_statement || p.original_problem_description}
                  </p>
                  <div className="tag-list">
                    <span className="badge badge-primary">{p.domain}</span>
                    {(p.technologies || []).slice(0, 3).map((tech) => (
                      <span key={tech} className="badge">
                        {tech}
                      </span>
                    ))}
                  </div>
                  <div className="card-meta">
                    <span>{p.source_platform}</span>
                    <span>{formatDate(p.discovered_at)}</span>
                  </div>
                </article>
              ))}
            </div>
          )}

          <div className="section-header">
            <h2>Recently Discovered Repositories</h2>
            <Link to="/opensource">View all →</Link>
          </div>
          {repos.length === 0 ? (
            <EmptyState
              title="No repositories collected yet"
              message="Open-source repositories will appear here after the GitHub collector runs."
            />
          ) : (
            <div className="cards-grid">
              {repos.map((r) => (
                <article key={r.id} className="card">
                  <div className="card-header">
                    <h3 className="card-title">
                      <Link to={`/opensource/repositories/${r.id}`}>
                        {r.repository_name}
                      </Link>
                    </h3>
                    <span className="badge badge-primary">{r.primary_language}</span>
                  </div>
                  <p className="card-desc">{r.description || r.readme_summary}</p>
                  <div className="card-meta">
                    <span className="meta-item">
                      <Star size={14} /> {r.stars}
                    </span>
                    <a
                      href={r.repository_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="meta-item"
                    >
                      GitHub <ExternalLink size={13} />
                    </a>
                  </div>
                </article>
              ))}
            </div>
          )}

          <div className="section-header">
            <h2>Useful Contribution Opportunities</h2>
            <Link to="/opensource?tab=issues">View all →</Link>
          </div>
          {issues.length === 0 ? (
            <EmptyState
              title="No contribution issues collected yet"
              message="Open GitHub issues with student-friendly guidance will appear here once collected."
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
                  <div className="card-meta">
                    <span>{issue.repository_name}</span>
                    <span>{formatDate(issue.created_at)}</span>
                  </div>
                </article>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
