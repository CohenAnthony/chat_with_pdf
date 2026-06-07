from app.config import get_settings
from app.schemas import Citation
from app.services import llm, vectorstore

_settings = get_settings()


def retrieve(query: str, doc_ids: list[str]) -> list[Citation]:
    vector = llm.embed([query])[0]
    hits = vectorstore.search(vector, doc_ids, _settings.top_k)
    citations: list[Citation] = []
    for i, h in enumerate(hits, start=1):
        p = h.payload or {}
        citations.append(
            Citation(
                id=i,
                doc_id=p.get("doc_id", ""),
                filename=p.get("filename", ""),
                page=p.get("page", 0),
                text=p.get("text", ""),
                score=round(h.score, 4),
            )
        )
    return citations


def build_context(citations: list[Citation]) -> str:
    blocks = [f"[{c.id}] (source: {c.filename}, page {c.page})\n{c.text}" for c in citations]
    return "\n\n".join(blocks)
