# Pilot 27, priority 6: the five preflight findings (SpaceLane_Trial and W011_Undercroft)

## GitHub copy versus GPT's local checkout

GPT's actual preflight output is **not on GitHub**, and the fast-preflight evidence artifacts
can't be downloaded from this environment. On the GitHub copy, `tools/level_invariants_gate.py
--strict` is **clean**, because neither world pack exists there:
`docs/production/FIRST_LEVEL_PRODUCT_CONTRACT.md` says SpaceLane_Trial's generated scene and
WorldPack are not committed, and the same holds for W011_Undercroft.

Both packs are written on GPT's machine by editor build hooks:

| Pack | Written by | Scene saved to |
|---|---|---|
| `SpaceLane_Trial_WorldPack` | `ScenePatcherSpaceLane.EnsureWorldPack` | `Assets/Ziptide/Scenes/SpaceLane_Trial.unity` |
| `W011_Undercroft_WorldPack` | `ScenePatcherCavern.EnsureWorldPackAsset` | `Assets/Scenes/W011_Undercroft.unity` |

Each hook sets only `packId`, `displayName`, `sceneName` and one `player` spawn marker. Every
other field keeps its C# default: `audioProfile` null, `deliberatelySilent` false,
`flagsGranted` empty and `jobs` empty.

I rebuilt those two packs and scenes exactly as the hooks write them, in the fixture
`tools/tests/fixtures/level_invariants/local_reconstruction/`. The pre-Pilot-27 gate reports
**exactly five findings** on it:

```
[A1] SpaceLane_Trial_WorldPack: no AudioProfile and not marked deliberatelySilent
[D2] SpaceLane_Trial_WorldPack: grants no flags and has no jobs
[D3] W011_Undercroft_WorldPack: sceneName 'W011_Undercroft' is not a scene in the project.
[A1] W011_Undercroft_WorldPack: no AudioProfile and not marked deliberatelySilent
[D2] W011_Undercroft_WorldPack: grants no flags and has no jobs
```

That match is strong, but it is a reconstruction from GitHub source, not GPT's output.
**GPT needs to confirm** it with the read-only command under "Confirm on the local checkout".

Evidence class: static source analysis plus a synthetic fixture. No Unity execution, packaged
APK or headset was involved.

## Classification

| # | Finding | Class | Who decides |
|---|---|---|---|
| 1 | A1 SpaceLane_Trial | Incomplete world contract | Terry/GPT |
| 2 | D2 SpaceLane_Trial | Incomplete world contract | Terry |
| 3 | D3 W011_Undercroft | **Validator defect** (fixed on this branch) | Review only |
| 4 | A1 W011_Undercroft | Incomplete world contract | Terry/GPT |
| 5 | D2 W011_Undercroft | Incomplete world contract | Terry |

None of the five is a defect in a scene's content. The A1 and D2 findings are correct: the
gate is reporting real gaps in what the build hooks write. I have not filled those gaps,
because Terry ruled out inventing audio configuration, story flags, jobs or rewards to
satisfy a checker.

### 3. D3 on W011_Undercroft: validator defect

The gate built its scene list from `Assets/Ziptide/Scenes/**` alone.
`ScenePatcherCavern.ScenePathOf` saves cave worlds to `Assets/Scenes/`, and
`CaveSpawnSafety` reads the Undercroft from the same place. The build ships that scene:
`EnsureUndercroftInBuildSettings` adds it to Build Settings. So the gate reported a scene
missing that the build actually ships.

The fix is in `tools/level_invariants_gate.py`:

- D3 now accepts a scene under either project scene root, `Assets/Ziptide/Scenes` or
  `Assets/Scenes`, or any enabled Build Settings entry that exists on disk.
- Vendor demo scenes (Photon, XR samples) still never satisfy D3. When the only match is one
  of these, the finding names where it was found.
- The same scene name in two places is now a D3 finding, because Unity loads scenes by name,
  so which one ships would be ambiguous.
- `--require-build-settings` (opt-in) also fails a pack whose scene is not an enabled Build
  Settings entry. Use it after the build hooks have run.
- `--project <path>` reads another Unity project folder, read-only.
- The JSON report gains three things, all additions:
  - `records`: one entry per finding, with code, pack and scene.
  - `scene_roots`.
  - `inventory`: which packs and scenes git does not track, meaning they were generated
    locally.
- The one-line finding strings and the exit codes are unchanged, so CI is unaffected.

There is also a real inconsistency nearby, though it is not one of the five.
`WorldImprovementRecipeFilesTests` names `Assets/Ziptide/Scenes/Generated/W011_Undercroft.unity`,
while the hooks use `Assets/Scenes/`. That test only checks that no manifest resolves for the
path, so it passes either way. Two fixes are possible:

- **Leave the scene where it is.** This has zero risk. Change the test to the real path.
- **Move cave worlds to `Assets/Ziptide/Scenes/Generated/`.** This needs the path changed in
  `ScenePathOf`, `CaveSpawnSafety.UndercroftScenePath` and Build Settings together, and the old
  scene deleted. Otherwise the new ambiguity check fires.

I suggest the first.

### 1 and 4. A1 on both packs: incomplete world contract

Neither world is silent at runtime. `BiomeAmbience.BiomeForScene` gives SpaceLane_Trial the
`void` bed and W011_Undercroft the `cave` bed, by scene name. What is missing is the pack's
declaration. There is a committed precedent: `W011_TheHum` and `W008_SealedArchive` are both
`deliberatelySilent: 1` with no AudioProfile, while BiomeAmbience gives them `underground` and
`interior` beds. The field's own tooltip names "caves, sealed spaces" as deliberately silent.

The only AudioProfile asset on GitHub is `DefaultCityAudioProfile`, which is a city profile.
Assigning it to space or a cave would be inventing audio configuration, so I don't propose it.

Option A follows the precedent, but needs Terry's or GPT's confirmation that these worlds are
meant to have no music. It is two lines in editor code that GPT owns. I have not applied them.

```diff
 // ScenePatcherCavern.EnsureWorldPackAsset
             pack.sceneName = cfg.sceneName;
+            pack.deliberatelySilent = true; // music vanishes underground; BiomeAmbience gives the "cave" bed
             pack.spawnMarkers.Clear();

 // ScenePatcherSpaceLane.EnsureWorldPack
             pack.sceneName = SceneName;
+            pack.deliberatelySilent = true; // decision pending: BiomeAmbience gives the "void" bed
```

In option B, Terry or Claude (PC) author a real space or cave AudioProfile, and the hooks
assign it.

### 2 and 5. D2 on both packs: incomplete world contract

Neither pack grants a flag or offers a job, so nothing can ever be gated behind it.

- **SpaceLane_Trial.** The first-level contract says it is "not integrated into the first-hour
  contract". What finishing the flight grants is a design decision. No space or lane flag
  exists in `ZiptideFlags`.
- **W011_Undercroft.** Its cave mouth is gated on `W011_COMPLETE`, which the surface world
  grants, but the Undercroft itself grants nothing.

There are two honest fixes. Both are Terry's call, and I have chosen neither:

1. **Story world.** Name the flag it grants, add it to `ZiptideFlags`, and have the hook set
   `flagsGranted`, or attach a real `JobDefinition`.
2. **Optional side space.** Add the pack to the gate's `NON_STORY_WORLDS`, and say why in the
   gate's comment, so the exemption is reviewed rather than silent.

### A possible sixth finding

`ScenePatcherCavern` also builds `Cavern_TestLab` from a menu item. If GPT has run it, that
pack gets the same A1 and D2 findings. It is a dev lab, so option 2 above fits it
(`NON_STORY_WORLDS`) without a design decision. That exemption leaves A1 in place: NON_STORY
does not exempt A1.

## Alternate scene directories checked

| Folder | Status | Ziptide content |
|---|---|---|
| `Assets/Ziptide/Scenes` (with `Generated/` and `Arenas/`) | Committed | All shipping scenes; all 24 Build Settings entries |
| `Assets/Scenes` | Committed | `MainScene` and `SampleScene` (template leftovers); the hooks also save `W011_Undercroft` and `Cavern_TestLab` here, locally |
| `Assets/Photon/**/Demos` | Vendor | Demo scenes only; excluded from D3 |
| `Assets/Samples/XR Interaction Toolkit/**` | Vendor | Demo scenes only; excluded from D3 |

None of the 32 committed packs points at a scene outside the 24 enabled Build Settings
entries, so the gate on GitHub is clean with and without `--require-build-settings`.

## Confirm on the local checkout (read-only)

Run these from this branch, pointing at the checkout. They need Python 3 with PyYAML and write
only to the `--json-report` path.

```
python tools/level_invariants_gate.py --project C:\Ziptide-gpt\Ziptide --json-report Builds\Reports\li_local.json
python tools/level_invariants_gate.py --project C:\Ziptide-gpt\Ziptide --require-build-settings
```

Expected results, if the reconstruction is right:

- Four findings: A1 and D2 on each pack, and no D3.
- `inventory.untracked_packs` lists both packs.
- After a build, `--require-build-settings` adds nothing.

Anything else means GPT's local code differs from GitHub. If so, paste the JSON into a reply.

## Tests

`tools/tests/test_level_invariants_gate.py` has 10 tests, picked up by CI's `test_*_gate.py`
pattern. They prove:

- The legacy scene root reproduces all five findings.
- The fix clears only the D3.
- The complete-contract fixture is clean, including under `--require-build-settings`.
- A vendor-only scene still fails D3, with a hint naming where it was found.
- An enabled Build Settings scene outside the roots passes.
- The same scene name in two places fails D3 as ambiguous.
- `--require-build-settings` catches a scene the build hook has not added yet.
- The D5 message format is unchanged.
- The committed project stays clean.
- The `--project` JSON report holds no absolute paths.

The complete-contract fixture's audio reference and flag names are fixture-only placeholders
(`FIXTURE_ONLY_*`). They are not proposed content.
