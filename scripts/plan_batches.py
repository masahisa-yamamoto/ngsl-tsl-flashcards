"""Partition all 4,059 NGSL + TSL lemmas into 12 balanced, scene-friendly chapters."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List

from lexicon import Lexicon, ROOT_DIR

GROUPS_DIR = ROOT_DIR / "data" / "word_groups"

# 12 thematic chapters, each with a distinct flavor palette and voice mix
CHAPTERS = [
    ("01_workplace_and_ambition", "職場のリアル・キャリア・交渉・会議の駆け引き"),
    ("02_money_markets_and_deals", "お金・商談・契約・買い物・失敗した投資や掘り出し物"),
    ("03_travel_transit_and_escapes", "旅・空港・ホテル・交通トラブル・出張先のハプニング"),
    ("04_food_home_and_daily_life", "食卓・カフェ・暮らし・近所づきあい・ちょっとした日常劇"),
    ("05_relationships_and_emotions", "人間関係・恋愛・友情・家族・本音とすれ違い"),
    ("06_city_society_and_law", "都市生活・ニュース・法律・ルール・社会の皮肉"),
    ("07_tech_media_and_communication", "IT・情報・メディア・SNS的やりとり・連絡の行き違い"),
    ("08_health_body_and_habits", "健康・運動・医療・ストレス・生活習慣の気づき"),
    ("09_nature_weather_and_places", "自然・天気・季節・風景・旅先や屋外での出来事"),
    ("10_learning_arts_and_ideas", "学び・芸術・読書・創作・知的好奇心とユーモア"),
    ("11_conflict_risk_and_turning_points", "危機・決断・ミステリー・逆転劇・人生の転機"),
    ("12_reflection_wit_and_human_nature", "人生訓・皮肉・観察眼・会話の妙・余韻の残る一言"),
]

# Light keyword hints to cluster obviously related words into matching chapters,
# while remaining words are distributed evenly across all 12 chapters (preserving NGSL/TSL balance).
CHAPTER_HINTS: Dict[int, List[str]] = {
    0: ["office", "boss", "manage", "employ", "hire", "fire", "staff", "career", "promot", "resign", "intern", "supervis", "colleague", "salary", "wage", "resume", "résumé", "interview", "department", "executive", "director", "chief", "memo", "agenda", "meeting", "deadline", "workload", "clerk", "secretary", "retire", "shift", "overtime", "mentor", "ceo", "payroll", "recruit", "applicant", "applicant", "labor", "work", "job", "task", "project", "firm", "corp", "company", "boardroom", "committee", "delegat"],
    1: ["money", "bank", "cash", "pay", "price", "cost", "tax", "loan", "debt", "credit", "budget", "profit", "loss", "stock", "market", "invest", "fund", "bill", "invoice", "receipt", "refund", "discount", "sale", "sell", "buy", "purchas", "retail", "wholesale", "vendor", "client", "customer", "trade", "export", "import", "currency", "wealth", "econom", "financ", "account", "audit", "fee", "charge", "deposit", "mortgage", "insur", "bargain", "auction", "cheap", "expensive", "afford", "bonus", "dividend", "revenue", "margin", "quote", "bid", "tender", "coupon", "voucher", "checkout", "wallet", "coin", "dollar", "cent", "worth", "value", "asset", "capital", "merchant", "shop", "store", "mall"],
    2: ["travel", "trip", "tour", "flight", "fly", "airport", "plane", "airline", "pilot", "cabin", "boarding", "luggage", "baggage", "suitcase", "passport", "visa", "customs", "hotel", "motel", "inn", "resort", "lounge", "lobby", "reserv", "book", "cancel", "delay", "depart", "arriv", "terminal", "gate", "train", "rail", "subway", "bus", "taxi", "cab", "ferry", "ship", "cruise", "harbor", "port", "station", "ticket", "fare", "itinerar", "destinat", "vacation", "holiday", "tourist", "souvenir", "map", "route", "highway", "freeway", "traffic", "commut", "driver", "vehicle", "car", "truck", "van", "bike", "bicycle", "parking", "garage", "fuel", "gas", "engine", "tire", "wheel", "seatbelt", "aisle"],
    3: ["food", "eat", "meal", "cook", "chef", "kitchen", "dish", "plate", "bowl", "cup", "glass", "fork", "spoon", "knife", "pan", "pot", "oven", "stove", "fridge", "freezer", "café", "coffee", "tea", "wine", "beer", "juice", "milk", "bread", "butter", "cheese", "egg", "meat", "beef", "pork", "chicken", "fish", "soup", "salad", "sauce", "spice", "salt", "sugar", "sweet", "sour", "bitter", "fruit", "apple", "orange", "cake", "pie", "ice cream", "entrée", "menu", "waiter", "restaurant", "dinner", "lunch", "breakfast", "snack", "bake", "roast", "fry", "boil", "taste", "flavor", "delicious", "hungry", "thirsty", "home", "house", "room", "bed", "chair", "table", "desk", "sofa", "couch", "lamp", "window", "door", "wall", "floor", "ceiling", "roof", "yard", "garden", "laundry", "clean", "wash", "soap", "towel", "mirror", "closet", "shelf", "furniture", "rent", "tenant", "landlord", "apartment", "neighbor", "chore", "broom", "carpet", "curtain", "pillow", "blanket", "cloth", "shirt", "coat", "dress", "suit", "shoe", "boot", "hat", "pocket", "button", "zipper", "fabric", "cotton", "wool", "silk", "leather", "fashion", "wear"],
    4: ["love", "hate", "like", "friend", "family", "parent", "mother", "father", "mom", "dad", "son", "daughter", "brother", "sister", "husband", "wife", "marry", "wedding", "divorce", "couple", "partner", "date", "kiss", "hug", "smile", "laugh", "cry", "tear", "angry", "mad", "sad", "happy", "glad", "joy", "fear", "afraid", "scare", "worry", "anxious", "nervous", "shy", "proud", "shame", "guilt", "jealous", "envy", "trust", "betray", "forgive", "apolog", "sorry", "thank", "grateful", "kind", "gentle", "rude", "polite", "honest", "loyal", "lonely", "miss", "care", "comfort", "sympath", "empath", "mood", "feel", "emotion", "heart", "soul", "romance", "affection", "charm", "greet", "welcome", "guest", "host", "party", "celebrat", "gift", "present", "favor", "promise", "secret", "gossip", "rumor", "quarrel", "argue", "reconcil", "baby", "child", "kid", "teen", "youth", "adult", "elder", "uncle", "aunt", "cousin", "grand"],
    5: ["law", "legal", "court", "judge", "jury", "lawyer", "attorney", "crime", "criminal", "police", "officer", "arrest", "prison", "jail", "trial", "verdict", "guilty", "innocent", "witness", "evidence", "sue", "lawsuit", "contract", "clause", "by-law", "regulat", "rule", "policy", "govern", "state", "nation", "country", "city", "town", "village", "mayor", "council", "senate", "congress", "parliament", "president", "minister", "vote", "elect", "campaign", "party", "democra", "citizen", "public", "civic", "communit", "societ", "social", "welfare", "charity", "protest", "strike", "union", "right", "freedom", "liberty", "justice", "equal", "fair", "corrupt", "bribe", "scandal", "ban", "permit", "license", "fine", "penalty", "custom", "tradition", "border", "immigra", "refugee", "census", "urban", "rural", "district", "county", "province", "federal", "municipal", "official", "bureau", "agency", "authority", "taxpayer", "reform"],
    6: ["tech", "comput", "soft", "hard", "code", "program", "app", "web", "site", "net", "online", "digital", "data", "file", "folder", "server", "cloud", "screen", "monitor", "keyboard", "mouse", "click", "link", "email", "e-book", "mail", "fax", "phone", "call", "text", "message", "chat", "post", "blog", "video", "audio", "radio", "tv", "television", "broadcast", "channel", "press", "news", "journal", "article", "headline", "editor", "publish", "print", "magazine", "paper", "report", "media", "ad", "advertis", "brand", "sponsor", "publicity", "pr", "network", "signal", "wire", "cable", "battery", "device", "gadget", "machine", "robot", "automat", "sensor", "chip", "laser", "satellite", "download", "upload", "login", "password", "hack", "virus", "backup", "database", "system", "update", "upgrade", "install", "bug", "error", "printer", "scanner", "copy", "photocopy", "microphone", "speaker", "camera", "photo", "lens", "film", "record", "stream", "subscribe", "newsletter", "notify", "alert", "reply", "forward", "inbox", "attach", "document", "draft", "script", "format"],
    7: ["health", "medic", "doctor", "nurse", "patient", "hospital", "clinic", "pharmacy", "drug", "pill", "tablet", "dose", "vaccin", "cure", "heal", "treat", "therapy", "surgery", "operat", "diagnos", "symptom", "disease", "ill", "sick", "flu", "fever", "cough", "ache", "pain", "hurt", "injur", "wound", "bleed", "blood", "bone", "muscle", "skin", "brain", "nerve", "lung", "stomach", "liver", "throat", "eye", "ear", "nose", "mouth", "tooth", "lip", "neck", "shoulder", "arm", "hand", "finger", "chest", "back", "leg", "knee", "foot", "toe", "hair", "face", "body", "weight", "diet", "calorie", "vitamin", "protein", "fat", "slim", "fit", "gym", "exercis", "workout", "run", "jog", "swim", "stretch", "sport", "game", "team", "coach", "player", "score", "win", "lose", "match", "race", "medal", "trophy", "sleep", "nap", "dream", "wake", "tired", "fatigue", "exhaust", "rest", "relax", "stress", "breath", "inhale", "sweat", "pulse", "checkup", "dental", "allergy", "hygiene", "mental", "habit", "smoke", "alcohol", "sober", "recover", "rehab"],
    8: ["nature", "earth", "world", "planet", "sky", "sun", "moon", "star", "cloud", "rain", "snow", "wind", "storm", "thunder", "lightning", "fog", "mist", "frost", "ice", "heat", "cold", "warm", "cool", "weather", "climate", "season", "spring", "summer", "autumn", "fall", "winter", "tree", "forest", "wood", "jungle", "bush", "grass", "leaf", "branch", "root", "seed", "flower", "rose", "plant", "crop", "farm", "harvest", "soil", "mud", "sand", "dust", "rock", "stone", "mountain", "hill", "valley", "cliff", "cave", "island", "coast", "beach", "shore", "ocean", "sea", "wave", "tide", "river", "stream", "lake", "pond", "waterfall", "desert", "plain", "field", "meadow", "park", "animal", "pet", "dog", "cat", "bird", "wing", "feather", "fish", "whale", "shark", "bear", "wolf", "lion", "tiger", "horse", "cow", "pig", "sheep", "deer", "fox", "rabbit", "mouse", "snake", "frog", "insect", "bee", "ant", "bug", "spider", "fly", "wildlife", "species", "eco", "environ", "pollut", "recycl", "waste", "trash", "garbage", "energy", "solar", "oil", "coal", "gas", "mineral", "metal", "iron", "steel", "gold", "silver", "copper", "plastic", "wood", "glass", "fire", "flame", "smoke", "ash", "flood", "drought", "earthquake", "volcano", "landscape", "scenery", "horizon", "north", "south", "east", "west"],
    9: ["school", "college", "universit", "campus", "class", "course", "lesson", "lecture", "seminar", "workshop", "study", "learn", "teach", "tutor", "professor", "teacher", "student", "pupil", "graduat", "degree", "diploma", "exam", "test", "quiz", "grade", "score", "homework", "essay", "thesis", "paper", "research", "lab", "science", "scientist", "experiment", "theor", "formula", "math", "number", "graph", "chart", "statist", "histor", "geograph", "biolog", "chemi", "physic", "psycholog", "philosoph", "literat", "book", "novel", "story", "tale", "poem", "poetry", "author", "writer", "library", "museum", "gallery", "art", "artist", "paint", "draw", "sketch", "sculpt", "design", "style", "color", "shade", "music", "song", "melody", "rhythm", "band", "concert", "orchestra", "piano", "guitar", "drum", "violin", "sing", "voice", "choir", "dance", "theater", "stage", "actor", "actress", "drama", "comedy", "tragedy", "movie", "cinema", "scene", "plot", "character", "critic", "review", "award", "prize", "talent", "genius", "skill", "craft", "hobby", "puzzle", "chess", "magic", "language", "word", "grammar", "accent", "translat", "speech", "debate", "lecture", "knowledge", "wisdom", "idea", "concept", "imagine", "creativ", "invent", "discover", "curious", "inspire", "masterpiece", "exhibit", "curat"],
    10: ["war", "battle", "fight", "army", "soldier", "troop", "weapon", "gun", "bomb", "missile", "shield", "sword", "enemy", "ally", "attack", "defend", "invad", "capture", "escape", "flee", "rescue", "save", "survive", "danger", "risk", "threat", "hazard", "crisis", "emergenc", "disaster", "traged", "accident", "crash", "wreck", "collid", "explod", "burst", "collapse", "sink", "drown", "burn", "alarm", "siren", "panic", "chaos", "terror", "horror", "shock", "mystery", "clue", "suspect", "detective", "investigat", "spy", "secret", "trap", "trick", "fraud", "scam", "theft", "thief", "steal", "rob", "murder", "kill", "dead", "death", "die", "grave", "funeral", "ghost", "shadow", "dark", "nightmare", "conflict", "struggle", "resist", "rebel", "riot", "violenc", "force", "power", "victory", "defeat", "surrender", "truce", "peace", "brave", "courage", "hero", "coward", "bold", "dare", "gamble", "bet", "luck", "fate", "destiny", "chance", "turn", "twist", "breakthrough", "triumph", "obstacle", "barrier", "challenge", "overcome", "endure", "persist", "resolve"],
    11: [],  # Catch-all + reflection/abstract/verbs/adjectives balanced evenly
}


def assign_chapter(lemma: str) -> int | None:
    """Return a preferred chapter index based on light lexical hints, or None."""
    for ch_idx, prefixes in CHAPTER_HINTS.items():
        for p in prefixes:
            if lemma == p or (len(p) >= 4 and lemma.startswith(p)):
                return ch_idx
    return None


def main() -> None:
    lex = Lexicon()
    GROUPS_DIR.mkdir(parents=True, exist_ok=True)

    # Identify ultra-high-frequency glue words (NGSL top 140) that naturally appear everywhere.
    # We still include them in the master count (and distribute them as light reminders or catch-up),
    # so every single one of the 4,059 words is explicitly assigned to a chapter!
    all_lemmas = sorted(
        lex.vocab.keys(),
        key=lambda k: (0 if lex.vocab[k]["source"] == "TSL" else 1, lex.vocab[k]["rank"]),
    )

    buckets: List[List[str]] = [[] for _ in range(len(CHAPTERS))]
    unassigned: List[str] = []

    target_cap = (len(all_lemmas) // len(CHAPTERS)) + 15  # ~353 max per bucket

    for lemma in all_lemmas:
        # Leave ultra-common NGSL glue words (rank <= 120) out of hint clustering so they spread evenly
        if lex.vocab[lemma]["source"] == "NGSL" and lex.vocab[lemma]["rank"] <= 120:
            unassigned.append(lemma)
            continue
        ch = assign_chapter(lemma)
        if ch is not None and len(buckets[ch]) < target_cap:
            buckets[ch].append(lemma)
        else:
            unassigned.append(lemma)

    # Distribute remaining words to the smallest buckets in deterministic round-robin by frequency
    # (mixing TSL and NGSL evenly across all 12 chapters)
    rng = random.Random(42)
    # Shuffle within slices of 48 so frequency bands stay balanced across chapters
    for start in range(0, len(unassigned), 48):
        chunk = unassigned[start : start + 48]
        rng.shuffle(chunk)
        for w in chunk:
            # Put into currently smallest bucket
            smallest_idx = min(range(len(CHAPTERS)), key=lambda i: len(buckets[i]))
            buckets[smallest_idx].append(w)

    manifest = []
    total = 0
    for idx, (slug, desc) in enumerate(CHAPTERS):
        words = sorted(
            buckets[idx],
            key=lambda k: (0 if lex.vocab[k]["source"] == "TSL" else 1, lex.vocab[k]["rank"]),
        )
        total += len(words)
        ngsl_c = sum(1 for w in words if lex.vocab[w]["source"] == "NGSL")
        tsl_c = sum(1 for w in words if lex.vocab[w]["source"] == "TSL")
        out_path = GROUPS_DIR / f"{slug}.json"
        payload = {
            "chapter_id": f"CH{idx + 1:02d}",
            "slug": slug,
            "description": desc,
            "total_words": len(words),
            "ngsl_count": ngsl_c,
            "tsl_count": tsl_c,
            "words": [
                {
                    "lemma": w,
                    "display": lex.vocab[w]["display"],
                    "source": lex.vocab[w]["source"],
                    "rank": lex.vocab[w]["rank"],
                }
                for w in words
            ],
        }
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.append(
            {
                "chapter_id": payload["chapter_id"],
                "slug": slug,
                "description": desc,
                "total": len(words),
                "ngsl": ngsl_c,
                "tsl": tsl_c,
                "file": out_path.relative_to(ROOT_DIR).as_posix(),
            }
        )
        print(f"CH{idx + 1:02d} {slug:36s} total={len(words):3d} (NGSL={ngsl_c:3d}, TSL={tsl_c:3d})")

    assert total == len(lex.vocab), f"Mismatch: {total} != {len(lex.vocab)}"
    (GROUPS_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nSuccessfully partitioned all {total} words into {len(CHAPTERS)} chapters.")


if __name__ == "__main__":
    main()
