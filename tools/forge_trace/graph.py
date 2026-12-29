"""Pure graph core of the forge trace. Standard library only.

A node is one thing the Forge makes or reads: a story-bible entity, a world spec, a concept sheet,
a generated mesh, a prefab. Each node has an ``out`` hash (what it is now) and an ``in`` hash (what it
was made from: its inputs' ``out`` hashes plus its producer script). Comparing both with a saved
baseline says what changed, what is stale because something upstream changed, and what may be
affected further down once the stale things are remade. A node whose content does not change after
it is remade stops the ripple (early cutoff), because its children's ``in`` hash stays the same.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

ERROR = "ERROR"
WARN = "WARN"
INFO = "INFO"


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    node: str
    message: str

    def __str__(self) -> str:
        return f"{self.level} {self.code} {self.node}: {self.message}"


@dataclass
class External:
    """A file that lives outside the repo (Terry's PC, art_intake/). Only its declared hash is known."""
    path: str
    sha256: str | None = None
    placeholder: bool = False


@dataclass
class Node:
    id: str
    kind: str
    source: str                      # which adapter made it
    paths: list[str] = field(default_factory=list)          # repo-relative files hashed for ``out``
    external: list[External] = field(default_factory=list)  # declared hashes, checked on the PC
    entity: object = None            # a JSON slice hashed for ``out`` (one world out of a catalog)
    inputs: list[str] = field(default_factory=list)
    producer: str | None = None      # repo-relative script or code file that makes this node
    note: str = ""
    out: str = ""
    inn: str = ""
    missing: list[str] = field(default_factory=list)

    def as_json(self) -> dict:
        return {
            "id": self.id, "kind": self.kind, "source": self.source, "paths": self.paths,
            "external": [e.__dict__ for e in self.external], "inputs": self.inputs,
            "producer": self.producer, "out": self.out, "in": self.inn, "missing": self.missing,
            "note": self.note,
        }


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def file_hash(root: Path, rel: str, cache: dict[str, str | None]) -> str | None:
    if rel not in cache:
        p = root / rel
        if p.is_file():
            data = p.read_bytes()
            if p.suffix.lower() in {".json", ".md", ".py", ".cs", ".asset", ".txt", ".yml", ".yaml", ".jsonl"}:
                data = data.replace(b"\r\n", b"\n")  # a Windows checkout must hash like CI
            cache[rel] = sha256_bytes(data)
        else:
            cache[rel] = None
    return cache[rel]


class Graph:
    def __init__(self, nodes: Iterable[Node]):
        self.nodes: dict[str, Node] = {}
        self.findings: list[Finding] = []
        for n in nodes:
            if n.id in self.nodes:
                self.findings.append(Finding(ERROR, "DUPLICATE_ID", n.id,
                                             f"made by {self.nodes[n.id].source} and {n.source}"))
                continue
            self.nodes[n.id] = n
        self.children: dict[str, list[str]] = {i: [] for i in self.nodes}
        for n in self.nodes.values():
            for i in n.inputs:
                if i in self.children:
                    self.children[i].append(n.id)
        for c in self.children.values():
            c.sort()

    # -- structure -----------------------------------------------------------------------------
    def order(self) -> list[str]:
        """Topological order; nodes in a cycle are reported and left out."""
        indeg = {i: 0 for i in self.nodes}
        for n in self.nodes.values():
            for i in n.inputs:
                if i in self.nodes:
                    indeg[n.id] += 1
        ready = sorted(i for i, d in indeg.items() if d == 0)
        out: list[str] = []
        while ready:
            i = ready.pop(0)
            out.append(i)
            for c in self.children[i]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    ready.append(c)
                    ready.sort()
        stuck = sorted(set(self.nodes) - set(out))
        if stuck:
            self.findings.append(Finding(ERROR, "CYCLE", ",".join(stuck[:6]), "these nodes depend on each other"))
        return out

    def validate(self) -> None:
        for n in self.nodes.values():
            for i in n.inputs:
                if i not in self.nodes:
                    self.findings.append(Finding(ERROR, "DANGLING_INPUT", n.id, f"input {i} is not a node"))

    # -- hashing -------------------------------------------------------------------------------
    def compute(self, root: Path) -> None:
        cache: dict[str, str | None] = {}
        self.validate()
        for nid in self.order():
            n = self.nodes[nid]
            parts: list[str] = []
            for rel in sorted(set(n.paths)):
                h = file_hash(root, rel, cache)
                if h is None:
                    n.missing.append(rel)
                    parts.append(f"missing:{rel}")
                else:
                    parts.append(f"{rel}:{h}")
            for e in sorted(n.external, key=lambda e: e.path):
                parts.append(f"ext:{e.path}:{e.sha256 or 'unhashed'}")
                if not e.sha256:
                    self.findings.append(Finding(WARN, "EXTERNAL_UNHASHED", n.id, f"{e.path} has no declared hash"))
                elif e.placeholder:
                    self.findings.append(Finding(WARN, "PLACEHOLDER_HASH", n.id, f"{e.path} hash is a placeholder"))
            if n.entity is not None:
                parts.append("entity:" + sha256_bytes(canonical(n.entity)))
            n.out = sha256_bytes("\n".join(parts).encode("utf-8"))
            ins: list[str] = [f"{i}:{self.nodes[i].out}" for i in sorted(set(n.inputs)) if i in self.nodes]
            if n.producer:
                ph = file_hash(root, n.producer, cache)
                if ph is None:
                    self.findings.append(Finding(WARN, "PRODUCER_MISSING", n.id, f"producer {n.producer} not found"))
                ins.append(f"producer:{n.producer}:{ph or 'missing'}")
            n.inn = sha256_bytes("\n".join(ins).encode("utf-8"))
            for rel in n.missing:
                self.findings.append(Finding(WARN, "MISSING_PATH", n.id, f"{rel} is not in this checkout"))

    # -- queries -------------------------------------------------------------------------------
    def downstream(self, nid: str) -> list[str]:
        seen: set[str] = set()
        stack = list(self.children.get(nid, []))
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            stack.extend(self.children.get(c, []))
        return sorted(seen)

    def upstream(self, nid: str) -> list[str]:
        seen: set[str] = set()
        stack = [i for i in self.nodes[nid].inputs if i in self.nodes] if nid in self.nodes else []
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            stack.extend(i for i in self.nodes[c].inputs if i in self.nodes)
        return sorted(seen)

    def baseline(self) -> dict:
        return {nid: {"out": n.out, "in": n.inn} for nid, n in sorted(self.nodes.items())}

    def status(self, base: dict) -> dict[str, list[str]]:
        """new / changed (its own content differs) / stale (made from inputs that changed since the
        baseline) / removed / ok, plus ``affected``: everything further down from a changed or stale
        node that may change once those are remade."""
        result: dict[str, list[str]] = {"new": [], "changed": [], "stale": [], "removed": [], "ok": []}
        for nid, n in sorted(self.nodes.items()):
            b = base.get(nid)
            if b is None:
                result["new"].append(nid)
            elif b.get("out") != n.out:
                result["changed"].append(nid)
            elif b.get("in") != n.inn:
                result["stale"].append(nid)
            else:
                result["ok"].append(nid)
        result["removed"] = sorted(set(base) - set(self.nodes))
        moving = set(result["changed"]) | set(result["stale"])
        affected: set[str] = set()
        for nid in moving:
            affected.update(self.downstream(nid))
        result["affected"] = sorted(affected - moving)
        return result


def load_baseline(path: Path) -> dict:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("nodes", {}) if isinstance(data, dict) else {}


def write_baseline(path: Path, graph: Graph, only: Iterable[str] | None = None) -> int:
    """Write (or merge, with ``only``) the accepted hashes. Deterministic: sorted, no timestamps."""
    current = load_baseline(path)
    fresh = graph.baseline()
    if only:
        for nid in only:
            if nid in fresh:
                current[nid] = fresh[nid]
        merged = current
    else:
        merged = fresh
    doc = {"schema": "ziptide.forge_trace_baseline/1",
           "about": "Accepted hashes for tools/forge_trace_gate.py status. Written by 'accept'; do not edit by hand.",
           "nodes": dict(sorted(merged.items()))}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    return len(merged)
