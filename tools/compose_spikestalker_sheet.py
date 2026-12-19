from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"C:\Ziptide-gpt\Ziptide\Assets\Ziptide\Art\Generated\SpikeStalker_Bot")
PANELS_DIR = OUT_DIR / "_preview_panels"
SHEET_PATH = OUT_DIR / "preview_sheet.png"


def main() -> None:
    cw, ch, hdr, pad = 760, 560, 34, 14
    sheet = Image.new("RGB", (pad + 3 * (cw + pad), 66 + 2 * (ch + hdr + pad)), (12, 15, 20))
    draw = ImageDraw.Draw(sheet)
    try:
        font_lg = ImageFont.truetype("arialbd.ttf", 24)
        font_sm = ImageFont.truetype("arialbd.ttf", 16)
    except OSError:
        font_lg = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    draw.text((pad, 18), "SPIKESTALKER_BOT & SPIKEPROJECTILE — Stage 5 Verification Sheet (1 Shared URP Material)", fill=(235, 242, 248), font=font_lg)
    panels = [
        ("1. Front (+Z) vs 1.8m Human Scale (2.15m / 2.65m)", PANELS_DIR / "p1_front.png"),
        ("2. Side (+X) Digitigrade Legs & ~40 deg Dorsal Spike", PANELS_DIR / "p2_side.png"),
        ("3. Rear (-Z) Backpack, Conduit & Spine Blade", PANELS_DIR / "p3_rear.png"),
        ("4. Right-Arm Pointing & Firing Pose + Projectile", PANELS_DIR / "p4_firing_pose.png"),
        ("5. Overheated Red-Heat Hit Reaction State", PANELS_DIR / "p5_overheated.png"),
        ("6. Wireframe + 24 Bones (Yellow) + ANCHOR (Cyan) + COL (Green)", PANELS_DIR / "p6_rig_overlay.png"),
    ]
    for idx, (lbl, pth) in enumerate(panels):
        r, c = divmod(idx, 3)
        x0 = pad + c * (cw + pad)
        y0 = 60 + r * (ch + hdr + pad)
        draw.rectangle([x0, y0, x0 + cw, y0 + hdr], fill=(26, 34, 44))
        draw.text((x0 + 10, y0 + 8), lbl, fill=(240, 240, 240), font=font_sm)
        im = Image.open(pth).convert("RGB")
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0 + (cw - im.width) // 2, y0 + hdr + (ch - im.height) // 2))
        draw.rectangle([x0, y0 + hdr, x0 + cw, y0 + hdr + ch], outline=(58, 70, 84))
    sheet.save(SHEET_PATH)
    print(f"Wrote {SHEET_PATH}")


if __name__ == "__main__":
    main()
