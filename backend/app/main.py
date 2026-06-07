from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import chat, suggest, upload

app = FastAPI(title="PDF Chat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, tags=["upload"])
app.include_router(chat.router, tags=["chat"])
app.include_router(suggest.router, tags=["suggest"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
