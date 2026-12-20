"""Compute a multi-factor difficulty score (0-100) for all 652 sentences and sort easiest-first.

Factors combined:
  1. Lexical difficulty (NGSL/TSL frequency rank + syllable/character complexity)
  2. Peak lexical difficulty (top-3 hardest unique words in the sentence)
  3. Sentence length & lexical density (word count + average syllable count)
  4. Syntactic complexity (clause punctuation, subordinators/conditionals, inversions)
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

from lexicon import Lexicon, ROOT_DIR, tokenize
from validator import BATCHES_DIR, load_records

SCORED_JSON = ROOT_DIR / "data" / "scored_sentences.json"

COMPLEX_MARKERS: Set[str] = {
    "although", "though", "whereas", "unless", "whether", "whenever", "wherever",
    "despite", "however", "nevertheless", "furthermore", "moreover", "therefore",
    "otherwise", "meanwhile", "instead", "rather", "while", "since", "because",
    "until", "before", "after", "which", "whom", "whose", "whoever", "whatever",
    "would", "could", "should", "might", "if", "yet", "nor", "except", "whilst",
    "regardless", "provided", "assuming",
}

INVERSION_RE = re.compile(
    r"^(only\s+\w+.*\b(do|does|did|can|will|would|have|had)\b|not\s+only\b|never\s+(have|had|did|do|will)\b|rarely\s+(do|does|did|have|had)\b|seldom\b|little\s+did\b)",
    re.I,
)

LEVEL_LABELS = [
    (1, "Lv.1 基礎"),
    (2, "Lv.2 初中級"),
    (3, "Lv.3 中級"),
    (4, "Lv.4 中上級"),
    (5, "Lv.5 上級"),
]


def estimate_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def word_difficulty(lemma: str, vocab: Dict[str, dict]) -> float:
    """Estimate realistic learner difficulty [0..100] blending corpus rank and morphological weight."""
    info = vocab.get(lemma)
    if not info:
        return 70.0
    rank = info["rank"]
    if info["source"] == "NGSL":
        # NGSL 1..2809 -> frequency score 0..66
        freq_score = 66.0 * ((math.log1p(rank) / math.log1p(2809)) ** 1.35)
    else:
        # TSL 1..1250 -> frequency score 44..88 (specialized, but modulated by morphology below)
        freq_score = 44.0 + 44.0 * (((rank - 1) / 1249.0) ** 0.85)

    # Morphological/phonological complexity: short concrete words (tray, vase, pet) score lower,
    # while long polysyllabic Latinate/business words (confidentiality, subsidize, reliability) score higher
    syl = estimate_syllables(lemma)
    clean_len = len(re.sub(r"[^a-zA-ZÀ-ÖØ-öø-ÿ]", "", lemma))
    morph_score = clamp(((syl - 1) * 20.0) + max(0.0, (clean_len - 4) * 5.0))

    return clamp(0.58 * freq_score + 0.42 * morph_score)


def score_sentence(lex: Lexicon, rec: dict) -> dict:
    en = rec["en"].strip()
    tokens = tokenize(en)
    word_count = max(len(tokens), 1)

    content_diffs: List[float] = []
    tsl_lemmas: Set[str] = set()
    complex_hits = 0
    total_syllables = 0

    for tok in tokens:
        tl = tok.lower().replace("’", "'")
        total_syllables += estimate_syllables(tl)
        if tl in COMPLEX_MARKERS:
            complex_hits += 1
        cands, _ = lex.lookup_token(tok)
        if not cands:
            continue
        if tl in lex.vocab:
            chosen = [tl]
        else:
            targets_set = set(rec.get("targets", []))
            thits = cands & targets_set
            chosen = sorted(thits) if thits else sorted(cands)

        for lem in chosen:
            if lem not in lex.vocab:
                continue
            info = lex.vocab[lem]
            if info["source"] == "TSL":
                tsl_lemmas.add(lem)
            if not (info["source"] == "NGSL" and info["rank"] <= 100):
                content_diffs.append(word_difficulty(lem, lex.vocab))

    if not content_diffs:
        content_diffs = [18.0]

    # 1. Mean difficulty of content words (0..100)
    vocab_mean = sum(content_diffs) / len(content_diffs)

    # 2. Peak difficulty: mean of top-3 hardest unique words (0..100)
    unique_diffs = sorted(set(content_diffs), reverse=True)
    top_k = unique_diffs[:3]
    vocab_peak = sum(top_k) / len(top_k)

    # 3. Reading/listening load: word count + average syllables per word (Flesch-Kincaid inspired)
    avg_syl = total_syllables / word_count
    len_part = clamp(((word_count - 16.0) / 20.0) * 100.0)
    syl_part = clamp(((avg_syl - 1.25) / 0.85) * 100.0)
    length_load = 0.50 * len_part + 0.50 * syl_part

    # 4. Syntactic complexity: clause punctuation + subordinators/modals + inversion
    clause_punct = en.count(",") + 1.6 * en.count(";") + 1.2 * en.count("—") + en.count(":")
    inversion_bonus = 22.0 if INVERSION_RE.search(en) else 0.0
    syntax_load = clamp(clause_punct * 13.0 + complex_hits * 12.0 + inversion_bonus)

    # 5. Moderate TSL domain bonus
    tsl_count = len(tsl_lemmas)
    tsl_load = clamp((tsl_count / 7.0) * 100.0)

    composite = (
        0.34 * vocab_mean
        + 0.24 * vocab_peak
        + 0.22 * length_load
        + 0.14 * syntax_load
        + 0.06 * tsl_load
    )

    return {
        "raw_score": round(composite, 3),
        "vocab_mean": round(vocab_mean, 1),
        "vocab_peak": round(vocab_peak, 1),
        "tsl_count": tsl_count,
        "word_count": word_count,
        "avg_syllables": round(avg_syl, 2),
        "syntax_load": round(syntax_load, 1),
    }


def assign_level(rank_1based: int, total: int) -> Tuple[int, str]:
    bucket = max(1, total // 5)
    lv_idx = min(4, (rank_1based - 1) // bucket)
    return LEVEL_LABELS[lv_idx]


def compute_all_scored() -> List[dict]:
    lex = Lexicon()
    paths = sorted(BATCHES_DIR.glob("*.jsonl"))
    records = load_records(paths)

    enriched: List[dict] = []
    for path, _, rec in records:
        metrics = score_sentence(lex, rec)
        item = dict(rec)
        item["chapter"] = rec.get("chapter", path.stem)
        item["metrics"] = metrics
        enriched.append(item)

    raw_vals = [x["metrics"]["raw_score"] for x in enriched]
    lo, hi = min(raw_vals), max(raw_vals)
    span = max(hi - lo, 1e-6)
    for x in enriched:
        scaled = 10.0 + ((x["metrics"]["raw_score"] - lo) / span) * 85.0
        x["difficulty_score"] = round(scaled, 1)

    enriched.sort(
        key=lambda x: (
            x["metrics"]["raw_score"],
            x["metrics"]["word_count"],
            x["id"],
        )
    )

    total_n = len(enriched)
    for idx, x in enumerate(enriched, 1):
        lv_num, lv_label = assign_level(idx, total_n)
        x["difficulty_rank"] = idx
        x["level_num"] = lv_num
        x["level_label"] = lv_label

    return enriched


def main() -> None:
    scored = compute_all_scored()
    SCORED_JSON.write_text(json.dumps(scored, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Scored and sorted {len(scored)} sentences -> {SCORED_JSON}")

    print("\n--- EASIEST 8 ---")
    for x in scored[:8]:
        m = x["metrics"]
        print(
            f"#{x['difficulty_rank']:03d} [{x['level_label']}] score={x['difficulty_score']:4.1f} "
            f"(words={m['word_count']:2d}, syl={m['avg_syllables']:.2f}, tsl={m['tsl_count']}, vmean={m['vocab_mean']:4.1f}) "
            f"{x['id']}: {x['en']}"
        )

    print("\n--- MIDDLE 5 (#324-#328) ---")
    for x in scored[323:328]:
        m = x["metrics"]
        print(
            f"#{x['difficulty_rank']:03d} [{x['level_label']}] score={x['difficulty_score']:4.1f} "
            f"(words={m['word_count']:2d}, syl={m['avg_syllables']:.2f}, tsl={m['tsl_count']}, vmean={m['vocab_mean']:4.1f}) "
            f"{x['id']}: {x['en']}"
        )

    print("\n--- HARDEST 8 ---")
    for x in scored[-8:]:
        m = x["metrics"]
        print(
            f"#{x['difficulty_rank']:03d} [{x['level_label']}] score={x['difficulty_score']:4.1f} "
            f"(words={m['word_count']:2d}, syl={m['avg_syllables']:.2f}, tsl={m['tsl_count']}, vmean={m['vocab_mean']:4.1f}) "
            f"{x['id']}: {x['en']}"
        )


if __name__ == "__main__":
    main()
