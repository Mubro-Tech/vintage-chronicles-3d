# Custom Character Plug-In Guide

To drop in your own custom characters later without changing any code:
1. Create a folder: `characters/<your_character_name>/`
2. Put transparent PNG pose/expression files (`512x1024`) inside it.
3. Add `character.json`:
{
  "name": "StationMaster",
  "height_m": 1.72,
  "expressions": {
    "neutral": "neutral.png",
    "shock": "shock.png",
    "effort": "effort.png",
    "smirk": "smirk.png",
    "worried": "worried.png",
    "blink": "blink.png"
  }
}
4. In `build_scene.py`, pass `custom_dir="characters/StationMaster"` to `create_storybook_character()`.