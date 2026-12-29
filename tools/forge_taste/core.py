"""Pure core of the taste ledger. Standard library only.

A record is one call Terry made about the game's look, feel, sound, story or scope: he kept
something, rejected it, picked one option over others, overrode an agent's output, or stated a
standing preference. The ledger never invents taste: every record names where the call is written
down, and says whether Terry's own words are quoted, he supplied or chose the thing, or an agent
only reported it (``basis``). Lookups weight records by that basis.

See docs/production/game_forge/taste/TASTE_LEDGER.md.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Iterable

SCHEMA = "ziptide.taste/1"
ERROR = "ERROR"
WARN = "WARN"

KINDS = ("keep", "reject", "pick", "override", "preference")
BASES = ("terry_words", "terry_supplied", "terry_reported", "agent_record")
# How much a record counts in a lookup. Terry's own quoted words count most; a call an agent
# wrote down without his words counts least. Never zero: it is still a lead.
BASIS_WEIGHT = {"terry_words": 1.0, "terry_supplied": 0.8, "terry_reported": 0.7, "agent_record": 0.4}
SOURCE_KINDS = ("chat", "doc", "pr", "headset", "commit")
DOMAINS = (
    "concept_art", "model_3d", "creature", "animation", "weapon", "vehicle", "level", "lighting",
    "vfx", "audio", "music", "story", "dialogue", "ui", "feel", "comfort", "performance", "scope",
)
ID_RE = re.compile(r"^taste-\d{8}-\d{3}$")
SUBJECT_RE = re.compile(r"^[A-Za-z0-9_.:/\-]+$")
LINK_RE = re.compile(r"https?://", re.I)
TOKEN_RE = re.compile(r"[a-z0-9]+")
STOP = frozenset(
    "a an and are as at be but by for from has have in is it its of on or that the this to was "
    "with not no too very so".split()
)


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.level} {self.code} {self.where}: {self.message}"


@dataclass
class Record:
    raw: dict
    line: int

    @property
    def id(self) -> str:
        return str(self.raw.get("id", ""))

    @property
    def basis(self) -> str:
        return str(self.raw.get("basis", ""))

    @property
    def domain(self) -> str:
        return str(self.raw.get("domain", ""))

    @property
    def subjects(self) -> list[str]:
        return [str(s) for s in self.raw.get("subjects") or []]

    @property
    def tags(self) -> list[str]:
        return [str(t) for t in self.raw.get("tags") or []]

    def text(self) -> str:
        parts = [self.raw.get("summary") or "", self.raw.get("words") or "", " ".join(self.tags),
                 " ".join(self.subjects), self.domain]
        for o in self.raw.get("options") or []:
            if isinstance(o, dict):
                parts.append(str(o.get("label", "")))
        return " ".join(parts)


def load(path: Path) -> tuple[list[Record], list[Finding]]:
    """Read a JSONL ledger. Blank lines and lines starting with // are skipped."""
    records: list[Record] = []
    findings: list[Finding] = []
    if not path.is_file():
        return records, findings
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("//"):
            continue
        try:
            obj = json.loads(s)
        except json.JSONDecodeError as exc:
            findings.append(Finding(ERROR, "BAD_JSON", f"line {n}", str(exc)))
            continue
        if not isinstance(obj, dict):
            findings.append(Finding(ERROR, "BAD_JSON", f"line {n}", "a record must be a JSON object"))
            continue
        records.append(Record(obj, n))
    return records, findings


def _date(value: object) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def validate(records: list[Record], today: date | None = None) -> list[Finding]:
    """Every rule a record must meet. Errors fail the gate; warnings are printed."""
    today = today or date.today()
    out: list[Finding] = []
    seen: dict[str, int] = {}
    for r in records:
        w = f"line {r.line} ({r.id or 'no id'})"
        d = r.raw
        if d.get("schema") != SCHEMA:
            out.append(Finding(ERROR, "SCHEMA", w, f"schema must be {SCHEMA}"))
        if not ID_RE.match(r.id):
            out.append(Finding(ERROR, "ID", w, "id must look like taste-YYYYMMDD-NNN"))
        elif r.id in seen:
            out.append(Finding(ERROR, "DUPLICATE_ID", w, f"also on line {seen[r.id]}"))
        else:
            seen[r.id] = r.line
        decided = _date(d.get("decidedOn"))
        if decided is None:
            out.append(Finding(ERROR, "DATE", w, "decidedOn must be YYYY-MM-DD"))
        elif decided > today:
            out.append(Finding(ERROR, "DATE", w, "decidedOn is in the future"))
        elif ID_RE.match(r.id) and r.id[6:14] != decided.strftime("%Y%m%d"):
            out.append(Finding(WARN, "ID_DATE", w, "id date differs from decidedOn"))
        if d.get("decidedBy") != "terry":
            out.append(Finding(ERROR, "DECIDER", w, "decidedBy must be terry: the ledger holds only his calls"))
        if d.get("kind") not in KINDS:
            out.append(Finding(ERROR, "KIND", w, f"kind must be one of {', '.join(KINDS)}"))
        if r.basis not in BASES:
            out.append(Finding(ERROR, "BASIS", w, f"basis must be one of {', '.join(BASES)}"))
        if r.domain not in DOMAINS:
            out.append(Finding(ERROR, "DOMAIN", w, f"domain must be one of {', '.join(DOMAINS)}"))
        summary = d.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            out.append(Finding(ERROR, "SUMMARY", w, "summary is required (one line, what was decided)"))
        words = d.get("words")
        if r.basis == "terry_words":
            if not isinstance(words, str) or not words.strip():
                out.append(Finding(ERROR, "WORDS", w, "basis terry_words needs Terry's words, quoted exactly"))
        elif words not in (None, ""):
            out.append(Finding(ERROR, "WORDS", w, "words may only hold Terry's exact quote (basis terry_words)"))
        for key in ("summary", "words"):
            if isinstance(d.get(key), str) and LINK_RE.search(d[key]):
                out.append(Finding(ERROR, "LINK", w, f"{key} must not contain a web link"))
        src = d.get("source")
        if not isinstance(src, dict) or src.get("kind") not in SOURCE_KINDS or not str(src.get("ref", "")).strip():
            out.append(Finding(ERROR, "SOURCE", w, f"source needs kind ({', '.join(SOURCE_KINDS)}) and ref"))
        elif r.basis == "terry_words" and src.get("kind") not in ("chat", "headset"):
            out.append(Finding(WARN, "SOURCE", w, "quoted words usually come from a chat message or a headset note"))
        subjects = d.get("subjects")
        if not isinstance(subjects, list) or not subjects:
            out.append(Finding(ERROR, "SUBJECTS", w, "subjects needs at least one traceability id"))
        else:
            for s in subjects:
                if not isinstance(s, str) or not SUBJECT_RE.match(s):
                    out.append(Finding(ERROR, "SUBJECTS", w, f"bad subject id {s!r}"))
        out.extend(_validate_options(d, w))
        for t in d.get("tags") or []:
            if not isinstance(t, str) or not t.strip():
                out.append(Finding(ERROR, "TAGS", w, "tags must be non-empty strings"))
    ids = set(seen)
    superseded_by: dict[str, str] = {}
    for r in records:
        sup = r.raw.get("supersedes")
        if sup in (None, ""):
            continue
        w = f"line {r.line} ({r.id})"
        if sup not in ids:
            out.append(Finding(ERROR, "SUPERSEDES", w, f"supersedes unknown record {sup}"))
        elif sup == r.id:
            out.append(Finding(ERROR, "SUPERSEDES", w, "a record cannot supersede itself"))
        elif sup in superseded_by:
            out.append(Finding(WARN, "SUPERSEDES", w, f"{sup} is already superseded by {superseded_by[sup]}"))
        else:
            superseded_by[sup] = r.id
    return out


def _validate_options(d: dict, w: str) -> list[Finding]:
    out: list[Finding] = []
    kind = d.get("kind")
    options = d.get("options") or []
    chosen = d.get("chosen") or []
    rejected = d.get("rejected") or []
    if not isinstance(options, list) or not isinstance(chosen, list) or not isinstance(rejected, list):
        return [Finding(ERROR, "OPTIONS", w, "options, chosen and rejected must be lists")]
    option_ids: list[str] = []
    for o in options:
        if not isinstance(o, dict) or not str(o.get("id", "")).strip() or not str(o.get("label", "")).strip():
            out.append(Finding(ERROR, "OPTIONS", w, "each option needs id and label"))
            continue
        option_ids.append(str(o["id"]))
    if len(option_ids) != len(set(option_ids)):
        out.append(Finding(ERROR, "OPTIONS", w, "option ids repeat"))
    known = set(option_ids)
    for name, ids in (("chosen", chosen), ("rejected", rejected)):
        for i in ids:
            if known and i not in known:
                out.append(Finding(ERROR, "OPTIONS", w, f"{name} id {i!r} is not an option"))
    if set(chosen) & set(rejected):
        out.append(Finding(ERROR, "OPTIONS", w, "an option is both chosen and rejected"))
    if kind == "pick":
        if len(option_ids) < 2:
            out.append(Finding(ERROR, "OPTIONS", w, "a pick needs at least two options"))
        if not chosen:
            out.append(Finding(ERROR, "OPTIONS", w, "a pick needs chosen"))
    return out


def active(records: Iterable[Record]) -> list[Record]:
    """Records not superseded by a later one."""
    recs = list(records)
    gone = {str(r.raw.get("supersedes")) for r in recs if r.raw.get("supersedes")}
    return [r for r in recs if r.id not in gone]


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP and len(t) > 1]


@dataclass
class Hit:
    record: Record
    score: float
    why: list[str] = field(default_factory=list)


def similar(records: Iterable[Record], text: str = "", domain: str | None = None,
            subjects: Iterable[str] = (), k: int = 8) -> list[Hit]:
    """BM25 over each record's text, plus boosts for the same domain and shared subjects,
    times the basis weight. Superseded records are left out. Deterministic: ties break by id."""
    recs = active(records)
    if not recs:
        return []
    docs = [tokens(r.text()) for r in recs]
    n = len(docs)
    avg = sum(len(d) for d in docs) / n or 1.0
    df: Counter[str] = Counter()
    for d in docs:
        df.update(set(d))
    q = tokens(text)
    want_subjects = {s.lower() for s in subjects}
    hits: list[Hit] = []
    k1, b = 1.2, 0.75
    for r, d in zip(recs, docs):
        tf = Counter(d)
        score = 0.0
        why: list[str] = []
        for t in set(q):
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            score += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avg))
            why.append(t)
        shared = want_subjects & {s.lower() for s in r.subjects}
        prefix = {s.split(":")[0] for s in want_subjects} & {s.lower().split(":")[0] for s in r.subjects}
        if shared:
            score += 3.0 * len(shared)
            why.append("subject:" + ",".join(sorted(shared)))
        elif prefix and want_subjects:
            score += 0.5
        if domain and r.domain == domain:
            score += 1.5
            why.append("domain")
        if score <= 0:
            continue
        hits.append(Hit(r, round(score * BASIS_WEIGHT.get(r.basis, 0.4), 4), why))
    hits.sort(key=lambda h: (-h.score, h.record.id))
    return hits[:k]


def elo(records: Iterable[Record], domain: str | None = None, k_factor: float = 24.0) -> list[tuple[str, float, int]]:
    """Elo over option ids from pick records: every chosen option beats every unchosen option of
    the same decision, in date order. Only meaningful where decisions share option ids (palettes,
    named variants). Returns (option id, rating, decisions seen), best first."""
    rating: dict[str, float] = defaultdict(lambda: 1500.0)
    seen: Counter[str] = Counter()
    picks = [r for r in active(records) if r.raw.get("kind") == "pick" and (domain is None or r.domain == domain)]
    picks.sort(key=lambda r: (str(r.raw.get("decidedOn")), r.id))
    for r in picks:
        ids = [str(o["id"]) for o in r.raw.get("options") or [] if isinstance(o, dict) and "id" in o]
        chosen = [str(c) for c in r.raw.get("chosen") or []]
        losers = [str(x) for x in (r.raw.get("rejected") or [])] or [i for i in ids if i not in chosen]
        for i in ids:
            seen[i] += 1
        for win in chosen:
            for lose in losers:
                ea = 1 / (1 + 10 ** ((rating[lose] - rating[win]) / 400))
                rating[win] += k_factor * (1 - ea)
                rating[lose] -= k_factor * (1 - ea)
    out = [(i, round(rating[i], 1), seen[i]) for i in seen]
    out.sort(key=lambda t: (-t[1], t[0]))
    return out


def stats(records: Iterable[Record]) -> dict:
    recs = active(records)
    return {
        "active": len(recs),
        "byDomain": dict(sorted(Counter(r.domain for r in recs).items())),
        "byKind": dict(sorted(Counter(str(r.raw.get("kind")) for r in recs).items())),
        "byBasis": dict(sorted(Counter(r.basis for r in recs).items())),
        "withTerryWords": sum(1 for r in recs if r.basis == "terry_words"),
    }


def next_id(records: Iterable[Record], on: date) -> str:
    stem = f"taste-{on.strftime('%Y%m%d')}-"
    used = [int(r.id[-3:]) for r in records if r.id.startswith(stem) and r.id[-3:].isdigit()]
    return f"{stem}{(max(used) + 1 if used else 1):03d}"


def hit_json(h: Hit) -> dict:
    d = h.record.raw
    return {
        "id": h.record.id, "score": h.score, "matched": h.why, "decidedOn": d.get("decidedOn"),
        "kind": d.get("kind"), "domain": d.get("domain"), "basis": d.get("basis"),
        "summary": d.get("summary"), "words": d.get("words"), "subjects": d.get("subjects"),
        "source": d.get("source"),
    }
