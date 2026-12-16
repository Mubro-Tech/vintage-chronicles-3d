#!/usr/bin/env python3
"""
Imports user recording / ElevenLabs / generated TTS into project:
- Trims leading & trailing silence only (NEVER speeds up or pitch-shifts speech!)
- Extracts exact per-word timing into build/words.json (30 fps compatible)
- Uses offline Parakeet (sherpa-onnx) or faster-whisper fallback.
"""
import argparse
import difflib
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import numpy as np

SR = 16000
HOP = 0.01
MODEL_NAME = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"


def norm(w: str) -> str:
    w = w.lower().replace("’", "'").replace("‘", "'")
    w = re.sub(r"[^a-z0-9']+", "", w)
    return w.strip("'")


def syllables(w: str) -> float:
    w = norm(w)
    if not w:
        return 0.5
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith("le"):
        n -= 1
    return max(1, n)


def read_script(proj: pathlib.Path):
    p = proj / "script.txt"
    if not p.exists():
        return None
    lines = []
    for raw in p.read_text(encoding="utf-8-sig").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        lines.append(re.sub(r"\s+", " ", s))
    return lines or None


def load_audio(path: pathlib.Path, sr=SR) -> np.ndarray:
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
    )
    if r.returncode != 0:
        raise SystemExit(f"ffmpeg could not read {path}:\n{r.stderr.decode(errors='replace')[:400]}")
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def runs(mask):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def speech_mask(x, sr=SR):
    n = int(sr * HOP)
    m = len(x) // n
    if m == 0:
        return np.zeros(0, bool)
    e = np.sqrt(np.mean(x[: m * n].reshape(m, n) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(e)
    ref = np.percentile(db, 95)
    thr = max(ref - 30, np.percentile(db, 10) + 6)
    on = db > thr
    merged = []
    for a, b in runs(on):
        if merged and a - merged[-1][1] <= 12:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    on[:] = False
    for a, b in merged:
        if b - a >= 6:
            on[a:b] = True
    return on


def speech_bounds(path, lead, tail):
    x = load_audio(path)
    L = len(x) / SR
    r = runs(speech_mask(x))
    if not r:
        raise SystemExit(f"No speech detected in {path}")
    s0, s1 = r[0][0] * HOP, r[-1][1] * HOP
    return max(0.0, s0 - lead), min(L, s1 + tail)


def build_voice(files, out: pathlib.Path, lead: float, tail: float, keep: bool, gap=0.25):
    args, fc, labels = ["ffmpeg", "-y", "-v", "error"], [], []
    for k, f in enumerate(files):
        a, b = (0.0, None) if keep else speech_bounds(f, lead, tail)
        args += ["-i", str(f)]
        trim = f"atrim=start={a:.3f}" + (f":end={b:.3f}" if b else "") + ",asetpts=PTS-STARTPTS"
        pad = f",apad=pad_dur={gap}" if k < len(files) - 1 else ""
        fc.append(f"[{k}:a]aformat=sample_rates=44100:channel_layouts=mono,{trim},afade=t=in:d=0.008{pad}[a{k}]")
        labels.append(f"[a{k}]")
    fc.append("".join(labels) + f"concat=n={len(files)}:v=0:a=1[out]")
    r = subprocess.run(
        args + ["-filter_complex", ";".join(fc), "-map", "[out]", "-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "192k", str(out)],
        capture_output=True,
    )
    if r.returncode != 0:
        raise SystemExit("ffmpeg concat failed:\n" + r.stderr.decode(errors="replace")[:500])


def find_parakeet():
    here = pathlib.Path(__file__).resolve().parent.parent
    for c in [os.environ.get("V3D_ASR_MODEL", ""), str(pathlib.Path.home() / "models" / MODEL_NAME), str(here / "models" / MODEL_NAME)]:
        if c and os.path.exists(os.path.join(c, "encoder.int8.onnx")):
            return c
    return None


def asr_parakeet(x, model):
    import sherpa_onnx
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=f"{model}/encoder.int8.onnx",
        decoder=f"{model}/decoder.int8.onnx",
        joiner=f"{model}/joiner.int8.onnx",
        tokens=f"{model}/tokens.txt",
        num_threads=max(1, min(8, os.cpu_count() or 2)),
        model_type="nemo_transducer",
    )
    on = speech_mask(x)
    L = len(x) / SR
    cuts = [0.0]
    t = 0.0
    while L - t > 24:
        lo, hi = int((t + 14) / HOP), int(min(t + 24, L) / HOP)
        pauses = runs(~on[lo:hi])
        if pauses:
            a, b = max(pauses, key=lambda p: p[1] - p[0])
            c = (lo + (a + b) / 2) * HOP
        else:
            c = t + 20
        cuts.append(c)
        t = c
    cuts.append(L)

    words = []
    for a, b in zip(cuts, cuts[1:]):
        st = rec.create_stream()
        st.accept_waveform(SR, x[int(a * SR) : int(b * SR)])
        rec.decode_stream(st)
        r = st.result
        durs = list(getattr(r, "durations", None) or [])
        cur = None
        for k, (tok, ts) in enumerate(zip(r.tokens, r.timestamps)):
            d = durs[k] if k < len(durs) else 0.08
            piece = tok.replace("▁", " ")
            new = piece.startswith(" ") or cur is None
            piece = piece.strip()
            if not piece:
                continue
            if new:
                if not norm(piece):
                    continue
                cur = [piece, a + ts, a + ts + d]
                words.append(cur)
            else:
                cur[0] += piece
                if norm(piece):
                    cur[2] = max(cur[2], a + ts + d)
    return [(w, round(max(0.0, t0 - 0.045), 3), round(t1 - 0.03, 3)) for w, t0, t1 in words]


def align_tokens(tokens, spoken, speech_start=0.0):
    A = [norm(w) for w in tokens]
    B = [norm(w) for w, _, _ in spoken]
    n, m = len(A), len(B)
    cache = {}

    def sim(a, b):
        if a == b:
            return 1.0 if a else 0.0
        if not a or not b:
            return 0.0
        k = (a, b)
        if k not in cache:
            cache[k] = difflib.SequenceMatcher(None, a, b).ratio()
        return cache[k]

    D = np.zeros((n + 1, m + 1))
    P = np.zeros((n + 1, m + 1), np.int8)
    D[1:, 0] = np.arange(1, n + 1)
    P[1:, 0] = 1
    D[0, 1:] = np.arange(1, m + 1)
    P[0, 1:] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            c0 = D[i - 1, j - 1] + 1.6 * (1 - sim(A[i - 1], B[j - 1]))
            c1 = D[i - 1, j] + 1
            c2 = D[i, j - 1] + 1
            if c0 <= c1 and c0 <= c2:
                D[i, j] = c0
                P[i, j] = 0
            elif c1 <= c2:
                D[i, j] = c1
                P[i, j] = 1
            else:
                D[i, j] = c2
                P[i, j] = 2

    mp = [-1] * n
    i, j = n, m
    while i > 0 or j > 0:
        k = P[i, j]
        if i > 0 and j > 0 and k == 0:
            if sim(A[i - 1], B[j - 1]) >= 0.34:
                mp[i - 1] = j - 1
            i -= 1
            j -= 1
        elif i > 0 and (k == 1 or j == 0):
            i -= 1
        else:
            j -= 1

    exact = sum(1 for i in range(n) if mp[i] >= 0 and A[i] == B[mp[i]] and A[i])
    found = sum(1 for i in range(n) if mp[i] >= 0)
    real = max(1, sum(1 for a in A if a))

    t0 = [spoken[mp[i]][1] if mp[i] >= 0 else None for i in range(n)]
    t1 = [spoken[mp[i]][2] if mp[i] >= 0 else None for i in range(n)]
    syl = [syllables(w) for w in tokens]
    end_limit = spoken[-1][2] if spoken else None

    i = 0
    while i < n:
        if t0[i] is not None:
            i += 1
            continue
        j = i
        while j < n and t0[j] is None:
            j += 1
        ta = t1[i - 1] if i > 0 else speech_start
        tb = t0[j] if j < n else ta + 0.24 * sum(syl[i:j]) + 0.05
        if i == 0 and j < n:
            ta = max(speech_start, tb - 0.26 * sum(syl[i:j]) - 0.05)
        tot = sum(syl[i:j])
        acc = 0.0
        for k in range(i, j):
            a = ta + (tb - ta) * acc / tot
            acc += syl[k]
            b = ta + (tb - ta) * acc / tot
            t0[k], t1[k] = a, b
        i = j

    for k in range(n):
        if k:
            t0[k] = max(t0[k], t0[k - 1])
        t1[k] = max(t1[k], t0[k] + 0.05)
        if end_limit is not None:
            t1[k] = min(t1[k], max(end_limit, t0[k] + 0.05))
    return list(zip(t0, t1)), exact / real, found / real


def estimate_times(lines, x):
    on = speech_mask(x)
    r = runs(on)
    if not r:
        raise SystemExit("No speech detected.")
    frames = np.where(on)[0]
    pauses = [(b0 * HOP, a1 * HOP) for (_, b0), (a1, _) in zip(r, r[1:]) if (a1 - b0) * HOP >= 0.15]
    lsyl = [sum(syllables(w) for w in ln.split()) for ln in lines]
    tot = sum(lsyl)
    cum = np.cumsum(lsyl)[:-1] / tot
    expected = [frames[min(len(frames) - 1, int(c * len(frames)))] * HOP for c in cum]
    spans = []
    start = r[0][0] * HOP
    p_idx = 0
    for exp_t in expected:
        chosen = None
        while p_idx < len(pauses) and pauses[p_idx][1] < exp_t - 2.0:
            p_idx += 1
        if p_idx < len(pauses) and abs((pauses[p_idx][0] + pauses[p_idx][1]) / 2 - exp_t) < 2.5:
            chosen = pauses[p_idx]
            p_idx += 1
        end, nxt = chosen if chosen else (max(start + 0.3, exp_t), max(start + 0.3, exp_t))
        spans.append((start, end))
        start = nxt
    spans.append((start, r[-1][1] * HOP))

    t0, t1 = [], []
    for ln, (a, b) in zip(lines, spans):
        toks = ln.split()
        fr = frames[(frames * HOP >= a - 1e-6) & (frames * HOP <= b + 1e-6)]
        if not len(fr):
            fr = np.arange(int(a / HOP), max(int(a / HOP) + 1, int(b / HOP)))
        syl = np.cumsum([0] + [syllables(w) for w in toks])
        s = syl[-1]
        for k in range(len(toks)):
            ta = fr[min(len(fr) - 1, int(syl[k] / s * len(fr)))] * HOP
            tb = fr[min(len(fr) - 1, max(0, int(syl[k + 1] / s * len(fr)) - 1))] * HOP + HOP
            t0.append(ta)
            t1.append(max(tb, ta + 0.05))
    return list(zip(t0, t1))


def write_words(proj, lines, times, source, matched, duration, voice_offset=0.25):
    tokens = [w for ln in lines for w in ln.split()]
    words = [
        {
            "w": w,
            "t0": round(float(a) + voice_offset, 3),
            "t1": round(float(b) + voice_offset, 3),
            "f0": math.floor((float(a) + voice_offset) * 30) + 1,
            "f1": math.floor((float(b) + voice_offset) * 30) + 1,
        }
        for w, (a, b) in zip(tokens, times)
    ]
    total_dur = round(max(duration + voice_offset + 0.6, words[-1]["t1"] + 0.6), 3)
    out = proj / "build" / "words.json"
    out.write_text(
        json.dumps(
            {
                "fps": 30,
                "voice_offset": voice_offset,
                "duration": total_dur,
                "total_frames": math.floor(total_dur * 30),
                "lines": lines,
                "words": words,
                "source": source,
                "matched": round(matched, 3),
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    return words, total_dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", help="Audio file(s) followed by project directory")
    ap.add_argument("--keep-silence", action="store_true")
    ap.add_argument("--lead", type=float, default=0.15)
    ap.add_argument("--tail", type=float, default=0.35)
    ap.add_argument("--voice-offset", type=float, default=0.25)
    a = ap.parse_args()

    *files, proj = a.paths
    proj = pathlib.Path(proj).resolve()
    files = [pathlib.Path(f).resolve() for f in files]
    (proj / "build").mkdir(parents=True, exist_ok=True)
    voice = proj / "build" / "voice.mp3"

    build_voice(files, voice, a.lead, a.tail, a.keep_silence)
    x = load_audio(voice)
    duration = len(x) / SR
    r = runs(speech_mask(x))
    speech_start = r[0][0] * HOP if r else 0.0

    lines = read_script(proj)
    if not lines:
        raise SystemExit("script.txt missing in project folder.")

    model = find_parakeet()
    spoken = asr_parakeet(x, model) if model else None
    tokens = [w for ln in lines for w in ln.split()]

    if spoken:
        times, exact, found = align_tokens(tokens, spoken, speech_start)
        source = "parakeet"
        if found < 0.35:
            spoken = None
    if not spoken:
        times = estimate_times(lines, x)
        exact = found = 0.0
        source = "envelope-estimate"

    words, total_dur = write_words(proj, lines, times, source, found, duration, a.voice_offset)
    print(f"voice -> {voice}")
    print(f"words -> {proj / 'build/words.json'} ({len(words)} words, {total_dur:.2f} s @ 30fps, source={source})")
    if source == "parakeet" and found < 0.60:
        print("WARNING: <60% script match — check if wrong audio file was uploaded.")
        sys.exit(3)


if __name__ == "__main__":
    main()