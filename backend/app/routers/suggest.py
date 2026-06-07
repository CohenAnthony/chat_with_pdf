from fastapi import APIRouter
from pydantic import BaseModel

from app.prompts.suggest import SUGGEST_SYSTEM, build_user
from app.services import llm

router = APIRouter()


class SuggestRequest(BaseModel):
    question: str
    answer: str


class SuggestResponse(BaseModel):
    suggestions: list[str]


@router.post("/suggest", response_model=SuggestResponse)
async def suggest(req: SuggestRequest) -> SuggestResponse:
    try:
        raw = llm.complete(SUGGEST_SYSTEM, build_user(req.question, req.answer))
        items = [s.strip("-• ").strip() for s in raw.splitlines() if s.strip()][:3]
    except Exception:
        items = []
    return SuggestResponse(suggestions=items)
