from __future__ import annotations
import re
import json
from typing import List
from dataclasses import dataclass, asdict

from .index_store import Chunk


# ----------------------------
# Rule Schema (simple version)
# ----------------------------

@dataclass
class Rule:
    id: str
    game: str
    type: str               # ACTION | CONSTRAINT | TRIGGER | SCORING | SETUP
    action: str
    phase: str              # setup | turn | endgame | scoring | any
    preconditions: List[str]
    effects: List[str]
    constraints: List[str]
    priority: int
    source: List[str]

    def to_dict(self):
        return asdict(self)


# ----------------------------
# Helpers
# ----------------------------

def _source_tag(c: Chunk) -> str:
    return f"game={c.game_id} page={c.page} chunk={c.chunk_id}"


def _split_sentences(text: str) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    return re.split(r"(?<=[\.\!\?])\s+", text)


def _classify(sentence: str):
    s = sentence.lower()

    if "end of the game" in s or "game ends" in s:
        return "TRIGGER", "end_game_trigger", "turn"

    if "score" in s or "points" in s:
        return "SCORING", "scoring_rule", "scoring"

    if "setup" in s or "shuffle" in s or "deal" in s:
        return "SETUP", "setup_rule", "setup"

    if "claim" in s and "route" in s:
        return "ACTION", "claim_route", "turn"

    if "draw" in s and "card" in s:
        return "ACTION", "draw_train_cards", "turn"

    if "must" in s or "cannot" in s or "may not" in s:
        return "CONSTRAINT", "generic_constraint", "any"

    return None, None, None


def _extract_preconditions(sentence: str):
    s = sentence.lower()
    if "if " in s:
        return [sentence.strip()]
    if "when " in s:
        return [sentence.strip()]
    return []


def _extract_constraints(sentence: str):
    s = sentence.lower()
    if "must" in s or "cannot" in s or "may not" in s:
        return [sentence.strip()]
    return []


# ----------------------------
# Main extraction function
# ----------------------------

def extract_rules_from_chunks(
    chunks: List[Chunk],
    game_id: str,
    start_id: int = 1,
    max_rules: int = 10
) -> List[Rule]:

    rules = []
    rid = start_id

    for c in chunks:
        sentences = _split_sentences(c.text)

        for sent in sentences:
            rule_type, action, phase = _classify(sent)

            if not rule_type:
                continue

            rule = Rule(
                id=f"R{rid}",
                game=game_id,
                type=rule_type,
                action=action,
                phase=phase,
                preconditions=_extract_preconditions(sent),
                effects=[],
                constraints=_extract_constraints(sent),
                priority=50,
                source=[_source_tag(c)]
            )

            rules.append(rule)
            rid += 1

            if len(rules) >= max_rules:
                return rules

    return rules


def save_rules_jsonl(rules: List[Rule], path: str):
    with open(path, "w", encoding="utf-8") as f:
        for r in rules:
            f.write(json.dumps(r.to_dict(), ensure_ascii=False) + "\n")
