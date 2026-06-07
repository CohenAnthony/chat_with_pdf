from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchAny, PointStruct, VectorParams

from app.config import get_settings

_settings = get_settings()


@lru_cache
def _get_client() -> QdrantClient:
    return QdrantClient(url=_settings.qdrant_url)


def ensure_collection() -> None:
    client = _get_client()
    if not client.collection_exists(_settings.qdrant_collection):
        client.create_collection(
            _settings.qdrant_collection,
            vectors_config=VectorParams(size=_settings.embed_dim, distance=Distance.COSINE),
        )


def upsert(points: list[PointStruct]) -> None:
    _get_client().upsert(_settings.qdrant_collection, points=points, wait=True)


def search(vector: list[float], doc_ids: list[str], top_k: int):
    flt = None
    if doc_ids:
        flt = Filter(must=[FieldCondition(key="doc_id", match=MatchAny(any=doc_ids))])
    result = _get_client().query_points(
        collection_name=_settings.qdrant_collection,
        query=vector,
        query_filter=flt,
        limit=top_k,
        with_payload=True,
    )
    return result.points
