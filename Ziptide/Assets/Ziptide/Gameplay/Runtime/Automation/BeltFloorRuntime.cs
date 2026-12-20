using System.Collections.Generic;
using UnityEngine;
using Ziptide.Content.Automation;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>One authored lattice cell — the serialized truth a patcher writes and Start() builds
    /// the pure lattice from (the pure sim itself never serializes).</summary>
    [System.Serializable]
    public struct BeltCellSpec
    {
        public int x, z;
        public CellKind kind;
        public BeltDir dir;
        public string resourceId; // Source: what it emits · Sink: what the payout grants
    }

    /// <summary>
    /// HARDWIRING 4.1b / AUTOMATION_CONVEYORS — the conveyor scene translator: owns ONE
    /// <see cref="BeltLattice"/>, builds the watchable layer (belt tiles + direction chevrons +
    /// pooled item pucks lerped from lattice state), ticks the sim on a fixed step (deterministic),
    /// and pays sunk items through the ONE economy path (<see cref="RewardRouter"/>,
    /// <see cref="LedgerSource.Factory"/>) onto the live SaveSystem profile.
    ///
    /// Patch-time contract (the SalvageCache lesson): a patcher authors <see cref="cells"/> (public
    /// Author* methods) — serialized data only; ALL building happens at runtime in Start(). Visuals
    /// are a skin: the lattice is the state, pucks just show it.
    /// </summary>
    public class BeltFloorRuntime : MonoBehaviour
    {
        [Tooltip("Lattice size in cells.")]
        public int width = 8, depth = 4;
        [Tooltip("World meters per cell.")]
        public float cellSize = 0.8f;
        [Tooltip("Authored layout — the serialized truth (patchers write via Author*).")]
        public List<BeltCellSpec> cells = new List<BeltCellSpec>();
        [Tooltip("Save identity (4.1f) — player edits persist under scene+floorId. Empty = this " +
                 "floor never persists (throwaway rigs).")]
        public string floorId = "";

        private const float FixedStep = 1f / 30f;  // fixed sim cadence — reproducible factories
        private const float PayoutInterval = 1.0f;

        private BeltLattice _lattice;
        private float _accum;
        private float _nextPayout;
        private readonly Dictionary<BeltItem, GameObject> _pucks = new Dictionary<BeltItem, GameObject>();
        private readonly Dictionary<GameObject, string> _puckPoolKeys = new Dictionary<GameObject, string>();
        private readonly Dictionary<int, GameObject> _cellVisuals = new Dictionary<int, GameObject>();
        private readonly List<Transform> _rollers = new List<Transform>();   // spin while ore flows (4.1j)
        private readonly List<Transform> _agitators = new List<Transform>(); // sink churn (4.1j)
        private static readonly List<BeltItem> _gone = new List<BeltItem>(); // scratch

        /// <summary>Live floors — held BeltTileItems query these for ghost + placement.</summary>
        public static readonly List<BeltFloorRuntime> Active = new List<BeltFloorRuntime>();
        private void OnEnable() => Active.Add(this);
        private void OnDisable() => Active.Remove(this);

        private readonly Dictionary<Color,Material> _paints = new Dictionary<Color,Material>();

        private void Tint(GameObject go,Color color)
        {
            if (!_paints.TryGetValue(color,out var paint))
            {
                var before = go.GetComponent<Renderer>().sharedMaterial;
                ItemFactory.ApplyURPColor(go,color);
                paint=go.GetComponent<Renderer>().sharedMaterial;
                if (paint != null && paint != before) _paints[color]=paint;
            }
            else go.GetComponent<Renderer>().sharedMaterial=paint;
        }

        private void OnDestroy()
        {
            foreach (var mat in _paints.Values) if (mat != null) Destroy(mat);
        }

        // ── Patch-time authoring (serialized; no scene wiring) ─────────────────────────────────
        public void AuthorBelt(int x, int z, BeltDir dir)
            => cells.Add(new BeltCellSpec { x = x, z = z, kind = CellKind.Belt, dir = dir });
        public void AuthorSource(int x, int z, BeltDir dir, string resourceId)
            => cells.Add(new BeltCellSpec { x = x, z = z, kind = CellKind.Source, dir = dir, resourceId = resourceId });
        public void AuthorSink(int x, int z, string payoutResourceId)
            => cells.Add(new BeltCellSpec { x = x, z = z, kind = CellKind.Sink, resourceId = payoutResourceId });
        public void AuthorSplitter(int x, int z, BeltDir dir)
            => cells.Add(new BeltCellSpec { x = x, z = z, kind = CellKind.Splitter, dir = dir });
        /// <summary>A machine port: emits only when an adapter feeds it (empty resourceId = port).</summary>
        public void AuthorPort(int x, int z, BeltDir dir)
            => cells.Add(new BeltCellSpec { x = x, z = z, kind = CellKind.Source, dir = dir, resourceId = "" });

        /// <summary>Machine adapters (mine ports etc.) emit through here. False = blocked, keep stock.</summary>
        public bool TryEmitPort(int x, int z, string resourceId)
            => _lattice != null && _lattice.TryEmit(x, z, resourceId);

        /// <summary>The live sim — read-only consumers (4.1h conductor route tracing). Null before Start.</summary>
        public BeltLattice Lattice => _lattice;
        public BeltCoord LastPlacement { get; private set; }
        public int ManualPlacements { get; private set; }

        /// <summary>Interpolated grid coordinates → world (cell CENTER is x.0, the BeltRoute convention).</summary>
        public Vector3 GridToWorld(float gx, float gz)
            => transform.TransformPoint(new Vector3((gx + 0.5f) * cellSize, 0f, (gz + 0.5f) * cellSize));

        public static BeltLattice CreateGrid(int width,int depth,IEnumerable<BeltCellSpec> cells)
        {
            var grid = new BeltLattice(width, depth);
            foreach (var c in cells)
            {
                switch (c.kind)
                {
                    case CellKind.Belt: grid.PlaceBelt(c.x, c.z, c.dir); break;
                    case CellKind.Source:
                        if (string.IsNullOrEmpty(c.resourceId)) grid.PlacePort(c.x, c.z, c.dir);
                        else grid.PlaceSource(c.x, c.z, c.dir, c.resourceId);
                        break;
                    case CellKind.Sink: grid.PlaceSink(c.x, c.z); break;
                    case CellKind.Splitter: grid.PlaceSplitter(c.x, c.z, c.dir); break;
                }
            }
            return grid;
        }

        private void Start()
        {
            foreach(var part in cells)
                if(part.kind==CellKind.Belt || part.kind==CellKind.Splitter)
                    _plan[CellKey(part.x,part.z)]=part;
            RestoreFromProfile(); // 4.1f: cells becomes authored ⊕ the player's saved overlay

            _lattice = CreateGrid(width,depth,cells);
            BuildTiles();
            foreach(var part in _plan.Values) Socket(part.x,part.z);
            Debug.Log("ZIPTIDE: BELT_FLOOR ready cells=" + cells.Count +
                      " size=" + width + "x" + depth);
        }

        // ── Persistence (HARDWIRING 4.1f — player factories survive quit/reload) ────────────────

        private readonly HashSet<long> _authoredRemovable = new HashSet<long>(); // pre-overlay Belt/Splitter coords
        private BeltFloorState _saveState; // lazy — created on the first player edit

        private long CellKey(int x, int z) => ((long)z << 32) | (uint)x;

        /// <summary>The overlay's home: this scene's WorldState (worldId = scene name, the
        /// BeltMinePortRuntime convention).</summary>
        private BeltFloorState SaveState(bool createIfMissing)
        {
            if (_saveState != null) return _saveState;
            if (string.IsNullOrEmpty(floorId)) return null;
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return null;
            var world = profile.GetWorld(gameObject.scene.name, createIfMissing);
            if (world == null) return null;
            _saveState = BeltFloorSave.GetFloor(world, floorId, createIfMissing);
            return _saveState;
        }

        /// <summary>Rebuild <see cref="cells"/> as canonical-authored + saved player overlay. The
        /// authored Belt coords are snapshotted first so RemoveBeltAt can tell an authored pick-up
        /// (remember it as removed) from a player-placed one (just drop it from the overlay).</summary>
        private readonly Dictionary<long,BeltCellSpec> _plan=new Dictionary<long,BeltCellSpec>();
        private readonly Dictionary<long,GameObject> _sockets=new Dictionary<long,GameObject>();
        public int MissingParts => _sockets.Count;
        public int Delivered {get;private set;}

        public bool MissingAt(int x,int z) => _sockets.ContainsKey(CellKey(x,z));

        private void Socket(int x,int z)
        {
            long key=CellKey(x,z);
            if(!_plan.TryGetValue(key,out var spec) || !CanPlaceAt(x,z) || MissingAt(x,z)) return;
            var socket=FoundryShell.At(transform,Vector3.zero,cellSize);
            socket.name="Service socket";
            socket.transform.position=CellCenter(x,z)+Vector3.up*.03f;
            socket.transform.localRotation=Quaternion.Euler(0,(int)spec.dir*90,0);
            socket.Lathe(1,Vector3.zero,Quaternion.identity,.31f,0,.32f,.028f,.28f,.03f,.28f,0);
            for(int i=-1;i<=1;i+=2)
                socket.Drum(2,new Vector3(i*.13f,.04f,-.09f),new Vector3(0,.04f,.12f),.023f);
            socket.Seal();
            _sockets.Add(key,socket.gameObject);
        }

        public bool RepairAt(Vector3 at)
        {
            if(!TryWorldToCell(at,out int x,out int z) || !MissingAt(x,z) ||
               !_plan.TryGetValue(CellKey(x,z),out var part)) return false;
            var heading=transform.rotation*Quaternion.Euler(0,90*(int)part.dir,0)*Vector3.forward;
            if(!PlaceCellFromHand(at,heading,part.kind)) return false;
            Debug.Log("ZIPTIDE: MODULE_REPAIRED x="+x+" z="+z+" remaining="+MissingParts);
            return true;
        }

        private void RestoreFromProfile()
        {
            _authoredRemovable.Clear();
            foreach (var c in cells)
                if (c.kind == CellKind.Belt || c.kind == CellKind.Splitter)
                    _authoredRemovable.Add(CellKey(c.x, c.z));

            var state = SaveState(createIfMissing: false);
            if (state == null || (state.placed.Count == 0 && state.removedAuthored.Count == 0))
                return; // neutral default — authored layout untouched

            var authored = new List<BeltCellRecord>(cells.Count);
            foreach (var c in cells)
                authored.Add(new BeltCellRecord
                {
                    x = c.x, z = c.z, kind = (int)c.kind, dir = (int)c.dir,
                    resourceId = c.resourceId ?? ""
                });
            var effective = BeltFloorSave.Apply(authored, state);

            cells = new List<BeltCellSpec>(effective.Count);
            foreach (var r in effective)
                cells.Add(new BeltCellSpec
                {
                    x = r.x, z = r.z, kind = (CellKind)r.kind, dir = (BeltDir)r.dir,
                    resourceId = r.resourceId
                });
            Debug.Log("ZIPTIDE: BELT_RESTORE floor=" + floorId +
                      " placed=" + state.placed.Count +
                      " removed=" + state.removedAuthored.Count);
        }

        private void PersistPlace(BeltCellSpec spec, bool autosave = true)
        {
            var state = SaveState(createIfMissing: true);
            if (state == null) return;
            BeltFloorSave.RecordPlace(state, new BeltCellRecord
            {
                x = spec.x, z = spec.z, kind = (int)spec.kind, dir = (int)spec.dir,
                resourceId = spec.resourceId ?? ""
            });
            if (autosave) SaveSystem.AutosaveNow("belt_edit");
        }

        // ── Blueprints (HARDWIRING 4.1k — capture a line, stamp it again) ───────────────────────

        /// <summary>Whether the blueprint fits with its seed cell anchored at (x,z).</summary>
        public bool CanStampBlueprint(BeltBlueprint bp, int anchorX, int anchorZ)
            => _lattice != null && bp != null
               && bp.CanStampAt(_lattice, anchorX - bp.SeedDx, anchorZ - bp.SeedDz);

        /// <summary>Stamp a captured line with its seed anchored at (x,z): lattice + visuals +
        /// persistence (one autosave for the whole stamp), all-or-nothing. Returns cells placed.</summary>
        public int StampBlueprint(BeltBlueprint bp, int anchorX, int anchorZ)
        {
            if (_lattice == null || bp == null) return 0;
            int ox = anchorX - bp.SeedDx, oz = anchorZ - bp.SeedDz;
            var placed = bp.StampInto(_lattice, ox, oz); // Dx/Dz carry WORLD grid coords here
            foreach (var c in placed)
            {
                var spec = new BeltCellSpec { x = c.Dx, z = c.Dz, kind = c.Kind, dir = c.Dir };
                cells.Add(spec);
                BuildCellVisual(spec);
                PersistPlace(spec, autosave: false);
            }
            if (placed.Count > 0)
            {
                SaveSystem.AutosaveNow("belt_stamp");
                Debug.Log("ZIPTIDE: BELT_STAMP cells=" + placed.Count + " origin=" + ox + "," + oz);
            }
            return placed.Count;
        }

        private void PersistRemove(int x, int z)
        {
            bool wasAuthored = _authoredRemovable.Contains(CellKey(x, z));
            var state = SaveState(createIfMissing: wasAuthored);
            if (state == null) return;
            BeltFloorSave.RecordRemove(state, x, z, wasAuthored);
            SaveSystem.AutosaveNow("belt_edit");
        }

        private Vector3 CellCenter(int x, int z)
            => transform.TransformPoint(new Vector3((x + 0.5f) * cellSize, 0f, (z + 0.5f) * cellSize));

        private void BuildTiles()
        {
            foreach (var c in cells) BuildCellVisual(c);
        }

        /// <summary>One cell's visual — a per-cell container so runtime removal is one Destroy.
        /// Hand-placed BELT tiles are grip-pickable (select → the belt returns to your hand).</summary>
        /// <summary>Turn an installed module in place, preserving its occupant and payout state.</summary>
        public bool TurnModule(Vector3 at)
        {
            if (_lattice==null || !TryWorldToCell(at,out int x,out int z)) return false;
            for(int i=0;i<cells.Count;i++)
            {
                var c=cells[i];
                if(c.x!=x || c.z!=z) continue;
                if(c.kind!=CellKind.Belt && c.kind!=CellKind.Splitter) return false;
                c.dir=(BeltDir)(((int)c.dir+1)%4);
                if(c.kind==CellKind.Belt) _lattice.PlaceBelt(x,z,c.dir);
                else _lattice.PlaceSplitter(x,z,c.dir);
                cells[i]=c;
                if(_cellVisuals.TryGetValue(z*width+x,out var old) && old) Destroy(old);
                BuildCellVisual(c);
                var save=SaveState(createIfMissing:true);
                if(save!=null)
                {
                    BeltFloorSave.RecordTurn(save,new BeltCellRecord{x=x,z=z,kind=(int)c.kind,dir=(int)c.dir},
                        _authoredRemovable.Contains(CellKey(x,z)));
                    SaveSystem.AutosaveNow("belt_edit");
                }
                Debug.Log("ZIPTIDE: MODULE_TURN x="+x+" z="+z+" dir="+c.dir);
                return true;
            }
            return false;
        }

        private void BuildCellVisual(BeltCellSpec c)
        {
            var key=CellKey(c.x,c.z);
            if(_sockets.TryGetValue(key,out var socket))
            {
                if(socket) Destroy(socket);
                _sockets.Remove(key);
            }
            var tileCol = new Color(0.17f, 0.19f, 0.21f);
            var chevCol = new Color(0.35f, 0.95f, 0.75f); // salvage teal — the automation accent
            var srcCol = new Color(0.30f, 0.45f, 0.60f);
            var sinkCol = new Color(0.55f, 0.40f, 0.20f);

            var cellRoot = new GameObject("Cell_" + c.x + "_" + c.z);
            cellRoot.transform.SetParent(transform, false);
            _cellVisuals[c.z * width + c.x] = cellRoot;

            Vector3 at = CellCenter(c.x, c.z);
            var casing=FoundryShell.At(cellRoot.transform,Vector3.zero,cellSize);
            casing.transform.position=at+Vector3.up*.1f;
            casing.transform.rotation=transform.rotation*Quaternion.Euler(0,90*(int)c.dir,0);
            if(c.kind==CellKind.Source){
                casing.Lathe(0,new Vector3(0,0,-.15f),Quaternion.identity,.34f,0,.36f,.05f,.32f,.54f,.21f,.7f,0,.7f);
                casing.Drum(1,new Vector3(0,.32f,-.17f),new Vector3(0,.32f,.2f),.28f);
                casing.Drum(0,new Vector3(0,.32f,.2f),new Vector3(0,.32f,.24f),.22f);
                casing.Drum(2,new Vector3(0,.32f,.24f),new Vector3(0,.32f,.26f),.145f);
            } else if(c.kind!=CellKind.Sink){
                for(int j=-2;j<=2;j++) if(j!=0)
                    casing.Drum(0,new Vector3(-.4f,.005f,j*.18f),new Vector3(.4f,.005f,j*.18f),.037f);
                for(int j=-1;j<=1;j+=2)
                    casing.Drum(1,new Vector3(j*.44f,.035f,-.45f),new Vector3(j*.44f,.035f,.45f),.052f);
            }
            casing.Seal();
            var tile = GameObject.CreatePrimitive(PrimitiveType.Cube);
            tile.name = "BeltTile";
            tile.transform.SetParent(cellRoot.transform, true);
            tile.transform.position = at + Vector3.up * 0.05f;
            tile.transform.localScale = new Vector3(cellSize * 0.96f, 0.1f, cellSize * 0.96f);
            Tint(tile,
                c.kind == CellKind.Source ? srcCol : c.kind == CellKind.Sink ? sinkCol : tileCol);

            if (c.kind == CellKind.Belt || c.kind == CellKind.Source || c.kind == CellKind.Splitter)
            {
                // Direction chevron: a flat teal bar pointing along flow — readable from above.
                // Parented to the UNSCALED cell root (a child of the squashed tile would shear).
                // Splitters get a SECOND bar on the right-hand exit — the fork reads at a glance.
                int bars = c.kind == CellKind.Splitter ? 2 : 1;
                for (int b = 0; b < bars; b++)
                {
                    var chev = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    chev.name = b == 0 ? "Chevron" : "ChevronAlt";
                    var cc = chev.GetComponent<Collider>();
                    if (cc != null) Destroy(cc);
                    chev.transform.SetParent(cellRoot.transform, true);
                    chev.transform.position = at + Vector3.up * 0.11f;
                    chev.transform.rotation = transform.rotation
                        * Quaternion.Euler(0f, 90f * ((int)c.dir + b), 0f);
                    chev.transform.localScale = new Vector3(0.065f, 0.03f, cellSize * (b == 0 ? 0.5f : 0.38f));
                    // A bar has no direction. The two swept tips show the actual output.
                    var forward=chev.transform.forward;
                    for(int side=-1;side<=1;side+=2)
                        Deco(cellRoot.transform,PrimitiveType.Cube,"Flow tip",
                            at+Vector3.up*.148f+forward*(cellSize*.17f)+chev.transform.right*(side*cellSize*.09f),
                            new Vector3(.05f,.018f,cellSize*.28f),
                            chev.transform.rotation*Quaternion.Euler(0,-side*42f,0),chevCol);
                    Tint(chev, chevCol);
                    var cr = chev.GetComponent<Renderer>();
                    if (cr != null) cr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                }
            }
            var tr = tile.GetComponent<Renderer>();
            if (tr != null) tr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

            // 4.1j (LAW 6 — richness): cells are little machines, not painted squares.
            if (c.kind == CellKind.Belt || c.kind == CellKind.Splitter)
            {
                // Side rails along flow + a roller ACROSS it that spins while ore moves.
                for (int side = -1; side <= 1; side += 2)
                {
                    var rail = Deco(cellRoot.transform, PrimitiveType.Cube, "Rail",
                        at + Vector3.up * 0.12f, new Vector3(0.05f, 0.05f, cellSize * 0.9f),
                        Quaternion.Euler(0f, 90f * (int)c.dir, 0f), new Color(0.28f, 0.30f, 0.33f));
                    rail.transform.position += rail.transform.right * (cellSize * 0.44f * side);
                }
                var roller = Deco(cellRoot.transform, PrimitiveType.Cylinder, "Roller",
                    at + Vector3.up * 0.115f, new Vector3(0.055f, cellSize * 0.38f, 0.055f),
                    Quaternion.Euler(0f, 90f * (int)c.dir, 90f), new Color(0.45f, 0.48f, 0.52f));
                _rollers.Add(roller.transform);
            }
            if (c.kind == CellKind.Splitter)
            {
                // The fork housing: a diamond hub where the line splits.
                Deco(cellRoot.transform, PrimitiveType.Cube, "SplitHub",
                    at + Vector3.up * 0.16f, new Vector3(0.16f, 0.06f, 0.16f),
                    Quaternion.Euler(0f, 45f, 0f), chevCol * 0.7f);
            }
            if (c.kind == CellKind.Sink)
            {
                // The depot: four leaning funnel plates + an agitator that churns while ore flows.
                var hopper=FoundryShell.At(cellRoot.transform,Vector3.zero,cellSize);
                hopper.transform.position=at+Vector3.up*.08f;
                hopper.Lathe(1,Vector3.zero,Quaternion.identity,.19f,0,.28f,.16f,.46f,.41f,.46f,.48f,.39f,.48f,.16f,.1f);
                hopper.Lathe(2,Vector3.zero,Quaternion.identity,.46f,.41f,.47f,.425f,.47f,.45f,.46f,.46f);
                hopper.Seal();
                var agitator = Deco(cellRoot.transform, PrimitiveType.Cube, "Agitator",
                    at + Vector3.up * 0.20f, new Vector3(0.30f, 0.04f, 0.06f),
                    Quaternion.identity, new Color(0.75f, 0.58f, 0.30f));
                _agitators.Add(agitator.transform);
            }

            if (c.kind == CellKind.Belt || c.kind == CellKind.Splitter)
            {
                // Grip a placed belt/splitter to pick it back up (its riding item lifts with it —
                // Clear's law). 4.1l: splitters are first-class — they round-trip like belts.
                int cx = c.x, cz = c.z;
                var pick = tile.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
                pick.selectEntered.AddListener(_ => RemoveBeltAt(cx, cz));
            }
        }

        /// <summary>A colliderless, shadowless decorative part — the cell-machine building block.</summary>
        private GameObject Deco(Transform parent, PrimitiveType prim, string name,
            Vector3 pos, Vector3 scale, Quaternion rot, Color color)
        {
            var go = GameObject.CreatePrimitive(prim);
            go.name = name;
            var col = go.GetComponent<Collider>();
            if (col != null) Destroy(col);
            go.transform.SetParent(parent, true);
            go.transform.position = pos;
            go.transform.rotation = parent.rotation * rot;
            go.transform.localScale = scale;
            Tint(go, color);
            var r = go.GetComponent<Renderer>();
            if (r != null) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }

        // ── Hand placement (HARDWIRING 4.1c — the VR-unique verb) ───────────────────────────────

        /// <summary>World position → cell coords. False when outside this floor's grid.</summary>
        public bool TryWorldToCell(Vector3 worldPos, out int x, out int z)
        {
            Vector3 local = transform.InverseTransformPoint(worldPos);
            x = Mathf.FloorToInt(local.x / cellSize);
            z = Mathf.FloorToInt(local.z / cellSize);
            return x >= 0 && x < width && z >= 0 && z < depth && Mathf.Abs(local.y) < 2.5f;
        }

        public bool CanPlaceAt(int x, int z)
            => _lattice != null && _lattice.KindAt(x, z) == CellKind.Empty;

        /// <summary>Quantize a held tile's facing to the nearest cardinal in floor space.</summary>
        public BeltDir DirFromForward(Vector3 worldForward)
        {
            Vector3 f = transform.InverseTransformDirection(worldForward);
            if (Mathf.Abs(f.x) >= Mathf.Abs(f.z)) return f.x >= 0f ? BeltDir.East : BeltDir.West;
            return f.z >= 0f ? BeltDir.North : BeltDir.South;
        }

        /// <summary>Place a belt from the hand (kept for callers/back-compat — delegates).</summary>
        public bool PlaceBeltFromHand(Vector3 worldPos, Vector3 worldForward)
            => PlaceCellFromHand(worldPos, worldForward, CellKind.Belt);

        /// <summary>4.1l: place a player-buildable cell (Belt or Splitter) from the hand: snaps to
        /// the cell under <paramref name="worldPos"/>, direction from the hand's facing. False if
        /// off-grid, the cell is taken, or the kind isn't hand-buildable.</summary>
        public bool PlaceCellFromHand(Vector3 worldPos, Vector3 worldForward, CellKind kind)
        {
            if (kind != CellKind.Belt && kind != CellKind.Splitter) return false;
            if (!TryWorldToCell(worldPos, out int x, out int z) || !CanPlaceAt(x, z)) return false;
            var dir = DirFromForward(worldForward);
            if (kind == CellKind.Splitter) _lattice.PlaceSplitter(x, z, dir);
            else _lattice.PlaceBelt(x, z, dir);
            var spec = new BeltCellSpec { x = x, z = z, kind = kind, dir = dir };
            cells.Add(spec);
            BuildCellVisual(spec);
            PersistPlace(spec); // 4.1f: player factories survive quit/reload
            LastPlacement = new BeltCoord(x, z);
            ManualPlacements++;
            Debug.Log("ZIPTIDE: BELT_PLACE x=" + x + " z=" + z + " dir=" + dir + " kind=" + kind);
            return true;
        }

        /// <summary>Pick a placed belt/splitter back up: clears the lattice cell (any riding item
        /// lifts with it), removes the visual, and spawns a grabbable tile of the SAME kind just
        /// above the cell — nothing degrades on the round trip (4.1l).</summary>
        public void RemoveBeltAt(int x, int z)
        {
            if (_lattice == null) return;
            var kind = _lattice.KindAt(x, z);
            if (kind != CellKind.Belt && kind != CellKind.Splitter) return;
            var lifted = _lattice.Clear(x, z);
            if (lifted != null && _pucks.TryGetValue(lifted, out var puck))
                ReleasePuck(puck, lifted);
            int idx = z * width + x;
            if (_cellVisuals.TryGetValue(idx, out var vis) && vis != null) Destroy(vis);
            _cellVisuals.Remove(idx);
            for (int i = cells.Count - 1; i >= 0; i--)
                if (cells[i].x == x && cells[i].z == z) cells.RemoveAt(i);
            Socket(x,z);
            PersistRemove(x, z); // 4.1f: an authored cell is remembered as removed; a placed one just leaves

            BeltTileItem.Spawn(CellCenter(x, z) + Vector3.up * 0.35f, kind);
            Debug.Log("ZIPTIDE: BELT_PICKUP x=" + x + " z=" + z + " kind=" + kind);
        }

        // ── Ghost preview (shown by the held tile; hidden on release) ───────────────────────────

        private GameObject _ghost;
        private Transform _ghostChev;
        private Renderer _ghostTileR, _ghostChevR;
        private readonly Transform[] _tips = new Transform[2];
        private int _ghostState = -1;

        public void ShowGhost(Vector3 worldPos, Vector3 worldForward)
        {
            if (!TryWorldToCell(worldPos, out int x, out int z)) { HideGhost(); return; }
            if (_ghost == null) BuildGhost();
            bool ok = CanPlaceAt(x, z);
            var dir = DirFromForward(worldForward);
            Vector3 at = CellCenter(x, z);
            _ghost.SetActive(true);
            _ghost.transform.position = at + Vector3.up * 0.06f;
            _ghostChev.position = at + Vector3.up * 0.14f;
            _ghostChev.rotation = transform.rotation * Quaternion.Euler(0f, 90f * (int)dir, 0f);
            var col = ok ? new Color(0.35f, 0.95f, 0.75f) : new Color(0.9f, 0.3f, 0.25f);
            for (int i=0;i<2;i++)
            {
                float side = i==0 ? -1f : 1f;
                _tips[i].position = _ghostChev.TransformPoint(new Vector3(side*.53f,0,.35f));
                _tips[i].rotation = _ghostChev.rotation * Quaternion.Euler(0,-side*45,0);
            }
            if (_ghostState == (ok ? 1 : 0)) return;
            _ghostState = ok ? 1 : 0;
            Tint(_ghostTileR.gameObject, col * 0.35f);
            Tint(_ghostChevR.gameObject, col);
            foreach(var tip in _tips) Tint(tip.gameObject,col);
        }

        public void HideGhost() { if (_ghost != null) _ghost.SetActive(false); }

        // ── Blueprint footprint ghost (4.1l — the wand's whole-stamp preview) ───────────────────

        private readonly List<GameObject> _bpGhost = new List<GameObject>();
        private GameObject _bpGhostRoot;
        private int _bpGhostFitsState = -1; // -1 unknown / 0 refuses / 1 fits — recolor only on change

        /// <summary>Show the FULL footprint of a held blueprint, seed-anchored under the hand:
        /// teal when the whole stamp fits, red when it refuses (including out-of-grid overhang, so
        /// the player sees WHY). Pooled quads — no per-frame allocation once grown.</summary>
        public void ShowBlueprintGhost(BeltBlueprint bp, Vector3 worldPos)
        {
            if (bp == null || !TryWorldToCell(worldPos, out int ax, out int az))
            {
                HideBlueprintGhost();
                return;
            }
            if (_bpGhostRoot == null)
            {
                _bpGhostRoot = new GameObject("BlueprintGhost");
                _bpGhostRoot.transform.SetParent(transform, false);
            }
            while (_bpGhost.Count < bp.Cells.Count)
            {
                var quad = GameObject.CreatePrimitive(PrimitiveType.Cube);
                quad.name = "BpGhostCell";
                var qc = quad.GetComponent<Collider>();
                if (qc != null) Destroy(qc);
                quad.transform.SetParent(_bpGhostRoot.transform, false);
                quad.transform.localScale = new Vector3(cellSize * 0.85f, 0.02f, cellSize * 0.85f);
                var qr = quad.GetComponent<Renderer>();
                if (qr != null) qr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                _bpGhost.Add(quad);
                _bpGhostFitsState = -1;
            }

            bool fits = CanStampBlueprint(bp, ax, az);
            int fitsState = fits ? 1 : 0;
            bool recolor = fitsState != _bpGhostFitsState;
            _bpGhostFitsState = fitsState;
            var col = fits ? new Color(0.35f, 0.95f, 0.75f) : new Color(0.9f, 0.3f, 0.25f);

            int ox = ax - bp.SeedDx, oz = az - bp.SeedDz;
            for (int i = 0; i < _bpGhost.Count; i++)
            {
                var g = _bpGhost[i];
                if (i >= bp.Cells.Count) { if (g != null) g.SetActive(false); continue; }
                if (g == null) continue;
                var c = bp.Cells[i];
                g.SetActive(true);
                g.transform.position = CellCenter(ox + c.Dx, oz + c.Dz) + Vector3.up * 0.16f;
                if (recolor) Tint(g, col);
            }
            _bpGhostRoot.SetActive(true);
        }

        public void HideBlueprintGhost()
        {
            if (_bpGhostRoot != null) _bpGhostRoot.SetActive(false);
            _bpGhostFitsState = -1;
        }

        private void BuildGhost()
        {
            _ghost = new GameObject("BeltGhost");
            _ghost.transform.SetParent(transform, false);
            var tile = GameObject.CreatePrimitive(PrimitiveType.Cube);
            tile.name = "GhostTile";
            Destroy(tile.GetComponent<Collider>());
            tile.transform.SetParent(_ghost.transform, false);
            tile.transform.localScale = new Vector3(cellSize * 0.9f, 0.02f, cellSize * 0.9f);
            _ghostTileR = tile.GetComponent<Renderer>();
            var chev = GameObject.CreatePrimitive(PrimitiveType.Cube);
            chev.name = "GhostChevron";
            Destroy(chev.GetComponent<Collider>());
            chev.transform.SetParent(_ghost.transform, true);
            chev.transform.localScale = new Vector3(0.065f, 0.03f, cellSize * 0.5f);
            _ghostChev = chev.transform;
            _ghostChevR = chev.GetComponent<Renderer>();
            for(int i=0;i<2;i++)
            {
                var tip=GameObject.CreatePrimitive(PrimitiveType.Cube);
                tip.GetComponent<Collider>().enabled=false;
                Destroy(tip.GetComponent<Collider>());
                tip.transform.SetParent(_ghost.transform,false);
                tip.transform.localScale=new Vector3(.065f,.03f,.21f);
                _tips[i]=tip.transform;
            }
            foreach (var r in _ghost.GetComponentsInChildren<Renderer>())
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private void Update()
        {
            if (_lattice == null) return;

            _accum += Time.deltaTime;
            while (_accum >= FixedStep)
            {
                _accum -= FixedStep;
                _lattice.Tick(FixedStep);
            }

            SyncPucks();
            AnimateMachinery();

            if (Time.time >= _nextPayout)
            {
                _nextPayout = Time.time + PayoutInterval;
                PaySunk();
            }
        }

        private void SyncPucks()
        {
            // New/moved items → pooled pucks lerped between cell centers by Progress. 4.1j: every
            // resource id rides as its OWN deterministic shape + color (BeltPuckStyle, pure), with a
            // soft bob + slow yaw so the cargo reads alive at a glance.
            var items = _lattice.Items;
            for (int i = 0; i < items.Count; i++)
            {
                var it = items[i];
                if (!_pucks.TryGetValue(it, out var go) || go == null)
                {
                    int shape = BeltPuckStyle.ShapeIndex(it.ResourceId);
                    string key = "belt_puck_" + shape;
                    go = Ziptide.Core.GamePool.Get(key, () => BuildPuck(shape), Vector3.zero);
                    BeltPuckStyle.ColorOf(it.ResourceId, out float hue, out float sat, out float val);
                    Tint(go, Color.HSVToRGB(hue, sat, val));
                    _pucks[it] = go;
                    _puckPoolKeys[go] = key;
                }
                Vector3 a = CellCenter(it.X, it.Z);
                var dir = _lattice.DirAt(it.X, it.Z);
                Vector3 step = dir == BeltDir.East ? Vector3.right : dir == BeltDir.West ? Vector3.left
                             : dir == BeltDir.North ? Vector3.forward : Vector3.back;
                // Progress 0..0.5 rides into the cell center; 0.5..1 rides toward the lip.
                Vector3 pos = a + transform.TransformDirection(step) * ((it.Progress - 0.5f) * cellSize);
                float wob = (it.X * 7 + it.Z * 13) % 6.28f;
                pos.y = CellCenter(it.X, it.Z).y + 0.22f + Mathf.Sin(Time.time * 2.2f + wob) * 0.012f;
                go.transform.position = pos;
                go.transform.rotation = transform.rotation
                    * Quaternion.Euler(0f, Time.time * 35f + wob * 57f, 0f);
            }

            // Consumed items → release their pucks back to their shape's pool.
            _gone.Clear();
            foreach (var kv in _pucks)
            {
                bool alive = false;
                for (int i = 0; i < items.Count; i++) if (ReferenceEquals(items[i], kv.Key)) { alive = true; break; }
                if (!alive) _gone.Add(kv.Key);
            }
            foreach (var dead in _gone) ReleasePuck(_pucks[dead], dead);
        }

        private void ReleasePuck(GameObject go, BeltItem item)
        {
            if (go != null)
            {
                string key = _puckPoolKeys.TryGetValue(go, out string k) ? k : "belt_puck_0";
                _puckPoolKeys.Remove(go);
                Ziptide.Core.GamePool.Release(key, go);
            }
            if (item != null) _pucks.Remove(item);
        }

        private static GameObject BuildPuck(int shape)
        {
            var prim = shape == 1 ? PrimitiveType.Cylinder
                     : shape == 2 ? PrimitiveType.Capsule : PrimitiveType.Cube;
            var go = GameObject.CreatePrimitive(prim);
            go.name = "BeltPuck_" + shape;
            var col = go.GetComponent<Collider>();
            if (col != null) Destroy(col);
            go.transform.localScale = shape == 0 ? Vector3.one * 0.24f
                : new Vector3(0.20f, 0.11f, 0.20f); // drums/pods sit squat on the roller
            var r = go.GetComponent<Renderer>();
            if (r != null) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }

        /// <summary>4.1j: the machinery only moves while ore does — rollers spin, depot agitators
        /// churn. A still line reads as jammed/idle at a glance, which is exactly the truth.</summary>
        private void AnimateMachinery()
        {
            if (_lattice.Items.Count == 0) return;
            float rollerDeg = 240f * Time.deltaTime;
            for (int i = _rollers.Count - 1; i >= 0; i--)
            {
                var t = _rollers[i];
                if (t == null) { _rollers.RemoveAt(i); continue; }
                t.Rotate(0f, rollerDeg, 0f, Space.Self);
            }
            float churnDeg = 150f * Time.deltaTime;
            for (int i = _agitators.Count - 1; i >= 0; i--)
            {
                var t = _agitators[i];
                if (t == null) { _agitators.RemoveAt(i); continue; }
                t.Rotate(0f, churnDeg, 0f, Space.Self);
            }
        }

        private void PaySunk()
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return;
            foreach (var c in cells)
            {
                if (c.kind != CellKind.Sink || string.IsNullOrEmpty(c.resourceId)) continue;
                int n = _lattice.DrainSunk(c.resourceId);
                if (n <= 0) continue;
                RewardRouter.Grant(profile, LedgerSource.Factory, c.resourceId, n,
                    reason: "belt_sink", relatedId: "");
                Delivered+=n;
                Debug.Log("ZIPTIDE: BELT_SUNK resource=" + c.resourceId + " n=" + n);
            }
        }
    }

}
