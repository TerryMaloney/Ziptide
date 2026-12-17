using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Ziptide.Core.Verification
{
    /// <summary>
    /// Where a gameplay verification number came from. Only the Measured* kinds can satisfy a
    /// gameplay check (docs/production/gameplay_verification/GAMEPLAY_VERIFICATION_CONTRACT.md);
    /// static analysis and design intent stay explicitly incomplete however good they look.
    /// </summary>
    public enum GameplayEvidenceKind
    {
        /// <summary>What a route card, spec or doc says the level will do. Never counts.</summary>
        DesignIntent = 0,
        /// <summary>A tool read data, code or a scene without playing it. Never counts.</summary>
        StaticAnalysis = 1,
        /// <summary>An EditMode NUnit test drove the real runtime logic (no scene). Counts only for
        /// scenarios whose contract says the logic level is enough.</summary>
        MeasuredEditMode = 2,
        /// <summary>A PlayMode NUnit test drove the built world scene.</summary>
        MeasuredPlayMode = 3,
        /// <summary>Measured on a Quest headset (logcat or capture), with a log.</summary>
        MeasuredHeadset = 4,
    }

    /// <summary>
    /// One gameplay verification record. A fixture fills it and prints <see cref="ToLine"/> into the
    /// NUnit test output; tools/gameplay_verification reads it back out of the result XML and accepts
    /// it only when the test case that printed it passed. Metrics keep their insertion order, so the
    /// same seed and the same code always print the same line (no wall-clock time in here).
    /// </summary>
    public sealed class GameplayEvidence
    {
        public const string Schema = "ziptide.gameplay_evidence/1";
        /// <summary>Line prefix the reader looks for in the test output.</summary>
        public const string LinePrefix = "ZIPTIDE_GV ";

        private readonly List<KeyValuePair<string, string>> _metrics = new List<KeyValuePair<string, string>>();
        private readonly List<KeyValuePair<string, string>> _incomplete = new List<KeyValuePair<string, string>>();
        private readonly List<string> _notes = new List<string>();

        public string ScenarioId { get; }
        public string WorldId { get; }
        public GameplayEvidenceKind Kind { get; }
        public ulong Seed { get; private set; }
        public string Subject { get; private set; } = "";

        public GameplayEvidence(string scenarioId, string worldId, GameplayEvidenceKind kind)
        {
            if (string.IsNullOrWhiteSpace(scenarioId)) throw new ArgumentException("scenarioId is required", nameof(scenarioId));
            if (string.IsNullOrWhiteSpace(worldId)) throw new ArgumentException("worldId is required", nameof(worldId));
            ScenarioId = scenarioId;
            WorldId = worldId;
            Kind = kind;
        }

        /// <summary>The seed the fixture's <see cref="DeterministicRandom"/> started from (0 when unseeded).</summary>
        public GameplayEvidence WithSeed(ulong seed) { Seed = seed; return this; }

        /// <summary>The real thing measured, e.g. an asset path or a runtime type name.</summary>
        public GameplayEvidence About(string subject) { Subject = subject ?? ""; return this; }

        public GameplayEvidence Metric(string name, int value) => Put(name, value.ToString(CultureInfo.InvariantCulture));
        public GameplayEvidence Metric(string name, long value) => Put(name, value.ToString(CultureInfo.InvariantCulture));
        public GameplayEvidence Metric(string name, bool value) => Put(name, value ? "true" : "false");

        public GameplayEvidence Metric(string name, double value)
        {
            if (double.IsNaN(value) || double.IsInfinity(value))
                return Incomplete(name, "value was not a finite number");
            return Put(name, value.ToString("R", CultureInfo.InvariantCulture));
        }

        /// <summary>A metric this fixture could not measure, with the reason. It never counts as measured.</summary>
        public GameplayEvidence Incomplete(string name, string reason)
        {
            CheckName(name);
            _incomplete.Add(new KeyValuePair<string, string>(name, string.IsNullOrWhiteSpace(reason) ? "no reason given" : reason));
            return this;
        }

        public GameplayEvidence Note(string note)
        {
            if (!string.IsNullOrWhiteSpace(note)) _notes.Add(note);
            return this;
        }

        public int MetricCount => _metrics.Count;

        public bool TryGetMetric(string name, out string jsonValue)
        {
            for (int i = 0; i < _metrics.Count; i++)
                if (_metrics[i].Key == name) { jsonValue = _metrics[i].Value; return true; }
            jsonValue = null;
            return false;
        }

        private GameplayEvidence Put(string name, string jsonLiteral)
        {
            CheckName(name);
            for (int i = 0; i < _metrics.Count; i++)
                if (_metrics[i].Key == name) throw new InvalidOperationException("metric recorded twice: " + name);
            _metrics.Add(new KeyValuePair<string, string>(name, jsonLiteral));
            return this;
        }

        private static void CheckName(string name)
        {
            if (string.IsNullOrEmpty(name)) throw new ArgumentException("metric name is required");
            for (int i = 0; i < name.Length; i++)
            {
                char c = name[i];
                bool ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_';
                if (!ok) throw new ArgumentException("metric names are letters, digits and _ only: " + name);
            }
        }

        public static string KindName(GameplayEvidenceKind kind)
        {
            switch (kind)
            {
                case GameplayEvidenceKind.DesignIntent: return "design_intent";
                case GameplayEvidenceKind.StaticAnalysis: return "static_analysis";
                case GameplayEvidenceKind.MeasuredEditMode: return "measured_editmode";
                case GameplayEvidenceKind.MeasuredPlayMode: return "measured_playmode";
                case GameplayEvidenceKind.MeasuredHeadset: return "measured_headset";
                default: return "unknown";
            }
        }

        /// <summary>One JSON object on one line, deterministic for the same inputs.</summary>
        public string ToJson()
        {
            var sb = new StringBuilder(256);
            sb.Append('{');
            Field(sb, "schema", Schema); sb.Append(',');
            Field(sb, "scenario", ScenarioId); sb.Append(',');
            Field(sb, "world", WorldId); sb.Append(',');
            Field(sb, "kind", KindName(Kind)); sb.Append(',');
            Field(sb, "subject", Subject); sb.Append(',');
            Quote(sb, "seed"); sb.Append(':'); Quote(sb, Seed.ToString(CultureInfo.InvariantCulture)); sb.Append(',');
            Quote(sb, "metrics"); sb.Append(":{");
            for (int i = 0; i < _metrics.Count; i++)
            {
                if (i > 0) sb.Append(',');
                Quote(sb, _metrics[i].Key); sb.Append(':').Append(_metrics[i].Value);
            }
            sb.Append("},");
            Quote(sb, "incomplete"); sb.Append(":{");
            for (int i = 0; i < _incomplete.Count; i++)
            {
                if (i > 0) sb.Append(',');
                Field(sb, _incomplete[i].Key, _incomplete[i].Value);
            }
            sb.Append("},");
            Quote(sb, "notes"); sb.Append(":[");
            for (int i = 0; i < _notes.Count; i++)
            {
                if (i > 0) sb.Append(',');
                Quote(sb, _notes[i]);
            }
            sb.Append("]}");
            return sb.ToString();
        }

        /// <summary>The line a fixture prints into its NUnit output.</summary>
        public string ToLine() => LinePrefix + ToJson();

        private static void Field(StringBuilder sb, string key, string value)
        {
            Quote(sb, key); sb.Append(':'); Quote(sb, value ?? "");
        }

        private static void Quote(StringBuilder sb, string s)
        {
            sb.Append('"');
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20 || c > 0x7e) sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                        else sb.Append(c);
                        break;
                }
            }
            sb.Append('"');
        }
    }
}
