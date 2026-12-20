"""Generate neural English MP3 audio for all NGSL+TSL flashcards with exact-text hash caching."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import edge_tts

from lexicon import ROOT_DIR
from score_difficulty import compute_all_scored

MEDIA_DIR = ROOT_DIR / "output" / "media"
CACHE_DIR = ROOT_DIR / "output" / "media_cache"
CACHE_INDEX = CACHE_DIR / "cache_index.json"
VOICE_MANIFEST = MEDIA_DIR / "voice_manifest.json"

# Natural US & UK neural voices (75% US, 25% UK)
VOICES: List[Tuple[str, str]] = [
    ("en-US-AriaNeural", "US Female (Aria)"),
    ("en-US-GuyNeural", "US Male (Guy)"),
    ("en-US-JennyNeural", "US Female (Jenny)"),
    ("en-US-AndrewNeural", "US Male (Andrew)"),
    ("en-GB-SoniaNeural", "UK Female (Sonia)"),
    ("en-US-AvaNeural", "US Female (Ava)"),
    ("en-US-ChristopherNeural", "US Male (Christopher)"),
    ("en-GB-RyanNeural", "UK Male (Ryan)"),
]


def text_hash(en: str) -> str:
    return hashlib.sha256(en.strip().encode("utf-8")).hexdigest()[:16]


def audio_filename(rank: int) -> str:
    return f"ngsl_tsl_{rank:03d}.mp3"


async def synth_to_cache(
    sem: asyncio.Semaphore,
    card_id: str,
    text: str,
    voice: str,
    cache_path: Path,
    rate: str,
    retries: int = 4,
) -> Tuple[str, bool, str]:
    if cache_path.exists() and cache_path.stat().st_size > 1000:
        return card_id, True, "cached"

    async with sem:
        last_err = ""
        for attempt in range(1, retries + 1):
            try:
                tmp_path = cache_path.with_suffix(".tmp.mp3")
                communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
                await communicate.save(str(tmp_path))
                if tmp_path.exists() and tmp_path.stat().st_size > 1000:
                    tmp_path.replace(cache_path)
                    return card_id, True, "generated"
                last_err = "Empty audio output"
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {exc}"
            await asyncio.sleep(1.2 * attempt)
        return card_id, False, last_err


async def run_all(limit: int = 0, concurrency: int = 8, rate: str = "+0%") -> int:
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    records = compute_all_scored()
    if limit > 0:
        records = records[:limit]

    cache_index: Dict[str, dict] = {}
    if CACHE_INDEX.exists():
        cache_index = json.loads(CACHE_INDEX.read_text(encoding="utf-8"))

    sem = asyncio.Semaphore(concurrency)
    tasks = []
    plan: List[Tuple[dict, str, str, str, Path]] = []

    for idx, rec in enumerate(records):
        card_id = rec["id"]
        en = rec["en"].strip()
        h = text_hash(en)
        cache_path = CACHE_DIR / f"{h}.mp3"
        if h in cache_index and cache_path.exists() and cache_path.stat().st_size > 1000:
            voice_id = cache_index[h]["voice"]
            voice_label = cache_index[h]["voice_label"]
        else:
            voice_id, voice_label = VOICES[idx % len(VOICES)]
            cache_index[h] = {"en": en, "voice": voice_id, "voice_label": voice_label}
        plan.append((rec, h, voice_id, voice_label, cache_path))
        tasks.append(synth_to_cache(sem, card_id, en, voice_id, cache_path, rate))

    total = len(tasks)
    done = 0
    generated = 0
    cached = 0
    failed: List[Tuple[str, str]] = []

    for coro in asyncio.as_completed(tasks):
        cid, ok, status = await coro
        done += 1
        if ok:
            if status == "generated":
                generated += 1
            else:
                cached += 1
        else:
            failed.append((cid, status))
        if done % 50 == 0 or done == total:
            print(
                f"Progress: {done}/{total} (generated={generated}, cached={cached}, failed={len(failed)})",
                flush=True,
            )

    CACHE_INDEX.write_text(json.dumps(cache_index, ensure_ascii=False, indent=2), encoding="utf-8")

    if failed:
        print(f"\nFailed ({len(failed)}):")
        for cid, err in failed[:20]:
            print(f"  - {cid}: {err}")
        return 1

    # Materialize cleanly ranked MP3s (removing any stale old MP3s first)
    for old_mp3 in MEDIA_DIR.glob("*.mp3"):
        old_mp3.unlink()

    manifest: Dict[str, dict] = {}
    for rec, h, voice_id, voice_label, cache_path in plan:
        rank = rec["difficulty_rank"]
        cid = rec["id"]
        fname = audio_filename(rank)
        shutil.copy2(cache_path, MEDIA_DIR / fname)
        manifest[cid] = {
            "rank": rank,
            "id": cid,
            "level": rec["level_label"],
            "difficulty_score": rec["difficulty_score"],
            "file": fname,
            "voice": voice_id,
            "voice_label": voice_label,
            "en": rec["en"].strip(),
        }

    VOICE_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nAll {total} ranked MP3 files ready in {MEDIA_DIR} (reused={cached}, newly_generated={generated})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate neural English MP3s with exact-text caching")
    parser.add_argument("--limit", type=int, default=0, help="Only process first N cards")
    parser.add_argument("--concurrency", type=int, default=8, help="Concurrent TTS requests")
    parser.add_argument("--rate", type=str, default="+0%", help="Speech rate (e.g., -5%, +0%, +5%)")
    args = parser.parse_args()
    return asyncio.run(run_all(limit=args.limit, concurrency=args.concurrency, rate=args.rate))


if __name__ == "__main__":
    sys.exit(main())
