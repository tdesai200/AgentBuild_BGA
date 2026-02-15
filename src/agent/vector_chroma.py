from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

from .index_store import Chunk, game_paths, load_index


def _persist_dir(game_id: str) -> Path:
    base = game_paths(game_id)["dir"]
    return base / "chroma_db"


def _embedding_model():
    # Good CPU default; fast and decent quality.
    # Later you can swap to a stronger model without changing your pipeline.
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


def _chunks_to_docs(chunks: List[Chunk]) -> List[Document]:
    docs: List[Document] = []
    for c in chunks:
        docs.append(
            Document(
                page_content=c.text,
                metadata={
                    "game_id": c.game_id,
                    "page": c.page,
                    "chunk_id": c.chunk_id,
                },
            )
        )
    return docs


def build_chroma_index(game_id: str, force_rebuild: bool = False) -> Path:
    """
    Build (or reuse) a persistent Chroma DB for a given game.
    Persists under output/games/<game_id>/chroma_db
    """
    paths = game_paths(game_id)
    if not paths["index_json"].exists():
        raise FileNotFoundError(
            f"Index not found for '{game_id}'. Run:\n"
            f"  python -m src.agent.cli build {game_id}"
        )

    persist_dir = _persist_dir(game_id)
    if force_rebuild and persist_dir.exists():
        # delete existing DB folder
        for p in persist_dir.rglob("*"):
            if p.is_file():
                p.unlink()
        for p in sorted([x for x in persist_dir.rglob("*") if x.is_dir()], reverse=True):
            p.rmdir()
        persist_dir.rmdir()

    persist_dir.mkdir(parents=True, exist_ok=True)

    # If a DB already exists and not rebuilding, just return path
    # (Chroma will reuse persisted collections)
    chunks = load_index(paths["index_json"])
    docs = _chunks_to_docs(chunks)

    embeddings = _embedding_model()

    # Use one collection per game
    _ = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        collection_name=f"{game_id}_rules",
        persist_directory=str(persist_dir),
    )

    return persist_dir


def _open_chroma(game_id: str) -> Chroma:
    persist_dir = _persist_dir(game_id)
    if not persist_dir.exists():
        raise FileNotFoundError(
            f"No Chroma DB found for '{game_id}'. Run:\n"
            f"  python -m src.agent.cli embed {game_id}"
        )

    embeddings = _embedding_model()
    return Chroma(
        collection_name=f"{game_id}_rules",
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )


def retrieve_top_k_vector(query: str, game_id: str, k: int = 3) -> List[Tuple[float, Chunk]]:
    """
    Returns list of (score, Chunk-like) where score is similarity-ish.
    We reconstruct a Chunk object from Document metadata and content.
    """
    vs = _open_chroma(game_id)

    # similarity_search_with_score returns (Document, score)
    # Note: score scale depends on backend; we treat it as a rank score.
    docs_scores = vs.similarity_search_with_score(query, k=k)

    results: List[Tuple[float, Chunk]] = []
    for doc, score in docs_scores:
        meta = doc.metadata or {}
        results.append(
            (
                float(score),
                Chunk(
                    game_id=str(meta.get("game_id", game_id)),
                    page=int(meta.get("page", -1)),
                    chunk_id=str(meta.get("chunk_id", "")),
                    text=doc.page_content,
                ),
            )
        )
    return results
