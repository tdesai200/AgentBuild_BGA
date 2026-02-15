from pathlib import Path
import argparse
import json

from .pdf_extract import extract_pdf_to_page_text, ocr_needed_flags
from .chunking import chunk_text
from .index_store import Chunk, game_paths, save_raw_text, save_ocr_report, save_index, load_index
from .keyword_retriever import retrieve_top_k
from .rule_extractor import extract_rules_from_chunks, save_rules_jsonl

def cmd_build(game_id: str):
    pdf_path = Path("data/games") / f"{game_id}.pdf"
    if not pdf_path.exists():
        raise FileNotFoundError(f"Missing PDF: {pdf_path.resolve()}")

    paths = game_paths(game_id)
    pages = extract_pdf_to_page_text(pdf_path)
    flags = ocr_needed_flags(pages)

    save_raw_text(paths["raw_txt"], pages)
    save_ocr_report(paths["ocr_csv"], flags)

    # Build chunk index
    chunks: list[Chunk] = []
    for page, text in pages:
        if not text:
            continue
        for i, ch in enumerate(chunk_text(text), start=1):
            chunks.append(Chunk(game_id=game_id, page=page, chunk_id=f"p{page}_c{i}", text=ch))

    save_index(paths["index_json"], chunks)

    flagged_pages = [p for p, needs, _, _ in flags if needs]
    print(f" Built index for '{game_id}'")
    print(f"   PDF: {pdf_path}")
    print(f"   chunks: {len(chunks)}")
    print(f"   OCR-flagged pages: {flagged_pages if flagged_pages else 'None'}")
    print(f"   index: {paths['index_json']}")

def cmd_ask(game_id: str, q: str, k: int, mode: str = "keyword"):
    paths = game_paths(game_id)
    if not paths["index_json"].exists():
        raise FileNotFoundError(f"Index not found for '{game_id}'. Run: python -m src.agent.cli build {game_id}")

    chunks = load_index(paths["index_json"])

    if mode == "vector":
        from .vector_chroma import retrieve_top_k_vector
        top = retrieve_top_k_vector(q, game_id, k=k)
    else:
        top = retrieve_top_k(q, chunks, k=k)

    if not top:
        print("No matches found. Try different wording.")
        return

    print("\n=== Top matches (citations) ===")
    for rank, (score, c) in enumerate(top, start=1):
        snippet = c.text[:500].replace("\n", " ")
        print(f"\n#{rank} score={score} | game={c.game_id} | page={c.page} | chunk={c.chunk_id}")
        print(snippet + " ...")


def cmd_embed(game_id: str, force: bool = False):
    # Builds persistent Chroma vectors under output/games/<game_id>/chroma_db
    from .vector_chroma import build_chroma_index

    out_dir = build_chroma_index(game_id, force_rebuild=force)
    print(f" Built Chroma DB for '{game_id}'")
    print(f"   chroma: {out_dir}")

def cmd_extract(game_id: str, question: str, k: int, mode: str = "vector", max_rules: int = 10):
    paths = game_paths(game_id)
    if not paths["index_json"].exists():
        raise FileNotFoundError(
            f"Index not found for '{game_id}'. Run: python -m src.agent.cli build {game_id}"
        )

    chunks = load_index(paths["index_json"])

    # Retrieve top chunks (vector recommended)
    if mode == "vector":
        from .vector_chroma import retrieve_top_k_vector
        top = retrieve_top_k_vector(question, game_id, k=k)
    else:
        top = retrieve_top_k(question, chunks, k=k)

    if not top:
        print("No matches found. Try different wording.")
        return

    top_chunks = [c for (score, c) in top]

    rules = extract_rules_from_chunks(
        top_chunks,
        game_id=game_id,
        start_id=1,
        max_rules=max_rules,
    )

    out_path = paths["dir"] / "rules_schema.jsonl"
    save_rules_jsonl(rules, str(out_path))

    print(f"\n Extracted {len(rules)} rules → {out_path}\n")
    for r in rules:
        print(json.dumps(r.to_dict(), ensure_ascii=False, indent=2))
        print("")


def main():
    parser = argparse.ArgumentParser(prog="rule-agent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_build = sub.add_parser("build", help="Extract + chunk + index a game's PDF")
    p_build.add_argument("game_id", help="e.g., catan (expects data/games/catan.pdf)")

    p_embed = sub.add_parser("embed", help="Build Chroma vector DB for a game")
    p_embed.add_argument("game_id")
    p_embed.add_argument("--force", action="store_true", help="Rebuild Chroma DB from scratch")


    p_ask = sub.add_parser("ask", help="Ask a rules question for a specific game")
    p_ask.add_argument("game_id")
    p_ask.add_argument("--q", required=True, help="Question text")
    p_ask.add_argument("--k", type=int, default=3, help="Top-k results")
    p_ask.add_argument("--mode", choices=["keyword", "vector"], default="keyword")

    p_extract = sub.add_parser("extract", help="Extract structured rule schema JSON from top retrieved chunks")
    p_extract.add_argument("game_id")
    p_extract.add_argument("--q", required=True, help="Question text / focus")
    p_extract.add_argument("--k", type=int, default=5, help="Top-k chunks to extract from")
    p_extract.add_argument("--mode", choices=["keyword", "vector"], default="vector")
    p_extract.add_argument("--max_rules", type=int, default=10, help="Max rules to output")



    args = parser.parse_args()

    if args.cmd == "build":
        cmd_build(args.game_id)
    elif args.cmd == "ask":
        cmd_ask(args.game_id, args.q, args.k, mode=args.mode)
    elif args.cmd == "embed":
        cmd_embed(args.game_id, force=args.force)
    elif args.cmd == "extract":
        cmd_extract(args.game_id, args.q, args.k, mode=args.mode, max_rules=args.max_rules)

if __name__ == "__main__":
    main()
