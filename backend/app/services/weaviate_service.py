"""Weaviate Cloud database service.

Free/sandbox Weaviate Cloud clusters allow 1 collection per instance.
We store all three logical record types (`ProblemChallenge`, `Repository`,
`ContributionIssue`) in a single `DiscoveryCatalog` collection partitioned by
`record_type`, while exposing clean collection-scoped methods to the app.
"""

from __future__ import annotations

from typing import Any, Optional
import weaviate
from weaviate.classes.config import Configure, DataType, Property, VectorDistances
from weaviate.classes.init import AdditionalConfig, Auth, Timeout
from weaviate.classes.query import Filter, MetadataQuery
from weaviate.util import generate_uuid5

from app.config import Settings, get_logger, get_settings

logger = get_logger(__name__)

UNIFIED_COLLECTION = "DiscoveryCatalog"

COLLECTION_PROBLEM_CHALLENGE = "ProblemChallenge"
COLLECTION_REPOSITORY = "Repository"
COLLECTION_CONTRIBUTION_ISSUE = "ContributionIssue"

ALL_COLLECTIONS = [
    COLLECTION_PROBLEM_CHALLENGE,
    COLLECTION_REPOSITORY,
    COLLECTION_CONTRIBUTION_ISSUE,
]


def _unified_properties() -> list[Property]:
    return [
        Property(name="record_type", data_type=DataType.TEXT),
        Property(name="content_hash", data_type=DataType.TEXT),
        Property(name="discovered_at", data_type=DataType.DATE),
        # ProblemChallenge
        Property(name="title", data_type=DataType.TEXT),
        Property(name="original_problem_description", data_type=DataType.TEXT),
        Property(name="generated_problem_statement", data_type=DataType.TEXT),
        Property(name="why_it_matters", data_type=DataType.TEXT),
        Property(name="domain", data_type=DataType.TEXT),
        Property(name="technologies", data_type=DataType.TEXT_ARRAY),
        Property(name="difficulty", data_type=DataType.TEXT),
        Property(name="expected_functionality", data_type=DataType.TEXT_ARRAY),
        Property(name="suggested_stack", data_type=DataType.TEXT_ARRAY),
        Property(name="required_skills", data_type=DataType.TEXT_ARRAY),
        Property(name="implementation_direction", data_type=DataType.TEXT_ARRAY),
        Property(name="possible_differentiation", data_type=DataType.TEXT),
        Property(name="source_platform", data_type=DataType.TEXT),
        Property(name="source_url", data_type=DataType.TEXT),
        Property(name="source_created_at", data_type=DataType.DATE),
        Property(name="generated_at", data_type=DataType.DATE),
        # Repository
        Property(name="repository_name", data_type=DataType.TEXT),
        Property(name="owner", data_type=DataType.TEXT),
        Property(name="description", data_type=DataType.TEXT),
        Property(name="repository_url", data_type=DataType.TEXT),
        Property(name="primary_language", data_type=DataType.TEXT),
        Property(name="languages", data_type=DataType.TEXT_ARRAY),
        Property(name="topics", data_type=DataType.TEXT_ARRAY),
        Property(name="stars", data_type=DataType.INT),
        Property(name="forks", data_type=DataType.INT),
        Property(name="last_updated", data_type=DataType.DATE),
        Property(name="readme_summary", data_type=DataType.TEXT),
        Property(name="contribution_guidelines_url", data_type=DataType.TEXT),
        # ContributionIssue
        Property(name="issue_title", data_type=DataType.TEXT),
        Property(name="issue_description", data_type=DataType.TEXT),
        Property(name="issue_url", data_type=DataType.TEXT),
        Property(name="labels", data_type=DataType.TEXT_ARRAY),
        Property(name="skills_required", data_type=DataType.TEXT_ARRAY),
        Property(name="created_at", data_type=DataType.DATE),
        Property(name="updated_at", data_type=DataType.DATE),
        Property(name="status", data_type=DataType.TEXT),
        Property(name="ai_explanation", data_type=DataType.TEXT),
    ]


def _combine_filters(record_type: str, extra: Optional[Filter]) -> Filter:
    base = Filter.by_property("record_type").equal(record_type)
    return base if extra is None else (base & extra)


class WeaviateService:
    """Handles Weaviate Cloud connection, schema setup, CRUD, and vector search."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self._client: Optional[weaviate.WeaviateClient] = None

    @property
    def is_configured(self) -> bool:
        return bool(
            self.settings.weaviate_url.strip()
            and self.settings.weaviate_api_key.strip()
        )

    def connect(self) -> weaviate.WeaviateClient:
        if not self.is_configured:
            raise RuntimeError("WEAVIATE_URL and WEAVIATE_API_KEY are not configured.")
        if self._client is not None and self._client.is_connected():
            return self._client

        client = weaviate.connect_to_weaviate_cloud(
            cluster_url=self.settings.weaviate_url.strip(),
            auth_credentials=Auth.api_key(self.settings.weaviate_api_key.strip()),
            additional_config=AdditionalConfig(
                timeout=Timeout(init=15, query=30, insert=60)
            ),
        )
        if not client.is_ready():
            client.close()
            raise RuntimeError("Weaviate Cloud cluster is not ready.")
        self._client = client
        logger.info("Connected to Weaviate Cloud.")
        return self._client

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            finally:
                self._client = None

    def _require_client(self) -> weaviate.WeaviateClient:
        if self._client is None or not self._client.is_connected():
            return self.connect()
        return self._client

    def ensure_collections(self) -> dict[str, bool]:
        """Ensure DiscoveryCatalog exists without recreating existing data."""
        client = self._require_client()
        if not client.collections.exists(UNIFIED_COLLECTION):
            client.collections.create(
                name=UNIFIED_COLLECTION,
                properties=_unified_properties(),
                vector_config=Configure.Vectors.self_provided(
                    vector_index_config=Configure.VectorIndex.hfresh(
                        distance_metric=VectorDistances.COSINE
                    )
                ),
            )
            logger.info("Created Weaviate collection: %s", UNIFIED_COLLECTION)
        return {name: True for name in ALL_COLLECTIONS}

    def health_check(self) -> tuple[bool, str, dict[str, bool]]:
        if not self.is_configured:
            return False, "WEAVIATE_URL and WEAVIATE_API_KEY are not configured.", {}
        try:
            client = self._require_client()
            ready = client.is_ready()
            exists = client.collections.exists(UNIFIED_COLLECTION)
            collections = {name: exists for name in ALL_COLLECTIONS}
            if not ready:
                return False, "Weaviate Cloud cluster is not ready.", collections
            return True, f"Connected to Weaviate Cloud ({UNIFIED_COLLECTION}).", collections
        except Exception as exc:
            return False, f"Weaviate Cloud error: {exc}", {}

    def exists_by_content_hash(self, record_type: str, content_hash: str) -> Optional[str]:
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        result = collection.query.fetch_objects(
            filters=_combine_filters(
                record_type,
                Filter.by_property("content_hash").equal(content_hash),
            ),
            limit=1,
        )
        if result.objects:
            return str(result.objects[0].uuid)
        return None

    def insert_record(
        self,
        record_type: str,
        properties: dict[str, Any],
        vector: Optional[list[float]] = None,
        unique_key: Optional[str] = None,
    ) -> tuple[str, bool]:
        """Insert a record with duplicate prevention. Returns (uuid, created)."""
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        payload = {**properties, "record_type": record_type}

        content_hash = payload.get("content_hash")
        if content_hash:
            existing = self.exists_by_content_hash(record_type, str(content_hash))
            if existing:
                return existing, False

        key = unique_key or content_hash
        obj_uuid = generate_uuid5(f"{record_type}:{key}") if key else None
        if obj_uuid and collection.data.exists(obj_uuid):
            return str(obj_uuid), False

        created_uuid = collection.data.insert(
            properties=payload,
            vector=vector,
            uuid=obj_uuid,
        )
        return str(created_uuid), True

    def get_by_id(self, record_type: str, object_id: str) -> Optional[dict[str, Any]]:
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        obj = collection.query.fetch_object_by_id(object_id)
        if obj is None or obj.properties.get("record_type") != record_type:
            return None
        return {"id": str(obj.uuid), **obj.properties}

    def list_records(
        self,
        record_type: str,
        limit: int = 20,
        offset: int = 0,
        filters: Optional[Filter] = None,
    ) -> list[dict[str, Any]]:
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        result = collection.query.fetch_objects(
            limit=limit,
            offset=offset,
            filters=_combine_filters(record_type, filters),
        )
        return [{"id": str(obj.uuid), **obj.properties} for obj in result.objects]

    def update_record(
        self,
        record_type: str,
        object_id: str,
        properties: dict[str, Any],
        vector: Optional[list[float]] = None,
    ) -> bool:
        if self.get_by_id(record_type, object_id) is None:
            return False
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        collection.data.update(uuid=object_id, properties=properties, vector=vector)
        return True

    def delete_record(self, record_type: str, object_id: str) -> bool:
        if self.get_by_id(record_type, object_id) is None:
            return False
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        return bool(collection.data.delete_by_id(object_id))

    def semantic_search(
        self,
        record_type: str,
        query_vector: list[float],
        limit: int = 10,
        filters: Optional[Filter] = None,
    ) -> list[dict[str, Any]]:
        client = self._require_client()
        collection = client.collections.get(UNIFIED_COLLECTION)
        result = collection.query.near_vector(
            near_vector=query_vector,
            limit=limit,
            filters=_combine_filters(record_type, filters),
            return_metadata=MetadataQuery(distance=True, certainty=True),
        )
        items: list[dict[str, Any]] = []
        for obj in result.objects:
            score = obj.metadata.certainty if obj.metadata else None
            items.append({"id": str(obj.uuid), "score": score, **obj.properties})
        return items


_weaviate_service: Optional[WeaviateService] = None


def get_weaviate_service() -> WeaviateService:
    global _weaviate_service
    if _weaviate_service is None:
        _weaviate_service = WeaviateService()
    return _weaviate_service
