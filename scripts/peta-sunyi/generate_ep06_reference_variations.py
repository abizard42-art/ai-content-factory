#!/usr/bin/env python3
"""Create nine distinct, no-cost editorial framings from the two approved EP06 master images.

This is deterministic image processing, NOT generative AI. It preserves source content and
does not invent scene-specific evidence. Each output changes crop, focal point, tonal grade,
and vignette to avoid repeating the exact same still.
"""
import json
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

CONFIG = Path("episodes/peta-sunyi/taman-festival-studio-3d-ep06.json")
OUTPUT = Path("work/assets")
SIZE = (1920, 1080)

# Focal points are normalized (0..1) and intentionally vary by scene.
# The source alternates according to the approved scene-to-master mapping in the config.
FOCAL_POINTS = [
    (0.50, 0.50),  # 01: full establishing view
    (0.52, 0.28),  # 02: upper facade and Studio 3D sign
    (0.52, 0.62),  # 03: dark stage opening
    (0.48, 0.82),  # 04: empty seats leading toward the stage
    (0.50, 0.56),  # 05: tree trunk and roots
    (0.88, 0.56),  # 06: side wall / edge of the building
    (0.25, 0.78),  # 07: exposed tree roots
    (0.68, 0.30),  # 08: canopy and dark path
    (0.50, 0.50),  # 09: return to the wide Studio 3D view
]
ZOOM = [1.00, 1.65, 1.75, 1.55, 1.25, 1.60, 1.65, 1.50, 1.18]
BRIGHTNESS = [0.88, 0.84, 0.80, 0.78, 0.86, 0.80, 0.78, 0.76, 0.84]
CONTRAST = [1.12, 1.18, 1.24, 1.20, 1.18, 1.25, 1.22, 1.28, 1.30]


def crop_at_focal(image, focal, zoom):
    image = ImageOps.exif_transpose(image).convert("RGB")
    target_ratio = SIZE[0] / SIZE[1]
    width, height = image.size
    crop_w = min(width, int(width / zoom))
    crop_h = min(height, int(height / zoom))
    if crop_w / crop_h > target_ratio:
        crop_w = int(crop_h * target_ratio)
    else:
        crop_h = int(crop_w / target_ratio)
    cx, cy = focal[0] * width, focal[1] * height
    left = max(0, min(width - crop_w, int(cx - crop_w / 2)))
    top = max(0, min(height - crop_h, int(cy - crop_h / 2)))
    crop = image.crop((left, top, left + crop_w, top + crop_h))
    return ImageOps.fit(crop, SIZE, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def vignette(size, strength):
    # Build the radial mask at 1/8 resolution, then upscale smoothly.
    # This avoids tens of millions of Python pixel-loop iterations per episode.
    w, h = size
    scale = 8
    small_w, small_h = max(1, w // scale), max(1, h // scale)
    mask = Image.new("L", (small_w, small_h), 255)
    pixels = mask.load()
    cx, cy = small_w / 2, small_h / 2
    max_dist = (cx * cx + cy * cy) ** 0.5
    for y in range(small_h):
        for x in range(small_w):
            dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / max_dist
            pixels[x, y] = max(0, min(255, int(255 * (1 - strength * dist ** 2))))
    return mask.resize(size, Image.Resampling.BICUBIC)


def apply_grade(image, index):
    image = ImageEnhance.Brightness(image).enhance(BRIGHTNESS[index])
    image = ImageEnhance.Contrast(image).enhance(CONTRAST[index])
    image = ImageEnhance.Color(image).enhance(0.48 if index not in (3, 8) else 0.35)
    # Edge falloff adds texture without adding objects or claims.
    dark = Image.new("RGB", image.size, (8, 10, 12))
    strength = 0.28 + (index % 3) * 0.035
    mask = vignette(image.size, strength)
    return Image.composite(image, dark, mask)


def main():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    scenes = cfg.get("scenes", [])
    if len(scenes) != 9:
        raise SystemExit(f"Expected exactly 9 scenes, found {len(scenes)}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for index, scene in enumerate(scenes):
        source = Path(scene["asset_file"])
        if not source.is_file() or source.stat().st_size == 0:
            raise FileNotFoundError(f"Missing approved master reference: {source}")
        with Image.open(source) as master:
            frame = crop_at_focal(master, FOCAL_POINTS[index], ZOOM[index])
        frame = apply_grade(frame, index)
        target = OUTPUT / f"ep06-scene-{index + 1:02d}.jpg"
        frame.save(target, quality=93, optimize=True)
        print(f"SCENE_VARIATION_OK={index + 1}; source={source.name}; output={target}")
    print("VARIATIONS=9; METHOD=deterministic_crop_and_grade; AI_GENERATION=false")


if __name__ == "__main__":
    main()
