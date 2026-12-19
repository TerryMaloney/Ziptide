using System;
using System.IO;
using UnityEditor;
using UnityEngine;
namespace Ziptide.Build
{
    // Measure after all generated scenes are saved. Do not fingerprint the stamp itself.
    internal static class PilotFingerprint
    {
        public static string Capture()
        {
            string project=Directory.GetParent(Application.dataPath).FullName;
            string repo=Directory.GetParent(project).FullName;
            string file=Path.Combine(project,"Library","fingerprint-"+Guid.NewGuid().ToString("N")+".json");
            var options=new System.Diagnostics.ProcessStartInfo("python",
                "tools/forge_provenance_gate.py fingerprint --include-ignored Ziptide/Assets --quiet --json-out \""+file+"\"")
            {
                WorkingDirectory=repo,CreateNoWindow=true,UseShellExecute=false
            };
            using(var process=System.Diagnostics.Process.Start(options))
            {
                if(!process.WaitForExit(180000) || process.ExitCode!=0)throw new Exception("Could not fingerprint QA content");
            }
            string hash=JsonUtility.FromJson<Result>(File.ReadAllText(file)).content_fingerprint;
            if(string.IsNullOrEmpty(hash)||!System.Text.RegularExpressions.Regex.IsMatch(hash,"^[0-9a-f]{64}$"))
                throw new Exception("Malformed content fingerprint");
            Debug.Log("ZIPTIDE: QA_INPUTS sha256="+hash+" record="+file);
            return hash;
        }

        [Serializable] private class Result { public string content_fingerprint; }
    }
}