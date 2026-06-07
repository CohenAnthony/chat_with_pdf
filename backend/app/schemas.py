from pydantic import BaseModel, Field


class UploadedDoc(BaseModel):
    doc_id: str
    filename: str
    pages: int
    chunks: int


class UploadResponse(BaseModel):
    documents: list[UploadedDoc]


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    doc_ids: list[str] = Field(default_factory=list)
    messages: list[ChatMessage]


class Citation(BaseModel):
    id: int
    doc_id: str
    filename: str
    page: int
    text: str
    score: float
