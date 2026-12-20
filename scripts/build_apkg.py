"""Build Anki .apkg deck package (with bundled MP3 audio + grammar breakdowns) and audio-enabled TSV."""

from __future__ import annotations

import html
import json
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Set

import genanki

from build_anki import (
    CHAPTER_LABELS,
    OUTPUT_DIR,
    clean_tsv,
    format_grammar_html,
    format_target_html,
    load_grammar_map,
)
from generate_audio import MEDIA_DIR, VOICE_MANIFEST, audio_filename
from lexicon import Lexicon
from score_difficulty import compute_all_scored
from validator import validate_record

# Deterministic IDs for the difficulty-sorted + grammar-annotated deck & model
MODEL_ID = 1948273630
LEVEL_DECK_BASE_ID = 2048274200
PARENT_DECK_NAME = "NGSL+TSL 4059"

CARD_CSS = """
.card {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Hiragino Sans", "Yu Gothic UI", Roboto, sans-serif;
  font-size: 18px;
  line-height: 1.6;
  color: #202124;
  background-color: #ffffff;
  text-align: left;
  max-width: 720px;
  margin: 0 auto;
  padding: 20px 18px;
}
.nightMode .card, .night_mode .card {
  color: #e8eaed;
  background-color: #1f1f1f;
}
.meta-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
  margin-bottom: 14px;
  font-size: 0.78em;
  color: #5f6368;
}
.nightMode .meta-bar, .night_mode .meta-bar {
  color: #9aa0a6;
}
.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  background: #f1f3f4;
  color: #3c4043;
  font-weight: 600;
}
.nightMode .badge, .night_mode .badge {
  background: #303134;
  color: #bdc1c6;
}
.lv-1 { background: #e6f4ea; color: #137333; }
.lv-2 { background: #e8f0fe; color: #1967d2; }
.lv-3 { background: #fef7e0; color: #b06000; }
.lv-4 { background: #fce8e6; color: #c5221f; }
.lv-5 { background: #f3e8fd; color: #7627bb; }
.nightMode .lv-1, .night_mode .lv-1 { background: #1e3a29; color: #81c995; }
.nightMode .lv-2, .night_mode .lv-2 { background: #1e3a5f; color: #8ab4f8; }
.nightMode .lv-3, .night_mode .lv-3 { background: #4a3800; color: #fdd663; }
.nightMode .lv-4, .night_mode .lv-4 { background: #4c1d1b; color: #f28b82; }
.nightMode .lv-5, .night_mode .lv-5 { background: #3b1f54; color: #c58af9; }
.sentence-en {
  font-size: 1.25em;
  line-height: 1.55;
  font-weight: 500;
  margin-bottom: 14px;
}
.audio-row {
  margin-top: 6px;
  margin-bottom: 4px;
}
hr#answer {
  border: none;
  border-top: 1px solid #dadce0;
  margin: 18px 0;
}
.nightMode hr#answer, .night_mode hr#answer {
  border-top-color: #3c4043;
}
.sentence-ja {
  font-size: 1.08em;
  line-height: 1.7;
  margin-bottom: 16px;
}
.section-label {
  font-size: 0.78em;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #5f6368;
  margin-bottom: 6px;
}
.nightMode .section-label, .night_mode .section-label {
  color: #9aa0a6;
}
.targets-box {
  line-height: 1.9;
  margin-bottom: 18px;
}
.chip {
  display: inline-block;
  padding: 2px 8px;
  margin: 2px 4px 2px 0;
  border-radius: 6px;
  background: #f1f3f4;
  color: #3c4043;
  font-size: 0.86em;
}
.chip-tsl {
  background: #e8f0fe;
  color: #174ea6;
  font-weight: 600;
}
.nightMode .chip, .night_mode .chip {
  background: #303134;
  color: #e8eaed;
}
.nightMode .chip-tsl, .night_mode .chip-tsl {
  background: #1e3a5f;
  color: #8ab4f8;
}
.grammar-section {
  margin-top: 4px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #f8f9fa;
  border: 1px solid #e0e3e7;
}
.nightMode .grammar-section, .night_mode .grammar-section {
  background: #28292c;
  border-color: #3c4043;
}
.grammar-structure {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.84em;
  line-height: 1.55;
  padding: 8px 10px;
  border-radius: 6px;
  background: #ffffff;
  border: 1px solid #e8eaed;
  color: #202124;
  margin-bottom: 10px;
  word-break: break-word;
}
.nightMode .grammar-structure, .night_mode .grammar-structure {
  background: #1f1f1f;
  border-color: #3c4043;
  color: #e8eaed;
}
.grammar-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.grammar-item {
  margin: 7px 0;
  font-size: 0.86em;
  line-height: 1.6;
}
.grammar-item:last-child {
  margin-bottom: 0;
}
.grammar-tag {
  display: inline-block;
  padding: 1px 7px;
  margin-right: 6px;
  border-radius: 4px;
  background: #fef7e0;
  color: #8d4e00;
  font-weight: 700;
  font-size: 0.9em;
  vertical-align: baseline;
}
.nightMode .grammar-tag, .night_mode .grammar-tag {
  background: #4a3800;
  color: #fdd663;
}
.g-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.92em;
  padding: 1px 4px;
  border-radius: 3px;
  background: #eceff1;
  color: #202124;
}
.nightMode .g-code, .night_mode .g-code {
  background: #3c4043;
  color: #e8eaed;
}
"""

FRONT_TEMPLATE = """
<div class="meta-bar">
  <span class="badge">#{{Rank}} / {{Total}}</span>
  <span class="badge lv-{{LevelNum}}">{{LevelLabel}} · {{DifficultyScore}}</span>
  <span>{{Chapter}}</span>
  <span>·</span>
  <span>{{Style}}</span>
  <span>·</span>
  <span>{{Voice}}</span>
</div>
<div class="sentence-en">{{English}}</div>
<div class="audio-row">{{Audio}}</div>
"""

# Grammar & Structure appears cleanly BELOW Target Vocabulary
BACK_TEMPLATE = """
{{FrontSide}}
<hr id="answer">
<div class="sentence-ja">{{Japanese}}</div>
<div class="section-label">Target Vocabulary ({{ID}})</div>
<div class="targets-box">{{TargetsHTML}}</div>
{{#GrammarHTML}}
<div class="grammar-section">
  <div class="section-label">Grammar &amp; Structure（構文・文法ポイント）</div>
  {{GrammarHTML}}
</div>
{{/GrammarHTML}}
"""


def format_targets_chips(targets: List[str], vocab: Dict[str, dict]) -> str:
    chips = []
    for t in targets:
        info = vocab.get(t)
        if not info:
            continue
        disp = html.escape(info["display"])
        if info["source"] == "TSL":
            chips.append(f'<span class="chip chip-tsl">{disp} <small>[TSL]</small></span>')
        else:
            chips.append(f'<span class="chip">{disp}</span>')
    return "".join(chips)


class StableGuidNote(genanki.Note):
    def __init__(self, card_id: str, **kwargs):
        self._card_id = card_id
        super().__init__(**kwargs)

    @property
    def guid(self):
        return genanki.guid_for("ngsl_tsl_4059_v4_polished", self._card_id)


def patch_apkg_due_order(apkg_path: Path) -> None:
    """Set cards.due = Rank (1..652) inside collection.anki2 so Anki strictly serves cards easiest-first."""
    tmp_zip = apkg_path.with_suffix(".tmp.apkg")
    with zipfile.ZipFile(apkg_path, "r") as zin:
        db_bytes = zin.read("collection.anki2")
        with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as tf:
            tf.write(db_bytes)
            db_path = Path(tf.name)
        try:
            conn = sqlite3.connect(str(db_path))
            cur = conn.cursor()
            rows = cur.execute(
                "SELECT c.id, n.flds FROM cards c JOIN notes n ON c.nid = n.id"
            ).fetchall()
            for cid, flds in rows:
                rank_num = int(flds.split("\x1f")[0])
                cur.execute("UPDATE cards SET due = ? WHERE id = ?", (rank_num, cid))
            conn.commit()
            conn.close()
            patched_db = db_path.read_bytes()
        finally:
            db_path.unlink(missing_ok=True)

        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "collection.anki2":
                    zout.writestr(item, patched_db)
                else:
                    zout.writestr(item, zin.read(item.filename))

    tmp_zip.replace(apkg_path)


def main() -> int:
    lex = Lexicon()
    grammar_map = load_grammar_map()
    scored_records = compute_all_scored()
    if not scored_records:
        print("No scored records found.")
        return 1

    voice_manifest: Dict[str, dict] = {}
    if VOICE_MANIFEST.exists():
        voice_manifest = json.loads(VOICE_MANIFEST.read_text(encoding="utf-8"))

    missing_audio: List[str] = []
    missing_grammar: List[str] = []
    validated_rows: List[dict] = []

    for rec in scored_records:
        rid = rec["id"]
        errs, warns, cov = validate_record(lex, rec)
        if errs:
            print(f"[ERROR] {rid}: {errs}")
            return 1

        fname = audio_filename(rec["difficulty_rank"])
        mp3_path = MEDIA_DIR / fname
        if not mp3_path.exists() or mp3_path.stat().st_size < 1000:
            missing_audio.append(rid)

        gnote = grammar_map.get(rid)
        if not gnote:
            missing_grammar.append(rid)

        seen_t: Set[str] = set()
        targets: List[str] = []
        for t in rec.get("targets", []):
            tl = t.strip().lower()
            if tl in lex.vocab and tl not in seen_t:
                seen_t.add(tl)
                targets.append(tl)

        validated_rows.append(
            {
                "rank": rec["difficulty_rank"],
                "level_num": rec["level_num"],
                "level_label": rec["level_label"],
                "score": rec["difficulty_score"],
                "id": rid,
                "chapter": rec["chapter"],
                "style": rec.get("style", "general"),
                "en": rec["en"].strip(),
                "ja": rec["ja"].strip(),
                "targets": targets,
                "grammar": gnote,
                "audio_file": fname,
                "audio_path": mp3_path,
                "voice_label": voice_manifest.get(rid, {}).get("voice_label", "Neural English"),
            }
        )

    if missing_audio:
        print(f"ERROR: Missing {len(missing_audio)} MP3 files (e.g. {missing_audio[:10]}).")
        return 1
    if missing_grammar:
        print(f"ERROR: Missing {len(missing_grammar)} grammar notes (e.g. {missing_grammar[:10]}).")
        return 1

    model = genanki.Model(
        MODEL_ID,
        "NGSL+TSL Sentence (Audio + Difficulty + Grammar)",
        fields=[
            {"name": "Rank"},
            {"name": "Total"},
            {"name": "LevelNum"},
            {"name": "LevelLabel"},
            {"name": "DifficultyScore"},
            {"name": "ID"},
            {"name": "English"},
            {"name": "Audio"},
            {"name": "Japanese"},
            {"name": "TargetsHTML"},
            {"name": "GrammarHTML"},
            {"name": "Chapter"},
            {"name": "Style"},
            {"name": "Voice"},
        ],
        templates=[
            {
                "name": "English Listening & Reading -> Japanese + Grammar",
                "qfmt": FRONT_TEMPLATE,
                "afmt": BACK_TEMPLATE,
            }
        ],
        css=CARD_CSS,
    )

    total_n = len(validated_rows)
    decks_by_level: Dict[int, genanki.Deck] = {}
    for lv in range(1, 6):
        lv_rows = [r for r in validated_rows if r["level_num"] == lv]
        if not lv_rows:
            continue
        first_r, last_r = lv_rows[0]["rank"], lv_rows[-1]["rank"]
        lv_label = lv_rows[0]["level_label"]
        deck_name = f"{PARENT_DECK_NAME}::{lv_label} ({first_r:03d}-{last_r:03d})"
        decks_by_level[lv] = genanki.Deck(LEVEL_DECK_BASE_ID + lv, deck_name)

    media_files: List[str] = []
    for row in validated_rows:
        ch_slug = row["chapter"]
        ch_label = CHAPTER_LABELS.get(ch_slug, ch_slug)
        sources = {lex.vocab[t]["source"] for t in row["targets"] if t in lex.vocab}
        tags = [
            "ngsl_tsl",
            f"level::Lv{row['level_num']}",
            f"chapter::{ch_slug}",
            f"style::{row['style']}",
        ]
        for s in sorted(sources):
            tags.append(f"list::{s}")

        note = StableGuidNote(
            card_id=row["id"],
            model=model,
            fields=[
                f"{row['rank']:03d}",
                str(total_n),
                str(row["level_num"]),
                html.escape(row["level_label"]),
                f"{row['score']:.1f}",
                html.escape(row["id"]),
                html.escape(row["en"]),
                f"[sound:{row['audio_file']}]",
                html.escape(row["ja"]),
                format_targets_chips(row["targets"], lex.vocab),
                format_grammar_html(row["grammar"], inline_style=False),
                html.escape(ch_label),
                html.escape(row["style"]),
                html.escape(row["voice_label"]),
            ],
            tags=tags,
        )
        decks_by_level[row["level_num"]].add_note(note)
        media_files.append(str(row["audio_path"]))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    apkg_path = OUTPUT_DIR / "ngsl_tsl_4059_with_audio.apkg"
    package = genanki.Package([decks_by_level[lv] for lv in sorted(decks_by_level)])
    package.media_files = media_files
    package.write_to_file(str(apkg_path))
    patch_apkg_due_order(apkg_path)

    # Also regenerate audio-referenced 3-col Basic TSV with Grammar below Target Vocabulary
    basic_audio_tsv = OUTPUT_DIR / "anki_basic_3col_audio.tsv"
    with basic_audio_tsv.open("w", encoding="utf-8", newline="\n") as f:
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
                f'<div style="margin-top:8px;">[sound:{row["audio_file"]}]</div>'
            )
            back = (
                f'<div style="font-size:1.05em;line-height:1.6;margin-bottom:10px;">{ja_html}</div>'
                f'<hr style="border:none;border-top:1px solid #dadce0;margin:8px 0;">'
                f'<div style="font-size:0.85em;color:#5f6368;margin-bottom:4px;">'
                f'<b>#{row["rank"]:03d} ({html.escape(row["id"])})</b> · {html.escape(row["level_label"])} · Score {row["score"]:.1f} · <i>{html.escape(row["style"])}</i> · {html.escape(row["voice_label"])}</div>'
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

    size_mb = apkg_path.stat().st_size / (1024 * 1024)
    print(f"Built Anki package : {apkg_path} ({size_mb:.2f} MB, {len(validated_rows)} notes, {len(media_files)} MP3s)")
    print(f"Built Audio TSV    : {basic_audio_tsv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
