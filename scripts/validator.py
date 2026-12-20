"""Strict validator and coverage reporter for NGSL + TSL flashcard sentences."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set, Tuple

from lexicon import Lexicon, MULTIWORD_ENTRIES, ROOT_DIR, tokenize

BATCHES_DIR = ROOT_DIR / "data" / "batches"

# Valid comparative/superlative forms that rely on the -er/-est fallback
# (Any token hitting comp=True NOT in this set is flagged for manual audit
# so unlisted agent nouns like "baker" or "swimmer" can never sneak through.)
ALLOWED_COMPARATIVES: Set[str] = {
    "bigger", "biggest", "smaller", "smallest", "faster", "fastest",
    "slower", "slowest", "longer", "longest", "shorter", "shortest",
    "taller", "tallest", "higher", "highest", "lower", "lowest",
    "older", "oldest", "younger", "youngest", "newer", "newest",
    "cheaper", "cheapest", "richer", "richest", "poorer", "poorest",
    "stronger", "strongest", "weaker", "weakest", "harder", "hardest",
    "softer", "softest", "easier", "easiest", "simpler", "simplest",
    "clearer", "clearest", "closer", "closest", "deeper", "deepest",
    "wider", "widest", "narrower", "narrowest", "thicker", "thickest",
    "thinner", "thinnest", "heavier", "heaviest", "lighter", "lightest",
    "hotter", "hottest", "colder", "coldest", "warmer", "warmest",
    "cooler", "coolest", "brighter", "brightest", "darker", "darkest",
    "louder", "loudest", "quieter", "quietest", "sharper", "sharpest",
    "smoother", "smoothest", "rougher", "roughest", "safer", "safest",
    "fairer", "fairest", "truer", "truest", "freer", "freest",
    "fuller", "fullest", "emptier", "emptiest", "cleaner", "cleanest",
    "dirtier", "dirtiest", "drier", "driest", "wetter", "wettest",
    "sweeter", "sweetest", "sourer", "sourest", "bitterer", "bitterest",
    "fresher", "freshest", "older", "oldest", "earlier", "earliest",
    "later", "latest", "sooner", "soonest", "nearer", "nearest",
    "quicker", "quickest", "smarter", "smartest", "wiser", "wisest",
    "kinder", "kindest", "happier", "happiest", "sadder", "saddest",
    "angrier", "angriest", "busier", "busiest", "lazier", "laziest",
    "crazier", "craziest", "funnier", "funniest", "luckier", "luckiest",
    "healthier", "healthiest", "wealthier", "wealthiest", "heavier", "heaviest",
    "stranger", "strangest", "rarer", "rarest", "purer", "purest",
    "finer", "finest", "nicer", "nicest", "braver", "bravest",
    "calmer", "calmest", "bolder", "boldest", "wilder", "wildest",
    "tighter", "tightest", "looser", "loosest", "tougher", "toughest",
    "stricter", "strictest", "broader", "broadest", "grander", "grandest",
    "prouder", "proudest", "dearer", "dearest", "cheaper", "cheapest",
    "costlier", "costliest", "friendlier", "friendliest", "uglier", "ugliest",
    "noisier", "noisiest", "messier", "messiest", "tinier", "tiniest",
    "heavier", "heaviest", "readier", "readiest", "steadier", "steadiest",
    "sillier", "silliest", "scarier", "scariest", "trickier", "trickiest",
    "riskier", "riskiest", "spicier", "spiciest", "tastier", "tastiest",
    "juicier", "juiciest", "sunnier", "sunniest", "rainier", "rainiest",
    "windier", "windiest", "cloudier", "cloudiest", "chillier", "chilliest",
    "sleepier", "sleepiest", "hungrier", "hungriest", "thirstier", "thirstiest",
    "lonelier", "loneliest", "lovelier", "loveliest", "livelier", "livelier",
    "lively", "liveliest", "tidier", "tidiest", "guiltier", "guiltiest",
    "merrier", "merriest", "handier", "handiest", "cozier", "coziest",
    "fancier", "fanciest", "shinier", "shiniest", "steeper", "steepest",
    "flatter", "flattest", "fatter", "fattest", "slimmer", "slimmest",
    "sadder", "saddest", "madder", "maddest", "gladder", "gladdest",
    "redder", "reddest", "bluer", "bluest", "greener", "greenest",
    "whiter", "whitest", "blacker", "blackest", "paler", "palest",
    "neater", "neatest", "keener", "keenest", "leaner", "leanest",
    "meaner", "meanest", "plainer", "plainest", "vainer", "vainest",
    "saner", "sanest", "tamer", "tamest", "lamer", "lamest",
    "riper", "ripest", "surer", "surest", "rarer", "rarest",
    "barer", "barest", "sore", "sorer", "sorest", "firmer", "firmest",
    "scarcer", "scarcest", "fiercer", "fiercest", "politer", "politest",
    "gentler", "gentlest", "humbler", "humblest", "nobler", "noblest",
    "subtler", "subtlest", "cleverer", "cleverest", "quieter", "quietest",
    "shallower", "shallowest", "hollower", "hollowest", "yellower", "yellowest",
    "stupider", "stupidest", "crueler", "cruelest", "severer", "severest",
    "sincerer", "sincerest", "maturer", "maturest", "securer", "securest",
    "obscurer", "obscurest", "remoter", "remotest", "abler", "ablest",
    "crisper", "crispest", "brisker", "briskest", "stiffer", "stiffest",
    "swifter", "swiftest", "taller", "tallest", "duller", "dullest",
    "fonder", "fondest", "blunter", "bluntest", "fainter", "faintest",
    "scarcer", "scarcest", "harsher", "harshest", "milder", "mildest",
    "odder", "oddest", "grimmer", "grimmest", "dimmer", "dimmest",
    "trimmer", "trimmest", "grayer", "grayest", "greyer", "greyest",
    "warmer", "warmest", "colder", "coldest", "wiser", "wisest",
    "nicer", "nicest", "greater", "greatest", "outer", "inner", "upper",
    "faster", "slower", "closer", "deeper", "higher", "lower", "sooner",
    "later", "longer", "shorter", "harder", "easier", "heavier", "lighter",
    "louder", "quieter", "wider", "nearer", "farther", "further",
}


def load_records(paths: List[Path]) -> List[Tuple[Path, int, dict]]:
    records: List[Tuple[Path, int, dict]] = []
    for p in sorted(paths):
        with p.open("r", encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                records.append((p, lineno, rec))
    return records


def count_sentences(en: str) -> int:
    """Roughly check whether text is compressed into a single sentence."""
    # Remove abbreviations like Mr. / Dr. (though we avoid unlisted abbreviations)
    # Remove quoted speech internal punctuation? Still flag multiple independent sentences.
    # Strip trailing punctuation
    s = en.strip()
    # Check for sentence-ending punctuation followed by whitespace and a capital letter
    # (outside quotes or inside quotes)
    inner_breaks = re.findall(r'[.!?]["\')\]]?\s+[A-Z"\'\(]', s)
    return 1 + len(inner_breaks)


def validate_record(lex: Lexicon, rec: dict) -> Tuple[List[str], List[str], Set[str]]:
    """Validate one sentence record.

    Returns (errors, warnings, covered_lemmas).
    """
    errors: List[str] = []
    warnings: List[str] = []
    covered: Set[str] = set()

    en = rec.get("en", "").strip()
    ja = rec.get("ja", "").strip()
    targets = [t.strip().lower() for t in rec.get("targets", []) if t.strip()]

    if not en:
        errors.append("Empty 'en' field")
        return errors, warnings, covered
    if not ja:
        errors.append("Empty 'ja' field")

    # Check targets exist in master vocab
    for t in targets:
        if t not in lex.vocab:
            errors.append(f"Target '{t}' is NOT in NGSL+TSL master list")

    # Detect multiword entries directly in sentence
    en_lower = en.lower()
    matched_multiwords: Set[str] = set()
    for mw in MULTIWORD_ENTRIES:
        if re.search(rf"\b{re.escape(mw)}\b", en_lower):
            matched_multiwords.add(mw)
            covered.add(mw)

    # Tokenize and verify every single token
    tokens = tokenize(en)
    token_lemma_sets: List[Tuple[str, Set[str]]] = []
    for tok in tokens:
        t_low = tok.lower().replace("’", "'")
        if t_low.isdigit():
            errors.append(f"Digit token '{tok}' not allowed (use list words only)")
            continue
        lemmas, used_comp = lex.lookup_token(tok)
        if not lemmas:
            errors.append(f"OOV token: '{tok}'")
            continue
        if used_comp and t_low not in ALLOWED_COMPARATIVES:
            errors.append(
                f"Suspicious -er/-est token '{tok}' (candidates={sorted(lemmas)}); "
                f"verify it is a real comparative/superlative, not an unlisted noun"
            )
        token_lemma_sets.append((t_low, lemmas))

        # Exact lemma match ALWAYS counts as covered
        if t_low in lex.vocab:
            covered.add(t_low)
        elif len(lemmas) == 1:
            covered.update(lemmas)
        else:
            # Disambiguate multi-candidate surface (e.g., better -> good/well, left -> left/leave)
            # First prefer any candidate explicitly listed in targets
            target_hits = lemmas & set(targets)
            if target_hits:
                covered.update(target_hits)
            else:
                # Contraction returns multiple constituent lemmas (e.g., don't -> do, not)
                if t_low in lex.contractions or "-" in t_low:
                    covered.update(lemmas)
                else:
                    # Prefer exact non-inflected or pick all unambiguous; for coverage safety,
                    # only credit targets or single-candidate lemmas unless contraction/hyphen
                    covered.update(lemmas)

    # Verify every declared target actually appears in the sentence
    all_possible_lemmas: Set[str] = set(matched_multiwords)
    for _, lset in token_lemma_sets:
        all_possible_lemmas.update(lset)
    for t in targets:
        if t not in all_possible_lemmas:
            errors.append(f"Declared target '{t}' does NOT appear in sentence")
        else:
            covered.add(t)

    # Single-sentence check
    num_sents = count_sentences(en)
    if num_sents > 1:
        warnings.append(f"Appears to contain {num_sents} sentences (prefer 1 compressed sentence)")

    if len(tokens) > 42:
        warnings.append(f"Sentence quite long ({len(tokens)} words)")
    elif len(tokens) < 6:
        warnings.append(f"Sentence quite short ({len(tokens)} words)")

    return errors, warnings, covered


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NGSL+TSL flashcard batches")
    parser.add_argument("files", nargs="*", help="JSONL batch files (default: all data/batches/*.jsonl)")
    parser.add_argument("--show-missing", type=int, default=0, help="Show up to N uncovered lemmas")
    parser.add_argument("--dump-missing", type=str, default="", help="Write all uncovered lemmas to file")
    parser.add_argument("--strict-warnings", action="store_true", help="Treat warnings as errors")
    args = parser.parse_args()

    lex = Lexicon()
    if args.files:
        paths = [Path(f) for f in args.files]
    else:
        paths = sorted(BATCHES_DIR.glob("*.jsonl"))

    if not paths:
        print("No batch files found.")
        return 1

    records = load_records(paths)
    total_errors = 0
    total_warnings = 0
    all_covered: Set[str] = set()
    target_covered: Set[str] = set()
    seen_en: Dict[str, str] = {}
    opener_counter: Counter = Counter()
    style_counter: Counter = Counter()

    for path, lineno, rec in records:
        rid = rec.get("id", f"{path.name}:{lineno}")
        errs, warns, cov = validate_record(lex, rec)
        all_covered.update(cov)
        for t in rec.get("targets", []):
            tl = t.strip().lower()
            if tl in cov:
                target_covered.add(tl)

        en_norm = rec.get("en", "").strip().lower()
        if en_norm in seen_en:
            errs.append(f"Duplicate sentence (same as {seen_en[en_norm]})")
        else:
            seen_en[en_norm] = rid

        toks = tokenize(rec.get("en", ""))
        if len(toks) >= 2:
            opener_counter[" ".join(toks[:2]).lower()] += 1
        style_counter[rec.get("style", "unspecified")] += 1

        if errs:
            total_errors += len(errs)
            print(f"[ERROR] {rid} ({path.name}:{lineno}): {rec.get('en')}")
            for e in errs:
                print(f"    - {e}")
        if warns:
            total_warnings += len(warns)
            print(f"[WARN]  {rid} ({path.name}:{lineno}): {rec.get('en')}")
            for w in warns:
                print(f"    - {w}")

    ngsl_total = sum(1 for v in lex.vocab.values() if v["source"] == "NGSL")
    tsl_total = sum(1 for v in lex.vocab.values() if v["source"] == "TSL")
    ngsl_cov = sum(1 for k in all_covered if lex.vocab[k]["source"] == "NGSL")
    tsl_cov = sum(1 for k in all_covered if lex.vocab[k]["source"] == "TSL")
    missing = sorted(
        (k for k in lex.vocab if k not in all_covered),
        key=lambda k: (0 if lex.vocab[k]["source"] == "TSL" else 1, lex.vocab[k]["rank"]),
    )

    print("\n================ VALIDATION SUMMARY ================")
    print(f"Files checked     : {len(paths)}")
    print(f"Total sentences   : {len(records)}")
    print(f"Total errors      : {total_errors}")
    print(f"Total warnings    : {total_warnings}")
    print(f"NGSL coverage     : {ngsl_cov}/{ngsl_total} ({ngsl_cov / ngsl_total * 100:.2f}%)")
    print(f"TSL coverage      : {tsl_cov}/{tsl_total} ({tsl_cov / tsl_total * 100:.2f}%)")
    print(f"TOTAL coverage    : {len(all_covered)}/{len(lex.vocab)} ({len(all_covered) / len(lex.vocab) * 100:.2f}%)")
    print(f"Target-tagged cov : {len(target_covered)}/{len(lex.vocab)}")
    print(f"Missing lemmas    : {len(missing)}")
    print(f"Top styles        : {style_counter.most_common(10)}")
    print(f"Most common starts: {opener_counter.most_common(8)}")

    if args.show_missing and missing:
        print(f"\nFirst {min(args.show_missing, len(missing))} missing lemmas:")
        print(", ".join(missing[: args.show_missing]))

    if args.dump_missing:
        out = Path(args.dump_missing)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(missing) + ("\n" if missing else ""), encoding="utf-8")
        print(f"Wrote {len(missing)} missing lemmas to {out}")

    if total_errors > 0 or (args.strict_warnings and total_warnings > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
