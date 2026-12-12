> Parked for outposts. Repairs use hub-and-strut sockets; campaign terrain uses WorldSpecCompiler and WorldExperienceBuilder. No scene integration.

# World Forge: Phase 1

Open Ziptide/ in Unity 6000.2.9f1. Under Window > General > Test Runner > EditMode, run WorldGridTests.
The new assembly Ziptide.WorldForge has no dependency on gameplay or scene objects. Use a reference from future runtime bindings, not the reverse.

## Phase 1 files (Unity .meta sidecars omitted)

```
Assets/
  Ziptide/ForgeExamples/Schemas/
    WorldBiomeConfig.json
    ModularPieceConfig.json
    ModularEntityConfig.json
  Ziptide/WorldForge/Core/
    Ziptide.WorldForge.asmdef
    Grid/WorldGridManager.cs
    Schemas/Blueprints.cs
  Ziptide/Tests/EditMode/
    Ziptide.Tests.EditMode.asmdef
    WorldGridTests.cs
```

Reserved, not created: Ziptide/WorldForge/Core/Terrain, Ziptide/WorldForge/Core/Structures, Scripts/Runtime/{Terrain,Pooling,Building,Entities,Rendering,Traversal}, Editor/IconStudio, Data/Icons. Scene binding, WFC/grammar, physics and rendering are not implemented by this phase.

## Contract

- Read JSON using JsonUtility.FromJson<T> and call Validate(). Version 1, snake_case IDs, case-sensitive socket names, #RRGGBB or #RRGGBBAA. JsonUtility ignores unknown keys and supplies defaults for omitted fields. Semantic validation is not a strict JSON schema or a catalog lookup. Example IDs are illustrative.
- Supply world-space metres relative to the grid origin. A voxel starts at index * 3 m, extends toward positive axes and excludes the far edge. A build pad is centred horizontally on its anchor cell at the bottom elevation. CellCenter returns a voxel's centre, not the foot of a multi-cell model.
- Both author and player use CanPlace for previews and TryPlace for authoritative edits. Grid axes: north +Z, east +X, top +Y. Axis-aligned rectangles only; sockets span each entire face. Every occupied touching face must match; diagonal adjacency never supports. The capacity guard is 64 per axis and 512 cells per piece.
- Default ground is Y=0. On uneven terrain replace this predicate with actual contact. One bottom contact anchors the rigid piece. A foundation may additionally attach at an approved anchor. An unsupported tagged foundation cannot float. Anchors are sampled at placement; rebuild if terrain changes. Do not mutate state inside predicates.
- TryRemove removes a whole piece by any voxel. BFS from all anchors plus island labelling takes O(occupied voxels) time. Remaining islands are removed before callbacks, which receive pieces once each, not individual voxels. The triggering piece is not in the event. Queue simulation changes outside callbacks. Run on one thread. No damage, rigidbodies, scene edits or automatic save writes.
- Reference implementation allocates on edits. Compile immutable definitions once, profile BFS and batch edits before considering it Quest-ready. No headset timing, batching or draw-call claims.
