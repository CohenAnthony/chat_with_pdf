import json
from collections.abc import Iterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.prompts.system import build_system
from app.schemas import ChatRequest
from app.services import llm, retrieval

router = APIRouter()


def _sse(event: str, data: dict | str) -> str:
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


def _stream(req: ChatRequest) -> Iterator[str]:
    query = req.messages[-1].content
    import logging; logging.warning("CHAT doc_ids=%r query=%r", req.doc_ids, query[:60])
    citations = retrieval.retrieve(query, req.doc_ids)
    import logging; logging.warning("CHAT citations=%d", len(citations))
    yield _sse("citations", {"citations": [c.model_dump() for c in citations]})
    doc_names = list(dict.fromkeys(c.filename for c in citations))
    system = build_system(retrieval.build_context(citations), doc_names)
    history = [m.model_dump() for m in req.messages]
    try:
        for token in llm.stream_chat(system, history):
            yield _sse("token", {"t": token})
    except Exception:
        yield _sse("error", {"message": "Erreur du modèle, réessayez."})
    yield _sse("done", "ok")


@router.post("/chat")
async def chat(req: ChatRequest) -> StreamingResponse:
    if not req.messages:
        raise HTTPException(400, "Aucun message fourni.")
    return StreamingResponse(_stream(req), media_type="text/event-stream")
