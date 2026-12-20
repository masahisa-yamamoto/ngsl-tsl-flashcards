"""Validate grammar explanation JSONL files against batch JSONL files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

from lexicon import ROOT_DIR
from validator import BATCHES_DIR

GRAMMAR_DIR = ROOT_DIR / "data" / "grammar_notes"


def load_jsonl(path: Path) -> List[dict]:
    items = []
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path.name}:{lineno} invalid JSON: {e}") from e
    return items


def check_pair(batch_path: Path, grammar_path: Path) -> int:
    batch_items = load_jsonl(batch_path)
    expected_ids = [x["id"] for x in batch_items]

    if not grammar_path.exists():
        print(f"[ERROR] Missing grammar file: {grammar_path}")
        return 1

    gram_items = load_jsonl(grammar_path)
    by_id: Dict[str, dict] = {}
    errors: List[str] = []

    for idx, g in enumerate(gram_items, 1):
        gid = g.get("id", "").strip()
        if not gid:
            errors.append(f"Line {idx}: missing id")
            continue
        if gid in by_id:
            errors.append(f"Duplicate id: {gid}")
        by_id[gid] = g

        structure = g.get("structure", "").strip()
        points = g.get("points", [])
        if not structure or len(structure) < 10:
            errors.append(f"{gid}: empty or too-short 'structure'")
        if not isinstance(points, list) or not (2 <= len(points) <= 4):
            errors.append(f"{gid}: 'points' must be a list of 2 to 4 items (got {len(points) if isinstance(points, list) else type(points).__name__})")
        else:
            for pi, pt in enumerate(points, 1):
                if not isinstance(pt, dict) or not pt.get("label", "").strip() or not pt.get("detail", "").strip():
                    errors.append(f"{gid}: point #{pi} must have non-empty 'label' and 'detail'")

    missing = [i for i in expected_ids if i not in by_id]
    extra = [i for i in by_id if i not in set(expected_ids)]
    if missing:
        errors.append(f"Missing {len(missing)} IDs: {missing[:10]}")
    if extra:
        errors.append(f"Extra unknown IDs ({len(extra)}): {extra[:10]}")

    print(f"=== Grammar Check: {grammar_path.name} ({len(gram_items)}/{len(expected_ids)}) | Errors: {len(errors)} ===")
    for e in errors[:20]:
        print("  -", e)
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate grammar explanation JSONL files")
    parser.add_argument("slugs", nargs="*", help="Chapter slugs to check (default: all chapters)")
    args = parser.parse_args()

    if args.slugs:
        batch_files = [BATCHES_DIR / f"{s}.jsonl" for s in args.slugs]
    else:
        batch_files = sorted(BATCHES_DIR.glob("*.jsonl"))

    rc = 0
    total = 0
    for bf in batch_files:
        gf = GRAMMAR_DIR / bf.name
        rc |= check_pair(bf, gf)
        if gf.exists():
            total += len(load_jsonl(gf))
    print(f"\nTotal grammar notes validated: {total}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
