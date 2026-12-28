import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ExternalLink } from "lucide-react";

import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import FilterPanel from "../components/FilterPanel";
import Loading from "../components/Loading";
import SearchBar from "../components/SearchBar";
import { fetchProblems, searchProblems } from "../services/problemService";
import {
  extractApiErrorMessage,
  formatDate,
  getDifficultyBadgeClass,
} from "../utils/formatters";

const PAGE_SIZE = 9;

const PROBLEM_FILTER_FIELDS = [
  {
    name: "domain",
    label: "Domain",
    type: "select",
    options: [
      "Artificial Intelligence",
      "Agentic AI",
      "Machine Learning",
      "Backend Development",
      "Frontend Development",
      "Full-Stack Development",
      "Database Engineering",
      "DevOps and Cloud",
      "System Design",
      "Developer Tools",
    ],
  },
  {
    name: "difficulty",
    label: "Difficulty",
    type: "select",
    options: ["Beginner", "Intermediate", "Advanced"],
  },
  {
    name: "source_platform",
    label: "Source Platform",
    type: "select",
    options: ["hackernews", "stackexchange", "github"],
  },
  {
    name: "technology",
    label: "Technology",
    type: "text",
    placeholder: "e.g. Python, FastAPI",
  },
  {
    name: "date_from",
    label: "Discovered After",
    type: "date",
  },
];

export default function Problems() {
  const [searchParams, setSearchParams] = useSearchParams();

  const [queryInput, setQueryInput] = useState(searchParams.get("q") || "");
  const [activeQuery, setActiveQuery] = useState(searchParams.get("q") || "");
  const [filters, setFilters] = useState({
    domain: searchParams.get("domain") || "",
    difficulty: searchParams.get("difficulty") || "",
    source_platform: searchParams.get("source_platform") || "",
    technology: searchParams.get("technology") || "",
    date_from: searchParams.get("date_from") || "",
  });
  const [page, setPage] = useState(Number(searchParams.get("page") || 0));

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadProblems = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = {
        domain: filters.domain,
        difficulty: filters.difficulty,
        source_platform: filters.source_platform,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      };
      let data;
      if (activeQuery.trim().length >= 2) {
        data = await searchProblems({ ...params, q: activeQuery.trim() });
      } else {
        data = await fetchProblems({
          ...params,
          technology: filters.technology,
          date_from: filters.date_from,
        });
      }
      let fetched = data.items || [];
      if (activeQuery.trim().length >= 2 && filters.technology) {
        const techLower = filters.technology.toLowerCase();
        fetched = fetched.filter((i) =>
          [...(i.technologies || []), ...(i.suggested_stack || [])].some((t) =>
            t.toLowerCase().includes(techLower)
          )
        );
      }
      setItems(fetched);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [activeQuery, filters, page]);

  useEffect(() => {
    const delay = filters.technology ? 450 : 0;
    const timer = setTimeout(() => {
      loadProblems();
    }, delay);
    return () => clearTimeout(timer);
  }, [loadProblems, filters.technology]);

  const syncUrlParams = (qVal, nextFilters, nextPage) => {
    const next = new URLSearchParams();
    if (qVal) next.set("q", qVal);
    Object.entries(nextFilters).forEach(([k, v]) => {
      if (v) next.set(k, v);
    });
    if (nextPage > 0) next.set("page", String(nextPage));
    setSearchParams(next);
  };

  const handleFilterChange = (name, value) => {
    const nextFilters = { ...filters, [name]: value };
    setFilters(nextFilters);
    setPage(0);
    syncUrlParams(activeQuery, nextFilters, 0);
  };

  const handleSearchSubmit = () => {
    setActiveQuery(queryInput);
    setPage(0);
    syncUrlParams(queryInput, filters, 0);
  };

  const handleClearSearch = () => {
    setQueryInput("");
    setActiveQuery("");
    setPage(0);
    syncUrlParams("", filters, 0);
  };

  const handleResetAll = () => {
    const empty = {
      domain: "",
      difficulty: "",
      source_platform: "",
      technology: "",
      date_from: "",
    };
    setQueryInput("");
    setActiveQuery("");
    setFilters(empty);
    setPage(0);
    setSearchParams(new URLSearchParams());
  };

  return (
    <div>
      <div className="page-header">
        <h1>Discover Real-World Problems</h1>
        <p>
          Explore actual software engineering problems from technical communities and turn
          them into meaningful development projects.
        </p>
      </div>

      <SearchBar
        value={queryInput}
        onChange={setQueryInput}
        onSubmit={handleSearchSubmit}
        onClear={handleClearSearch}
        placeholder="Search problems semantically (e.g. distributed rate limiting, SQLite concurrency)..."
      />

      <FilterPanel
        fields={PROBLEM_FILTER_FIELDS}
        values={filters}
        onChange={handleFilterChange}
        onReset={handleResetAll}
      />

      {loading && <Loading message="Loading problem challenges..." />}
      {!loading && error && <ErrorMessage message={error} onRetry={loadProblems} />}

      {!loading && !error && items.length === 0 && (
        <EmptyState
          title="No matching problem challenges"
          message="No stored problem challenges matched your search or filters."
          action={
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleResetAll}>
              Reset Filters
            </button>
          }
        />
      )}

      {!loading && !error && items.length > 0 && (
        <>
          <div className="cards-grid">
            {items.map((p) => (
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
                  {(p.technologies || []).slice(0, 4).map((tech) => (
                    <span key={tech} className="badge">
                      {tech}
                    </span>
                  ))}
                </div>

                <div className="card-meta">
                  <span>{p.source_platform}</span>
                  <span>{formatDate(p.discovered_at)}</span>
                  {p.source_url && (
                    <a
                      href={p.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="meta-item"
                    >
                      Source <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              </article>
            ))}
          </div>

          <div className="pagination">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={page === 0}
              onClick={() => {
                const next = Math.max(0, page - 1);
                setPage(next);
                syncUrlParams(activeQuery, filters, next);
              }}
            >
              Previous
            </button>
            <span style={{ fontSize: "0.9rem", color: "var(--text-muted)" }}>
              Page {page + 1}
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={items.length < PAGE_SIZE}
              onClick={() => {
                const next = page + 1;
                setPage(next);
                syncUrlParams(activeQuery, filters, next);
              }}
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  );
}
