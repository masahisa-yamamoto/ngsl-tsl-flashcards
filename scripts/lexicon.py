"""Lexicon loader and strict inflection matcher for NGSL 1.2 + TSL 1.2."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
NGSL_CSV = DATA_DIR / "NGSL_1.2_stats.csv"
TSL_CSV = DATA_DIR / "TSL_1.2_stats.csv"

# Multi-word or special-token entries present directly in the lists
MULTIWORD_ENTRIES = ["ice cream"]

# Standard irregular verbs: lemma -> set of inflected forms
IRREGULAR_VERBS: Dict[str, List[str]] = {
    "arise": ["arose", "arisen"],
    "awake": ["awoke", "awoken", "awaked"],
    "be": ["am", "is", "are", "was", "were", "been", "being"],
    "bear": ["bore", "borne", "born"],
    "beat": ["beat", "beaten"],
    "become": ["became", "become"],
    "begin": ["began", "begun"],
    "bend": ["bent"],
    "bet": ["bet", "betted"],
    "bid": ["bid", "bade", "bidden"],
    "bind": ["bound"],
    "bite": ["bit", "bitten"],
    "bleed": ["bled"],
    "blow": ["blew", "blown"],
    "break": ["broke", "broken"],
    "breed": ["bred"],
    "bring": ["brought"],
    "broadcast": ["broadcast", "broadcasted"],
    "build": ["built"],
    "burn": ["burnt", "burned"],
    "burst": ["burst"],
    "buy": ["bought"],
    "can": ["could"],
    "cast": ["cast"],
    "catch": ["caught"],
    "choose": ["chose", "chosen"],
    "cling": ["clung"],
    "come": ["came", "come"],
    "cost": ["cost"],
    "creep": ["crept"],
    "cut": ["cut"],
    "deal": ["dealt"],
    "dig": ["dug"],
    "dive": ["dove", "dived"],
    "do": ["does", "did", "done", "doing"],
    "draw": ["drew", "drawn"],
    "dream": ["dreamt", "dreamed"],
    "drink": ["drank", "drunk"],
    "drive": ["drove", "driven"],
    "eat": ["ate", "eaten"],
    "fall": ["fell", "fallen"],
    "feed": ["fed"],
    "feel": ["felt"],
    "fight": ["fought"],
    "find": ["found"],
    "flee": ["fled"],
    "fling": ["flung"],
    "fly": ["flew", "flown"],
    "forbid": ["forbade", "forbidden"],
    "forecast": ["forecast", "forecasted"],
    "forget": ["forgot", "forgotten"],
    "forgive": ["forgave", "forgiven"],
    "freeze": ["froze", "frozen"],
    "get": ["got", "gotten"],
    "give": ["gave", "given"],
    "go": ["goes", "went", "gone", "going"],
    "grind": ["ground"],
    "grow": ["grew", "grown"],
    "hang": ["hung", "hanged"],
    "have": ["has", "had", "having"],
    "hear": ["heard"],
    "hide": ["hid", "hidden"],
    "hit": ["hit"],
    "hold": ["held"],
    "hurt": ["hurt"],
    "keep": ["kept"],
    "kneel": ["knelt", "kneeled"],
    "knit": ["knit", "knitted"],
    "know": ["knew", "known"],
    "lay": ["laid", "laying"],
    "lead": ["led"],
    "lean": ["leant", "leaned"],
    "leap": ["leapt", "leaped"],
    "learn": ["learnt", "learned"],
    "leave": ["left"],
    "lend": ["lent"],
    "let": ["let"],
    "lie": ["lay", "lain", "lying", "lied"],
    "light": ["lit", "lighted"],
    "lose": ["lost"],
    "make": ["made"],
    "may": ["might"],
    "mean": ["meant"],
    "meet": ["met"],
    "mislead": ["misled"],
    "mistake": ["mistook", "mistaken"],
    "misunderstand": ["misunderstood"],
    "offset": ["offset"],
    "outdo": ["outdid", "outdone"],
    "outgrow": ["outgrew", "outgrown"],
    "output": ["output", "outputted"],
    "overcome": ["overcame", "overcome"],
    "overdo": ["overdid", "overdone"],
    "overhear": ["overheard"],
    "override": ["overrode", "overridden"],
    "oversee": ["oversaw", "overseen"],
    "overtake": ["overtook", "overtaken"],
    "overthrow": ["overthrew", "overthrown"],
    "pay": ["paid"],
    "prove": ["proved", "proven"],
    "put": ["put"],
    "quit": ["quit", "quitted"],
    "read": ["read"],
    "rebuild": ["rebuilt"],
    "redo": ["redid", "redone"],
    "remake": ["remade"],
    "repay": ["repaid"],
    "reset": ["reset"],
    "retell": ["retold"],
    "rethink": ["rethought"],
    "rewrite": ["rewrote", "rewritten"],
    "rid": ["rid", "ridded"],
    "ride": ["rode", "ridden"],
    "ring": ["rang", "rung"],
    "rise": ["rose", "risen"],
    "run": ["ran", "run"],
    "saw": ["sawed", "sawn"],
    "say": ["says", "said", "saying"],
    "see": ["saw", "seen", "seeing"],
    "seek": ["sought"],
    "sell": ["sold"],
    "send": ["sent"],
    "set": ["set"],
    "sew": ["sewed", "sewn"],
    "shake": ["shook", "shaken"],
    "shall": ["should"],
    "shed": ["shed"],
    "shine": ["shone", "shined"],
    "shoot": ["shot"],
    "show": ["showed", "shown"],
    "shrink": ["shrank", "shrunk", "shrunken"],
    "shut": ["shut"],
    "sing": ["sang", "sung"],
    "sink": ["sank", "sunk"],
    "sit": ["sat"],
    "sleep": ["slept"],
    "slide": ["slid"],
    "sling": ["slung"],
    "slip": ["slipped"],
    "slit": ["slit"],
    "smell": ["smelt", "smelled"],
    "sow": ["sowed", "sown"],
    "speak": ["spoke", "spoken"],
    "speed": ["sped", "speeded"],
    "spell": ["spelt", "spelled"],
    "spend": ["spent"],
    "spill": ["spilt", "spilled"],
    "spin": ["spun"],
    "spit": ["spat", "spit"],
    "split": ["split"],
    "spoil": ["spoilt", "spoiled"],
    "spread": ["spread"],
    "spring": ["sprang", "sprung"],
    "stand": ["stood"],
    "steal": ["stole", "stolen"],
    "stick": ["stuck"],
    "sting": ["stung"],
    "stink": ["stank", "stunk"],
    "stride": ["strode", "stridden"],
    "strike": ["struck", "stricken"],
    "string": ["strung"],
    "strive": ["strove", "striven"],
    "swear": ["swore", "sworn"],
    "sweep": ["swept"],
    "swell": ["swelled", "swollen"],
    "swim": ["swam", "swum"],
    "swing": ["swung"],
    "take": ["took", "taken"],
    "teach": ["taught"],
    "tear": ["tore", "torn"],
    "tell": ["told"],
    "think": ["thought"],
    "throw": ["threw", "thrown"],
    "thrust": ["thrust"],
    "tread": ["trod", "trodden"],
    "undergo": ["underwent", "undergone"],
    "understand": ["understood"],
    "undertake": ["undertook", "undertaken"],
    "undo": ["undid", "undone"],
    "unwind": ["unwound"],
    "uphold": ["upheld"],
    "upset": ["upset"],
    "wake": ["woke", "woken", "waked"],
    "wear": ["wore", "worn"],
    "weave": ["wove", "woven"],
    "wed": ["wed", "wedded"],
    "weep": ["wept"],
    "wet": ["wet", "wetted"],
    "will": ["would"],
    "win": ["won"],
    "wind": ["wound"],
    "withdraw": ["withdrew", "withdrawn"],
    "withhold": ["withheld"],
    "withstand": ["withstood"],
    "wring": ["wrung"],
    "write": ["wrote", "written"],
}

# Standard irregular plurals / grammatical variants
IRREGULAR_FORMS: Dict[str, List[str]] = {
    "a": ["an"],
    "this": ["these"],
    "that": ["those"],
    "i": ["me", "my", "mine", "myself"],
    "you": ["your", "yours", "yourself", "yourselves"],
    "he": ["him", "his", "himself"],
    "she": ["her", "hers", "herself"],
    "it": ["its", "itself"],
    "we": ["us", "our", "ours", "ourselves"],
    "they": ["them", "their", "theirs", "themselves"],
    "who": ["whom", "whose"],
    "good": ["better", "best"],
    "well": ["better", "best"],
    "bad": ["worse", "worst"],
    "badly": ["worse", "worst"],
    "far": ["farther", "farthest", "further", "furthest"],
    "little": ["less", "least"],
    "much": ["more", "most"],
    "many": ["more", "most"],
    "old": ["elder", "eldest"],
    "child": ["children"],
    "man": ["men"],
    "woman": ["women"],
    "person": ["people", "persons"],
    "foot": ["feet"],
    "tooth": ["teeth"],
    "mouse": ["mice"],
    "goose": ["geese"],
    "ox": ["oxen"],
    "die": ["dice"],
    "criterion": ["criteria"],
    "phenomenon": ["phenomena"],
    "datum": ["data"],
    "medium": ["media"],
    "crisis": ["crises"],
    "analysis": ["analyses"],
    "basis": ["bases"],
    "thesis": ["theses"],
    "hypothesis": ["hypotheses"],
    "diagnosis": ["diagnoses"],
    "axis": ["axes"],
    "appendix": ["appendices"],
    "index": ["indices"],
    "formula": ["formulae"],
    "curriculum": ["curricula"],
    "memorandum": ["memoranda"],
    "stimulus": ["stimuli"],
    "focus": ["foci"],
    "radius": ["radii"],
    "shelf": ["shelves"],
    "knife": ["knives"],
    "life": ["lives"],
    "wife": ["wives"],
    "leaf": ["leaves"],
    "loaf": ["loaves"],
    "half": ["halves"],
    "wolf": ["wolves"],
    "calf": ["calves"],
    "self": ["selves"],
    "thief": ["thieves"],
    "scarf": ["scarves"],
    "roof": ["roofs"],
    "chief": ["chiefs"],
    "belief": ["beliefs"],
    "proof": ["proofs"],
    "safe": ["safes"],
    "hero": ["heroes"],
    "potato": ["potatoes"],
    "tomato": ["tomatoes"],
    "echo": ["echoes"],
    "veto": ["vetoes"],
    "cargo": ["cargoes", "cargos"],
    "volcano": ["volcanoes", "volcanos"],
    "mosquito": ["mosquitoes", "mosquitos"],
    "quiz": ["quizzes"],
    "bus": ["buses", "busses"],
    "gas": ["gases", "gasses"],
    "résumé": ["résumés"],
    "café": ["cafés"],
    "entrée": ["entrées"],
    "e-book": ["e-books"],
    "by-law": ["by-laws"],
    "businessman": ["businessmen"],
    "businesswoman": ["businesswomen"],
    "spokesman": ["spokesmen"],
    "spokeswoman": ["spokeswomen"],
    "chairman": ["chairmen"],
    "chairwoman": ["chairwomen"],
    "fireman": ["firemen"],
    "policeman": ["policemen"],
    "salesman": ["salesmen"],
    "craftsman": ["craftsmen"],
    "gentleman": ["gentlemen"],
    "workman": ["workmen"],
    "freshman": ["freshmen"],
    "fisherman": ["fishermen"],
    "congressman": ["congressmen"],
    "superman": ["supermen"],
}

# Standard English contractions -> constituent lemmas
CONTRACTIONS: Dict[str, List[str]] = {
    "i'm": ["i", "be"],
    "you're": ["you", "be"],
    "we're": ["we", "be"],
    "they're": ["they", "be"],
    "he's": ["he", "be"],
    "she's": ["she", "be"],
    "it's": ["it", "be"],
    "that's": ["that", "be"],
    "there's": ["there", "be"],
    "here's": ["here", "be"],
    "what's": ["what", "be"],
    "who's": ["who", "be"],
    "where's": ["where", "be"],
    "when's": ["when", "be"],
    "why's": ["why", "be"],
    "how's": ["how", "be"],
    "let's": ["let", "we"],
    "don't": ["do", "not"],
    "doesn't": ["do", "not"],
    "didn't": ["do", "not"],
    "won't": ["will", "not"],
    "wouldn't": ["would", "not"],
    "can't": ["can", "not"],
    "cannot": ["can", "not"],
    "couldn't": ["could", "not"],
    "shouldn't": ["should", "not"],
    "isn't": ["be", "not"],
    "aren't": ["be", "not"],
    "wasn't": ["be", "not"],
    "weren't": ["be", "not"],
    "haven't": ["have", "not"],
    "hasn't": ["have", "not"],
    "hadn't": ["have", "not"],
    "mustn't": ["must", "not"],
    "mightn't": ["might", "not"],
    "needn't": ["need", "not"],
    "i've": ["i", "have"],
    "you've": ["you", "have"],
    "we've": ["we", "have"],
    "they've": ["they", "have"],
    "could've": ["could", "have"],
    "would've": ["would", "have"],
    "should've": ["should", "have"],
    "might've": ["might", "have"],
    "must've": ["must", "have"],
    "who've": ["who", "have"],
    "i'll": ["i", "will"],
    "you'll": ["you", "will"],
    "he'll": ["he", "will"],
    "she'll": ["she", "will"],
    "it'll": ["it", "will"],
    "we'll": ["we", "will"],
    "they'll": ["they", "will"],
    "that'll": ["that", "will"],
    "there'll": ["there", "will"],
    "who'll": ["who", "will"],
    "i'd": ["i", "would"],
    "you'd": ["you", "would"],
    "he'd": ["he", "would"],
    "she'd": ["she", "would"],
    "it'd": ["it", "would"],
    "we'd": ["we", "would"],
    "they'd": ["they", "would"],
    "that'd": ["that", "would"],
    "there'd": ["there", "would"],
    "who'd": ["who", "would"],
    "what're": ["what", "be"],
    "who're": ["who", "be"],
    "there're": ["there", "be"],
    "y'all": ["you", "all"],
}

VOWELS = set("aeiou")
DOUBLE_CONSONANTS = set("bcdfglmnprstz")

# Words that should NOT receive productive inflection rules (function words, etc.)
NO_REGULAR_INFLECTION = {
    "a", "the", "and", "of", "to", "in", "it", "you", "he", "for", "they", "not",
    "that", "we", "on", "with", "this", "i", "as", "at", "she", "but", "from", "by",
    "or", "if", "so", "no", "yes", "up", "out", "into", "onto", "upon", "about",
    "than", "then", "now", "here", "there", "where", "when", "why", "how", "what",
    "who", "which", "whose", "whom", "all", "some", "any", "each", "every", "both",
    "either", "neither", "nor", "yet", "very", "too", "also", "just", "only", "even",
    "ever", "never", "always", "often", "still", "already", "almost", "enough",
    "perhaps", "maybe", "whether", "because", "although", "though", "unless", "until",
    "while", "since", "during", "through", "between", "among", "against", "within",
    "without", "under", "over", "above", "below", "beneath", "beside", "besides",
    "behind", "beyond", "before", "after", "around", "across", "along", "toward",
    "towards", "per", "via", "etc", "o'clock", "ma'am",
}


def load_master_vocab() -> Dict[str, dict]:
    """Load NGSL + TSL vocabularies into a normalized dictionary."""
    vocab: Dict[str, dict] = {}
    with NGSL_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader)  # header
        for row in reader:
            if not row or not row[0].strip():
                continue
            orig = row[0].strip()
            lemma = orig.lower()
            vocab[lemma] = {
                "lemma": lemma,
                "display": orig if orig == "I" else lemma,
                "source": "NGSL",
                "rank": int(row[1]),
            }
    with TSL_CSV.open("r", encoding="cp1252", newline="") as f:
        reader = csv.reader(f)
        next(reader)  # header
        for row in reader:
            if not row or not row[0].strip():
                continue
            orig = row[0].strip()
            lemma = orig.lower()
            vocab[lemma] = {
                "lemma": lemma,
                "display": lemma,
                "source": "TSL",
                "rank": int(row[1]),
            }
    return vocab


def _regular_inflections(word: str) -> Tuple[Set[str], Set[str]]:
    """Generate regular inflections.

    Returns (standard_inflections, er_est_inflections) so -er/-est can be audited
    to make sure derivational agent nouns (e.g., teach -> teacher if unlisted) don't slip through.
    """
    forms: Set[str] = set()
    comp_forms: Set[str] = set()
    if word in NO_REGULAR_INFLECTION or " " in word or "'" in word or len(word) < 2:
        return forms, comp_forms

    # Plurals / 3rd-person singular (-s / -es / -ies)
    if re.search(r"(s|sh|ch|x|z)$", word):
        forms.add(word + "es")
    elif len(word) >= 2 and word.endswith("y") and word[-2] not in VOWELS:
        forms.add(word[:-1] + "ies")
    else:
        forms.add(word + "s")
    if word.endswith("o"):
        forms.add(word + "es")

    # Past / Past Participle (-ed / -d / -ied / doubled)
    if word.endswith("e"):
        forms.add(word + "d")
    elif len(word) >= 2 and word.endswith("y") and word[-2] not in VOWELS:
        forms.add(word[:-1] + "ied")
    elif word.endswith("ic"):
        forms.add(word + "ked")
    else:
        forms.add(word + "ed")
        if (
            len(word) >= 3
            and word[-1] in DOUBLE_CONSONANTS
            and word[-2] in VOWELS
            and word[-3] not in VOWELS
        ):
            forms.add(word + word[-1] + "ed")
        # British/American l-doubling for words ending in vowel + l
        if len(word) >= 3 and word.endswith("l") and word[-2] in VOWELS:
            forms.add(word + "led")

    # Present Participle (-ing)
    if word.endswith("ie"):
        forms.add(word[:-2] + "ying")
    elif word.endswith("ee") or word.endswith("ye") or word.endswith("oe"):
        forms.add(word + "ing")
    elif word.endswith("e"):
        forms.add(word[:-1] + "ing")
    elif word.endswith("ic"):
        forms.add(word + "king")
    else:
        forms.add(word + "ing")
        if (
            len(word) >= 3
            and word[-1] in DOUBLE_CONSONANTS
            and word[-2] in VOWELS
            and word[-3] not in VOWELS
        ):
            forms.add(word + word[-1] + "ing")
        if len(word) >= 3 and word.endswith("l") and word[-2] in VOWELS:
            forms.add(word + "ling")

    # Comparative / Superlative (-er / -est)
    if word.endswith("e"):
        comp_forms.add(word + "r")
        comp_forms.add(word + "st")
    elif len(word) >= 2 and word.endswith("y") and word[-2] not in VOWELS:
        comp_forms.add(word[:-1] + "ier")
        comp_forms.add(word[:-1] + "iest")
    else:
        comp_forms.add(word + "er")
        comp_forms.add(word + "est")
        if (
            len(word) >= 3
            and word[-1] in DOUBLE_CONSONANTS
            and word[-2] in VOWELS
            and word[-3] not in VOWELS
        ):
            comp_forms.add(word + word[-1] + "er")
            comp_forms.add(word + word[-1] + "est")

    return forms, comp_forms


class Lexicon:
    def __init__(self) -> None:
        self.vocab: Dict[str, dict] = load_master_vocab()
        self.surface_to_lemmas: Dict[str, Set[str]] = {}
        self.comp_only_surfaces: Dict[str, Set[str]] = {}
        self.contractions: Dict[str, List[str]] = {}
        self._build_maps()

    def _add(self, surface: str, lemma: str) -> None:
        self.surface_to_lemmas.setdefault(surface, set()).add(lemma)

    def _build_maps(self) -> None:
        # 1. Exact lemmas
        for lemma in self.vocab:
            self._add(lemma, lemma)

        # 2. Irregular verbs & forms (only when lemma exists in vocab)
        for lemma, forms in IRREGULAR_VERBS.items():
            if lemma in self.vocab:
                for f in forms:
                    self._add(f, lemma)

        for lemma, forms in IRREGULAR_FORMS.items():
            if lemma in self.vocab:
                for f in forms:
                    self._add(f, lemma)

        # 3. Regular inflections
        for lemma in self.vocab:
            std_forms, comp_forms = _regular_inflections(lemma)
            for f in std_forms:
                self._add(f, lemma)
            for f in comp_forms:
                self.comp_only_surfaces.setdefault(f, set()).add(lemma)

        # 4. Contractions (only if all constituent lemmas exist in vocab)
        for cont, parts in CONTRACTIONS.items():
            if all(p in self.vocab for p in parts):
                self.contractions[cont] = parts

    def lookup_token(self, token: str) -> Tuple[Set[str], bool]:
        """Resolve a lowercased token to candidate master lemmas.

        Returns (matched_lemmas, used_comp_fallback).
        Exact matches take priority over inflected matches when resolving,
        though all valid candidate lemmas are returned for disambiguation with target lists.
        """
        t = token.lower().replace("’", "'")

        # Contractions
        if t in self.contractions:
            return set(self.contractions[t]), False

        # Direct surface match
        if t in self.surface_to_lemmas:
            return set(self.surface_to_lemmas[t]), False

        # Possessive 's or trailing ' on plural s'
        if t.endswith("'s") and len(t) > 2:
            base = t[:-2]
            lemmas, comp = self.lookup_token(base)
            if lemmas:
                return lemmas, comp
        if t.endswith("s'") and len(t) > 2:
            base = t[:-1]
            lemmas, comp = self.lookup_token(base)
            if lemmas:
                return lemmas, comp

        # Hyphenated compound (e.g., full-time, well-known, long-term)
        if "-" in t and not t.startswith("-") and not t.endswith("-"):
            parts = t.split("-")
            all_lemmas: Set[str] = set()
            any_comp = False
            ok = True
            for p in parts:
                pl, pc = self.lookup_token(p)
                if not pl:
                    ok = False
                    break
                all_lemmas.update(pl)
                any_comp = any_comp or pc
            if ok:
                return all_lemmas, any_comp

        # Comparative / superlative fallback (-er / -est)
        if t in self.comp_only_surfaces:
            return set(self.comp_only_surfaces[t]), True

        return set(), False


TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’\-][A-Za-zÀ-ÖØ-öø-ÿ]+)*['’]?|\d+")


def tokenize(sentence: str) -> List[str]:
    """Tokenize an English sentence, normalizing curly apostrophes and detecting numbers."""
    # Replace em-dash / en-dash with spaces so words around dashes split cleanly
    cleaned = sentence.replace("—", " ").replace("–", " ").replace("’", "'")
    # Remove leading/trailing quotes around tokens
    raw_tokens = TOKEN_RE.findall(cleaned)
    tokens: List[str] = []
    for tok in raw_tokens:
        # Strip leading apostrophe if used as single quote
        tok = tok.lstrip("'")
        # Strip trailing apostrophe unless possessive plural (s')
        if tok.endswith("'") and not tok.lower().endswith("s'"):
            tok = tok.rstrip("'")
        if tok:
            tokens.append(tok)
    return tokens


if __name__ == "__main__":
    lex = Lexicon()
    print(f"Loaded {len(lex.vocab)} master lemmas.")
    samples = [
        "I'm reviewing the client's résumé at a café before three o'clock.",
        "She didn't eat ice cream, yet she felt much better.",
    ]
    for s in samples:
        toks = tokenize(s)
        print("SENT:", s)
        for tok in toks:
            lemmas, comp = lex.lookup_token(tok)
            print(f"  {tok:12s} -> {sorted(lemmas)} (comp={comp})")
