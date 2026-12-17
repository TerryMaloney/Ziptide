# ZIPTIDE PROJECT ART PLAN — INDEX

This directory is the art/audio/presentation plan of record. Read the active sprint first, then the relevant plan here.

## Current execution order

1. `../SPRINT_ART.md` — Picasso’s live Forge/Art board and file ownership.
2. `FORGE_III_PLAN.md` — current Cohesion Leap implementation; finish its open envelopes and device evidence first.
3. `CREATURE_QUALITY_V2_LIFE_LEAP.md` — creature-specific life/presentation follow-on.
4. `FORGE_IV_CINEMATIC_PRESENCE.md` — Terry-approved canonical next-generation program for cinematic realism, depth, awe and soundtrack.
5. `CINEMATIC_PRESENCE_CONSTITUTION.md` — CP-0 decision contract; **complete** and binding before FORGE IV implementation.
5b. `FORGE_V_AND_BEYOND.md` — the horizon program (Forge V Living Stage · VI World Compiler · VII Director's Chair); planning only, hard-gated behind recovery exit → Forge III close → FORGE IV two-world proof.
6. `../GPT_ADDITIONS/2026-07-11_GPT56_CINEMATIC_PRESENCE/CINEMATIC_PRESENCE_HANDOFF.md` — Did/Next/Heads-up/Commits and the preserved Picasso queue.

### Live concept-generation packs (prompts out, keepers in)

- `CONCEPT_ART_PROMPT_PLAYBOOK.md` — **the prompt engine.** Anatomy (§2), canonical structured
  template (§3), world visual constants (§4), archetypes (§5). Every pack below uses it.
- `PROMPT_TEST_09_THE_CATCH_SPACE_INFRASTRUCTURE.md` — **awaiting keepers.** Six prompts for the
  space leg: catch ring, cargo pod, ring-tender drone, orbital debris kit, Overrun hauler, and THE
  THROW. Design authority is `../design/THE_CATCH.md` — read it before generating, because these six
  are one machine and the prompts only work if the generator knows what the machine does.

### Hero asset verification

- `HERO_EVIDENCE_SYSTEM.md` — versioned hero-asset manifests, source fingerprints and the evidence
  checker (`tools/hero_evidence_gate.py`). A hero asset is accepted only when every stage, through
  Terry's headset verdict, has current proof. SpikeStalker is the worked negative example.
  `hero_evidence_gate.py local` checks one asset on the PC that holds its files, without uploading them.
- `HERO_SEMANTIC_ROLES.md` — body-plan profiles (biped, quadruped, multi-legged, flying, aquatic,
  mechanical, companion), marker and action roles, reviewer-approved aliases, and the separate
  engineering/visual verdicts.
- `HERO_ACCEPTANCE_TEMPLATES.md` — ready-to-fill acceptance templates for ships, vehicles, weapons,
  suits, machinery, creatures, companions and levels.
- `BLENDER_EXPORT_REPORT.md` — the Blender script that reimports an exported FBX/GLB, measures it
  (meshes, materials, skeleton, sockets, clips, root motion, frame-by-frame clipping) and writes the
  report the checker reads; anything it cannot measure is listed as incomplete.
- `LEVEL_QUALITY_CHECKLIST.md` — reusable level checklist: onboarding, navigation, interaction
  recovery, encounter variety, material production, crafting, optional branches, campaign
  continuity, replayability, accessibility and performance.
- `FORGE_V2_EVIDENCE_CONTRACT.md` — how GPT's Game Forge V2 route reports become level evidence:
  the report format, the category map, and the eight reusable areas in `forge_level_evidence.json`.

## Canonical program sequence

### Forge I — generation

Prompt/recipe → generated game-ready mesh.

### Forge II — quality

Textures, normal/MSA/emissive, baking, creatures, buildings, flora, budgets and the photo-iteration loop.

### Forge III — cohesion

Light script, grade, practical lighting, water, grounding, VFX vocabulary, reactive world, signage, macro variation and art-conformance ratchet.

### Creature Quality V2 — life

Species passports, motion intent, contact, secondary motion, tells/voice, habitat affordances and imported-hero escape hatch.

### Forge IV — cinematic presence

Perceptual fidelity packages, lived-in material intelligence, Prospect-depth atmosphere, Awe Nodes, cinematic light/surface response, runtime fidelity allocation, Audio Forge, diegetic interfaces, W002 technical proof and W001 emotional proof.

### Forge V–VII — the horizon program (planned direction only)

Companion program: **`DAMAGE_RESPONSE_AND_RUIN.md`** — the response matrix (destructible/damageable/movable/recoverable per weapon verb and world gravity); art half expands FORGE IV CP-6, physics half is cross-lane, memory half is Forge V.

`FORGE_V_AND_BEYOND.md` is the horizon index (gate ladder, debt intake, standing rejections). Each generation now has its fleshed-out plan of record: **`FORGE_V_LIVING_STAGE.md`** (world states, staging grammar + freedom contract, RILL presence, ambient society, weather/tide acts, return & memory) · **`FORGE_VI_WORLD_COMPILER.md`** (world recipes, kit completion, deterministic compile pass + hash law, identity guarantee + hero-element law, backend/streaming on-ramps, review farm) · **`FORGE_VII_DIRECTORS_CHAIR.md`** (command seam + author-power law, clamped live tuning, verdict chamber, photo mode/capture, cosmetic forge). All planning only — the §1 gate ladder in the horizon index governs when anything starts.

## Important status

- FORGE IV is **planned**, not a blanket authorization to edit runtime/art systems.
- CP-0 constitution is complete.
- CP-1 review artifacts is the first implementation envelope only after FORGE III and the required device pass.
- Existing Forge class budgets, light/VFX/water rails and the 72 Hz Quest floor remain binding.
- The old narrow “FORGE IV Diegetic UI Art” candidate is retained inside the canonical program as CP-9.

## Working laws

- One envelope at a time.
- CI green before stacking work.
- Photo/contact-sheet verdict before visual completion.
- Headset verdict before promotion to blocker.
- No scene/prefab YAML edits.
- No cross-lane ownership without a named claim.
- Never raise budgets merely to make an asset easier to build.
