import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ExternalLink, GitFork, Star } from "lucide-react";

import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import FilterPanel from "../components/FilterPanel";
import Loading from "../components/Loading";
import SearchBar from "../components/SearchBar";
import { fetchIssues, searchIssues } from "../services/issueService";
import { fetchRepositories, searchRepositories } from "../services/repositoryService";
import {
  extractApiErrorMessage,
  formatDate,
  getDifficultyBadgeClass,
} from "../utils/formatters";

const PAGE_SIZE = 9;

const REPO_FILTER_FIELDS = [
  {
    name: "language",
    label: "Programming Language",
    type: "select",
    options: ["Python", "JavaScript", "TypeScript", "Go", "Rust", "Java", "C++"],
  },
  {
    name: "activity",
    label: "Repository Activity",
    type: "select",
    options: ["Last 30 days", "Last 90 days"],
  },
];

const ISSUE_FILTER_FIELDS = [
  {
    name: "difficulty",
    label: "Difficulty",
    type: "select",
    options: ["Beginner", "Intermediate", "Advanced"],
  },
  {
    name: "label",
    label: "Issue Label",
    type: "select",
    options: ["good first issue", "help wanted", "bug", "documentation", "enhancement"],
  },
  {
    name: "status",
    label: "Issue Status",
    type: "select",
    options: ["open", "closed"],
  },
];

export default function OpenSource() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get("tab") === "issues" ? "issues" : "repositories";

  const [tab, setTab] = useState(initialTab);
  const [queryInput, setQueryInput] = useState(searchParams.get("q") || "");
  const [activeQuery, setActiveQuery] = useState(searchParams.get("q") || "");
  const [repoFilters, setRepoFilters] = useState({
    language: searchParams.get("language") || "",
    activity: searchParams.get("activity") || "",
  });
  const [issueFilters, setIssueFilters] = useState({
    difficulty: searchParams.get("difficulty") || "",
    label: searchParams.get("label") || "",
    status: searchParams.get("status") || "",
  });
  const [page, setPage] = useState(Number(searchParams.get("page") || 0));

  const [repos, setRepos] = useState([]);
  const [issues, setIssues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      if (tab === "repositories") {
        const params = {
          language: repoFilters.language,
          limit: PAGE_SIZE,
          offset: page * PAGE_SIZE,
        };
        const data =
          activeQuery.trim().length >= 2
            ? await searchRepositories({ ...params, q: activeQuery.trim() })
            : await fetchRepositories(params);

        let items = data.items || [];
        if (repoFilters.activity) {
          const days = repoFilters.activity === "Last 30 days" ? 30 : 90;
          const cutoff = Date.now() - days * 86400000;
          items = items.filter((r) => {
            const ts = new Date(r.last_updated).getTime();
            return !Number.isNaN(ts) && ts >= cutoff;
          });
        }
        setRepos(items);
      } else {
        const params = {
          difficulty: issueFilters.difficulty,
          label: issueFilters.label,
          status: issueFilters.status,
          limit: PAGE_SIZE,
          offset: page * PAGE_SIZE,
        };
        const data =
          activeQuery.trim().length >= 2
            ? await searchIssues({ ...params, q: activeQuery.trim() })
            : await fetchIssues(params);
        setIssues(data.items || []);
      }
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [tab, activeQuery, repoFilters, issueFilters, page]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const switchTab = (nextTab) => {
    setTab(nextTab);
    setPage(0);
    setQueryInput("");
    setActiveQuery("");
    setSearchParams({ tab: nextTab });
  };

  const handleReset = () => {
    setQueryInput("");
    setActiveQuery("");
    setRepoFilters({ language: "", activity: "" });
    setIssueFilters({ difficulty: "", label: "", status: "" });
    setPage(0);
    setSearchParams({ tab });
  };

  const activeItems = tab === "repositories" ? repos : issues;

  return (
    <div>
      <div className="page-header">
        <h1>Explore Open Source</h1>
        <p>
          Discover real open-source projects and find contribution opportunities that help
          you gain practical development experience.
        </p>
      </div>

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn ${tab === "repositories" ? "active" : ""}`}
          onClick={() => switchTab("repositories")}
        >
          Repositories
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === "issues" ? "active" : ""}`}
          onClick={() => switchTab("issues")}
        >
          Contribution Issues
        </button>
      </div>

      <SearchBar
        value={queryInput}
        onChange={setQueryInput}
        onSubmit={() => {
          setActiveQuery(queryInput);
          setPage(0);
        }}
        onClear={() => {
          setQueryInput("");
          setActiveQuery("");
          setPage(0);
        }}
        placeholder={
          tab === "repositories"
            ? "Search repositories (e.g. python cli tool, machine learning)..."
            : "Search open issues (e.g. unit tests, documentation, parser bug)..."
        }
      />

      {tab === "repositories" ? (
        <FilterPanel
          fields={REPO_FILTER_FIELDS}
          values={repoFilters}
          onChange={(name, value) => {
            setRepoFilters((prev) => ({ ...prev, [name]: value }));
            setPage(0);
          }}
          onReset={handleReset}
        />
      ) : (
        <FilterPanel
          fields={ISSUE_FILTER_FIELDS}
          values={issueFilters}
          onChange={(name, value) => {
            setIssueFilters((prev) => ({ ...prev, [name]: value }));
            setPage(0);
          }}
          onReset={handleReset}
        />
      )}

      {loading && <Loading message={`Loading ${tab}...`} />}
      {!loading && error && <ErrorMessage message={error} onRetry={loadData} />}

      {!loading && !error && activeItems.length === 0 && (
        <EmptyState
          title={`No matching ${tab} found`}
          message={`No stored ${tab} matched your search or filters yet.`}
          action={
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleReset}>
              Reset Filters
            </button>
          }
        />
      )}

      {!loading && !error && tab === "repositories" && repos.length > 0 && (
        <div className="cards-grid">
          {repos.map((r) => (
            <article key={r.id} className="card">
              <div className="card-header">
                <h3 className="card-title">
                  <Link to={`/opensource/repositories/${r.id}`}>{r.repository_name}</Link>
                </h3>
                <span className="badge badge-primary">{r.primary_language}</span>
              </div>

              <p className="card-desc">{r.description || r.readme_summary}</p>

              <div className="tag-list">
                {(r.topics || []).slice(0, 4).map((topic) => (
                  <span key={topic} className="badge">
                    {topic}
                  </span>
                ))}
              </div>

              <div className="card-meta">
                <span className="meta-item">
                  <Star size={14} /> {r.stars}
                </span>
                <span className="meta-item">
                  <GitFork size={14} /> {r.forks}
                </span>
                <span>Updated {formatDate(r.last_updated)}</span>
                <a
                  href={r.repository_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="meta-item"
                >
                  GitHub <ExternalLink size={12} />
                </a>
              </div>
            </article>
          ))}
        </div>
      )}

      {!loading && !error && tab === "issues" && issues.length > 0 && (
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

              <div className="tag-list">
                {(issue.labels || []).slice(0, 3).map((lbl) => (
                  <span key={lbl} className="badge badge-primary">
                    {lbl}
                  </span>
                ))}
                {(issue.skills_required || []).slice(0, 3).map((skill) => (
                  <span key={skill} className="badge">
                    {skill}
                  </span>
                ))}
              </div>

              <div className="card-meta">
                <span>{issue.repository_name}</span>
                <span>{issue.status}</span>
                <a
                  href={issue.issue_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="meta-item"
                >
                  Issue <ExternalLink size={12} />
                </a>
              </div>
            </article>
          ))}
        </div>
      )}

      {!loading && !error && activeItems.length > 0 && (
        <div className="pagination">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={page === 0}
            onClick={() => setPage((p) => Math.max(0, p - 1))}
          >
            Previous
          </button>
          <span style={{ fontSize: "0.9rem", color: "var(--text-muted)" }}>
            Page {page + 1}
          </span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={activeItems.length < PAGE_SIZE}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
