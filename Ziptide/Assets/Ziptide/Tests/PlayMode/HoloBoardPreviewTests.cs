using System.Collections;
using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Ziptide.Gameplay;

namespace Ziptide.Tests.PlayMode
{
    /// <summary>
    /// The redesigned match board builds cleanly on the holo kit, and (when ZIPTIDE_UI_PREVIEW names a
    /// folder) renders a picture of it for review: one shot idle, one with a tile hovered.
    /// </summary>
    public class HoloBoardPreviewTests
    {
        [UnityTest]
        public IEnumerator MatchBoardBuildsOnTheHoloKit()
        {
            var root = new GameObject("PreviewRoot");
            root.transform.position = new Vector3(1200, 0, 1200);
            var boardGo = new GameObject("ArenaLobbyBoard");
            boardGo.transform.SetParent(root.transform, false);
            boardGo.AddComponent<ArenaLobbyBoard>();
            var camGo = new GameObject("PreviewCam");
            var cam = camGo.AddComponent<Camera>();
            cam.transform.position = new Vector3(1200.6f, 1.45f, 1196.6f);
            cam.transform.LookAt(new Vector3(1200.6f, 1.35f, 1200));
            cam.fieldOfView = 62;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.02f, 0.03f, 0.04f);
            try
            {
                yield return new WaitForSeconds(1.4f); // staggered build-in finishes

                var tiles = boardGo.GetComponentsInChildren<HoloTile>();
                Assert.GreaterOrEqual(tiles.Length, 15, "mode, difficulty, bots and action tiles");
                int selected = 0;
                foreach (var t in tiles) if (t.Selected) selected++;
                Assert.AreEqual(3, selected, "one pick per row is shown selected");
                Assert.IsNotNull(HoloUi.TitleFont, "Orbitron ships in Resources/Fonts");
                Assert.IsNotNull(HoloUi.BodyFont, "Jura ships in Resources/Fonts");
                foreach (var r in boardGo.GetComponentsInChildren<Renderer>())
                    if (!(r is MeshRenderer mr && mr.GetComponent<TextMesh>() != null))
                        Assert.AreSame(HoloUi.Material, r.sharedMaterial, "one shared material: " + r.name);

                string dir = System.Environment.GetEnvironmentVariable("ZIPTIDE_UI_PREVIEW");
                if (!string.IsNullOrEmpty(dir))
                {
                    Directory.CreateDirectory(dir);
                    Save(cam, Path.Combine(dir, "match_board_idle.png"));
                    // Fake a hover on GUN GAME to show the lift and the bright rim.
                    var gun = System.Array.Find(tiles, t => t.Title == "GUN GAME");
                    var simple = gun.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
                    simple.hoverEntered.Invoke(new UnityEngine.XR.Interaction.Toolkit.HoverEnterEventArgs());
                    yield return new WaitForSeconds(0.4f);
                    Save(cam, Path.Combine(dir, "match_board_hover.png"));
                }
            }
            finally
            {
                Object.Destroy(root);
                Object.Destroy(camGo);
            }
        }

        private static void Save(Camera cam, string path)
        {
            var rt = new RenderTexture(1920, 1080, 24) { antiAliasing = 4 };
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            tex.Apply();
            File.WriteAllBytes(path, tex.EncodeToPNG());
            cam.targetTexture = null;
            RenderTexture.active = null;
            Object.Destroy(rt);
            Object.Destroy(tex);
            Debug.Log("ZIPTIDE: UI_PREVIEW saved=" + path);
        }
    }
}
