# 30 FPS Spatial & Physics SFX Engineering Bible

Cheap AI sound drops random clips at identical flat volume. Every project MUST export 30 fps 3D spatial telemetry (`build/audio_telemetry.json`) and mix via `audio_engine.py`:

## The 8 Acoustic Laws
1. **3D World Coordinates:** Every sound source tracks `[x, y, z]` and `[vx, vy, vz]` per 30 fps frame—never just a timestamp.
2. **Inverse-Distance Volume:** Loud when camera is 0.5m away; smoothly fades down when crane rises 250m into the sky (`d_ref / (d_ref + max(0, dist - d_ref))`).
3. **Air Absorption Low-Pass Filter:** Real air eats treble over distance (`18,000 Hz` @ 1m -> `4,000 Hz` @ 30m -> `850 Hz` @ 250m).
4. **Stereo Panning + Haas Delay:** Sounds pan dynamically across left/right ears (`dot(cam_right, dir_to_source)`) plus subtle `0–0.6ms` interaural delay so passing trucks/trains physically sweep across headphones.
5. **Doppler Pitch Shift:** High-speed vehicles/objects shift pitch cleanly (`343 / (343 + v_rel)`) as they rush past the lens.
6. **Wall, Glass & Door Acoustic Occlusion:** When raycast hits a wall/glass pane (`wall_occluded`), apply a realistic glass muffle filter (`LPF ~1,100 Hz` + `-10 to -13 dB`), opening smoothly if `door_open` transitions `0.0 -> 1.0`. Switch room tone/reverb between `outdoor`, `indoor_tight`, and `aerial_wind`.
7. **Physics- & Material-Matched Synthesis:**
   - `rail_clack`: impulse cadence driven dynamically by real train velocity (`speed / rail_length`).
   - `metal_rip` / `brake_screech` / `sparks`: FM-modulated steel modes + high-band crackles.
   - `air_burst` / `steam_hiss`: pressure pop + whipping band-passed air noise.
   - `wood_knock` / `door_slam` / `chalk` / `water_splash`: modal body frequencies & bubble pops.
8. **5-Tier Broadcast Mix (`-14 LUFS`, Peak `<= -1.0 dBFS`):**
   - Tier 1: Voiceover (Center, `-14 to -16 LUFS`, generates lookahead ducking envelope from `words.json`)
   - Tier 2: Foreground Hero Foley (`±1 frame` locked)
   - Tier 3: Moving Midground (Panned + Doppler + Distance LPF)
   - Tier 4: Continuous Room Tone / Atmosphere Bed (`50ms` crossfades, zero dead silence)
   - Tier 5: Subtle Underscore Bed (ducked `-6 dB` under speech)