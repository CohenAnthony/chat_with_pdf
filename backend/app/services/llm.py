from collections.abc import Iterator
from functools import lru_cache

from openai import OpenAI

from app.config import get_settings

_settings = get_settings()


@lru_cache
def _get_client() -> OpenAI:
    return OpenAI(api_key=_settings.openai_api_key)


def embed(texts: list[str]) -> list[list[float]]:
    """Embeddings par batch pour tenir un PDF de 50 pages sans tout charger d'un coup."""
    vectors: list[list[float]] = []
    for i in range(0, len(texts), 100):
        batch = texts[i : i + 100]
        resp = _get_client().embeddings.create(model=_settings.openai_embed_model, input=batch)
        vectors.extend(d.embedding for d in resp.data)
    return vectors


def complete(system: str, user: str) -> str:
    resp = _get_client().chat.completions.create(
        model=_settings.openai_chat_model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.4,
    )
    return resp.choices[0].message.content or ""


def stream_chat(system: str, messages: list[dict]) -> Iterator[str]:
    stream = _get_client().chat.completions.create(
        model=_settings.openai_chat_model,
        messages=[{"role": "system", "content": system}, *messages],
        temperature=0.1,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
