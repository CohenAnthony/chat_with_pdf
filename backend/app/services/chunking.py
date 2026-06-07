from functools import lru_cache

import tiktoken


@lru_cache
def _encoder():
    return tiktoken.get_encoding("cl100k_base")


class _Enc:
    def encode(self, text: str):
        return _encoder().encode(text)


_enc = _Enc()


def _split_page(text: str, max_tokens: int, overlap: int) -> list[str]:
    """Découpe une page en respectant les paragraphes, fenêtre token-aware."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    buf_tokens = 0
    for para in paragraphs:
        n = len(_enc.encode(para))
        if buf_tokens + n > max_tokens and buf:
            chunks.append("\n\n".join(buf))
            tail = buf[-1] if len(_enc.encode(buf[-1])) <= overlap else ""
            buf = [tail] if tail else []
            buf_tokens = len(_enc.encode(tail)) if tail else 0
        buf.append(para)
        buf_tokens += n
    if buf:
        chunks.append("\n\n".join(buf))
    return chunks


def chunk_pages(pages: list[str], max_tokens: int, overlap: int) -> list[dict]:
    """Retourne des chunks {page, text}; page conservée pour les citations."""
    out: list[dict] = []
    for page_idx, text in enumerate(pages, start=1):
        for piece in _split_page(text, max_tokens, overlap):
            if piece.strip():
                out.append({"page": page_idx, "text": piece})
    return out
