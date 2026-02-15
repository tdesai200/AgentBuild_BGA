from __future__ import annotations
from dataclasses import dataclass, field
from typing import List

from .index_store import game_paths, load_index, Chunk
from .keyword_retriever import retrieve_top_k


@dataclass
class ChatState:
    game_id: str = ""
    k: int = 3
    show_sources: bool = True
    history: List[dict] = field(default_factory=list)  # store Q/A turns (optional)


def format_results(results, show_sources: bool) -> str:
    lines = []
    if not results:
        return "No matches found (keyword baseline). Try different wording."

    for rank, (score, c) in enumerate(results, start=1):
        snippet = c.text[:500].replace("\n", " ")
        lines.append(f"#{rank} score={score}")
        lines.append(f"{snippet} ...")
        if show_sources:
            lines.append(f"  source: game={c.game_id} page={c.page} chunk={c.chunk_id}")
        lines.append("")  # blank line
    return "\n".join(lines).strip()


def load_game_chunks(game_id: str) -> list[Chunk]:
    paths = game_paths(game_id)
    if not paths["index_json"].exists():
        raise FileNotFoundError(
            f"Index not found for '{game_id}'. Run:\n"
            f"  python -m src.agent.cli build {game_id}"
        )
    return load_index(paths["index_json"])


def main():
    state = ChatState()

    print("BGA Rule Chat Agent (Week 1 keyword baseline)")
    print("Commands:")
    print("  use <game_id>          (e.g., use azul)")
    print("  ask <question>         (e.g., ask what is the setup?)")
    print("  k <num>                (e.g., k 5)")
    print("  sources on|off         (toggle citations)")
    print("  exit\n")

    cached_chunks: dict[str, list[Chunk]] = {}

    while True:
        msg = input("> ").strip()
        if not msg:
            continue

        if msg.lower() in ("exit", "quit"):
            break

        if msg.lower().startswith("use "):
            game_id = msg.split(" ", 1)[1].strip()
            if not game_id:
                print("Usage: use <game_id>")
                continue

            # Load & cache the game index
            try:
                if game_id not in cached_chunks:
                    cached_chunks[game_id] = load_game_chunks(game_id)
                state.game_id = game_id
                print(f" Using game: {state.game_id} (chunks={len(cached_chunks[game_id])})")
            except Exception as e:
                print(f" {e}")
            continue

        if msg.lower().startswith("k "):
            val = msg.split(" ", 1)[1].strip()
            try:
                state.k = max(1, int(val))
                print(f" top-k set to {state.k}")
            except ValueError:
                print("Usage: k <num>")
            continue

        if msg.lower().startswith("sources "):
            val = msg.split(" ", 1)[1].strip().lower()
            if val in ("on", "true", "yes"):
                state.show_sources = True
                print(" sources ON")
            elif val in ("off", "false", "no"):
                state.show_sources = False
                print(" sources OFF")
            else:
                print("Usage: sources on|off")
            continue

        if msg.lower().startswith("ask "):
            if not state.game_id:
                print("❌ Select a game first: use <game_id>")
                continue

            question = msg.split(" ", 1)[1].strip()
            if not question:
                print("Usage: ask <question>")
                continue

            chunks = cached_chunks[state.game_id]
            results = retrieve_top_k(question, chunks, k=state.k)
            answer = format_results(results, state.show_sources)
            print("\n" + answer + "\n")

            # store history (optional)
            state.history.append({"game": state.game_id, "q": question, "results": len(results)})
            continue

        # If user typed a raw question without "ask", treat it as ask
        if state.game_id:
            question = msg
            chunks = cached_chunks[state.game_id]
            results = retrieve_top_k(question, chunks, k=state.k)
            answer = format_results(results, state.show_sources)
            print("\n" + answer + "\n")
            state.history.append({"game": state.game_id, "q": question, "results": len(results)})
        else:
            print("Tip: use <game_id> first, then ask <question>.")


if __name__ == "__main__":
    main()
