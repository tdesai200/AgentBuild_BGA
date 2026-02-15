from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import json

@dataclass
class Chunk:
    game_id: str
    page: int
    chunk_id: str
    text: str

def game_paths(game_id: str) -> dict[str, Path]:
    base = Path("output/games") / game_id
    return {
        "dir": base,
        "raw_txt": base / "rules_raw.txt",
        "ocr_csv": base / "ocr_report.csv",
        "index_json": base / "index.json",
    }

def save_raw_text(raw_txt_path: Path, pages: list[tuple[int, str]]):
    raw_txt_path.parent.mkdir(parents=True, exist_ok=True)
    parts = []
    for p, t in pages:
        parts.append(f"\n\n--- PAGE {p} ---\n{t}")
    raw_txt_path.write_text("\n".join(parts), encoding="utf-8")

def save_ocr_report(ocr_csv_path: Path, flags: list[tuple[int, bool, int, float]]):
    ocr_csv_path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["page,extracted_chars,alpha_ratio,needs_ocr"]
    for p, needs, chars, ar in flags:
        lines.append(f"{p},{chars},{ar:.3f},{'Y' if needs else 'N'}")
    ocr_csv_path.write_text("\n".join(lines), encoding="utf-8")

def save_index(index_path: Path, chunks: list[Chunk]):
    index_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(c) for c in chunks]
    index_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

def load_index(index_path: Path) -> list[Chunk]:
    data = json.loads(index_path.read_text(encoding="utf-8"))
    return [Chunk(**x) for x in data]
