import re
from .index_store import Chunk

def keyword_score(query: str, text: str) -> int:
    terms = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]
    hay = text.lower()
    return sum(hay.count(t) for t in terms)

def retrieve_top_k(query: str, chunks: list[Chunk], k: int = 3) -> list[tuple[int, Chunk]]:
    scored = []
    for c in chunks:
        s = keyword_score(query, c.text)
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]
