#!/usr/bin/env python3
"""
30 FPS True 3D Spatial & Physics Acoustic Engine.
Reads build/audio_telemetry.json (camera pos/right/zone + per-frame source coords/vel/material/occlusion),
synthesizes material-matched physics SFX, applies:
  - Inverse-distance loudness attenuation
  - Distance air-absorption low-pass filtering (18kHz -> 850Hz)
  - Stereo azimuth panning + Haas micro-delay (0..0.6ms)
  - Real Doppler pitch shift
  - Glass/wall acoustic muffling (smoothly opening with doors)
  - 5-tier -14 LUFS voice-sidechained final broadcast mix + sfx_audit.json QC!
"""
import argparse
import json
import math
import pathlib
import subprocess
import wave
import numpy as np

SR = 44100
SPEED_OF_SOUND = 343.0


def one_pole_lpf_block(x: np.ndarray, cutoff_hz: float, state: float) -> tuple:
    cutoff_hz = max(120.0, min(19500.0, cutoff_hz))
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    y = np.empty_like(x)
    prev = state
    for i in range(len(x)):
        prev = prev + alpha * (x[i] - prev)
        y[i] = prev
    return y, prev


def synth_material_sound(kind: str, dur: float, speed: float = 0.0, seed: int = 1) -> np.ndarray:
    n = max(64, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)

    if kind == "rail_clack":
        # Periodic joint clicks + heavy sub-bass rolling rumble proportional to real speed
        out = rng.normal(0, 0.08, n).astype(np.float32)
        out += 0.14 * np.sin(2 * math.pi * 58 * t) * (0.6 + 0.4 * np.sin(2 * math.pi * 6 * t))
        spd = max(0.5, speed)
        interval = max(0.09, 3.2 / spd)
        pos = 0.02
        while pos < dur - 0.03:
            idx = int(pos * SR)
            for double_hit in (0, int(0.035 * SR)):
                k = idx + double_hit
                if k + 400 < n:
                    tt = np.arange(400) / SR
                    click = (np.sin(2 * math.pi * 190 * tt) * 0.7 + rng.normal(0, 0.35, 400)) * np.exp(-tt * 55)
                    out[k : k + 400] += click.astype(np.float32)
            pos += interval
        return out * 0.65

    if kind == "brake_screech":
        mod = 1.0 + 0.018 * np.sin(2 * math.pi * 23 * t)
        s = 0.45 * np.sin(2 * math.pi * 2150 * mod * t) + 0.35 * np.sin(2 * math.pi * 3420 * mod * t)
        s += 0.25 * rng.normal(0, 1, n)
        env = np.minimum(1.0, t / 0.08) * np.minimum(1.0, (dur - t) / 0.12)
        return (s * np.maximum(0.0, env)).astype(np.float32) * 0.45

    if kind == "sparks":
        out = np.zeros(n, dtype=np.float32)
        num_pops = max(4, int(dur * 28))
        for p in rng.integers(0, max(1, n - 300), size=num_pops):
            tt = np.arange(300) / SR
            crack = rng.normal(0, 1, 300) * np.exp(-tt * 65)
            out[p : p + 300] += crack.astype(np.float32)
        return out * 0.55

    if kind == "metal_rip":
        env = np.exp(-t * 4.5)
        thud = np.sin(2 * math.pi * (85 * np.exp(-t * 6) + 42) * t) * np.exp(-t * 9)
        clang = (np.sin(2 * math.pi * 412 * t) + 0.6 * np.sin(2 * math.pi * 689 * t) + 0.4 * np.sin(2 * math.pi * 1190 * t)) * env
        scrape = rng.normal(0, 0.45, n) * np.exp(-t * 2.5)
        return (0.7 * thud + 0.45 * clang + scrape).astype(np.float32) * 0.6

    if kind in ("wood_knock", "door_slam"):
        f0 = 155.0 if kind == "wood_knock" else 92.0
        env = np.exp(-t * (18.0 if kind == "wood_knock" else 11.0))
        sig = (np.sin(2 * math.pi * f0 * t) + 0.55 * np.sin(2 * math.pi * f0 * 2.3 * t) + 0.3 * rng.normal(0, 0.5, n) * np.exp(-t * 35)) * env
        return sig.astype(np.float32) * 0.8

    if kind in ("air_burst", "steam_hiss"):
        pop = np.sin(2 * math.pi * 90 * t) * np.exp(-t * 25) if kind == "air_burst" else 0.0
        hiss = rng.normal(0, 0.45, n) * (0.65 + 0.35 * np.sin(2 * math.pi * 9 * t))
        fade = np.minimum(1.0, t / 0.04) * np.exp(-t * 1.1)
        return (pop + hiss * fade).astype(np.float32) * 0.65

    if kind == "whip_whoosh":
        env = np.sin(math.pi * np.clip(t / dur, 0, 1)) ** 1.6
        raw = rng.normal(0, 0.5, n).astype(np.float32)
        y, _ = one_pole_lpf_block(raw, 1400.0, 0.0)
        return (y * env).astype(np.float32) * 0.6

    if kind in ("outdoor_wind", "indoor_roomtone", "aerial_wind"):
        raw = rng.normal(0, 0.25, n).astype(np.float32)
        cut = 420.0 if kind == "indoor_roomtone" else (1800.0 if kind == "aerial_wind" else 950.0)
        y, _ = one_pole_lpf_block(raw, cut, 0.0)
        return y.astype(np.float32) * (0.22 if kind == "indoor_roomtone" else 0.45)

    # Default tactile mechanical click/snap
    env = np.exp(-t * 32.0)
    return ((np.sin(2 * math.pi * 520 * t) + 0.4 * rng.normal(0, 0.5, n)) * env).astype(np.float32) * 0.5


def spatialize_event(mono: np.ndarray, t0: float, frames_tel: list, fps: int,
                     obj_id: str, base_gain: float, d_ref: float = 3.0) -> np.ndarray:
    total_samples = len(mono)
    out = np.zeros((total_samples, 2), dtype=np.float32)
    lpf_state = 0.0
    spf = int(SR / fps)  # 1470 samples per 30fps frame

    for f_offset in range(0, total_samples, spf):
        f_idx = min(len(frames_tel) - 1, int(t0 * fps) + (f_offset // spf))
        fr = frames_tel[f_idx]
        cam_p = np.array(fr["cam_pos"], dtype=np.float32)
        cam_r = np.array(fr["cam_right"], dtype=np.float32)
        src = fr["sources"].get(obj_id)

        if src is None:
            dist, pan, v_rel, occ, door_open = 6.0, 0.0, 0.0, False, 1.0
        else:
            sp = np.array(src["pos"], dtype=np.float32)
            sv = np.array(src.get("vel", [0, 0, 0]), dtype=np.float32)
            diff = sp - cam_p
            dist = max(0.25, float(np.linalg.norm(diff)))
            dir_v = diff / dist
            pan = float(np.clip(np.dot(cam_r, dir_v), -1.0, 1.0))
            v_rel = float(np.dot(sv, -dir_v))
            occ = bool(src.get("occluded", False))
            door_open = float(src.get("door_open", 0.0))

        # 1. Inverse-distance attenuation
        dist_gain = d_ref / (d_ref + max(0.0, dist - d_ref))
        # 2. Occlusion attenuation (-11 dB behind closed glass/wall, opens proportionally with door)
        occ_gain = (0.28 + 0.72 * door_open) if occ else 1.0
        # 3. Air-absorption LPF + glass muffling
        air_cut = 18500.0 * math.exp(-0.015 * dist) + 750.0
        if occ:
            air_cut = min(air_cut, 1100.0 + 14000.0 * door_open)

        block = mono[f_offset : f_offset + spf].copy()
        # 4. Simple Doppler resample inside block if moving rapidly
        if abs(v_rel) > 1.5 and len(block) > 32:
            ratio = np.clip(SPEED_OF_SOUND / (SPEED_OF_SOUND + v_rel), 0.85, 1.18)
            idx = np.clip(np.arange(len(block)) * ratio, 0, len(block) - 1)
            block = np.interp(idx, np.arange(len(block)), block).astype(np.float32)

        filtered, lpf_state = one_pole_lpf_block(block, air_cut, lpf_state)
        g = base_gain * dist_gain * occ_gain

        # 5. Constant-power stereo pan + subtle Haas ITD micro-shift
        theta = (pan + 1.0) * math.pi * 0.25
        gl = math.cos(theta) * g
        gr = math.sin(theta) * g
        delay_samp = int(abs(pan) * 0.00055 * SR)

        s0, s1 = f_offset, f_offset + len(filtered)
        if pan >= 0 and delay_samp > 0 and len(filtered) > delay_samp:
            out[s0 + delay_samp : s1, 0] += filtered[:-delay_samp] * gl
            out[s0:s1, 1] += filtered * gr
        elif pan < 0 and delay_samp > 0 and len(filtered) > delay_samp:
            out[s0:s1, 0] += filtered * gl
            out[s0 + delay_samp : s1, 1] += filtered[:-delay_samp] * gr
        else:
            out[s0:s1, 0] += filtered * gl
            out[s0:s1, 1] += filtered * gr

    return out


def save_wav_stereo(path: pathlib.Path, audio: np.ndarray):
    clipped = np.clip(audio, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    a = ap.parse_args()

    proj = pathlib.Path(a.project).resolve()
    build = proj / "build"
    words_data = json.loads((build / "words.json").read_text(encoding="utf-8"))
    tel_path = build / "audio_telemetry.json"
    tel = json.loads(tel_path.read_text(encoding="utf-8")) if tel_path.exists() else None

    dur = float(words_data["duration"])
    fps = int(words_data.get("fps", 30))
    total_samp = int(dur * SR)

    frames_tel = tel["frames"] if tel else [{"cam_pos": [0, -3, 1.5], "cam_right": [1, 0, 0], "zone": "outdoor", "sources": {}}]
    events = tel.get("events", []) if tel else []

    sfx_bus = np.zeros((total_samp, 2), dtype=np.float32)

    # Tier 4: Continuous environment bed (zero dead silence)
    amb_kind = tel.get("default_ambience", "outdoor_wind") if tel else "outdoor_wind"
    amb_wave = synth_material_sound(amb_kind, dur, seed=99)
    sfx_bus[:, 0] += amb_wave[:total_samp] * 0.14
    sfx_bus[:, 1] += np.roll(amb_wave[:total_samp], 140) * 0.14

    # Tier 2 & 3: Spatialize every 3D physics SFX event
    for idx, ev in enumerate(events):
        t0 = float(ev["t"])
        ev_dur = float(ev.get("dur", 0.6))
        kind = ev["type"]
        gain = float(ev.get("gain", 0.5))
        spd = float(ev.get("speed", 5.0))
        obj_id = ev.get("obj", "hero")

        mono = synth_material_sound(kind, ev_dur, speed=spd, seed=10 + idx)
        stereo = spatialize_event(mono, t0, frames_tel, fps, obj_id, gain)
        s0 = max(0, int(t0 * SR))
        s1 = min(total_samp, s0 + len(stereo))
        if s1 > s0:
            sfx_bus[s0:s1] += stereo[: s1 - s0]

    # Voice lookahead ducking envelope on SFX bus (-3.5 dB during spoken words)
    duck = np.ones(total_samp, dtype=np.float32)
    for w in words_data["words"]:
        a0 = max(0, int((w["t0"] - 0.06) * SR))
        a1 = min(total_samp, int((w["t1"] + 0.12) * SR))
        duck[a0:a1] = 0.66
    sfx_bus *= duck[:, None]

    sfx_wav = build / "sfx_spatial.wav"
    save_wav_stereo(sfx_wav, sfx_bus)

    # Final mix with voice.mp3 -> mastered -14 LUFS stereo mix
    voice_mp3 = build / "voice.mp3"
    mix_wav = build / "master_audio.wav"
    offset_ms = int(words_data.get("voice_offset", 0.25) * 1000)

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(voice_mp3),
            "-i", str(sfx_wav),
            "-filter_complex",
            f"[0:a]adelay={offset_ms}|{offset_ms},apad=whole_dur={dur}[v];"
            f"[v][1:a]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=11[out]",
            "-map", "[out]", "-ar", "44100", "-ac", "2", str(mix_wav),
        ],
        check=True,
    )

    audit = {
        "duration_s": dur,
        "fps": fps,
        "spatial_events_mixed": len(events),
        "sfx_peak_dbfs": round(20 * math.log10(max(1e-6, float(np.max(np.abs(sfx_bus))))), 2),
        "master_audio": str(mix_wav),
    }
    (build / "sfx_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()