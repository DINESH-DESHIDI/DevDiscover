import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, Sparkles } from "lucide-react";

import ErrorMessage from "../components/ErrorMessage";
import Loading from "../components/Loading";
import { fetchProblemById, fetchSimilarProblems } from "../services/problemService";
import {
  extractApiErrorMessage,
  formatDate,
  getDifficultyBadgeClass,
} from "../utils/formatters";

export default function ProblemDetails() {
  const { id } = useParams();
  const [problem, setProblem] = useState(null);
  const [similarData, setSimilarData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await fetchProblemById(id);
        if (!active) return;
        setProblem(data);
        try {
          const sim = await fetchSimilarProblems(id, 3);
          if (active) setSimilarData(sim);
        } catch {
          // Similar lookup is optional; do not fail the page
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

  if (loading) return <Loading message="Loading project challenge..." />;
  if (error) return <ErrorMessage message={error} />;
  if (!problem) return null;

  return (
    <div className="detail-container">
      <div>
        <Link to="/problems" className="btn btn-secondary btn-sm">
          <ArrowLeft size={15} />
          Back to Problem Discovery
        </Link>
      </div>

      <section className="detail-card">
        <div className="card-header" style={{ marginBottom: 12 }}>
          <h1 style={{ margin: 0, fontSize: "1.65rem" }}>{problem.title}</h1>
          <span className={getDifficultyBadgeClass(problem.difficulty)}>
            {problem.difficulty}
          </span>
        </div>

        <div className="tag-list" style={{ marginBottom: 16 }}>
          <span className="badge badge-primary">{problem.domain}</span>
          {(problem.technologies || []).map((t) => (
            <span key={t} className="badge">
              {t}
            </span>
          ))}
        </div>

        <div className="source-banner">
          <div>
            <strong>Original Source:</strong> {problem.source_platform} •{" "}
            <span>Published {formatDate(problem.source_created_at)}</span>
          </div>
          {problem.source_url && (
            <a
              href={problem.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-secondary btn-sm"
            >
              View Original Discussion <ExternalLink size={14} />
            </a>
          )}
        </div>
      </section>

      <section className="detail-card">
        <h2>Original Problem Description</h2>
        <p style={{ marginBottom: 0, color: "var(--text-muted)", whiteSpace: "pre-line" }}>
          {problem.original_problem_description}
        </p>
      </section>

      <section className="detail-card ai-section">
        <div className="tag-list" style={{ marginBottom: 10 }}>
          <span className="badge badge-primary">
            <Sparkles size={12} /> AI-Structured Project Challenge
          </span>
        </div>

        <h2>Problem Statement</h2>
        <p>{problem.generated_problem_statement}</p>

        {problem.why_it_matters && (
          <>
            <h3>Why This Problem Matters</h3>
            <p>{problem.why_it_matters}</p>
          </>
        )}

        {problem.expected_functionality?.length > 0 && (
          <>
            <h3>Expected Functionality</h3>
            <ul className="detail-list">
              {problem.expected_functionality.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </>
        )}

        {problem.suggested_stack?.length > 0 && (
          <>
            <h3 style={{ marginTop: 18 }}>Suggested Technology Stack</h3>
            <div className="tag-list">
              {problem.suggested_stack.map((tech) => (
                <span key={tech} className="badge">
                  {tech}
                </span>
              ))}
            </div>
          </>
        )}

        {problem.required_skills?.length > 0 && (
          <>
            <h3 style={{ marginTop: 18 }}>Required Skills</h3>
            <div className="tag-list">
              {problem.required_skills.map((skill) => (
                <span key={skill} className="badge">
                  {skill}
                </span>
              ))}
            </div>
          </>
        )}

        {problem.implementation_direction?.length > 0 && (
          <>
            <h3 style={{ marginTop: 18 }}>Suggested Implementation Direction</h3>
            <ol className="detail-list">
              {problem.implementation_direction.map((step, idx) => (
                <li key={idx}>{step}</li>
              ))}
            </ol>
          </>
        )}

        {problem.possible_differentiation && (
          <>
            <h3 style={{ marginTop: 18 }}>Possible Project Differentiation</h3>
            <p style={{ marginBottom: 0 }}>{problem.possible_differentiation}</p>
          </>
        )}
      </section>

      {similarData && similarData.similar_problems?.length > 0 && (
        <section className="detail-card">
          <h2>Similar Stored Challenges (RAG Evidence)</h2>
          {similarData.grounded_comparison && (
            <p style={{ color: "var(--text-muted)", whiteSpace: "pre-line" }}>
              {similarData.grounded_comparison}
            </p>
          )}
          <div className="cards-grid" style={{ marginTop: 14 }}>
            {similarData.similar_problems.map((sim) => (
              <article key={sim.id} className="card">
                <h3 className="card-title">
                  <Link to={`/problems/${sim.id}`}>{sim.title}</Link>
                </h3>
                <p className="card-desc">{sim.generated_problem_statement}</p>
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
