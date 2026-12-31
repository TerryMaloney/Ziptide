"""Family saves: a synthetic, in-memory model of the save path on `main`, beside a proposed design.

CurrentStore/CurrentGame mirror SaveFileStore.cs, SaveSystem.cs and HomeHubRuntime.cs as read at
main cceb567. ProposedStore/ProposedGame are a PROPOSAL for the save lane, not shipped behaviour.
There is no real file access in this module, on purpose.
"""
import json
import random


class Crash(Exception):
    """The process died here."""


class Unreadable(Exception):
    """The file exists but could not be opened this time (a lock, an I/O error)."""


class MemFS:
    """An in-memory folder that can die before, or halfway through, any single operation."""

    def __init__(self):
        self.files, self.ops, self.die_at, self.half, self.unreadable = {}, 0, None, False, set()

    def _op(self, partial=None):
        self.ops += 1
        if self.die_at is not None and self.ops == self.die_at:
            if self.half and partial:
                partial()
            raise Crash()

    def arm(self, op_from_now, half=False):
        self.die_at, self.half = self.ops + op_from_now, half

    def disarm(self):
        self.die_at = None

    def exists(self, p):
        return p in self.files

    def read(self, p):
        if p in self.unreadable:
            raise Unreadable(p)
        return self.files.get(p)

    def write(self, p, text):
        self._op(lambda: self.files.__setitem__(p, text[: len(text) // 2]))
        self.files[p] = text

    def move(self, a, b):
        self._op()
        self.files[b] = self.files.pop(a)

    def delete(self, p):
        self._op()
        self.files.pop(p, None)

    def replace(self, tmp, main, bak, mode):
        """File.Replace. Which of the two native shapes a Quest build has is NOT known here."""
        if mode == "atomic":
            self._op()
            self.files[bak] = self.files[main]
            self.files[main] = self.files.pop(tmp)
        else:  # "two_step": main -> bak, then tmp -> main, with a gap between them
            self._op()
            self.files[bak] = self.files.pop(main)
            self._op()
            self.files[main] = self.files.pop(tmp)


def new_profile(owner):
    return {"playerId": owner, "displayName": "Cal", "step": 0, "scrap": 0, "flags": [], "receipts": []}


def dump(p):
    return json.dumps(p, sort_keys=True)


def parse(text):
    try:
        p = json.loads(text)
        return p if isinstance(p, dict) and p.get("playerId") else None
    except (TypeError, ValueError):
        return None


FS_MODES = ("atomic", "two_step", "fallback")


class CurrentStore:
    """SaveFileStore.cs: one main file, one backup generation, .tmp never read back."""

    def __init__(self, fs, mode="atomic", base="profile.json"):
        self.fs, self.mode, self.main = fs, mode, base
        self.bak, self.tmp = base + ".bak", base + ".tmp"

    def _try(self, p):
        try:
            return self.fs.read(p)
        except Unreadable:      # TryRead swallows every exception and returns null
            return None

    def write(self, text):
        self.fs.write(self.tmp, text)
        if not self.fs.exists(self.main):
            self.fs.move(self.tmp, self.main)
        elif self.mode != "fallback":
            self.fs.replace(self.tmp, self.main, self.bak, self.mode)
        else:                   # the PlatformNotSupportedException branch
            if self.fs.exists(self.bak):
                self.fs.delete(self.bak)
            self.fs.move(self.main, self.bak)
            self.fs.move(self.tmp, self.main)

    def read(self):
        for p in (self.main, self.bak):
            got = parse(self._try(p))
            if got:
                return got
        return None


class CurrentGame:
    def __init__(self, fs, mode="atomic"):
        self.fs, self.mode = fs, mode
        self.boot()

    def boot(self):
        self.store = CurrentStore(self.fs, self.mode)
        self.profile = self.store.read() or new_profile("fresh")
        # FirstHourDirector builds its core from whoever loaded at boot and never rebuilds it.
        self.first_hour_done = {f for f in self.profile["flags"] if f.startswith("FH_")}

    def can_continue(self):
        return self.store.read() is not None

    def new_game(self, owner):
        self.profile = new_profile(owner)
        self.save()

    def continue_game(self, owner=None):    # the button cannot say, or ask, whose save it is
        self.profile = self.store.read() or new_profile("fresh")

    def save(self):
        self.store.write(dump(self.profile))
        return True

    def play(self):
        self.profile["step"] += 1

    def recoverable(self, owner):
        """Newest step for `owner` in any file the game itself would ever read."""
        best = None
        for p in (self.store.main, self.store.bak):
            got = parse(self.fs.files.get(p))
            if got and got["playerId"] == owner:
                best = max(best or 0, got["step"])
        return best


class Refused(Exception):
    """The proposed store declined to write. The caller must tell the player."""


class ProposedStore:
    """PROPOSAL. One slot = one owner. Never destroys the last good copy.

    `broken` switches single rules off, so tests can prove each rule is load-bearing.
    """

    def __init__(self, fs, mode="atomic", slot=0, broken=()):
        self.fs, self.mode, self.broken = fs, mode, set(broken)
        # Slot 0 IS today's file, so no migration is needed (FAMILY_PROFILES.md).
        self.main = "profile.json" if slot == 0 else "profile_slot%d.json" % slot
        self.bak, self.tmp = self.main + ".bak", self.main + ".tmp"
        self.quarantine = self.main + ".corrupt"

    def status(self, p):
        if not self.fs.exists(p):
            return "missing", None
        try:
            got = parse(self.fs.read(p))
        except Unreadable:
            return ("missing", None) if "unreadable" in self.broken else ("unreadable", None)
        return ("ok", got) if got else ("corrupt", None)

    def read(self):
        """(state, profile). state: ok | recovered | empty | unreadable | lost"""
        states = []
        # .tmp is never read: it only ever holds a save that was not acknowledged.
        for p in (self.main, self.bak):
            st, got = self.status(p)
            states.append(st)
            if st == "unreadable":
                return "unreadable", None
            if st == "ok":
                return ("ok" if p == self.main else "recovered"), got
        return ("empty" if all(s == "missing" for s in states) else "lost"), None

    def write(self, profile):
        st, held = self.read()
        if st == "unreadable":
            raise Refused("unreadable")
        if st == "lost" and "lost" not in self.broken:
            raise Refused("lost")       # keep the evidence; the player picks another slot
        if held and held["playerId"] != profile["playerId"] and "owner" not in self.broken:
            raise Refused("wrong_owner")
        main_state = self.status(self.main)[0]
        self.fs.write(self.tmp, dump(profile))
        if main_state == "ok":
            if self.mode != "fallback":
                self.fs.replace(self.tmp, self.main, self.bak, self.mode)
            else:
                self.fs.move(self.main, self.bak)   # rename over the top, no delete first
                self.fs.move(self.tmp, self.main)
        else:
            if main_state == "corrupt":
                # Never let a corrupt main replace the only good backup.
                self.fs.move(self.main, self.bak if "demote" in self.broken else self.quarantine)
            self.fs.move(self.tmp, self.main)


class ProposedGame:
    SLOTS = 4

    def __init__(self, fs, mode="atomic", broken=()):
        self.fs, self.mode, self.broken = fs, mode, set(broken)
        self.boot()

    def _store(self, slot):
        return ProposedStore(self.fs, self.mode, slot, self.broken)

    def boot(self):
        self.stores = [self._store(i) for i in range(self.SLOTS)]
        self.slot, self.profile, self.first_hour_done = None, None, set()

    def _activate(self, slot, profile):
        self.slot, self.profile = slot, profile
        self.first_hour_done = {f for f in profile["flags"] if f.startswith("FH_")}

    def new_game(self, owner):
        for i, s in enumerate(self.stores):
            if s.read()[0] == "empty" or "anyslot" in self.broken:
                self._activate(i, new_profile(owner))
                return self.save()
        self.play_guest()       # full: play as guest until a grown-up frees a slot
        return False

    def play_guest(self):
        self._activate(None, new_profile("guest"))

    def continue_game(self, owner):
        for i, s in enumerate(self.stores):
            st, got = s.read()
            if got and got["playerId"] == owner:
                self._activate(i, got)
                return True
        self.play_guest()
        return False

    def save(self):
        if self.slot is None:
            return False        # guest, or nobody chosen yet: never written
        try:
            self.stores[self.slot].write(self.profile)
            return True
        except Refused:
            return False

    def play(self):
        self.profile["step"] += 1

    def recoverable(self, owner):
        best = None
        for s in self.stores:
            for p in (s.main, s.bak):
                got = parse(self.fs.files.get(p))
                if got and got["playerId"] == owner:
                    best = max(best or 0, got["step"])
        return best


GAMES = {"current": CurrentGame, "proposed": ProposedGame}


# -- named scenarios: each returns {"lost": bool, "detail": str} ----------------------------------
def _seeded(kind, mode="atomic", steps=5):
    fs = MemFS()
    g = GAMES[kind](fs, mode)
    g.new_game("A")
    for _ in range(steps):
        g.play()
        g.save()
    return fs, g


def overwrite(kind):
    """A has progress. B presses New Game, then travels once (one autosave)."""
    fs, g = _seeded(kind)
    g.boot()
    g.new_game("B")
    after_new = g.recoverable("A")
    g.play()
    g.save()
    after_travel = g.recoverable("A")
    return {"lost": after_travel is None,
            "detail": "A step after New Game: %s, after the next autosave: %s" % (after_new, after_travel)}


def wrong_player(kind):
    """B played last. A comes back and presses Continue."""
    fs, g = _seeded(kind)
    g.boot()
    g.new_game("B")
    g.boot()
    g.continue_game("A")
    who = g.profile["playerId"]
    return {"lost": who != "A", "detail": "A pressed Continue and was given profile %s" % who}


def corrupt_primary(kind):
    """Main is corrupted; the backup saves the day; then main is corrupted once more."""
    fs, g = _seeded(kind)
    fs.files["profile.json"] = "{broken"
    g.boot()
    g.continue_game("A")
    first = g.profile["step"]
    g.play()
    g.save()
    fs.files["profile.json"] = "{broken again"
    left = g.recoverable("A")
    return {"lost": left is None, "detail": "recovered at step %s; after a second corruption: %s" % (first, left)}


def transient_unreadable(kind):
    """Both files are locked for one boot. The game pauses twice, then the lock clears."""
    fs, g = _seeded(kind)
    fs.unreadable = {"profile.json", "profile.json.bak"}
    g.boot()
    if kind == "proposed":
        g.continue_game("A")
    g.save()
    g.save()
    fs.unreadable = set()
    left = g.recoverable("A")
    return {"lost": left is None, "detail": "A step on disk after the lock cleared: %s" % left}


def interruption(kind):
    """Die at every operation, before it and halfway through it, in every file mode, from a healthy
    main and from a corrupt one. Lost = no copy of A that the game itself would load on next boot."""
    cases, lost, slipped = 0, [], []
    for mode in FS_MODES:
        for start in ("healthy", "corrupt_main"):
            for op in range(1, 8):
                for half in (False, True):
                    fs, g = _seeded(kind, mode)
                    base = 5
                    if start == "corrupt_main":
                        fs.files["profile.json"] = "{broken"
                        g.boot()
                        g.continue_game("A")
                        base = g.profile["step"]
                    g.play()
                    fs.arm(op, half)
                    try:
                        g.save()
                        fs.disarm()
                        continue        # finished before op N: not a crash case
                    except Crash:
                        fs.disarm()
                    cases += 1
                    g.boot()
                    g.continue_game("A")
                    tag = "%s/%s/op%d%s" % (mode, start, op, "/half" if half else "")
                    if g.profile["playerId"] != "A":
                        lost.append(tag)
                    elif g.profile["step"] < base:
                        slipped.append(tag)
    return {"lost": bool(lost), "cases": cases, "lostCases": lost, "slippedCases": slipped,
            "detail": "%d crash points: %d lose the profile, %d load an older step than the last save"
                      % (cases, len(lost), len(slipped))}


def first_hour_leak(kind):
    """A finished the tutorial. B starts a new game in the same session."""
    fs, g = _seeded(kind)
    g.profile["flags"].append("FH_GRAB")
    g.save()
    g.boot()
    g.new_game("B")
    leaked = sorted(g.first_hour_done)
    return {"lost": bool(leaked), "detail": "beats B inherits as already done: %s" % leaked}


def rollback_rewards(kind, receipt=True):
    """Pay once, lose main, fall back to a backup from before the payment, pay again.
    Correct = the profile ends with exactly one payment, because receipt and money share a file."""
    fs, g = _seeded(kind)

    def pay():
        if receipt and "job1" in g.profile["receipts"]:
            return
        g.profile["receipts"].append("job1")
        g.profile["scrap"] += 10
    pay(); pay()
    g.save()
    fs.files["profile.json"] = "{broken"
    g.boot()
    g.continue_game("A")
    rolled = g.profile["scrap"]
    pay(); pay()
    return {"lost": g.profile["scrap"] != 10,
            "detail": "scrap after rollback %d, after replay %d (10 is right)" % (rolled, g.profile["scrap"])}


def cache_reload(receipt):
    """SalvageCacheRuntime: `_opened` lives on the instance, so each scene load pays again."""
    p = new_profile("A")
    for _load in range(3):
        opened = False
        for _press in range(2):
            if opened or (receipt and "cache7" in p["receipts"]):
                continue
            opened = True
            p["scrap"] += 5
            if receipt:
                p["receipts"].append("cache7")
    return {"lost": p["scrap"] != 5, "detail": "3 scene loads paid %d (5 is right)" % p["scrap"]}


def play_mode_test_backup(crash):
    """RecoverySaveFileBackup keeps the developer's save only in memory while the test runs."""
    fs, g = _seeded("current")
    held = dict(fs.files)
    fs.files.clear()
    if not crash:
        fs.files.update(held)
    return {"lost": g.recoverable("A") is None,
            "detail": "editor %s during the test" % ("died" if crash else "survived")}


SCENARIOS = {"overwrite": overwrite, "wrong_player": wrong_player, "corrupt_primary": corrupt_primary,
             "transient_unreadable": transient_unreadable, "interruption": interruption,
             "first_hour_leak": first_hour_leak, "rollback_rewards": rollback_rewards}


# -- seeded fuzz -----------------------------------------------------------------------------------
def fuzz_one(kind, seed, broken=(), steps=40):
    """Random family life, for people who never asked to be erased. Two kinds of failure:
    gone   = no file the game reads holds that player at all
    behind = the player survives, but at an older step than their third-best acknowledged save"""
    r = random.Random(seed)
    fs, mode = MemFS(), r.choice(FS_MODES)
    g = GAMES[kind](fs, mode) if kind == "current" else ProposedGame(fs, mode, broken)
    acked, trace = {}, []

    def ack(ok):
        if ok and g.profile and g.profile["playerId"] in "ABC":
            acked.setdefault(g.profile["playerId"], []).append(g.profile["step"])

    corrupted = False
    for i in range(steps):
        act = r.choices(("play", "new", "cont", "reboot", "crash", "corrupt", "lock", "stray"),
                        (50, 5, 14, 10, 8, 6, 4, 3))[0]
        who = r.choice("ABC")
        trace.append(act + (":" + who if act in ("new", "cont") else ""))
        if act in ("new", "cont"):
            if act == "new" and who not in acked:
                ack(g.new_game(who) is not False)
            elif who in acked:
                g.continue_game(who)
        elif act == "play" and g.profile:
            g.play()
            ack(g.save())
            corrupted = False
        elif act == "stray" and kind == "proposed" and g.slot is not None:
            keep, g.slot = g.slot, r.randrange(g.SLOTS)     # a bug points the save at another slot
            g.save()
            g.slot = keep
        elif act == "reboot":
            g.boot()
        elif act == "crash" and g.profile:
            g.play()
            fs.arm(r.randint(1, 4), r.random() < .5)
            try:
                ack(g.save())
            except Crash:
                g.fs.disarm()
                g.boot()
            fs.disarm()
        elif act == "corrupt" and not corrupted:
            # Fault budget: one bad main per acknowledged save, for an owner with two or more saves.
            mains = [p for p in sorted(fs.files) if p.endswith(".json") and parse(fs.files[p])
                     and len(acked.get(parse(fs.files[p])["playerId"], ())) > 1]
            if mains:
                fs.files[r.choice(mains)] = "{broken"
                corrupted = True
                g.boot()
        elif act == "lock":
            fs.unreadable = set(fs.files)
            g.boot()
            if who not in acked:
                g.new_game(who)         # someone new taps New Game while the files are locked
            for _ in range(2):
                if g.profile:
                    g.save()
            fs.unreadable = set()
            g.boot()
        for p, seen in acked.items():
            have = g.recoverable(p)
            floor = sorted(seen)[-3] if len(seen) > 2 else 0
            if have is None or have < floor:
                return {"kind": "gone" if have is None else "behind", "seed": seed, "mode": mode, "at": i, "who": p, "have": have,
                        "acked": max(seen), "trace": trace[-6:]}
    return None


def fuzz(kind, seeds, broken=()):
    bad = [x for x in (fuzz_one(kind, s, broken) for s in seeds) if x]
    return {"kind": kind, "seeds": len(seeds), "losses": len(bad), "gone": sum(b["kind"] == "gone" for b in bad),
            "behind": sum(b["kind"] == "behind" for b in bad), "examples": bad[:5],
            "lossSeeds": [b["seed"] for b in bad]}


RULES = {"owner": "a slot belongs to one player", "demote": "a corrupt main never becomes the backup",
         "unreadable": "unreadable is not the same as empty",
         "anyslot": "New Game only uses an empty slot"}


def report(n=2000):
    out = {"scenarios": {}, "fuzz": {}, "rulesRemoved": {}}
    for name, fn in SCENARIOS.items():
        out["scenarios"][name] = {k: fn(k) for k in GAMES}
    out["scenarios"]["cache_reload"] = {"current": cache_reload(False), "proposed": cache_reload(True)}
    out["scenarios"]["play_mode_test_backup"] = {
        "current": play_mode_test_backup(True),
        "proposed": {"lost": False, "detail": "point tests at a temporary folder: nothing to back up (by design, not simulated)"}}
    for k in GAMES:
        out["fuzz"][k] = fuzz(k, range(n))
    for rule in list(RULES) + ["owner+anyslot"]:
        got = fuzz("proposed", range(n), rule.split("+"))
        out["rulesRemoved"][rule] = {"rule": " AND ".join(RULES[x] for x in rule.split("+")),
                                     "gone": got["gone"], "behind": got["behind"], "firstSeeds": got["lossSeeds"][:5]}
    return out
