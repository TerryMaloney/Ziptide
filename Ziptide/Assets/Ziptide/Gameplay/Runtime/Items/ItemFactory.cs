using UnityEngine;

using Ziptide.Content;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// Runtime factory for creating items from their itemId.
    /// Mirrors ScenePatcherC0's item creation but works at runtime without Editor APIs.
    /// </summary>
    public static class ItemFactory
    {
        public static GameObject Create(string itemId, Vector3 position)
        {
            if (string.IsNullOrEmpty(itemId)) return null;

            var def = FindDefinition(itemId);
            if (def == null)
            {
                Debug.LogWarning("ZIPTIDE: ITEM_DEF_NOT_FOUND id=" + itemId + " known=[" + KnownIds() + "]");
                return null;
            }

            GameObject built;
            if (def is PistolDefinition pistolDef)
                built = CreatePistol(pistolDef, position);
            else if (def is TaserDartGunDefinition taserDef)
                built = CreateTaserDartGun(taserDef, position);
            else if (def is GravityGunDefinition gravDef)
                built = CreateGravityGun(gravDef, position);
            else if (def is ArenaWeaponDefinition arenaDef)
                built = CreateArenaWeapon(arenaDef, position);
            else if (def is AugmentDefinition augDef)
                built = CreateAugment(augDef, position);
            else if (def is CameraDefinition camDef)
                built = CreateCamera(camDef, position);
            else
                built = CreateGenericItem(def, position);

            // Forge look (art track): definitions carrying a forgeRecipeId swap the primitive body for
            // the generated mesh — a look, never a stat; missing recipe = graceful primitive fallback.
            // A definition with a device-tuned body (visualScale) keeps that size, grip and tip under
            // the forged look; zero visualScale = the recipe's own metres (see ForgeVisualApplier).
            if (built != null && !string.IsNullOrEmpty(def.forgeRecipeId))
                Ziptide.Visuals.ForgeVisualApplier.TryApply(built, def.forgeRecipeId, def.visualScale);

            ApplyEquippedCosmetic(built, itemId);
            // Release polish LAST so its selectExited listener runs after RestorePhysicsOnRelease.
            if (built != null && built.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>() != null)
                built.AddComponent<ReleaseFeel>();
            // Every gun (anything with a Muzzle + grab) gets the aim line (CONTROL_SCHEME "Aim").
            if (built != null && built.transform.Find("Muzzle") != null
                && built.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>() != null)
                built.AddComponent<GunLaserSight>().Init(def.laserSightColor);
            if (built != null)
                Debug.Log("ZIPTIDE: ITEM_SPAWN id=" + itemId + " scale=" + built.transform.localScale.ToString("F3"));
            return built;
        }

        /// <summary>
        /// The GUN grip tilt (ASSET_SWAP_PIPELINE §4): +45° X on the attach transform so the barrel
        /// points where the index finger points, instead of down the controller body (Test Day 1:
        /// "guns aim at whatever angle you picked them up at"). This is an AIM affordance — right for
        /// anything you point-and-fire, wrong for melee (a sword/pike is an extension of the arm, not
        /// a sight line), which is why melee passes a different factory default below.
        /// </summary>
        private static readonly Vector3 GunGripTilt = new Vector3(45f, 0f, 0f);

        /// <summary>
        /// Pose the grip attach transform. Definitions override per item via <c>gripLocalEuler</c>;
        /// zero on the asset means "use <paramref name="factoryDefault"/>" (guns → the +45° aim tilt,
        /// melee → straight along the hand). Decoupling melee from the gun tilt is the fix for the
        /// melee pair being held at a gun's aim angle (Terry: "held differently than guns").
        /// </summary>
        private static void PoseGrip(Transform grip, Vector3 defEuler, Vector3 factoryDefault)
        {
            grip.localRotation = Quaternion.Euler(Vec(defEuler, factoryDefault));
        }

        /// <summary>
        /// The QUARTERS seam (docs/systems/QUARTERS.md): if the profile has a weapon skin equipped for
        /// this itemId (via the pure CosmeticLocker), tint the built weapon with it. A LOOK, never a
        /// stat — colliders/physics untouched, so skins are legal in every mode including PvP. No
        /// cosmetics authored yet → GetEquipped returns null → no-op.
        /// </summary>
        private static void ApplyEquippedCosmetic(GameObject go, string itemId)
        {
            if (go == null) return;
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            string equippedId = Ziptide.Core.CosmeticLocker.GetEquipped(profile, itemId);
            if (string.IsNullOrEmpty(equippedId)) return;

            var cosmetic = Resources.Load<Ziptide.Content.CosmeticDefinition>("Cosmetics/" + equippedId);
            if (cosmetic == null || cosmetic.bodyColor.a <= 0.01f) return;

            Color c = cosmetic.bodyColor;
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (r == null || r.sharedMaterial == null) continue;
                var mat = new Material(r.sharedMaterial);
                if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", c);
                else if (mat.HasProperty("_Color")) mat.SetColor("_Color", c);
                r.sharedMaterial = mat;
            }
            Debug.Log("ZIPTIDE: COSMETIC_APPLIED id=" + equippedId + " item=" + itemId);
        }

        // Holds a static reference to every ItemDefinition we ever resolve. This keeps the
        // ScriptableObject loaded (prevents GC unload) so inventory restore after scene travel
        // can still find it even when the destination scene doesn't reference it directly
        // (fixes ITEM_DEF_NOT_FOUND on travel-restore).
        private static readonly System.Collections.Generic.Dictionary<string, ItemDefinition> _cache
            = new System.Collections.Generic.Dictionary<string, ItemDefinition>();

        private static bool _resourcesPreloaded;

        internal static ItemDefinition FindDefinition(string itemId)
        {
            if (_cache.TryGetValue(itemId, out var cached) && cached != null)
                return cached;

            // CANONICAL PATH — every ItemDefinition asset lives under Resources/Items (enforced by the
            // ItemRegistryConventionTests CI guard). Resources assets are loadable at runtime in ANY
            // scene and survive IL2CPP builds, which fixes ITEM_DEF_NOT_FOUND when restoring a
            // holstered item after the scene it came from has unloaded.
            if (!_resourcesPreloaded)
            {
                _resourcesPreloaded = true;
                foreach (var d in Resources.LoadAll<ItemDefinition>("Items"))
                    if (d != null && !string.IsNullOrEmpty(d.itemId))
                        _cache[d.itemId] = d;
                Debug.Log("ZIPTIDE: ITEM_REGISTRY loaded=" + _cache.Count + " ids=[" + KnownIds() + "]");
                if (_cache.TryGetValue(itemId, out var fromRes) && fromRes != null)
                    return fromRes;
            }

            // LAST-RESORT fallback — only sees definitions something already loaded (a scene reference).
            // Unreliable on device: nothing keeps them loaded after travel. If THIS is what resolves the
            // id, the asset is misplaced — warn so it gets moved under Resources/Items.
            var allDefs = Resources.FindObjectsOfTypeAll<ItemDefinition>();
            foreach (var d in allDefs)
            {
                if (d != null && !string.IsNullOrEmpty(d.itemId))
                    _cache[d.itemId] = d;
            }

            if (_cache.TryGetValue(itemId, out var found) && found != null)
            {
                Debug.LogWarning("ZIPTIDE: ITEM_DEF_OUTSIDE_RESOURCES id=" + itemId +
                                 " (resolved only via the loaded-objects scan — move the asset under a Resources/Items folder or it will fail after travel on device)");
                return found;
            }
            return null;
        }

        // ── Definition-driven visual tuning (zero/clear on the asset = keep the factory default) ──
        private static Vector3 Vec(Vector3 fromDef, Vector3 factoryDefault)
            => fromDef == Vector3.zero ? factoryDefault : fromDef;

        private static Color Col(Color fromDef, Color factoryDefault)
            => fromDef.a <= 0f ? factoryDefault : fromDef;

        private static string KnownIds()
        {
            var sb = new System.Text.StringBuilder();
            foreach (var kv in _cache)
            {
                if (sb.Length > 0) sb.Append(',');
                sb.Append(kv.Key);
            }
            return sb.ToString();
        }

        private static GameObject CreatePistol(PistolDefinition def, Vector3 position)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "Pistol";
            go.transform.position = position;
            go.transform.localScale = Vec(def.visualScale, new Vector3(0.08f, 0.04f, 0.2f));

            ApplyURPColor(go, Col(def.visualColor, new Color(0.3f, 0.3f, 0.35f)));

            var rb = go.AddComponent<Rigidbody>();
            rb.mass = def.mass > 0 ? def.mass : 0.3f;
            rb.useGravity = true;
            rb.isKinematic = false;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.interpolation = RigidbodyInterpolation.Interpolate;

            var grab = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            grab.movementType = UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable.MovementType.VelocityTracking;
            grab.useDynamicAttach = false; // snap to the Grip attach transform so the gun faces forward on grab
            grab.attachEaseInTime = 0f;    // instant snap to the grip, no slow drift toward the hand
            grab.trackPosition = true;
            grab.trackRotation = true;
            grab.retainTransformParent = false;

            var grip = new GameObject("Grip");
            grip.transform.SetParent(go.transform, false);
            grip.transform.localPosition = Vec(def.gripLocalPos, new Vector3(0f, -0.01f, -0.05f));
            PoseGrip(grip.transform, def.gripLocalEuler, GunGripTilt);
            grab.attachTransform = grip.transform;

            var itemRt = go.AddComponent<ItemRuntime>();
            itemRt.Init(def);

            var pistolRt = go.AddComponent<PistolRuntime>();
            pistolRt.Init(def);

            var muzzle = new GameObject("Muzzle");
            muzzle.transform.SetParent(go.transform, false);
            muzzle.transform.localPosition = Vec(def.muzzleLocalPos, new Vector3(0f, 0f, 0.12f));

            RestorePhysicsOnRelease(go, grab);
            return go;
        }

        private static GameObject CreateTaserDartGun(TaserDartGunDefinition def, Vector3 position)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "TaserDartGun";
            go.transform.position = position;
            go.transform.localScale = Vec(def.visualScale, new Vector3(0.07f, 0.06f, 0.25f));

            ApplyURPColor(go, Col(def.visualColor, new Color(0.2f, 0.55f, 0.6f)));

            var rb = go.AddComponent<Rigidbody>();
            rb.mass = def.mass > 0 ? def.mass : 0.4f;
            rb.useGravity = true;
            rb.isKinematic = false;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.interpolation = RigidbodyInterpolation.Interpolate;

            var grab = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            grab.movementType = UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable.MovementType.VelocityTracking;
            grab.useDynamicAttach = false; // snap to the Grip attach transform so the gun faces forward on grab
            grab.attachEaseInTime = 0f;    // instant snap to the grip, no slow drift toward the hand
            grab.trackPosition = true;
            grab.trackRotation = true;
            grab.retainTransformParent = false;

            var grip = new GameObject("Grip");
            grip.transform.SetParent(go.transform, false);
            grip.transform.localPosition = Vec(def.gripLocalPos, new Vector3(0f, -0.01f, -0.06f));
            PoseGrip(grip.transform, def.gripLocalEuler, GunGripTilt);
            grab.attachTransform = grip.transform;

            var itemRt = go.AddComponent<ItemRuntime>();
            itemRt.Init(def);

            go.AddComponent<TaserDartGunRuntime>();

            var muzzle = new GameObject("Muzzle");
            muzzle.transform.SetParent(go.transform, false);
            muzzle.transform.localPosition = Vec(def.muzzleLocalPos, new Vector3(0f, 0f, 0.14f));

            RestorePhysicsOnRelease(go, grab);
            return go;
        }

        /// <summary>FIELD CAMERA — the handheld vista camera. A compact grabbable body with a
        /// forward "Lens" child (NOT "Muzzle", so no laser sight is attached) and a level grip (you
        /// hold a camera up and point it, not gun-tilted). CameraRuntime builds the lens ring +
        /// viewfinder and owns the shutter.</summary>
        private static GameObject CreateCamera(CameraDefinition def, Vector3 position)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "FieldCamera";
            go.transform.position = position;
            go.transform.localScale = Vec(def.visualScale, new Vector3(0.10f, 0.07f, 0.05f));

            ApplyURPColor(go, Col(def.visualColor, new Color(0.16f, 0.17f, 0.19f))); // dark camera body

            var rb = go.AddComponent<Rigidbody>();
            rb.mass = def.mass > 0 ? def.mass : 0.4f;
            rb.useGravity = true;
            rb.isKinematic = false;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.interpolation = RigidbodyInterpolation.Interpolate;

            var grab = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            grab.movementType = UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable.MovementType.VelocityTracking;
            grab.useDynamicAttach = false;
            grab.attachEaseInTime = 0f;
            grab.trackPosition = true;
            grab.trackRotation = true;
            grab.retainTransformParent = false;

            var grip = new GameObject("Grip");
            grip.transform.SetParent(go.transform, false);
            grip.transform.localPosition = Vec(def.gripLocalPos, new Vector3(0f, -0.03f, -0.01f));
            PoseGrip(grip.transform, def.gripLocalEuler, Vector3.zero); // held level — tune on device
            grab.attachTransform = grip.transform;

            var itemRt = go.AddComponent<ItemRuntime>();
            itemRt.Init(def);

            var lens = new GameObject("Lens");
            lens.transform.SetParent(go.transform, false);
            lens.transform.localPosition = new Vector3(0f, 0f, 0.03f); // front face — the shot points +Z

            go.AddComponent<CameraRuntime>();

            RestorePhysicsOnRelease(go, grab);
            return go;
        }

        private static GameObject CreateGravityGun(GravityGunDefinition def, Vector3 position)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "GravityGun";
            go.transform.position = position;
            go.transform.localScale = Vec(def.visualScale, new Vector3(0.08f, 0.07f, 0.22f));

            ApplyURPColor(go, Col(def.visualColor, new Color(0.45f, 0.3f, 0.7f))); // violet default — distinct from the taser

            var rb = go.AddComponent<Rigidbody>();
            rb.mass = def.mass > 0 ? def.mass : 0.45f;
            rb.useGravity = true;
            rb.isKinematic = false;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.interpolation = RigidbodyInterpolation.Interpolate;

            var grab = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            grab.movementType = UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable.MovementType.VelocityTracking;
            grab.useDynamicAttach = false; // snap to the Grip attach transform so it faces forward on grab
            grab.attachEaseInTime = 0f;
            grab.trackPosition = true;
            grab.trackRotation = true;
            grab.retainTransformParent = false;

            var grip = new GameObject("Grip");
            grip.transform.SetParent(go.transform, false);
            grip.transform.localPosition = Vec(def.gripLocalPos, new Vector3(0f, -0.01f, -0.06f));
            PoseGrip(grip.transform, def.gripLocalEuler, GunGripTilt);
            grab.attachTransform = grip.transform;

            var itemRt = go.AddComponent<ItemRuntime>();
            itemRt.Init(def);

            go.AddComponent<GravityGunRuntime>();

            var muzzle = new GameObject("Muzzle");
            muzzle.transform.SetParent(go.transform, false);
            muzzle.transform.localPosition = Vec(def.muzzleLocalPos, new Vector3(0f, 0f, 0.15f));

            RestorePhysicsOnRelease(go, grab);
            return go;
        }

        /// <summary>
        /// On release, force the gun back to a falling rigidbody. A gun pulled out of a holster (which
        /// sets isKinematic=true for transport) is otherwise "restored" by XRGrab to kinematic on
        /// release and FLOATS in mid-air instead of dropping. This listener runs after XRGrab's restore,
        /// so it wins. Safe for holstering: the socket re-sets kinematic right after it grabs the gun.
        /// </summary>
        private static void RestorePhysicsOnRelease(GameObject go, UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable grab)
        {
            if (grab == null) return;
            grab.selectExited.AddListener(_ =>
            {
                var rb = go != null ? go.GetComponent<Rigidbody>() : null;
                if (rb == null) return;
                rb.isKinematic = false;
                rb.useGravity = true;
            });
        }

        /// <summary>The A4 arsenal: one shared gun shell, the kind picks the runtime. Distinct default
        /// silhouettes/colors so each reads at a glance (green net-lobber / amber mallet / magenta prism).</summary>
        private static GameObject CreateArenaWeapon(ArenaWeaponDefinition def, Vector3 position)
        {
            // gripEuler: ranged arena weapons keep the gun aim-tilt (you point-and-fire them); the melee
            // pair does NOT — a blade/pike is an extension of the arm, so each gets its own starting hold
            // (Terry: "the placement and holding is going to be different than guns"). These melee angles
            // are reasoned STARTING defaults — dial the exact feel on-device via ItemDefinition.gripLocalEuler.
            Vector3 scale; Color color; Vector3 grip; Vector3 muzzle; Vector3 gripEuler;
            switch (def.kind)
            {
                case ArenaWeaponKind.SonicThumper:
                    scale = new Vector3(0.09f, 0.09f, 0.34f);        // stubby mallet
                    color = new Color(1f, 0.62f, 0.25f);
                    grip = new Vector3(0f, -0.01f, -0.12f);
                    muzzle = new Vector3(0f, 0f, 0.17f);
                    gripEuler = GunGripTilt;
                    break;
                case ArenaWeaponKind.PrismBeam:
                    scale = new Vector3(0.06f, 0.08f, 0.34f);        // long prism rifle
                    color = new Color(0.85f, 0.35f, 0.9f);
                    grip = new Vector3(0f, -0.02f, -0.10f);
                    muzzle = new Vector3(0f, 0f, 0.18f);
                    gripEuler = GunGripTilt;
                    break;
                case ArenaWeaponKind.BreakerBlade:
                    scale = new Vector3(0.035f, 0.10f, 0.62f);       // flat 1H salvage blade
                    color = new Color(0.55f, 0.85f, 0.95f);
                    grip = new Vector3(0f, -0.02f, -0.24f);
                    muzzle = new Vector3(0f, 0f, 0.31f);             // the tip — the contact point
                    gripEuler = new Vector3(70f, 0f, 0f);            // rides ABOVE the fist — a raised blade, not an aimed barrel
                    break;
                case ArenaWeaponKind.TidePike:
                    scale = new Vector3(0.045f, 0.045f, 1.15f);      // long two-hand-feel shaft
                    color = new Color(0.25f, 0.6f, 0.65f);
                    grip = new Vector3(0f, 0f, -0.38f);
                    muzzle = new Vector3(0f, 0f, 0.58f);             // the point of the thrust
                    gripEuler = new Vector3(30f, 0f, 0f);            // flatter than a gun — the tip LEADS on a straight thrust
                    break;
                default: // StaticNet
                    scale = new Vector3(0.09f, 0.06f, 0.24f);        // wide-mouth lobber
                    color = new Color(0.3f, 0.85f, 0.5f);
                    grip = new Vector3(0f, -0.01f, -0.07f);
                    muzzle = new Vector3(0f, 0.01f, 0.13f);
                    gripEuler = GunGripTilt;
                    break;
            }

            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = def.itemId;
            go.transform.position = position;
            go.transform.localScale = Vec(def.visualScale, scale);
            ApplyURPColor(go, Col(def.visualColor, color));

            var rb = go.AddComponent<Rigidbody>();
            rb.mass = def.mass > 0 ? def.mass : 0.45f;
            rb.useGravity = true;
            rb.isKinematic = false;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.interpolation = RigidbodyInterpolation.Interpolate;

            var grab = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            grab.movementType = UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable.MovementType.VelocityTracking;
            grab.useDynamicAttach = false;
            grab.attachEaseInTime = 0f;
            grab.trackPosition = true;
            grab.trackRotation = true;
            grab.retainTransformParent = false;

            var gripGo = new GameObject("Grip");
            gripGo.transform.SetParent(go.transform, false);
            gripGo.transform.localPosition = Vec(def.gripLocalPos, grip);
            PoseGrip(gripGo.transform, def.gripLocalEuler, gripEuler);
            grab.attachTransform = gripGo.transform;

            var itemRt = go.AddComponent<ItemRuntime>();
            itemRt.Init(def);

            var muzzleGo = new GameObject("Muzzle");
            muzzleGo.transform.SetParent(go.transform, false);
            muzzleGo.transform.localPosition = Vec(def.muzzleLocalPos, muzzle);

            switch (def.kind)
            {
                case ArenaWeaponKind.SonicThumper: go.AddComponent<SonicThumperRuntime>(); break;
                case ArenaWeaponKind.PrismBeam: go.AddComponent<PrismBeamRuntime>(); break;
                case ArenaWeaponKind.BreakerBlade:
                case ArenaWeaponKind.TidePike: go.AddComponent<MeleeWeaponRuntime>(); break;
                default: go.AddComponent<StaticNetGunRuntime>(); break;
            }

            RestorePhysicsOnRelease(go, grab);
            return go;
        }

        /// <summary>A4.5 — an augment gem: a small diamond-read cube you SELECT (not grab-carry) to
        /// equip. Trigger collider + XRSimpleInteractable; AugmentPickupRuntime does the equip.</summary>
        private static GameObject CreateAugment(AugmentDefinition def, Vector3 position)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = def.itemId;
            go.transform.position = position;
            go.transform.rotation = Quaternion.Euler(45f, 45f, 0f);   // the diamond read
            go.transform.localScale = Vec(def.visualScale, Vector3.one * 0.16f);
            ApplyURPColor(go, def.gemColor);
            var col = go.GetComponent<Collider>();
            if (col != null) col.isTrigger = true;
            go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();                   // collider exists first (gotcha #6)
            go.AddComponent<AugmentPickupRuntime>().Init(def);         // no ItemRuntime — a gem is
                                                                       // selected, never grab-carried
            return go;
        }

        private static GameObject CreateGenericItem(ItemDefinition def, Vector3 position)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = def.itemId;
            go.transform.position = position;
            go.transform.localScale = Vec(def.visualScale, Vector3.one * 0.1f);
            if (def.visualColor.a > 0f) ApplyURPColor(go, def.visualColor);

            var rb = go.AddComponent<Rigidbody>();
            rb.mass = def.mass > 0 ? def.mass : 0.5f;
            go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();

            var itemRt = go.AddComponent<ItemRuntime>();
            itemRt.Init(def);

            if (Application.isPlaying) DressRelic(go, def.itemId);
            return go;
        }

        // The grab volume stays unchanged. The two nested rings reappear together in the key.
        private static void DressRelic(GameObject go, string id)
        {
            bool full = id == ArtifactJoinRuntime.KeyItemId;
            bool outer = full || id == ArtifactJoinRuntime.HalfAItemId;
            bool inner = full || id == ArtifactJoinRuntime.HalfBItemId;
            if (!outer && !inner) return;
            var shell = FoundryShell.At(go.transform, Vector3.zero);
            var face = Quaternion.Euler(90, 0, 0);
            var c = Vector3.zero;
            if (outer)
            {
                shell.Lathe(0,c,face,.31f,-.34f,.43f,-.34f,.5f,-.21f,.5f,.21f,.43f,.34f,.31f,.34f);
                shell.Lathe(1,c,face,.33f,.34f,.293f,.25f,.293f,-.25f,.33f,-.34f);
                for (int n=0;n<8;n++)
                {
                    var v = Quaternion.Euler(0,0,n*45)*Vector3.up*.39f;
                    shell.Drum(n%2==0?2:1,v-Vector3.forward*.39f,v+Vector3.forward*.39f,.036f);
                }
            }
            if (inner)
            {
                if (!full) shell.transform.localScale = Vector3.one*1.5f;
                shell.Lathe(1,c,face,0,-.27f,.21f,-.27f,.28f,-.16f,.28f,.16f,.21f,.27f,0,.27f);
                shell.Lathe(2,c,face,0,-.31f,.15f,-.31f,.19f,-.26f,.19f,.26f,.15f,.31f,0,.31f);
            }
            shell.Seal();
            if (shell.GetComponent<MeshRenderer>()) go.GetComponent<MeshRenderer>().enabled = false;
        }

        /// <summary>
        /// Paint a renderer URP-safe. <b>Builds a NEW material every call, and that is deliberate —
        /// do not "optimise" it into a shared cache.</b>
        ///
        /// `PlayerAvatarRig` and `PvpOnlinePresence` both paint with this and then write straight to
        /// `renderer.sharedMaterial` (EnableKeyword + SetColor on `_EmissionColor`). Handing them a
        /// shared instance would make one player's avatar tint recolour every object in the world that
        /// happened to use the same base colour — in multiplayer, silently, and only sometimes.
        ///
        /// EDITOR AUTHORS SHOULD NOT USE THIS. A bake paints thousands of cubes and never mutates a
        /// material afterwards, so the per-call allocation is pure cost: this helper is where the
        /// city's districts each got 44–52 unique materials. Editor patchers use
        /// `PatchMaterials.Paint`, which shares.
        /// </summary>
        public static void ApplyURPColor(GameObject go, Color color)
        {
            var r = go.GetComponent<Renderer>();
            if (r == null) return;
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return;
            var mat = new Material(shader);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
