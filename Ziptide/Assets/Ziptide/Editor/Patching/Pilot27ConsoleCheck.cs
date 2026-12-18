using UnityEngine;
using Ziptide.Gameplay;
using UnityEditor.SceneManagement;

namespace Ziptide.Editor.Patching
{
    public static class Pilot27ConsoleCheck
    {
        public static void Run()
        {
            if (!Application.isBatchMode) throw new System.InvalidOperationException();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (string mode in new[] { "anchor", "nested", "deck", "berth" })
            {
                var ship = new GameObject("Ship").transform;
                ship.SetPositionAndRotation(new Vector3(12,4,-3), Quaternion.Euler(0,37,0));
                Transform Child(string name, Transform parent, Vector3 local)
                {
                    var t = new GameObject(name).transform;
                    t.SetParent(parent,false);
                    t.localPosition = local;
                    return t;
                }
                Vector3 expected = ship.TransformPoint(-4,0,-3);
                Transform socket = null;
                if (mode != "berth")
                {
                    var deck = Child("CockpitDeck",ship,new Vector3(0,2,0));
                    expected = deck.TransformPoint(-1.05f,.1f,-.15f);
                    if (mode != "deck")
                    {
                        var root = mode == "nested" ? Child("SLV01_Scrapper",ship,Vector3.zero) : ship;
                        socket = Child("CastOffConsole_Anchor",root,new Vector3(2.05f,6,6.95f));
                        socket.localRotation = Quaternion.Euler(0,90,0);
                        expected = socket.position;
                    }
                }
                var runtime = ship.gameObject.AddComponent<ShipCastOffRuntime>();
                typeof(ShipCastOffRuntime).GetMethod("BuildConsole",System.Reflection.BindingFlags.NonPublic |
                    System.Reflection.BindingFlags.Instance).Invoke(runtime,null);
                var result = runtime.ConsoleAnchor;
                if (!result || Vector3.Distance(result.position,expected) > .001f ||
                    (socket && Quaternion.Angle(socket.rotation,result.rotation) > .1f))
                    throw new System.Exception("Console pose failed " + mode);
                Debug.Log("CONSOLE_CHECK pass " + mode);
                Object.DestroyImmediate(result.gameObject);
                Object.DestroyImmediate(ship.gameObject);
            }
            PatchMaterials.CheckPalette();
        }
    }
}
