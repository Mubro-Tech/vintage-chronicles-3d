#!/usr/bin/env python3
"""
Storybook Inked Character Asset Engine.
- Mode 1: Loads user's custom drop-in PNG sprites from characters/<name>/character.json
- Mode 2: Procedurally draws unique era-tailored, inked ~5-head storybook characters
          (suits, trench coats, overalls, ties, hats, mustaches, 6 facial expressions)
          matching the vintage railway illustration style — never reusing the same cast!
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw


def load_custom_character(char_dir: Path) -> dict:
    meta = json.loads((char_dir / "character.json").read_text(encoding="utf-8"))
    poses = {}
    for key, rel_path in meta.get("expressions", {}).items():
        p = char_dir / rel_path
        if p.exists():
            poses[key] = str(p.resolve())
    return {
        "name": meta.get("name", char_dir.name),
        "height_m": float(meta.get("height_m", 1.70)),
        "expressions": poses,
        "hat_png": str((char_dir / meta["hat_png"]).resolve()) if meta.get("hat_png") else None,
    }


def draw_storybook_character(
    char_id: str,
    out_dir: Path,
    coat_color=(72, 122, 168),
    pants_color=(85, 118, 152),
    tie_color=(188, 44, 38),
    hair_color=(232, 232, 236),
    skin_color=(244, 214, 192),
    mustache=True,
    hat_style="bowler",
    hat_color=(196, 178, 146),
    expression="neutral",
) -> str:
    """Renders a crisp inked 512x1024 RGBA storybook cutout character sprite."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{char_id}_{expression}.png"
    W, H = 512, 1024
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = (26, 26, 32, 255)
    lw = 7

    # Boots (dark grounded leather, never #000000)
    boot = (42, 40, 44, 255)
    d.rounded_rectangle([168, 922, 238, 976], radius=18, fill=boot, outline=ink, width=lw)
    d.rounded_rectangle([274, 922, 344, 976], radius=18, fill=boot, outline=ink, width=lw)

    # Trousers (5-head classic proportions)
    d.polygon([(180, 680), (245, 680), (235, 930), (178, 930)], fill=pants_color + (255,), outline=ink, width=lw)
    d.polygon([(267, 680), (332, 680), (334, 930), (277, 930)], fill=pants_color + (255,), outline=ink, width=lw)

    # Tailored Coat / Jacket + Lapels + Shirt + Tie
    d.rounded_rectangle([146, 355, 366, 705], radius=48, fill=coat_color + (255,), outline=ink, width=lw)
    d.polygon([(216, 360), (296, 360), (256, 515)], fill=(246, 244, 238, 255), outline=ink, width=5)
    d.polygon([(248, 378), (264, 378), (272, 488), (256, 510), (240, 488)], fill=tie_color + (255,), outline=ink, width=4)
    # Coat buttons & pocket flap
    for by in (535, 595):
        d.ellipse([249, by, 263, by + 14], fill=(45, 45, 52, 255), outline=ink, width=3)
    d.line([(295, 585), (345, 585)], fill=ink, width=5)

    # Sleeves & Hands
    d.rounded_rectangle([112, 382, 166, 625], radius=24, fill=coat_color + (255,), outline=ink, width=lw)
    d.rounded_rectangle([346, 382, 400, 625], radius=24, fill=coat_color + (255,), outline=ink, width=lw)
    d.ellipse([116, 608, 162, 662], fill=skin_color + (255,), outline=ink, width=lw)
    d.ellipse([350, 608, 396, 662], fill=skin_color + (255,), outline=ink, width=lw)

    # Ears + Expressive Storybook Head
    d.ellipse([160, 212, 195, 268], fill=skin_color + (255,), outline=ink, width=lw)
    d.ellipse([317, 212, 352, 268], fill=skin_color + (255,), outline=ink, width=lw)
    d.rounded_rectangle([178, 138, 334, 352], radius=70, fill=skin_color + (255,), outline=ink, width=lw)

    # Side hair tufts
    d.chord([154, 152, 206, 232], start=90, end=290, fill=hair_color + (255,), outline=ink, width=5)
    d.chord([306, 152, 358, 232], start=250, end=90, fill=hair_color + (255,), outline=ink, width=5)

    # Rosy storybook cheeks
    d.ellipse([194, 248, 224, 270], fill=(235, 146, 136, 175))
    d.ellipse([288, 248, 318, 270], fill=(235, 146, 136, 175))

    # Eyes & Brows by expression
    if expression == "blink":
        d.line([(208, 224), (240, 224)], fill=ink, width=6)
        d.line([(272, 224), (304, 224)], fill=ink, width=6)
    elif expression == "shock":
        d.ellipse([204, 198, 244, 244], fill=(255, 255, 255, 255), outline=ink, width=5)
        d.ellipse([268, 198, 308, 244], fill=(255, 255, 255, 255), outline=ink, width=5)
        d.ellipse([220, 216, 230, 226], fill=ink)
        d.ellipse([284, 216, 294, 226], fill=ink)
        d.arc([200, 174, 248, 204], 190, 350, fill=hair_color + (255,), width=9)
        d.arc([264, 174, 312, 204], 190, 350, fill=hair_color + (255,), width=9)
    else:
        d.ellipse([210, 206, 238, 236], fill=(255, 255, 255, 255), outline=ink, width=4)
        d.ellipse([274, 206, 302, 236], fill=(255, 255, 255, 255), outline=ink, width=4)
        d.ellipse([221, 215, 231, 227], fill=ink)
        d.ellipse([285, 215, 295, 227], fill=ink)
        tilt = 10 if expression in ("worried", "effort") else 0
        d.line([(202, 196 + tilt), (242, 194 - tilt)], fill=ink, width=7)
        d.line([(270, 194 - tilt), (310, 196 + tilt)], fill=ink, width=7)

    # Classic Nose
    d.arc([242, 222, 272, 266], 290, 130, fill=ink, width=5)

    # Mouth + Mustache
    if expression == "shock":
        d.ellipse([240, 290, 272, 326], fill=(82, 30, 30, 255), outline=ink, width=5)
    elif expression == "smirk":
        d.arc([226, 282, 286, 314], 10, 160, fill=ink, width=6)
    elif expression == "effort":
        d.rounded_rectangle([226, 288, 286, 312], radius=8, fill=(252, 252, 252, 255), outline=ink, width=5)
    else:
        d.line([(236, 298), (276, 298)], fill=ink, width=6)

    if mustache:
        d.chord([204, 264, 258, 302], 170, 360, fill=hair_color + (255,), outline=ink, width=5)
        d.chord([254, 264, 308, 302], 180, 10, fill=hair_color + (255,), outline=ink, width=5)

    # Era Hat (unless hat_style == "none")
    if hat_style == "bowler":
        d.ellipse([178, 72, 334, 158], fill=hat_color + (255,), outline=ink, width=lw)
        d.rounded_rectangle([146, 126, 366, 150], radius=12, fill=hat_color + (255,), outline=ink, width=lw)
    elif hat_style == "cap":
        d.chord([174, 86, 338, 178], 180, 360, fill=hat_color + (255,), outline=ink, width=lw)
        d.rounded_rectangle([162, 132, 355, 154], radius=10, fill=hat_color + (255,), outline=ink, width=lw)

    img.save(out_path)
    return str(out_path)


def build_character_set(char_id: str, out_dir: Path, **style_kwargs) -> dict:
    exprs = {}
    for ex in ("neutral", "shock", "effort", "smirk", "worried", "blink"):
        exprs[ex] = draw_storybook_character(char_id, out_dir, expression=ex, **style_kwargs)
    return {"name": char_id, "height_m": 1.70, "expressions": exprs}