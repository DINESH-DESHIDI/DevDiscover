# Database Design — Weaviate Cloud

## 1. Free-Tier Single-Collection Design (`DiscoveryCatalog`)
Weaviate Cloud's free/sandbox cluster enforces a **limit of 1 collection per instance**. To support all three logical collections (`ProblemChallenge`, `Repository`, `ContributionIssue`) without introducing a second database, `WeaviateService` stores all records in one collection named `DiscoveryCatalog`, partitioned by a `record_type` property:
- `record_type = "ProblemChallenge"`
- `record_type = "Repository"`
- `record_type = "ContributionIssue"`

`WeaviateService` automatically injects `record_type` on insert and scopes every `get_by_id`, `list_records`, `update_record`, `delete_record`, and `semantic_search` call by `record_type`.

## 2. Vector Configuration
- **Vectorizer**: `Configure.Vectors.self_provided()` (vectors generated locally by `intfloat/multilingual-e5-small`, 384 dimensions).
- **Index**: `Configure.VectorIndex.hfresh(distance_metric=VectorDistances.COSINE)` (required by Weaviate Cloud Serverless).

## 3. Logical Schemas

### `ProblemChallenge`
`title`, `original_problem_description`, `generated_problem_statement`, `why_it_matters`, `domain`, `technologies`, `difficulty`, `expected_functionality`, `suggested_stack`, `required_skills`, `implementation_direction`, `possible_differentiation`, `source_platform`, `source_url`, `source_created_at`, `discovered_at`, `generated_at`, `content_hash`.

### `Repository`
`repository_name`, `owner`, `description`, `repository_url`, `primary_language`, `languages`, `topics`, `stars`, `forks`, `last_updated`, `readme_summary`, `contribution_guidelines_url`, `discovered_at`, `content_hash`.

### `ContributionIssue`
`issue_title`, `issue_description`, `issue_url`, `repository_name`, `repository_url`, `labels`, `difficulty`, `skills_required`, `created_at`, `updated_at`, `status`, `ai_explanation`, `discovered_at`, `content_hash`.

## 4. Duplicate Prevention
- `content_hash` (SHA-256 of normalized source platform, URL, and title) is checked via `exists_by_content_hash()` before insertion.
- Deterministic UUIDv5 (`generate_uuid5(f"{record_type}:{key}")`) guarantees idempotent inserts.
