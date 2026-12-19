#!/usr/bin/env python3
"""Local music / ambience / SFX generation with Stable Audio Open 1.0 (diffusers).

Runs on the local RTX 3060 in the isolated venv at C:\\ZiptideAI\\audio_gen\\venv.
See docs/audio/AUDIO_WORKFLOW.md for setup, prompt recipes and VRAM rules.

Output: 44.1 kHz stereo (or --mono) 16-bit WAV + a JSON sidecar per take that records
the prompt, seed and model (the provenance the licensing flow in
docs/audio/AUDIO_PRODUCTION_MASTER_PLAN.md §9 needs).

Example:
    tools/audio_gen/gen.ps1 --name w001_toxiccity_bed --duration 45 --count 4 --loop ^
        --prompt "Toned-down atmospheric sci-fi background score, deep string drones, ..."
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gc
import json
import re
import sys
import time
from pathlib import Path

MODEL_ID = "stabilityai/stable-audio-open-1.0"
MAX_SECONDS = 47.0  # the model's window (2097152 samples at 44.1 kHz ≈ 47.55 s)
DEFAULT_NEGATIVE = "low quality, muddy, mono, distorted, vocals, singing"
DEFAULT_OUTPUT = Path(r"C:\ZiptideAI\work\audio_gen")
MIN_FREE_VRAM_GB = 6.0  # fp16 pipeline peaks around 4-5 GB on a 47 s take


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate music/ambience/SFX with Stable Audio Open 1.0.")
    p.add_argument("--prompt", required=True, help="Descriptive tags: genre, instruments, tempo, mood, space.")
    p.add_argument("--negative_prompt", default=DEFAULT_NEGATIVE)
    p.add_argument("--duration", type=float, default=30.0, help=f"Seconds of final audio (max {MAX_SECONDS}).")
    p.add_argument("--count", type=int, default=1, help="Number of takes; each gets its own seed.")
    p.add_argument("--seed", type=int, default=None, help="Base seed (take i uses seed+i). Random if omitted.")
    p.add_argument("--loop", action="store_true", help="Crossfade the tail into the head for a seamless loop.")
    p.add_argument("--crossfade", type=float, default=3.0, help="Loop crossfade length in seconds.")
    p.add_argument("--output_dir", type=Path, default=DEFAULT_OUTPUT)
    p.add_argument("--name", default=None, help="Cue id used as the filename stem, e.g. w001_toxiccity_bed.")
    p.add_argument("--steps", type=int, default=100, help="Diffusion steps (100 good, 200 best, 50 draft).")
    p.add_argument("--guidance", type=float, default=7.0, help="CFG scale.")
    p.add_argument("--mono", action="store_true", help="Fold to mono (3D point-source SFX).")
    p.add_argument("--peak_db", type=float, default=-1.0, help="Peak-normalise to this dBFS.")
    p.add_argument("--no_normalize", action="store_true")
    p.add_argument("--force", action="store_true", help="Skip the free-VRAM guard.")
    args = p.parse_args(argv)
    if not 0.5 <= args.duration <= MAX_SECONDS:
        p.error(f"--duration must be between 0.5 and {MAX_SECONDS}")
    if args.count < 1:
        p.error("--count must be >= 1")
    if args.loop and args.crossfade * 2 >= args.duration:
        p.error("--crossfade must be less than half of --duration")
    return args


def slugify(text: str, words: int = 6, max_len: int = 48) -> str:
    tokens = re.findall(r"[a-z0-9]+", text.lower())[:words]
    return ("_".join(tokens) or "audio")[:max_len].strip("_")


def make_loop(audio, sr: int, crossfade_s: float):
    """audio: (samples, channels) float array. Returns a seamless loop of len(audio) - xf samples.

    The last xf samples are blended (equal power) into the first xf, and the tail is dropped,
    so the loop's end runs straight into what was originally the tail's continuation.
    """
    import numpy as np

    xf = int(round(crossfade_s * sr))
    n = audio.shape[0]
    t = np.linspace(0.0, 1.0, xf, endpoint=False)[:, None]
    fade_in = np.sin(t * np.pi / 2)
    fade_out = np.cos(t * np.pi / 2)
    head = audio[:xf] * fade_in + audio[n - xf:] * fade_out
    return np.concatenate([head, audio[xf:n - xf]], axis=0)


def declick(audio, sr: int, ms: float = 15.0):
    import numpy as np

    k = min(int(sr * ms / 1000.0), audio.shape[0] // 2)
    if k > 0:
        ramp = np.linspace(0.0, 1.0, k)[:, None]
        audio[:k] *= ramp
        audio[-k:] *= ramp[::-1]
    return audio


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    import warnings

    import numpy as np
    import soundfile as sf
    import torch

    warnings.filterwarnings("ignore", category=FutureWarning)
    warnings.filterwarnings("ignore", message="Should have t")  # torchsde float-edge noise

    if not torch.cuda.is_available():
        print("ZIPTIDE: AUDIOGEN_FAIL reason=no_cuda (install the CUDA build of torch)", file=sys.stderr)
        return 2

    free_b, total_b = torch.cuda.mem_get_info()
    free_gb, total_gb = free_b / 1024**3, total_b / 1024**3
    print(f"ZIPTIDE: AUDIOGEN_GPU name={torch.cuda.get_device_name(0)} free_gb={free_gb:.1f} total_gb={total_gb:.1f}")
    if free_gb < MIN_FREE_VRAM_GB and not args.force:
        print(f"ZIPTIDE: AUDIOGEN_FAIL reason=low_vram free_gb={free_gb:.1f} need={MIN_FREE_VRAM_GB} "
              "(a build/bake/Hunyuan job is probably using the GPU; wait or pass --force)", file=sys.stderr)
        return 3

    from diffusers import StableAudioPipeline

    # The loop crossfade eats `crossfade` seconds, so generate that much extra (within the window).
    gen_seconds = min(args.duration + (args.crossfade if args.loop else 0.0), MAX_SECONDS)
    if args.loop and gen_seconds - args.crossfade < args.duration:
        print(f"ZIPTIDE: AUDIOGEN_NOTE loop_length={gen_seconds - args.crossfade:.1f}s (window cap)")

    out_dir = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = slugify(args.name, words=12, max_len=64) if args.name else slugify(args.prompt)
    base_seed = args.seed if args.seed is not None else int(torch.randint(0, 2**31 - 1, (1,)).item())

    t_load = time.time()
    pipe = StableAudioPipeline.from_pretrained(MODEL_ID, dtype=torch.float16)
    pipe = pipe.to("cuda")
    pipe.set_progress_bar_config(disable=True)
    sr = int(pipe.vae.sampling_rate)
    print(f"ZIPTIDE: AUDIOGEN_LOADED seconds={time.time() - t_load:.1f} sr={sr}")

    written: list[Path] = []
    try:
        for i in range(args.count):
            seed = base_seed + i
            torch.cuda.reset_peak_memory_stats()
            gen = torch.Generator("cuda").manual_seed(seed)
            t0 = time.time()
            with torch.inference_mode():
                result = pipe(
                    prompt=args.prompt,
                    negative_prompt=args.negative_prompt or None,
                    num_inference_steps=args.steps,
                    guidance_scale=args.guidance,
                    audio_end_in_s=gen_seconds,
                    num_waveforms_per_prompt=1,
                    generator=gen,
                )
            gen_s = time.time() - t0
            peak_gb = torch.cuda.max_memory_allocated() / 1024**3
            audio = result.audios[0].T.float().cpu().numpy()  # (samples, channels)
            del result
            torch.cuda.empty_cache()

            if not np.isfinite(audio).all():
                print(f"ZIPTIDE: AUDIOGEN_FAIL reason=nan_output seed={seed}", file=sys.stderr)
                continue
            if args.loop:
                audio = make_loop(audio, sr, args.crossfade)
            else:
                audio = declick(audio, sr)
            if args.mono:
                audio = audio.mean(axis=1, keepdims=True)
            peak = float(np.max(np.abs(audio))) if audio.size else 0.0
            if not args.no_normalize and peak > 1e-6:
                audio = audio * (10 ** (args.peak_db / 20.0) / peak)
            audio = np.clip(audio, -1.0, 1.0)

            wav = out_dir / f"{stem}_s{seed}{'_loop' if args.loop else ''}.wav"
            sf.write(wav, audio, sr, subtype="PCM_16")
            sidecar = {
                "file": wav.name,
                "prompt": args.prompt,
                "negative_prompt": args.negative_prompt,
                "seed": seed,
                "steps": args.steps,
                "guidance": args.guidance,
                "requested_seconds": args.duration,
                "generated_seconds": gen_seconds,
                "final_seconds": round(audio.shape[0] / sr, 3),
                "loop": args.loop,
                "crossfade_seconds": args.crossfade if args.loop else 0.0,
                "channels": int(audio.shape[1]),
                "sample_rate": sr,
                "peak_db_target": None if args.no_normalize else args.peak_db,
                "model": MODEL_ID,
                "generator": "tools/audio_gen/generate_music.py (diffusers StableAudioPipeline, fp16)",
                "license": "Stability AI Community License (stable-audio-open-1.0); AI-generated original work",
                "created": _dt.datetime.now().isoformat(timespec="seconds"),
                "gpu": torch.cuda.get_device_name(0),
                "generation_seconds": round(gen_s, 1),
                "peak_vram_gb": round(peak_gb, 2),
                "versions": {"torch": torch.__version__, "cuda": torch.version.cuda},
            }
            wav.with_suffix(".json").write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
            written.append(wav)
            print(f"ZIPTIDE: AUDIOGEN_OK file={wav} seconds={sidecar['final_seconds']} "
                  f"gen_s={gen_s:.1f} peak_vram_gb={peak_gb:.2f}")
    finally:
        del pipe
        gc.collect()
        torch.cuda.empty_cache()
        free_after = torch.cuda.mem_get_info()[0] / 1024**3
        print(f"ZIPTIDE: AUDIOGEN_RELEASED allocated_gb={torch.cuda.memory_allocated() / 1024**3:.2f} "
              f"free_gb={free_after:.1f}")

    return 0 if len(written) == args.count else 1


if __name__ == "__main__":
    sys.exit(main())
