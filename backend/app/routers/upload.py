from fastapi import APIRouter, File, HTTPException, UploadFile

import logging

from app.schemas import UploadResponse
from app.services import ingestion

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload(files: list[UploadFile] = File(...)) -> UploadResponse:
    if not 1 <= len(files) <= 3:
        raise HTTPException(400, "Importez entre 1 et 3 PDF.")
    docs = []
    for f in files:
        if f.content_type != "application/pdf":
            raise HTTPException(415, f"{f.filename}: seuls les PDF sont acceptés.")
        doc = ingestion.ingest(await f.read(), f.filename or "document.pdf")
        logging.warning("UPLOAD doc_id=%s filename=%s chunks=%d", doc.doc_id, doc.filename, doc.chunks)
        docs.append(doc)
    return UploadResponse(documents=docs)
