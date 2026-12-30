"""Markdown renderers for factory reports. Plain tables; every page says what kind of evidence it is."""

from __future__ import annotations


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def batch_md(res) -> str:
    s = res["summary"]
    rows = [(c, s["rawFindingsByCode"].get(c, 0), s["worldsWithCode"][c]["raw"], s["finalFindingsByCode"].get(c, 0),
             s["worldsWithCode"][c]["final"]) for c in sorted(s["worldsWithCode"])]
    rep = s["repetition"]
    lines = [
        f"# World factory batch: {s['worlds']} synthetic worlds (master seed {s['masterSeed']}, identity allocator {'on' if s['identityAllocator'] else 'off'})",
        "",
        "**Evidence kind: DEMONSTRATED** (this prototype, run in a cloud container). Synthetic test worlds, not canon. "
        "Timings are CPython on a server, not a Quest.",
        "",
        f"- Worlds failing before repair: **{s['worldsFailingRaw']}**; after repair: **{s['worldsFailingFinal']}**",
        f"- Repairs applied: {s['repairsTotal']}",
        f"- Deterministic regeneration (same spec and seed gives a byte-identical world): {s['deterministicRegeneration']}/{s['worlds']}",
        f"- Save round trip (save, regenerate, load, compare): {s['saveRoundTrip']}/{s['worlds']}",
        f"- Worlds whose return visit shows a visible change: {s['worldsWithVisibleReturnChange']}/{s['worlds']}",
        f"- Median generate+validate+repair: {s['timingMs']['medianGenerateValidateRepair']} ms; median 430 simulated days: {s['timingMs']['medianSimulate430Days']} ms",
        f"- Simulation work: median {s['simOps']['medianOpsPerDay']} rule evaluations per simulated day (max {s['simOps']['maxOpsPerDay']}); "
        f"a 400-day absence costs a median {s['simOps']['medianOpsLongAbsence400Days']} evaluations",
        "",
        "## Findings by code",
        "",
        _table(["code", "raw findings", "worlds (raw)", "after repair", "worlds (after)"], rows),
        "",
        "## Repetition across the catalogue",
        "",
        f"- Pairs at or above similarity {rep['threshold']}: **{rep['pairsAtOrAboveThreshold']}**",
        f"- Pairs at or above 0.5 / 0.6 / 0.7: {rep['pairsAtOrAbove']['0.5']} / {rep['pairsAtOrAbove']['0.6']} / {rep['pairsAtOrAbove']['0.7']} (of {s['worlds'] * (s['worlds'] - 1) // 2} pairs)",
        f"- Mean nearest-neighbour similarity: {rep['meanNearestSimilarity']} (max {rep['maxNearestSimilarity']})",
        f"- Distinct full identities (landmark, sky, palette, sound, verb): {rep['distinctFullIdentities']}/{s['worlds']}",
        f"- Most reused landmarks: {', '.join(f'{k} x{v}' for k, v in rep['landmarkReuseTop'])}",
        f"- Distinct job structures: {rep['jobStructureDistinct']}; most common structure share: {rep['jobStructureMostCommonShare']}",
        "",
        "## Medians per world",
        "",
        _table(["entity", "median"], sorted(s["entityMedians"].items())),
        "",
    ]
    return "\n".join(lines)


def named_md(recs) -> str:
    lines = ["# Named worlds: W001 and W002 references, HX01-HX03 hypotheticals", "",
             "**Evidence kind: DEMONSTRATED.** W001 and W002 are read-only references to canon: imported or anchored "
             "entities are never moved, and every generated layer is marked PROPOSAL. HX01-HX03 are HYPOTHETICAL, not canon.", ""]
    for r in recs:
        lines.append(f"## {r['worldId']} ({r['canonStatus']}, {r['archetype']})")
        lines.append("")
        lines.append(f"- Before repair: {r['raw']['verdict']} {r['raw']['byCode']}")
        lines.append(f"- After repair: {r['final']['verdict']} {r['final']['byCode']} ({r['repairs']} repairs)")
        lines.append(f"- Identity: {r['identity']}")
        lines.append(f"- Counts: {r['counts']}")
        anc = [f for f in r.get("allFinalFindings", []) if f.get("anchored") and f["severity"] != "info"]
        if anc:
            lines.append(f"- Report-only findings on canon geometry ({len(anc)}), for a person to check in the editor:")
            for f in anc:
                lines.append(f"  - `{f['code']}` {' / '.join(f['subjects'])} {f['measured']}")
        if r["sim"]["immediateVisibleChanges"]:
            lines.append(f"- What restoring changes at once: {r['sim']['immediateVisibleChanges']}")
        if r["sim"]["returnVisitDiff"]:
            lines.append(f"- What a return visit 400 days later shows: {r['sim']['returnVisitDiff']}")
        lines.append("")
    return "\n".join(lines)


def scan_md(out) -> str:
    lines = ["# Read-only spatial scan of docs/worldspecs", "",
             "**Evidence kind: DEMONSTRATED on canon data, at layout level.** The scan models each connection the way "
             "CityBuilder.BuildConnection builds it (one straight slab, anchor to anchor, `width` wide), hero buildings "
             "as their footprint, landmarks as `width` x `width` boxes. It cannot see doors, interiors, slab height against "
             "a tall landmark's base, or anything a patcher adds later, so every row is a candidate for an editor look, "
             "not a confirmed defect. Nothing was changed.", ""]
    for o in out:
        lines.append(f"## {o['worldspec']}")
        lines.append("")
        rows = [(f["code"], f["severity"], " / ".join(f["subjects"]), f["measured"]) for f in o["findings"]]
        lines.append(_table(["code", "severity", "subjects", "measured"], rows) if rows else "No findings.")
        lines.append("")
    return "\n".join(lines)
