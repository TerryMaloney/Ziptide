"""Trace what is live. Names are matched generously, so "never reached" means nothing live even mentions it.

Two passes. First the bake: everything the build's PatchAndAudit step can reach, which puts components into scenes.
Then the player's game: start-up hooks, plus every component saved in a scene or prefab, or added by the bake.
Looking for a component (GetComponent, FindObjectOfType) does not create it. That is how unfinished wiring hides.
"""
import re
import subprocess
from collections import defaultdict, deque
from pathlib import Path

from . import csharp

ROOT = Path(__file__).resolve().parents[2]
ASSETS = "Ziptide/Assets/"
RUNTIME = ("Core", "Content", "Gameplay", "Visuals", "Ship", "Multiplayer", "Platform.Quest")
MESSAGES = set("""Awake Start OnEnable OnDisable OnDestroy Update LateUpdate FixedUpdate Reset OnValidate OnTriggerEnter OnTriggerExit
OnTriggerStay OnCollisionEnter OnCollisionExit OnCollisionStay OnApplicationPause OnApplicationQuit OnApplicationFocus OnBecameVisible
OnBecameInvisible OnRenderObject OnGUI OnAudioFilterRead OnTransformChildrenChanged OnTransformParentChanged OnDrawGizmos
OnBeforeSerialize OnAfterDeserialize OnControllerColliderHit OnJointBreak OnParticleCollision OnParticleSystemStopped OnParticleTrigger OnAnimatorIK OnAnimatorMove""".split())
MAKES = re.compile(r"Add|Ensure|Create|Make|Spawn|Attach|Install")
HOOK = "RuntimeInitializeOnLoadMethod"
BUILD_ROOT = ("BuildAndroid", "PatchAndAudit")


def git_files(root, *patterns):
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", *patterns], capture_output=True, check=True).stdout.decode()
    return [f for f in out.split("\0") if f]


def area(path):
    p = path[len(ASSETS):].split("/")
    if p[0] == "ZiptideNet":
        return "Net"
    if p[0] != "Ziptide":
        return "other"
    return "Tests" if "Tests" in p else "Editor" if "Editor" in p else p[1]


class Code:
    def __init__(self, root=ROOT, sources=None):
        """`sources` maps path to text for tests; otherwise the repository's tracked files are read."""
        self.root = root
        if sources is None:
            sources = {f: (root / f).read_text(encoding="utf-8-sig", errors="replace")
                       for f in git_files(root, ASSETS + "Ziptide/*.cs", ASSETS + "ZiptideNet/*.cs")}
        settings = root / "Ziptide/ProjectSettings/ProjectSettings.asset"
        defs = re.search(r"scriptingDefineSymbols:\n\s+Android: (.*)", settings.read_text()) if settings.exists() else None
        defines = set(defs.group(1).split(";")) if defs else set()
        self.sources, self.types = sources, defaultdict(list)
        for f, text in sources.items():
            if area(f) != "Tests":
                for t in csharp.parse(text, f, defines, editor=area(f) == "Editor"):
                    self.types[t.name].append(t)
        self.by_name, self.decl, self.kids = defaultdict(set), defaultdict(list), defaultdict(set)
        for ts in self.types.values():
            for t in ts:
                for b in t.bases:
                    self.kids[b].add(t.name)
                for m in t.members:
                    self.by_name[m.name].add(t.name)
                    self.decl[t.name, m.name].append(m)
        self._bases, self._near = {}, {}
        self.refs = {k: self._refs(ms) for k, ms in self.decl.items()}

    def area_of(self, name):
        return area(self.types[name][0].file)

    def bases(self, name):
        if name not in self._bases:
            self._bases[name] = self._all_bases(name)
        return self._bases[name]

    def near(self, name):
        """Types whose members a bare name inside `name` could mean: itself, its bases, outer types and subclasses."""
        if name in self._near:
            return self._near[name]
        near = {name, *self.bases(name)}
        for ty in self.types.get(name, ()):
            while ty and ty.outer:
                near |= {ty.outer, *self.bases(ty.outer)}
                ty = next(iter(self.types.get(ty.outer, ())), None)
        near |= self.below(name)              # a base's helper may call into its own subclasses only
        self._near[name] = near
        return near

    def below(self, name):
        seen, todo = set(), [name]
        while todo:
            for k in self.kids.get(todo.pop(), ()):
                if k not in seen:
                    seen.add(k)
                    todo.append(k)
        return seen

    def _all_bases(self, name):
        seen, todo = [], [name]
        while todo:
            for t in self.types.get(todo.pop(), ()):
                for b in t.bases:
                    if b not in seen:
                        seen.append(b)
                        todo.append(b)
        return seen

    def is_component(self, name):
        return bool({"MonoBehaviour", "MonoBehaviourPunCallbacks"} & set(self.bases(name))) or any(
            b.startswith("XR") and b not in self.types for b in self.bases(name))

    def is_asset(self, name):
        return "ScriptableObject" in self.bases(name)

    def _refs(self, members):
        """(types made, (type, member) pairs, .member names, bare names, names inside strings)"""
        made, pairs, dotted, bare, strings = set(), set(), set(), set(), set()
        for m in members:
            b = m.body
            for n, (k, v, _) in enumerate(b):
                if k == "s":
                    strings.update(re.findall(r"^[@$]*\"(\w+)\"$", v))
                    if v.lstrip("@$") != v:          # names used inside $"{...}"
                        bare.update(w for x in re.findall(r"{([^{}]*)}", v) for w in re.findall(r"[A-Za-z_]\w*", x))
                        dotted.update(w for x in re.findall(r"{([^{}]*)}", v) for w in re.findall(r"[A-Za-z_]\w*", x))
                if k != "i":
                    continue
                if (v == m.name and m.kind != "method" and not n) or (v == m.name and b[n][2] == m.line and n + 1 < len(b) and n
                                                                       and b[n - 1][1] not in (".", "return", "=", "(", ",")):
                    continue                          # the declaration itself
                before = b[n - 1][1] if n else ""
                if v in self.types:
                    j = n - 1                         # step back over a namespace path
                    while j > 0 and b[j][1] == "." and b[j - 1][0] == "i" and b[j - 1][1] not in self.types:
                        j -= 2
                    lead = b[j][1] if j >= 0 else ""
                    if lead == "new":
                        made.add(v)
                    elif lead == "<" and j > 0 and MAKES.search(b[j - 1][1]):
                        made.add(v)
                    elif lead == "(" and j > 1 and b[j - 1][1] == "typeof":
                        back = [x[1] for x in b[max(0, j - 14):j - 1]]
                        if any(MAKES.search(x) or x == "GameObject" for x in back):
                            made.add(v)
                    if n + 2 < len(b) and b[n + 1][1] == "." and b[n + 2][0] == "i":
                        pairs.add((v, b[n + 2][1]))
                if before in (".", "?."):
                    if n < 2 or b[n - 2][1] not in self.types:
                        dotted.add(v)
                else:
                    bare.add(v)
        return made, pairs, dotted, bare, strings

    def saved_components(self):
        """Scripts attached to anything in an enabled scene, a prefab in Resources, or an asset file."""
        guid = {}
        for f in git_files(self.root, ASSETS + "Ziptide*/**/*.cs.meta"):
            m = re.search(r"guid: (\w+)", (self.root / f).read_text())
            guid[m.group(1)] = Path(f).name[:-8]
        out = defaultdict(set)
        for f in git_files(self.root, ASSETS + "Ziptide/*.unity", ASSETS + "Ziptide/*.prefab", ASSETS + "Ziptide/*.asset"):
            for g in set(re.findall(rb"m_Script: {fileID: 11500000, guid: (\w+)", (self.root / f).read_bytes())):
                g = g.decode()
                if g in guid:
                    out[guid[g]].add(f)
        return out


class Live:
    def __init__(self, code, roots=(), made=(), allow=lambda area: True):
        self.c, self.allow = code, allow
        self.made, self.members, self.why = set(), set(), {}
        self.names, self.queue = defaultdict(set), deque()
        self._waiting = defaultdict(set)
        for t in made:
            self._make(t, "saved in a scene, prefab or asset")
        for k in roots:
            self._reach(k, "root")
        while self.queue:
            self._walk(self.queue.popleft())

    def _family(self, t):
        return [t, *self.c.bases(t)]

    def _make(self, t, why):
        if t in self.made or t not in self.c.types or not self.allow(self.c.area_of(t)):
            return
        self.made.add(t)
        self.why.setdefault(t, why)
        for x in self._family(t):
            for ty in self.c.types.get(x, ()):
                known = {m.name for b in ty.bases for bt in self.c.types.get(b, ()) for m in bt.members}
                outside = [b for b in ty.bases if b not in self.c.types and b not in ("MonoBehaviour", "ScriptableObject")]
                for m in ty.members:
                    starts = m.kind in ("field", "property") and any(b[1] == "=" for b in m.body)
                    if m.name in MESSAGES or m.name == ty.name or starts or "override" in m.mods or m.name in known and m.kind != "field" \
                            or (outside and "public" in m.mods and m.kind != "field"):
                        self._reach((x, m.name), "runs because %s exists" % t, body_only=starts and m.name not in known)
            for n in list(self._waiting.pop(x, ())):
                self._reach((x, n), "called on it")

    def _reach(self, key, why, body_only=False):
        if key not in self.c.decl or not self.allow(self.c.area_of(key[0])):
            return
        tag = (key, body_only)
        if key in self.members or tag in self.why:
            return
        self.why[tag] = why
        if not body_only:
            self.members.add(key)
        self.queue.append(key)

    def _walk(self, key):
        owner = key[0]
        made, pairs, dotted, bare, strings = self.c.refs[key]
        for t in made:
            self._make(t, "made by %s.%s" % key)
        for t, n in pairs:
            for x in self._family(t):
                self._reach((x, n), "%s.%s" % key)
        near = self.c.near(owner)
        for n in bare | strings:
            for x in self.c.by_name.get(n, set()) & near:
                self._reach((x, n), "%s.%s" % key)
        for n in dotted | (strings if owner in self.c.types else set()):
            for x in self.c.by_name.get(n, ()):
                ty = self.c.types[x][0]
                ms = self.c.decl[x, n]
                ext = any(m.name == n and any(b[1] == "this" for b in m.body[:12]) for m in ms)
                if ty.kind in ("struct", "enum") or ext or x in self.made or self.c.below(x) & self.made:
                    self._reach((x, n), "%s.%s" % key)
                else:
                    self._waiting[x].add(n)


def trace(code, saved=None):
    saved = code.saved_components() if saved is None else saved
    hooks = [(m.owner, m.name) for ms in code.decl.values() for m in ms if HOOK in m.attrs and code.area_of(m.owner) != "Editor"]
    hooked = [BUILD_ROOT]                      # editor hooks run by themselves while the build opens and saves scenes
    for ts in code.types.values():
        for t in ts:
            if area(t.file) == "Editor":
                if "InitializeOnLoad" in t.attrs:
                    hooked.append((t.name, t.name))
                if "IProcessSceneWithReport" in t.bases:
                    hooked.append((t.name, "OnProcessScene"))
                hooked += [(t.name, m.name) for m in t.members if "InitializeOnLoadMethod" in m.attrs]
    bake = Live(code, hooked, ())
    placed = {t for t in bake.made if t in code.types and code.area_of(t) != "Editor" and (code.is_component(t) or code.is_asset(t))}
    game = Live(code, hooks, set(saved) | placed, allow=lambda a: a != "Editor")
    return bake, game


def report(code=None):
    """Code the shipped game never uses. Read each one before calling it dead; names are matched generously, not perfectly."""
    code = code or Code()
    bake, game = trace(code)
    runtime = [t for t in code.types if code.area_of(t) not in ("Editor", "other", "Tests")]
    touched = {k[0] for k in game.members} | game.made
    baked = {k[0] for k in bake.members} | bake.made
    parts = [t for t in runtime if code.is_component(t) and "abstract" not in code.types[t][0].mods]
    classes = [t for t in runtime if not code.is_component(t) and code.types[t][0].kind in ("class", "struct")]
    methods = defaultdict(list)
    for (t, n), ms in code.decl.items():
        if t in touched and code.area_of(t) in RUNTIME and ms[0].kind == "method" and n != t and (t, n) not in game.members | bake.members:
            methods[t].append(n)
    return {"components": len(parts), "neverCreated": sorted(t for t in parts if t not in game.made),
            "classes": len(classes), "neverUsed": sorted(t for t in classes if t not in touched | baked),
            "methodsNeverCalled": {t: sorted(v) for t, v in sorted(methods.items())}}
