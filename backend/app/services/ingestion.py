import uuid

from fastapi import HTTPException
from pypdf import PdfReader
from qdrant_client.models import PointStruct

from app.config import get_settings
from app.schemas import UploadedDoc
from app.services import llm, vectorstore
from app.services.chunking import chunk_pages

_settings = get_settings()


def _read_pages(data: bytes, filename: str) -> list[str]:
    try:
        reader = PdfReader(__import__("io").BytesIO(data))
    except Exception:
        raise HTTPException(422, f"{filename}: PDF illisible ou corrompu.")
    if len(reader.pages) > _settings.max_pages:
        raise HTTPException(413, f"{filename}: dépasse {_settings.max_pages} pages.")
    pages = [(p.extract_text() or "").strip() for p in reader.pages]
    if not any(pages):
        raise HTTPException(422, f"{filename}: aucun texte extractible (PDF scanné/vide ?).")
    return pages


def ingest(data: bytes, filename: str) -> UploadedDoc:
    vectorstore.ensure_collection()
    pages = _read_pages(data, filename)
    doc_id = uuid.uuid4().hex
    chunks = chunk_pages(pages, _settings.chunk_tokens, _settings.chunk_overlap)
    vectors = llm.embed([c["text"] for c in chunks])
    points = [
        PointStruct(
            id=uuid.uuid4().hex,
            vector=vec,
            payload={"doc_id": doc_id, "filename": filename, **c},
        )
        for c, vec in zip(chunks, vectors)
    ]
    vectorstore.upsert(points)
    return UploadedDoc(doc_id=doc_id, filename=filename, pages=len(pages), chunks=len(chunks))
