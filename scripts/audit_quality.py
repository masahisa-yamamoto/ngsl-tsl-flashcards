"""Deep quality, inflection, and pattern-diversity audit across all batches."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from lexicon import Lexicon, tokenize
from validator import BATCHES_DIR, load_records

SPECIALS = {"résumé", "café", "entrée", "e-book", "by-law", "o'clock", "ma'am", "ice cream"}


def main() -> None:
    lex = Lexicon()
    records = load_records(sorted(BATCHES_DIR.glob("*.jsonl")))

    comp_hits: Counter = Counter()
    nothing_faster = []
    special_sents = []
    lengths = []
    trigrams: Counter = Counter()
    question_count = 0
    exclam_count = 0
    hyphen_forms: Counter = Counter()

    for _, _, rec in records:
        en = rec["en"]
        toks = tokenize(en)
        lengths.append(len(toks))
        if en.rstrip().endswith("?"):
            question_count += 1
        elif en.rstrip().endswith("!"):
            exclam_count += 1
        if re.search(r"^nothing\b.*\bfaster than\b", en, re.I):
            nothing_faster.append((rec["id"], en))
        if len(toks) >= 3:
            trigrams[" ".join(t.lower() for t in toks[:3])] += 1
        if any(t in SPECIALS for t in rec.get("targets", [])):
            special_sents.append((rec["id"], [t for t in rec["targets"] if t in SPECIALS], en, rec["ja"]))
        for tok in toks:
            tl = tok.lower().replace("’", "'")
            if "-" in tl and tl not in lex.vocab:
                hyphen_forms[tl] += 1
            lemmas, comp = lex.lookup_token(tok)
            if comp:
                comp_hits[(tl, tuple(sorted(lemmas)))] += 1

    print(f"Total sentences : {len(records)}")
    print(f"Word counts     : min={min(lengths)}, avg={sum(lengths)/len(lengths):.1f}, max={max(lengths)}")
    print(f"Questions (?)   : {question_count}")
    print(f"Exclamations (!): {exclam_count}")
    print(f"'Nothing ... faster than' count: {len(nothing_faster)}")
    for sid, en in nothing_faster:
        print(f"  - {sid}: {en[:90]}...")
    print(f"\nTop 3-word openings: {trigrams.most_common(10)}")
    print(f"\nComp (-er/-est) unique forms ({len(comp_hits)}):")
    print("  ", [f"{k[0]}<-{k[1][0]}" for k, _ in comp_hits.most_common(60)])
    print(f"\nHyphenated compounds not direct lemmas ({len(hyphen_forms)}):")
    print("  ", hyphen_forms.most_common(40))
    print("\nSpecial-word sentences:")
    for sid, sp, en, ja in special_sents:
        print(f"  [{sid}] {sp}: {en}")
        print(f"       -> {ja}")


if __name__ == "__main__":
    main()
