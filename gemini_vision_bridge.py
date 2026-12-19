import hashlib
import io
import json
import os
import time
from datetime import datetime
from pathlib import Path

import mss
import pygetwindow as gw
from PIL import Image
from google import genai
from google.genai import types

WINDOW_TITLE = "Ziptide Live QA"
REPORT_FILE = Path(__file__).resolve().parent / "ziptide_live_qa.jsonl"
MODEL_ID = "gemini-3.8-flash"

SYSTEM_PROMPT = """
You are a real-time VR QA vision observer watching live gameplay from 'Ziptide' on Meta Quest 3S.
Analyze the attached screenshot and report ONLY actionable visual, spatial, or gameplay anomalies for GPT to fix:
- Geometry clipping, z-fighting, missing/pink shaders, or floating props
- Diegetic UI/HUD overlap, unreadable gauges, or misaligned tool reticles
- Physics glitches, stuck creatures, broken tether/beam endpoints, or lighting artifacts
- Major state transitions (e.g., 'Lock screen active', 'Entered Race scene', 'Equipped sword/repair tool').
If the scene looks clean and nothing changed, output 'OK: Scene clean.' in 5 words or less.
"""


def capture_window_jpeg(title: str) -> tuple[bytes | None, str]:
    windows = gw.getWindowsWithTitle(title)
    if not windows:
        return None, f"Window '{title}' not found"
    win = windows[0]
    if win.isMinimized or win.width <= 0 or win.height <= 0:
        return None, f"Window '{title}' is minimized or zero-size"

    monitor = {
        "top": max(0, win.top + 32),
        "left": max(0, win.left + 8),
        "width": max(100, win.width - 16),
        "height": max(100, win.height - 40),
    }
    with mss.mss() as sct:
        raw = sct.grab(monitor)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
        img = img.resize((960, 540), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        return buf.getvalue(), "OK"


def main():
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client()
    last_hash = None
    print(f"[Bridge] Started {MODEL_ID} watcher -> {REPORT_FILE}")

    while True:
        frame, status = capture_window_jpeg(WINDOW_TITLE)
        if not frame:
            print(f"[Bridge] Waiting: {status}")
            time.sleep(2.0)
            continue

        frame_hash = hashlib.md5(frame).hexdigest()
        if frame_hash == last_hash:
            time.sleep(1.5)
            continue

        try:
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=[
                    types.Part.from_bytes(data=frame, mime_type="image/jpeg"),
                    "Inspect this live Quest 3S frame from Ziptide.",
                ],
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=120,
                    temperature=0.2,
                ),
            )
            last_hash = frame_hash
            obs = (response.text or "").strip()
            if obs:
                entry = {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "observation": obs,
                }
                print(f"[Gemini QA] {entry['timestamp']}: {obs}")
                with open(REPORT_FILE, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
                    f.flush()
        except Exception as exc:
            print(f"[Bridge ERROR] {type(exc).__name__}: {exc}")

        time.sleep(3.0)


if __name__ == "__main__":
    main()
