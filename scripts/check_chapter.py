"""Validate a single chapter JSONL file against both the master lexicon and its assigned word group."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Set

from lexicon import Lexicon, ROOT_DIR, tokenize
from validator import load_records, validate_record


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a single chapter's batch JSONL")
    parser.add_argument("group_json", help="Path to data/word_groups/<slug>.json")
    parser.add_argument("batch_jsonl", help="Path to data/batches/<slug>.jsonl")
    args = parser.parse_args()

    group_path = Path(args.group_json)
    batch_path = Path(args.batch_jsonl)

    group = json.loads(group_path.read_text(encoding="utf-8"))
    assigned: Set[str] = {w["lemma"] for w in group["words"]}

    lex = Lexicon()
    if not batch_path.exists():
        print(f"Batch file does not exist: {batch_path}")
        return 1

    records = load_records([batch_path])
    total_errors = 0
    total_warnings = 0
    covered_all: Set[str] = set()
    covered_assigned: Set[str] = set()
    seen_en = {}
    starts = {}

    for path, lineno, rec in records:
        rid = rec.get("id", f"{path.name}:{lineno}")
        errs, warns, cov = validate_record(lex, rec)
        covered_all.update(cov)
        covered_assigned.update(cov & assigned)

        en_norm = rec.get("en", "").strip().lower()
        if en_norm in seen_en:
            errs.append(f"Duplicate sentence (same as {seen_en[en_norm]})")
        else:
            seen_en[en_norm] = rid

        toks = tokenize(rec.get("en", ""))
        if len(toks) >= 2:
            st = " ".join(toks[:2]).lower()
            starts[st] = starts.get(st, 0) + 1

        if errs:
            total_errors += len(errs)
            print(f"[ERROR] {rid} (line {lineno}): {rec.get('en')}")
            for e in errs:
                print(f"    - {e}")
        if warns:
            total_warnings += len(warns)
            print(f"[WARN]  {rid} (line {lineno}): {rec.get('en')}")
            for w in warns:
                print(f"    - {w}")

    missing_assigned = sorted(assigned - covered_assigned)
    repeated_starts = [(k, v) for k, v in sorted(starts.items(), key=lambda x: -x[1]) if v >= 4]

    print(f"\n=== Chapter Check: {group['chapter_id']} ({group['slug']}) ===")
    print(f"Sentences         : {len(records)}")
    print(f"Errors            : {total_errors}")
    print(f"Warnings          : {total_warnings}")
    print(f"Assigned coverage : {len(covered_assigned)}/{len(assigned)} ({len(covered_assigned)/len(assigned)*100:.2f}%)")
    if repeated_starts:
        print(f"Repeated starts   : {repeated_starts[:8]}")
    if missing_assigned:
        print(f"Missing assigned ({len(missing_assigned)}):")
        print(", ".join(missing_assigned))

    if total_errors > 0 or missing_assigned:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
