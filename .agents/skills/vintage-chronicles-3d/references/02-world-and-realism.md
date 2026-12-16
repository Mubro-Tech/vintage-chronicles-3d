# Single Stitched 360° World, Storybook Ink & Material Realism Bible

## 1. One Stitched Continuous 360° World (`1.0 Unit = 1.0 Meter`)
- **Zero Disconnected Sets or Empty Voids:** Build the entire story inside ONE persistent world map with three concentric zones:
  1. **Foreground (`0–15 m`):** Hero stage (brick station, bridge, train cab, shop interior, engine room, lighthouse) + tactile micro-props (pebbles, bolts, grass tufts, puddles, signs).
  2. **Midground (`15–150 m`):** Connected tracks, streets, adjacent buildings, lamp posts, power lines, trees, background traffic/pedestrians.
  3. **Horizon (`150–3,000 m+`):** Rolling hills, distant village/city landmarks (church spire, factory chimneys), river/valley, full 360° sky dome + layered puffy clouds.
- **True Scale Continuity:** `door = 2.10m`, `ceiling = 3.0m`, `char = 1.70m`, `train wheel = 1.0m`, `table = 0.75m`. Never rescale background towns between shots; move the physical camera so perspective naturally enlarges buildings as you approach them.
- **Seamless Interior ↔ Exterior:** Buildings and vehicle cabs have real wall thickness (`0.15–0.28m`), recessed window/door cutouts, interior walls/furniture/mirrors, and transparent glass so cameras can glide smoothly from outdoors indoors and look straight back out at the exact same street/train!
- **World State Persistence:** Broken handles, curled peeled roofs, scattered debris, fallen hats, and updated chalkboards remain altered for all subsequent shots.

## 2. Unified Storybook-Inked + Sunlit PBR Visual Harmony
Matching the vintage railway reference aesthetic:
- **Matching Ink Outlines on World & Characters:** Enable Blender Grease Pencil **Line Art** (`collection` edge contour pass, clean `1.2–2.2px` ink thickness) over **BOTH** buildings/trains/props **and** characters so nothing looks pasted onto a mismatched photo.
- **Unified Same-Side World Lighting:** Lock **ONE Master Key Sun** (`warm afternoon 3800K–5200K`, `angle = 2.2°–3.5°`) + aligned 360° Sky/HDRI in World Space across every shot.
- **Zero Pure `#000000` Black & Cool Shadow Contrast:** Never use pure black `#000000` in materials or crevices. Keep warm golden sunlight balanced against cool sky-blue/indigo bounce shadows (`AgX - Medium High Contrast`).
- **Motivated Practical Lights Only:** Headlamps, strobes, sparks, and vanity bulbs add warm local pools without fighting sun direction.

## 3. Constructibility & Material Micro-Physics
- **Mandatory Bevels:** Every solid mesh gets `BEVEL` (`0.5mm–5mm`) so edges catch sunlit rim highlights.
- **Zero-Gap Grounding + Contact AO:** Snap every prop flush with `snap_to_surface()` (`<= 1mm` tolerance) and multiply `ShaderNodeAmbientOcclusion` (`distance = 0.25m`) into base colors so corners and tires/feet ground visibly.
- **Z-Fighting Prevention:** Offset wall posters/signs/decals at least `>= 1.5mm` off walls.
- **Wood:** Directional grain along planks, individual plank gaps (`1–3mm`), matte-to-satin roughness variation, edge wear.
- **Glass Walls, Windows & Puddles:** `Solidify` real thickness (`6–12mm`), `IOR 1.51`, green-cyan edge `Volume Absorption`, Fresnel grazing reflections, micro-smudge roughness (`0.01–0.05`). Wet puddles (`Roughness = 0.03`) mirror sky clouds & trains.
- **Brick, Plaster & Asphalt:** Recessed mortar/cracks, multi-scale bump stipple, bottom-edge grime gradient (`Z < 0.25m`), weeds sprouting along rail/wall seams.
- **Metal & Machinery:** Brushed roughness maps, bright `Pointiness` edge wear, rivets/bolts/pipes, soot near chimneys.
- **Cloth, Tarp & Foliage:** Wind sway/cloth turbulence (`flags, laundry, coats`), fabric `Sheen` (`0.4–0.7`), `Subsurface Weight` (`0.2–0.35`) on leaves & grass backlit by sun.
- **Air, Dust & Physics VFX:** Floating sunbeam dust motes, settled top dust (`Normal.Z > 0.72`), thin volumetric depth haze (`Density 0.002–0.008`), tangential gravity-obeying sparks, billowing smoke/steam plumes.

## 4. Living Background & Embedded Diagrams
- Always include **>= 2 living background layers** (flying birds, drifting smoke/clouds, distant cars/trains, walking background townsfolk, swaying foliage).
- Explain invisible physics/mechanisms via **in-world translucent X-ray cutaways** inside the machine or **animated blueprints/chalkboards physically sitting on a desk/wall** inside the scene!