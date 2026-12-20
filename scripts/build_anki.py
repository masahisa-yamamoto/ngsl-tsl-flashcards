"""Build Anki TSV (Basic 3-col & Structured) and generic UTF-8 CSV sorted easiest-first, with grammar notes."""

from __future__ import annotations

import csv
import html
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Set

from lexicon import Lexicon, ROOT_DIR
from score_difficulty import compute_all_scored
from validator import validate_record

OUTPUT_DIR = ROOT_DIR / "output"
GRAMMAR_DIR = ROOT_DIR / "data" / "grammar_notes"

CHAPTER_LABELS = {
    "01_workplace_and_ambition": "Ch.01 職場・キャリア・交渉",
    "02_money_markets_and_deals": "Ch.02 お金・商談・買い物",
    "03_travel_transit_and_escapes": "Ch.03 旅・交通・ハプニング",
    "04_food_home_and_daily_life": "Ch.04 食卓・暮らし・日常",
    "05_relationships_and_emotions": "Ch.05 人間関係・感情",
    "06_city_society_and_law": "Ch.06 都市・社会・法律",
    "07_tech_media_and_communication": "Ch.07 IT・メディア・連絡",
    "08_health_body_and_habits": "Ch.08 健康・身体・習慣",
    "09_nature_weather_and_places": "Ch.09 自然・天気・風景",
    "10_learning_arts_and_ideas": "Ch.10 学び・芸術・発想",
    "11_conflict_risk_and_turning_points": "Ch.11 危機・決断・転機",
    "12_reflection_wit_and_human_nature": "Ch.12 人生訓・皮肉・人間観察",
    "99_final_polish": "Ch.13 総仕上げ・補完",
}

BACKTICK_RE = re.compile(r"`([^`]+)`")


def clean_tsv(text: str) -> str:
    return text.replace("\t", " ").replace("\r", "").replace("\n", "<br>")


def load_grammar_map() -> Dict[str, dict]:
    """Load all grammar notes keyed by card ID."""
    gmap: Dict[str, dict] = {}
    if not GRAMMAR_DIR.exists():
        return gmap
    for p in sorted(GRAMMAR_DIR.glob("*.jsonl")):
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                gmap[rec["id"]] = rec
    return gmap


def _render_inline_code(text: str, inline_style: bool = False) -> str:
    escaped = html.escape(text)
    if inline_style:
        repl = (
            r'<code style="font-family:Consolas,monospace;font-size:0.92em;'
            r'padding:1px 4px;border-radius:3px;background:#f1f3f4;color:#202124;">\1</code>'
        )
    else:
        repl = r'<code class="g-code">\1</code>'
    return BACKTICK_RE.sub(repl, escaped)


def format_grammar_html(note: dict | None, inline_style: bool = False) -> str:
    """Render grammar skeleton and bullet points as clean HTML."""
    if not note:
        return ""
    structure_html = html.escape(note["structure"])
    items = []
    for pt in note["points"]:
        lbl = html.escape(pt["label"])
        det = _render_inline_code(pt["detail"], inline_style=inline_style)
        if inline_style:
            items.append(
                f'<li style="margin:4px 0;line-height:1.55;">'
                f'<span style="display:inline-block;padding:1px 6px;margin-right:6px;'
                f'border-radius:4px;background:#fef7e0;color:#8d4e00;font-weight:600;font-size:0.85em;">{lbl}</span>'
                f'{det}</li>'
            )
        else:
            items.append(
                f'<li class="grammar-item">'
                f'<span class="grammar-tag">{lbl}</span>'
                f'<span class="grammar-detail">{det}</span>'
                f'</li>'
            )

    if inline_style:
        return (
            f'<div style="margin-top:12px;padding:10px 12px;border-radius:8px;'
            f'background:#f8f9fa;border:1px solid #e0e0e0;font-size:0.88em;text-align:left;">'
            f'<div style="font-weight:700;color:#5f6368;font-size:0.85em;margin-bottom:6px;">構文・文法ポイント</div>'
            f'<div style="font-family:Consolas,monospace;font-size:0.9em;line-height:1.5;'
            f'padding:6px 8px;border-radius:6px;background:#ffffff;border:1px solid #eceff1;margin-bottom:8px;">'
            f'{structure_html}</div>'
            f'<ul style="margin:0;padding-left:18px;">{"".join(items)}</ul>'
            f'</div>'
        )

    return (
        f'<div class="grammar-structure">{structure_html}</div>'
        f'<ul class="grammar-list">{"".join(items)}</ul>'
    )


def format_grammar_plain(note: dict | None) -> str:
    if not note:
        return ""
    pts = " / ".join(f"【{p['label']}】{p['detail'].replace('`', '')}" for p in note["points"])
    return pts


def format_target_html(targets: List[str], vocab: Dict[str, dict]) -> str:
    chips = []
    for t in targets:
        info = vocab.get(t)
        if not info:
            continue
        disp = html.escape(info["display"])
        src = info["source"]
        if src == "TSL":
            chips.append(
                f'<span style="display:inline-block;padding:1px 6px;margin:2px;'
                f'border-radius:4px;background:#e8f0fe;color:#174ea6;font-size:0.85em;">'
                f'{disp} <small>[TSL]</small></span>'
            )
        else:
            chips.append(
                f'<span style="display:inline-block;padding:1px 6px;margin:2px;'
                f'border-radius:4px;background:#f1f3f4;color:#3c4043;font-size:0.85em;">'
                f'{disp}</span>'
            )
    return "".join(chips)


def format_target_plain(targets: List[str], vocab: Dict[str, dict]) -> str:
    items = []
    for t in targets:
        info = vocab.get(t)
        if not info:
            continue
        items.append(f"{info['display']} [{info['source']}]")
    return ", ".join(items)


def main() -> int:
    lex = Lexicon()
    grammar_map = load_grammar_map()
    scored_records = compute_all_scored()
    if not scored_records:
        print("No scored records found.")
        return 1

    all_covered: Set[str] = set()
    word_to_cards: Dict[str, List[str]] = {k: [] for k in lex.vocab}
    validated_rows: List[dict] = []

    total_errors = 0
    missing_grammar = 0
    for rec in scored_records:
        rid = rec["id"]
        errs, warns, cov = validate_record(lex, rec)
        if errs:
            total_errors += len(errs)
            print(f"[ERROR] {rid}: {errs}")
            continue
        all_covered.update(cov)
        for lemma in cov:
            if lemma in word_to_cards:
                word_to_cards[lemma].append(rid)

        seen_t: Set[str] = set()
        targets: List[str] = []
        for t in rec.get("targets", []):
            tl = t.strip().lower()
            if tl in lex.vocab and tl not in seen_t:
                seen_t.add(tl)
                targets.append(tl)

        gnote = grammar_map.get(rid)
        if not gnote:
            missing_grammar += 1

        validated_rows.append(
            {
                "rank": rec["difficulty_rank"],
                "level_num": rec["level_num"],
                "level_label": rec["level_label"],
                "score": rec["difficulty_score"],
                "metrics": rec["metrics"],
                "id": rid,
                "chapter": rec["chapter"],
                "style": rec.get("style", "general"),
                "en": rec["en"].strip(),
                "ja": rec["ja"].strip(),
                "targets": targets,
                "grammar": gnote,
            }
        )

    if total_errors > 0:
        print(f"Aborting build: {total_errors} validation errors found.")
        return 1

    missing = sorted(k for k in lex.vocab if k not in all_covered)
    print(
        f"Validated {len(validated_rows)} sentences (easiest-first). "
        f"Coverage: {len(all_covered)}/{len(lex.vocab)} (missing: {len(missing)}, missing_grammar: {missing_grammar})"
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Anki Basic 3-column TSV (Front, Back, Tags) — Target Vocabulary followed by Grammar & Structure
    basic_path = OUTPUT_DIR / "anki_basic_3col.tsv"
    with basic_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("#separator:tab\n")
        f.write("#html:true\n")
        f.write("#tags column:3\n")
        for row in validated_rows:
            en_html = html.escape(row["en"])
            ja_html = html.escape(row["ja"])
            ch_label = html.escape(CHAPTER_LABELS.get(row["chapter"], row["chapter"]))
            targets_html = format_target_html(row["targets"], lex.vocab)
            grammar_html = format_grammar_html(row["grammar"], inline_style=True)

            front = (
                f'<div style="font-size:0.8em;color:#5f6368;margin-bottom:6px;">'
                f'#{row["rank"]:03d} · {html.escape(row["level_label"])} (Score {row["score"]:.1f}) · {ch_label}</div>'
                f'<div style="font-size:1.15em;line-height:1.55;">{en_html}</div>'
            )
            back = (
                f'<div style="font-size:1.05em;line-height:1.6;margin-bottom:10px;">{ja_html}</div>'
                f'<hr style="border:none;border-top:1px solid #dadce0;margin:8px 0;">'
                f'<div style="font-size:0.85em;color:#5f6368;margin-bottom:4px;">'
                f'<b>#{row["rank"]:03d} ({html.escape(row["id"])})</b> · {html.escape(row["level_label"])} · Score {row["score"]:.1f} · <i>{html.escape(row["style"])}</i></div>'
                f'<div style="line-height:1.8;">{targets_html}</div>'
                f'{grammar_html}'
            )

            sources = {lex.vocab[t]["source"] for t in row["targets"] if t in lex.vocab}
            tags = [
                "ngsl_tsl",
                f"level::Lv{row['level_num']}",
                f"chapter::{row['chapter']}",
                f"style::{row['style']}",
            ]
            for s in sorted(sources):
                tags.append(f"list::{s}")
            f.write(f"{clean_tsv(front)}\t{clean_tsv(back)}\t{' '.join(tags)}\n")

    # 2. Anki Structured 6-column TSV (ID, English, Japanese, Targets+Grammar, Meta, Tags)
    struct_path = OUTPUT_DIR / "anki_structured_6col.tsv"
    with struct_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("#separator:tab\n")
        f.write("#html:true\n")
        f.write("#tags column:6\n")
        for row in validated_rows:
            sources = {lex.vocab[t]["source"] for t in row["targets"] if t in lex.vocab}
            tags = [
                "ngsl_tsl",
                f"level::Lv{row['level_num']}",
                f"chapter::{row['chapter']}",
                f"style::{row['style']}",
            ]
            for s in sorted(sources):
                tags.append(f"list::{s}")
            meta = (
                f"#{row['rank']:03d} | {row['level_label']} (Score {row['score']:.1f}) | "
                f"{CHAPTER_LABELS.get(row['chapter'], row['chapter'])} ({row['style']})"
            )
            targets_and_grammar = format_target_plain(row["targets"], lex.vocab)
            if row["grammar"]:
                targets_and_grammar += (
                    f"<br><br><b>骨組み:</b> {html.escape(row['grammar']['structure'])}"
                    f"<br><b>構文:</b> {html.escape(format_grammar_plain(row['grammar']))}"
                )
            f.write(
                f"{clean_tsv(row['id'])}\t"
                f"{clean_tsv(html.escape(row['en']))}\t"
                f"{clean_tsv(html.escape(row['ja']))}\t"
                f"{clean_tsv(targets_and_grammar)}\t"
                f"{clean_tsv(html.escape(meta))}\t"
                f"{' '.join(tags)}\n"
            )

    # 3. Generic UTF-8 with BOM CSV (easiest-first, with Structure & GrammarPoints columns)
    csv_path = OUTPUT_DIR / "ngsl_tsl_flashcards.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Rank",
                "Level",
                "DifficultyScore",
                "ID",
                "Chapter",
                "Style",
                "English",
                "Japanese",
                "Targets",
                "Structure",
                "GrammarPoints",
                "Tags",
            ]
        )
        for row in validated_rows:
            sources = {lex.vocab[t]["source"] for t in row["targets"] if t in lex.vocab}
            tags = [
                "ngsl_tsl",
                f"level::Lv{row['level_num']}",
                f"chapter::{row['chapter']}",
                f"style::{row['style']}",
            ]
            for s in sorted(sources):
                tags.append(f"list::{s}")
            writer.writerow(
                [
                    row["rank"],
                    row["level_label"],
                    f"{row['score']:.1f}",
                    row["id"],
                    row["chapter"],
                    row["style"],
                    row["en"],
                    row["ja"],
                    format_target_plain(row["targets"], lex.vocab),
                    row["grammar"]["structure"] if row["grammar"] else "",
                    format_grammar_plain(row["grammar"]),
                    " ".join(tags),
                ]
            )

    # 4. Coverage & Difficulty Summary JSON
    level_summary = {}
    for lv in range(1, 6):
        subset = [r for r in validated_rows if r["level_num"] == lv]
        if subset:
            level_summary[subset[0]["level_label"]] = {
                "count": len(subset),
                "rank_range": f"#{subset[0]['rank']:03d}-#{subset[-1]['rank']:03d}",
                "score_min": subset[0]["score"],
                "score_max": subset[-1]["score"],
            }

    report_path = OUTPUT_DIR / "coverage_report.json"
    report = {
        "total_sentences": len(validated_rows),
        "total_vocab": len(lex.vocab),
        "covered_vocab": len(all_covered),
        "coverage_percent": round(len(all_covered) / len(lex.vocab) * 100, 4),
        "missing_vocab": missing,
        "grammar_notes_count": sum(1 for r in validated_rows if r["grammar"]),
        "difficulty_levels": level_summary,
        "word_index": word_to_cards,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Generated outputs:")
    for p in (basic_path, struct_path, csv_path, report_path):
        print(" -", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
