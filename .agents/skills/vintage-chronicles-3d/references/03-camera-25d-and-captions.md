# 30 FPS Cinematography, Custom Storybook Characters & CapCut Captions

## 1. Strict 30 FPS & Frame Math
- **Locked Frame Rate:** `30 fps`.
- **Zero Banker's Rounding Bug:** Always convert seconds to frames via `math.floor(t * 30) + 1`. Enforce `>= 1` frame gap between opposing ON/OFF keyframes (flashes, sparks, visibility swaps).

## 2. Camera Choreography & Anti-Bug Guards
- **Format:** Locked `9:16` (`1080x1920`), `sensor_fit = 'VERTICAL'`, `sensor_height = 36.0`. Keep hero action inside central horizontal safe zone and above bottom `28%` (UI + caption clearance).
- **Lenses:** `28–35mm` action/chase/environment, `50mm` natural story, `85mm` dramatic mechanical/face close-ups.
- **Camera Never Sleeps:** Continuous smooth tracking chases, crane reveals, whip-pans (`8–18 frames` with `180°` shutter `motion_blur_shutter = 0.5`), and Move-Hold glides (`20–25 frames` Bezier ease-in-out).
- **Physics-Matched Camera Shake:** High-frequency rumble during high speed, spring jolt on crashes, calm `0.3mm` breathing when still.
- **Dense Splines (`every 0.5–1.0s`):** Never use only 2 keyframes on long tracking shots (prevents camera swinging into empty grass/walls).
- **2.5D Card Overhead Pitch Guard:** Never tilt camera steeper than **`58°` downward** over flat 2.5D character cutouts (prevents characters turning into 2mm slivers).
- **Dynamic DOF & Line-Art Order:** Lock `FocusTarget` Empty (`f/2.8–5.6`). Render Grease Pencil Line Art cleanly so background DOF blur never smears character ink outlines.

## 3. Custom Story-Matched Characters (New Characters Every Video!)
Never reuse the exact same protagonist across different videos. Every story casts bespoke roles matching its era and setting (1890s railroad crew, Victorian lighthouse keepers, 1920s factory inspectors, harbor pilots):
- **Proportion & Style (Matching Reference Artwork):** `~4.8 – 5.5` heads tall, layered tailored coats/suits/uniforms/helmets/vests, expressive inked eyebrows/mustaches/eyes, crisp dark outer ink line, real 3D cast shadows (`shadow_visibility = True`).
- **Option A — Custom Art Plug-In (`characters/<char_id>/character.json`):** Drop custom pose/expression PNG sheets (`idle, shock, effort, smirk, worried, blink`) with real-world `height_m` (default `1.70m`) and automatic `2.5mm` paper depth + sticker/ink rim.
- **Option B — Procedural Storybook Character Generator (`cine3d_lib.create_storybook_character`):** Generates custom-colored, multi-expression inked character planes/rigs with detachable hats/props (`tumbling 3D physics`) and articulated arms/head pivots!

## 4. Clean CapCut-Style Captions (`captions_render.py`)
- **1–3 Words Per Beat ONLY** (max ~16 characters per chunk — never full-sentence blocks).
- **Typography:** Heavy **Montserrat ExtraBold / Bold** (pure white `#FFFFFF`, crisp `3.2px` black outline `#000000`, subtle soft shadow, active spoken word highlighted subtly in warm cream-gold `#FFE082`).
- **3-Frame Spring Pop Animation (`30 fps`):** Enters `0.10 s` (`scale 86% -> 105% -> 100%`).
- **Placement:** Centered cleanly around `Y = 72%` (`MarginV = 500` on `1920px` height) — completely clear of YouTube Shorts/Reels title text and right-side icons.