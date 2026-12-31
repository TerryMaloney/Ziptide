import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from reality_map import content, csharp, trace  # noqa: E402

SRC = '''
using X; namespace N {
  // class Fake {}
  [Attr] public sealed class A : MonoBehaviour, IThing<int> {
    public const string S = "class B {"; [SerializeField] private float speed = 2f, lift;
    public event System.Action<int, string> Done;
    public int P { get; set; } = 3; public bool Q => speed > 1f;
    private readonly Dictionary<string, int> map = new Dictionary<string, int> { { "a", 1 } };
    void Awake() { if (Q) { Go<int>(1); } }
    private T Go<T>(T x) where T : struct { return x; }
#if UNITY_EDITOR
    void OnlyEditor() {}
#else
    void OnlyPlayer() {}
#endif
    static readonly (string flag, int n)[] Pairs = { ("a", 1) };
    (int a, int b) Two() { return (1, 2); }
    enum E { One, Two = 5 }
    struct In { public int z; }
  }
}
'''


class Reader(unittest.TestCase):
    def setUp(self):
        self.types = {t.name: t for t in csharp.parse(SRC, "a.cs")}

    def test_types_members_and_player_branches(self):
        self.assertEqual({"A", "E", "In"}, set(self.types))
        a = self.types["A"]
        self.assertEqual(["MonoBehaviour", "IThing"], a.bases)
        self.assertEqual({"S", "speed", "lift", "Done", "P", "Q", "map", "Awake", "Go", "OnlyPlayer", "Pairs", "Two"}, {m.name for m in a.members})
        kinds = {m.name: m.kind for m in a.members}
        self.assertEqual(("event", "property", "method", "field"), (kinds["Done"], kinds["Q"], kinds["Go"], kinds["map"]))
        self.assertEqual({"One", "Two"}, {m.name for m in self.types["E"].members})

    def test_tuple_types_are_not_methods(self):
        kinds = {m.name: m.kind for m in self.types["A"].members}
        self.assertEqual(("field", "method"), (kinds["Pairs"], kinds["Two"]))


GAME = "Ziptide/Assets/Ziptide/Gameplay/Runtime/"
EDITOR = "Ziptide/Assets/Ziptide/Editor/"
PLANTED = {
    GAME + "Boot.cs": """class Boot { [RuntimeInitializeOnLoadMethod] static void Go() { new GameObject("x").AddComponent<Made>(); } }""",
    GAME + "Made.cs": """class Made : MonoBehaviour { IThing thing = new Thing();
        void Update() { FindObjectOfType<OnlyLookedFor>(); thing.Use(); Invoke("ByName", 1f); OnChosen += Chosen; Helper.Live(); }
        void ByName() {} void Chosen() {} void Forgotten() { Helper.OnlyFromDead(); } static event Action OnChosen;
        #if UNITY_EDITOR
        void Tool() { Helper.OnlyInEditor(); }
        #endif
        }""",
    GAME + "Other.cs": """interface IThing { void Use(); } class Thing : IThing { public void Use() {} public void Extra() {} }
        class OnlyLookedFor : MonoBehaviour { void Awake() {} } class ByHook : MonoBehaviour { void Start() { Helper.FromHook(); } }
        class ByBuild : MonoBehaviour { void Start() {} } class ByScene : MonoBehaviour { void Start() {} } class NoOne { public void A() {} }
        static class Helper { public static void Live() {} public static void OnlyFromDead() {} public static void OnlyInEditor() {} public static void FromHook() {} }""",
    EDITOR + "BuildAndroid.cs": "class BuildAndroid { static void PatchAndAudit() { PatcherUtil.EnsureComponent<ByBuild>(go); } }",
    EDITOR + "Hook.cs": "[InitializeOnLoad] static class Hook { static Hook() { EditorSceneManager.sceneSaving += Save; } static void Save() { go.AddComponent<ByHook>(); } }",
}


class Tracer(unittest.TestCase):
    """Unused code planted on purpose, beside code that only looks unused."""

    @classmethod
    def setUpClass(cls):
        cls.code = trace.Code(root=Path("/nowhere"), sources=PLANTED)
        cls.code.saved_components = lambda: {"ByScene": {"a.unity"}}
        cls.doc = trace.report(cls.code)

    def test_finds_only_the_planted_component(self):
        self.assertEqual(["OnlyLookedFor"], self.doc["neverCreated"])

    def test_finds_only_the_planted_class(self):
        self.assertEqual(["NoOne"], self.doc["neverUsed"])

    def test_finds_only_the_planted_methods(self):
        self.assertEqual({"Helper": ["OnlyFromDead", "OnlyInEditor"], "Made": ["Forgotten"], "Thing": ["Extra"]}, self.doc["methodsNeverCalled"])


def pack(i, scene, folder="Worlds", suffix="", needs=()):
    return "%sContent/%s/Packs/%s%s_WorldPack.asset" % (content.A, folder, scene, suffix), {"id": i, "scene": scene, "needs": list(needs), "grants": []}


class Helm(unittest.TestCase):
    def test_rows_are_alphabetical_and_cut_off(self):
        ps = dict([pack("c", "C"), pack("a", "A"), pack("b", "B"), pack("d", "Here"), pack("aa", "A", suffix="Exit"), pack("e", "NotBuilt"), pack("0", "Arena", "Arenas")])
        shown, dropped = content.helm(ps, {"A", "B", "C", "Here", "Arena"}, "Here", rows=2)
        self.assertEqual((["a", "b"], ["c"]), ([p["id"] for p in shown], [p["id"] for p in dropped]))


class Shipped(unittest.TestCase):
    """The claims in the write-up, against the files on this branch."""

    @classmethod
    def setUpClass(cls):
        cls.repo = content.Repo()

    def test_helm_rule_gives_the_lists_saved_in_the_scenes(self):
        ps = content.packs(self.repo)
        ships = [s for s in self.repo.enabled if self.repo.saved(s, "ShipBoardingStation")]
        self.assertEqual(5, len(ships))
        for s in ships:
            saved = [ps[f]["id"] for d in self.repo.saved(s, "ShipBoardingStation") for f in self.repo.linked(d) if f in ps and ps[f]["scene"] != s]
            a, b = content.helm(ps, self.repo.enabled, s)
            self.assertEqual([p["id"] for p in a + b], saved, s)

    def test_copied_rules_still_match_the_code(self):
        ship = self.repo.code[content.A + "Gameplay/Runtime/World/ShipBoardingStation.cs"]
        self.assertIn("shown < %d" % content.ROWS, ship)
        self.assertIn("CompareOrdinal(a.packId, b.packId)", self.repo.code[content.A + "Editor/Patching/CityBuilder.cs"])
        self.assertIn("TravelTo(ZiptideConstants.SceneW000)", self.repo.code[content.A + "Gameplay/Runtime/Player/PlayerMenuRuntime.cs"])

    def test_story_stops_after_w009_and_a_story_only_helm_fixes_it(self):
        story = set(content.story(self.repo))
        self.assertEqual(13, len(story))
        self.assertEqual({"W010_TidalArray", "W011_TheHum", "W012_MarasLastJump"}, story & set(content.travel(self.repo)["missed"]))
        self.assertFalse(story & set(content.travel(self.repo, story_only=True)["missed"]))
        ps = content.packs(self.repo)
        for s in story:
            self.assertLessEqual(len(content.helm(ps, self.repo.enabled, s, rows=99, story_only=True)[0]), content.ROWS)

    def test_line_count_matches_the_build_log(self):
        d = content.lines(self.repo)   # the CI bake logs "RILL line library authored: 159 lines"
        self.assertEqual((159, 0), (d["count"], d["voiced"]))
        unset = {x["needs"] for x in d["neverSetOff"]}
        self.assertTrue({"FIRST_DRONE_DOWN", "FIRST_ZIPTIDE_RIDDEN", "VEX_NOTICED"} <= unset)
        self.assertNotIn("FIRST_HOLSTER", unset)


if __name__ == "__main__":
    unittest.main()
