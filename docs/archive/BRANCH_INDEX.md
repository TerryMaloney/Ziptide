# Branch index (archive)

Generated 2026-12-11 by `python tools/branch_index.py --fetch` - rerun it to refresh.
**135 branches on origin. None are deleted:** old work is archived by keeping its branch.
The trunk is `main`. A branch with 0 commits "not on main" is fully contained in `main`.

## Finding something Terry mentions
If Terry refers to a feature, doc, plan or fix you cannot find on `main`, it is probably on one
of these branches. Search all of them at once (Git Bash; run `git fetch origin` first):

```bash
git log --remotes=origin --oneline -i --grep='<word>'          # commit messages
git grep -i -l '<text>' $(git for-each-ref --format='%(refname)' refs/remotes/origin) -- docs   # file contents
git log --remotes=origin --oneline -S'<code>'                    # when code appeared or vanished
git show origin/<branch>:<path>                                  # read a file without switching
```

Never check out an old branch in another agent's folder (see CLAUDE.md); read it with
`git show`, or use `git worktree add` in a folder of your own.

## Branch families

| Prefix | Branches | What it is |
|---|---:|---|
| `recovery/` | 64 | July 2026 recovery work (audits and fixes before the Unity 6 line). |
| `gpt/` | 33 | GPT / Codex sessions: features, fixes, gates and isolated build candidates. |
| `claude/` | 14 | Claude Code sessions (local and cloud). claude/quest-recovery-20260929 became main on 2026-12-11. |
| `gpt56-staging/` | 5 | GPT staging branches from July 2026 (Field Camera, F3.6 wiring, F3.7 signage). |
| `archive/` | 4 | Things preserved on purpose, e.g. archive/local-stash/* = stashes from Terry's PC. |
| `planning/` | 3 | Design and planning documents that were proposed through PRs. |
| `docs/` | 3 | Documentation-only branches (handoffs, art plan, Quest checkpoint staging). |
| `fable/` | 3 | Fable-era planning packets (post-recovery integration, slice and hero-ship packets). |
| `(other)` | 2 | Unprefixed branches, e.g. gpt-fullsend-* GPT full-send work. |
| `main` | 1 | The trunk. Headset builds come from here; work lands through PRs with CI green. |
| `wip/` | 1 | Snapshots of uncommitted local work, saved before switching branches. |
| `terry-local-wip` | 1 | The old shared build branch (retired 2026-12-11; last commit 2026-08-02). |
| `cursor/` | 1 | Cursor agent work from February 2026 (early AGENTS.md and a C# compile check). |

## All branches, newest first

| Branch | Last commit | Author | Not on main | PR | Last commit message |
|---|---|---|---:|---|---|
| `claude/archive-branch-index` | 2026-12-11 | Terry | 1 | #105 open | docs(archive): index every branch on origin; never delete, search them first |
| `archive/local-stash/20260805-unity6-pre-api-updater-b` | 2026-12-11 | Terry | 1 |  | archive: local commit 863046cc (wip: pre-API-updater snapshot on 6000.2.9f1) + stash@{1} from claude/unity6-m… |
| `archive/local-stash/20260805-unity6-pre-api-updater-a` | 2026-12-11 | Terry | 1 |  | archive: local commit 863046cc (wip: pre-API-updater snapshot on 6000.2.9f1) + stash@{0} from claude/unity6-m… |
| `claude/quest-recovery-20260929` | 2026-12-11 | Terry | merged |  | Merge main into the Unity 6 line; main becomes the trunk again |
| `main` | 2026-12-11 | Terry | merged |  | Merge main into the Unity 6 line; main becomes the trunk again |
| `wip/unity6-local-snapshot-20261211` | 2026-12-11 | Terry | 1 |  | wip: snapshot of uncommitted Unity 6 local work (2026-12-11) |
| `claude/unity6-migration` | 2026-08-05 | Terry | merged |  | fix(unity6): three real blockers between this branch and an APK |
| `terry-local-wip` | 2026-08-02 | github-actions[bot] | 2 | #75 merged, #73 merged, #3 closed | ci: record verdict for 58ab574 [skip ci] |
| `gpt/quest-sword-height-apk-ba505` | 2026-07-28 | TerryMaloney | 1 |  | ci: build sword and height fix on isolated branch |
| `archive/local-stash/20260728-terry-local-wip-pre-headset-test` | 2026-07-28 | Terry | 3 |  | On terry-local-wip: pre-headset-test-20260728_131809 |
| `gpt/m0-homehub-settings-release-20260728` | 2026-07-28 | TerryMaloney | merged | #104 merged | test: respect XRI auto-release after Settings selection |
| `gpt/m0-kiosk-subtitle-separation-20260728` | 2026-07-28 | TerryMaloney | merged | #103 merged | test: keep kiosk plaque above subtitle band |
| `gpt/recovery-jobs-dispatch-20260728` | 2026-07-28 | TerryMaloney | merged | #102 merged | ci: dispatch recovery proofs for Jobs/UI-only changes |
| `gpt/m0-kiosk-spatial-20260728` | 2026-07-28 | TerryMaloney | merged | #101 merged | test: add Unity metadata for kiosk spatial regression |
| `gpt/m0-turn-readiness-20260728` | 2026-07-28 | TerryMaloney | merged | #100 merged | test: forbid XRI turn reads before bound controls are ready |
| `gpt/m0-height-recovery-severity-20260728` | 2026-07-28 | TerryMaloney | merged | #99 merged | test: keep successful height recovery nonfatal |
| `gpt/m0-device-finish-20260728` | 2026-07-28 | TerryMaloney | merged | #98 merged | test: retire the headset-disproven Breaker Blade Euler pin |
| `gpt/m0-final-playmode-fixes-20260728` | 2026-07-27 | TerryMaloney | merged | #97 merged | Lock objective-beacon spawn exclusion in M0 regressions |
| `gpt/m0-playmode-owner-fixes-20260728` | 2026-07-27 | TerryMaloney | 4 | #96 merged | Require M0 safety bootstraps in Golden exposure profile |
| `gpt/proof-trigger-hardening-20260728` | 2026-07-27 | TerryMaloney | 2 | #95 merged, #92 closed | Dispatch recovery proof for every shared route owner |
| `gpt/m0-stale-contract-fixes-20260728` | 2026-07-27 | TerryMaloney | 3 | #94 merged | Update Breaker Blade device contract to forward pose |
| `gpt/m0-boot-spawn-exemption-20260728` | 2026-07-27 | TerryMaloney | 2 | #93 merged | Lock intentional Boot no-floor exception in M0 regressions |
| `claude/ci-mirror-m0-systemic-20260728` | 2026-07-27 | TerryMaloney | 35 |  | Zero and validate generated XR camera offset transform |
| `gpt/m0-systemic-device-fixes-20260728` | 2026-07-27 | TerryMaloney | 35 | #91 merged | Zero and validate generated XR camera offset transform |
| `gpt/first-route-feel-live-20260726` | 2026-07-27 | TerryMaloney | 9 | #90 merged | fix(first-route): refresh only active objective boards |
| `gpt/vehicle-playability-live-20260726` | 2026-07-26 | TerryMaloney | 3 | #89 merged | chore(unity): track vehicle playability test meta |
| `claude/ci-vehicle-playability-20260726` | 2026-07-26 | TerryMaloney | 19 |  | chore(unity): track vehicle playability test meta |
| `gpt/vehicle-playability-20260726` | 2026-07-26 | TerryMaloney | 19 |  | chore(unity): track vehicle playability test meta |
| `claude/ci-recovery-playability-20260726` | 2026-07-26 | TerryMaloney | 15 | #88 closed | fix(tests): point laser contract at canonical weapon owner |
| `gpt/recovery-playability-20260726` | 2026-07-26 | TerryMaloney | 15 | #87 merged | fix(tests): point laser contract at canonical weapon owner |
| `gpt/input-settle-compile-fix` | 2026-07-20 | TerryMaloney | 5 |  | build: remove one-shot diagnostic compile-fix applicator |
| `gpt/headset-round3-candidate` | 2026-07-20 | github-actions[bot] | 2 |  | ci: record isolated headset candidate for a860b94 [skip ci] |
| `gpt/input-settle-value-types` | 2026-07-20 | TerryMaloney | 27 | #86 merged | build: remove one-shot travel-aware settle applicator |
| `gpt/recovery-proof-refresh` | 2026-07-20 | TerryMaloney | 2 | #85 merged | test: add recovery proof refresh marker metadata |
| `gpt/recovery-xr-mutation-boundary` | 2026-07-20 | TerryMaloney | 1 | #84 merged | test: repair headless XR state at each input mutation boundary |
| `gpt/recovery-xr-readability` | 2026-07-20 | TerryMaloney | 4 | #83 merged | test: read locomotion actions using their declared value type |
| `gpt/recovery-xr-device-reuse` | 2026-07-20 | TerryMaloney | 2 | #82 merged | docs: complete the recovery XR ordering system change |
| `gpt/round3-input-idempotence` | 2026-07-20 | TerryMaloney | 5 |  | fix: avoid redundant canonical input asset reassignment |
| `gpt/round3-discovery-init` | 2026-07-20 | TerryMaloney | 2 | #81 merged | docs: log Unity object allocation construction miss |
| `gpt/round3-early-simulator` | 2026-07-20 | TerryMaloney | 2 | #80 merged | docs: record the complete recovery input harness diagnosis |
| `gpt/round3-input-session-latch` | 2026-07-20 | TerryMaloney | 6 | #79 merged | docs: correct the PlayMode input-settle miss diagnosis |
| `gpt/world-improvement-round3` | 2026-07-20 | TerryMaloney | 33 | #78 merged | test: enforce pipeline spine and amendment law |
| `claude/world-improvement-framework-gate` | 2026-07-20 | TerryMaloney | 73 | #77 closed | ci: trigger isolated World Improvement framework proof |
| `gpt/world-improvement-framework-round2` | 2026-07-20 | TerryMaloney | 72 | #76 merged | Merge latest Architect one-shot framework docs |
| `gpt/perceptual-gates-round2` | 2026-07-20 | TerryMaloney | 27 | #74 closed | audit: invoke PG-4 reach envelope gate |
| `claude/fullsend-round2-gate1` | 2026-07-20 | TerryMaloney | 72 | #71 closed | docs(gate): trigger full-send round 2 integration proof |
| `gpt/fullsend-round2` | 2026-07-20 | TerryMaloney | 71 | #72 merged | Vehicles: compact full-send runtime and fix safe dismount assignment |
| `gpt-fullsend-drone-presentation` | 2026-07-19 | TerryMaloney | 14 | #70 merged | Drone Excellence: add persistent threat telegraph and phase evidence |
| `gpt-fullsend-weapon-runtime` | 2026-07-19 | TerryMaloney | 9 |  | Weapon Feel Phase 1: add confirmed taser impact pulse |
| `claude/recovery-quest-toxiccity-egress-physics-fix` | 2026-07-19 | TerryMaloney | 15 | #69 merged | Recovery: prove dead Golden destination rows are filtered |
| `claude/recovery-coupler-editmode-destroy-fix` | 2026-07-19 | TerryMaloney | 3 | #68 merged | Recovery: route the corrected candidate through the exact proof ladder |
| `claude/recovery-coupler-stripcollider-fix` | 2026-07-19 | TerryMaloney | 1 | #67 merged | Recovery: correct the indicator regression to assert the player-facing interaction contract |
| `claude/recovery-quest-weapon-coupler-fix` | 2026-07-19 | TerryMaloney | 22 | #66 merged | Recovery: remove unrelated generated-directory marker |
| `recovery/quest-weapon-coupler-fix` | 2026-07-19 | TerryMaloney | 7 |  | Recovery: make coupler power stage reachable and unambiguous |
| `planning/post-headset-operator-map` | 2026-07-18 | TerryMaloney | 5 | #65 closed | docs(post-recovery): integrate music and world-assembly readiness plans |
| `planning/orbital-interiors-gravity-doors` | 2026-07-18 | TerryMaloney | 2 | #64 closed | docs(design): add horror microworld and material-audio plan |
| `planning/shooting-range-variant` | 2026-07-17 | TerryMaloney | 1 | #63 closed | docs(range): plan canonical all-weapons shooting range variant |
| `docs/tdog-weapon-system-handoff` | 2026-07-17 | TerryMaloney | merged | #62 merged | docs: map the existing weapon stack for T-Dog |
| `fable/post-recovery-master-integration` | 2026-07-17 | Claude | 1 | #61 closed | docs(post-recovery): master execution packet — reconciliation, two-outcome switch, integrated 8-PR queue |
| `fable/first-complete-slice-packet` | 2026-07-17 | Claude | 1 | #60 closed | docs(post-recovery): first complete slice packet — the 22-beat contract made executable |
| `fable/hero-ship-production-packet` | 2026-07-17 | Claude | 1 | #59 closed | docs(post-recovery): hero ship production packet — repository truth, reuse matrix, 7-PR sequence |
| `docs/final-quest-checkpoint` | 2026-07-16 | TerryMaloney | 2 |  | docs(recovery): stage Quest authorization for 19b86b6 |
| `recovery/finalize-verification-system` | 2026-07-16 | TerryMaloney | merged | #58 merged | docs(recovery): add canonical verification system guide |
| `recovery/cleanup-proof-machinery` | 2026-07-16 | TerryMaloney | 1 |  | ci(recovery): restore normal proof workflow and remove delivery helpers |
| `recovery/trigger-clean-package-proof` | 2026-07-16 | TerryMaloney | 1 | #57 merged | ci(recovery): trigger clean package proof |
| `recovery/debug-cache-contract-delivery` | 2026-07-16 | TerryMaloney | merged | #56 merged | ci(recovery): make cache contract delivery self-reporting |
| `recovery/clean-cache-contract-robust` | 2026-07-16 | TerryMaloney | merged | #55 merged | ci(recovery): rerun robust cache contract delivery |
| `recovery/clean-unity-package-import` | 2026-07-16 | TerryMaloney | merged | #54 merged | ci(recovery): apply clean Unity package cache contract |
| `recovery/unity-2022-input-xri-matrix` | 2026-07-16 | TerryMaloney | merged | #53 merged | docs(recovery): record bounded Unity 2022 XR package matrix |
| `recovery/prove-disabled-reference-fix` | 2026-07-16 | TerryMaloney | merged | #52 merged | ci(recovery): prove disabled-reference readiness fix |
| `recovery/disabled-reference-readiness` | 2026-07-16 | TerryMaloney | merged | #51 merged | ci(recovery): apply disabled-reference readiness contract |
| `recovery/prove-e1d8-source` | 2026-07-16 | TerryMaloney | merged | #50 merged | ci(recovery): keep proof descendant behavior-neutral |
| `recovery/apply-input-patch-encoded` | 2026-07-16 | TerryMaloney | merged | #49 merged | ci(recovery): run transparent input patch script |
| `recovery/apply-input-patch-narrow` | 2026-07-16 | TerryMaloney | merged | #47 merged | ci(recovery): apply narrow input ownership patch |
| `recovery/project-completion-roadmap` | 2026-07-16 | TerryMaloney | 2 | #48 merged | docs(recovery): add bounded Quest Golden checkpoint |
| `recovery/apply-input-patch-via-playmode` | 2026-07-16 | TerryMaloney | merged | #46 merged | ci(recovery): apply input patch through established PlayMode lane |
| `recovery/trigger-input-session-runner` | 2026-07-16 | TerryMaloney | merged | #45 merged | ci(recovery): retrigger input patch with safe push retry |
| `recovery/input-session-stability` | 2026-07-16 | TerryMaloney | merged | #44 merged, #43 closed | ci(recovery): preserve action state across manager activation |
| `recovery/golden-observation-bootstrap` | 2026-07-16 | TerryMaloney | merged | #42 merged | ci(recovery): retrigger proof lanes with tracked Golden observation |
| `recovery/fix-proof-lane-path-filters` | 2026-07-16 | TerryMaloney | 1 | #41 merged | ci(recovery): retrigger proof lanes for PlayerRigPersistence fix |
| `recovery/r1-10-finite-input-state-ownership` | 2026-07-16 | TerryMaloney | merged | #40 merged | test(recovery): make virtual XR action ownership finite |
| `recovery/r1-10-current-performance-route` | 2026-07-16 | TerryMaloney | merged | #37 merged | test(recovery): add current R1.10 post-sweep performance route |
| `recovery/r1-9-forge-canary-assembly-fix` | 2026-07-16 | TerryMaloney | merged | #39 merged | test(recovery): keep Forge ownership canary inside PlayMode assembly seams |
| `recovery/r1-9-forge-material-ownership` | 2026-07-16 | TerryMaloney | merged | #38 merged | fix(forge): restore scene-authored visual material ownership |
| `recovery/r1-9-current-fallback-surfaces` | 2026-07-16 | TerryMaloney | merged | #36 merged | test(recovery): restore the incoming exposure profile after R1.9 canary |
| `recovery/r1-preserve-action-state` | 2026-07-16 | TerryMaloney | merged | #35 merged | Recovery: preserve exact virtual XR action state |
| `recovery/r1-final-input-batchmode` | 2026-07-16 | TerryMaloney | merged | #34 merged | Recovery: bound batchmode render settle and prove XR reads |
| `recovery/r1-independent-evidence-audit` | 2026-07-15 | TerryMaloney | 2 |  | test(recovery): prove independent artifact audit blockers |
| `recovery/r1-performance-route` | 2026-07-15 | TerryMaloney | 6 | #33 closed | add Golden performance route test metadata |
| `recovery/r1-final-two-failures-v2` | 2026-07-15 | TerryMaloney | merged | #32 merged | fix(recovery): close XR teardown and loose ship panel failures |
| `recovery/r1-presentation-late-hierarchy` | 2026-07-15 | TerryMaloney | 2 | #31 closed | test(recovery): prove late quarters hierarchy is captured next frame |
| `recovery/r1-final-two-failures` | 2026-07-16 | github-actions[bot] | merged |  | ci(playmode): record observation for 7334779 [skip ci] |
| `recovery/r1-tmp-canvas-spatial-audit` | 2026-07-15 | TerryMaloney | 5 | #30 closed | test(recovery): include world canvas text in actual UI reports |
| `recovery/r1-presentation-guard-cache` | 2026-07-15 | TerryMaloney | merged | #29 merged | test(recovery): prove ship guard steady-state cache |
| `recovery/governance-paused-lanes` | 2026-07-15 | TerryMaloney | merged | #26 merged | test(recovery): distinguish explicit lane pauses from stale claims |
| `recovery/r1-performance-sampling` | 2026-07-15 | TerryMaloney | 4 | #27 closed | add performance sample test metadata |
| `recovery/r1-input-dispose-order` | 2026-07-15 | TerryMaloney | merged | #25 merged | test(recovery): expose controlled camera through MainCamera contract |
| `recovery/r1-fallback-surface-audit` | 2026-07-15 | TerryMaloney | 6 | #28 closed | test(recovery): attach Home Hub material audit |
| `recovery/r1-consolidate-visual-proof` | 2026-07-15 | TerryMaloney | merged |  | test(recovery): make controlled renderer proof synchronous |
| `recovery/r1-home-choice-retained-cleanup` | 2026-07-15 | TerryMaloney | merged |  | test(recovery): retain controlled batch objects under explicit caps |
| `recovery/r1-virtual-layout-render-retention` | 2026-07-15 | TerryMaloney | merged | #24 merged | test(recovery): canary-prove shader and build hook gates |
| `recovery/r1-static-binding-call-fix` | 2026-07-15 | TerryMaloney | merged | #23 merged | fix(recovery): call static binding refresh statically |
| `recovery/r1-headless-lifecycle-fixes` | 2026-07-15 | TerryMaloney | merged | #22 merged | fix(recovery): rebuild canonical input bindings for virtual XR devices |
| `recovery/r1-virtual-xr-type-fix` | 2026-07-15 | TerryMaloney | merged | #21 merged | fix(recovery): disambiguate Input System XR controller type |
| `recovery/r1-three-red-fixes` | 2026-07-15 | TerryMaloney | merged | #20 merged | fix(home-hub): fit the actual title inside its board |
| `recovery/r1-spawn-test-yield-fix` | 2026-07-15 | TerryMaloney | merged | #19 merged | fix(recovery): yield from spawn-clearance Unity test |
| `recovery/r1-spawn-clearance-proof` | 2026-07-15 | TerryMaloney | merged | #18 merged | test(recovery): embed spawn clearance in actual content artifacts |
| `recovery/r1-tmp-facing-contract` | 2026-07-15 | TerryMaloney | merged | #17 merged | test(recovery): prove TMP readable-face orientation |
| `recovery/r1-ui-actual-tmp` | 2026-07-15 | TerryMaloney | merged | #16 merged | test(recovery): audit actual Golden scene UI viewpoints |
| `recovery/r1-compile-fix-abdb441` | 2026-07-15 | TerryMaloney | merged | #15 merged | fix(recovery): audit TextMesh renderer state without invalid API |
| `recovery/r1-actual-ui-spatial` | 2026-07-15 | github-actions[bot] | merged |  | docs(recovery): refresh generated audit reports [skip ci] |
| `recovery/r1-ui-spatial-audit` | 2026-07-15 | TerryMaloney | merged | #14 merged | test(recovery): add UI spatial audit test metadata [skip ci] |
| `recovery/r1-actual-scene-snapshots` | 2026-07-15 | TerryMaloney | merged | #13 merged | test(recovery): add actual scene snapshot metadata [skip ci] |
| `recovery/r1-bilateral-tracked-rig` | 2026-07-15 | TerryMaloney | 1 | #11 closed | test(recovery): simulate bilateral rays and standing tracked head [skip ci] |
| `recovery/r1-render-snapshot-spike` | 2026-07-15 | TerryMaloney | merged | #12 merged | test(recovery): prove renderer snapshot PNG and metrics |
| `recovery/r1-travel-save-roundtrip-v2` | 2026-07-15 | TerryMaloney | merged | #10 merged | test(recovery): add round-trip proof metadata [skip ci] |
| `recovery/r1-stale-runtime-artifacts` | 2026-07-15 | TerryMaloney | merged | #9 merged | test(recovery): add runtime artifact guard test metadata [skip ci] |
| `recovery/r1-actual-rig-simulation` | 2026-07-15 | TerryMaloney | merged | #8 merged | test(recovery): activate actual right ray through test-owned tracking |
| `recovery/r1-travel-save-roundtrip` | 2026-07-15 | TerryMaloney | 5 |  | test(recovery): stop travel owners before profile restoration [skip ci] |
| `recovery/r1-input-session-consolidation` | 2026-07-15 | TerryMaloney | merged | #7 merged | test(recovery): add input-session guard test metadata [skip ci] |
| `recovery/r1-boot-scene-smoke` | 2026-07-15 | TerryMaloney | merged | #6 merged | test(recovery): add actual Boot smoke metadata [skip ci] |
| `recovery/r1-runtime-census` | 2026-07-15 | TerryMaloney | merged | #5 merged | test(recovery): add runtime census test metadata [skip ci] |
| `recovery/r1-red-fix` | 2026-07-15 | TerryMaloney | merged | #4 merged | docs(recovery): record canonical CreditsHud surface gate [skip ci] |
| `recovery/golden-surface-policy` | 2026-07-15 | TerryMaloney | 6 |  | test(recovery): add Golden surface test metadata [skip ci] |
| `recovery/amendment4-proof` | 2026-07-15 | TerryMaloney | merged |  | test(recovery): lock amendment 4 checkpoint evidence |
| `gpt56-staging/field-camera-final` | 2026-07-12 | TerryMaloney | merged |  | chore: add camera completion test metadata [skip ci] |
| `gpt56-staging/field-camera-complete` | 2026-07-12 | TerryMaloney | 13 |  | chore: add Field Camera completion test metadata [skip ci] |
| `gpt56-staging/f36-wiring` | 2026-07-12 | TerryMaloney | merged |  | docs: request final F3.6 verification |
| `gpt56-staging/f36-core` | 2026-07-12 | TerryMaloney | merged |  | docs: request F3.6 core verification |
| `gpt56-staging/f37-signage` | 2026-07-11 | TerryMaloney | merged |  | chore: add Shell sign placement test metadata [skip ci] |
| `archive/local-stash/terry-local-wip-tdog-scene-audit-churn` | 2026-06-18 | Terry | 3 |  | On terry-local-wip: tdog: local scene+audit churn (not mine, preserving) |
| `claude/architect-project-onboarding-2x7h60` | 2026-06-16 | Claude | 6 |  | Integrate GPT planning additions into docs (gear/tools + Tidefront) |
| `docs/project-art-plan` | 2026-06-14 | TerryMaloney | 1 |  | Add ZIPTIDE project art direction plan |
| `claude/debug-fix-project-issues-0ip5st` | 2026-06-14 | Claude | merged | #2 merged, #1 merged | Fix activation workflow: deprecated GameCI action -> Unity docker image |
| `cursor/development-environment-setup-6e04` | 2026-02-25 | Cursor Agent | 1 |  | Add AGENTS.md and .build-check C# compile validator |
