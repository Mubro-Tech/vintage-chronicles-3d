#!/usr/bin/env python3
"""
Clean CapCut-Style Shorts Caption Generator (1-3 word dynamic chunks, 30fps spring pop).
Outputs an ASS subtitle file styled with crisp pure white + clean 3.2px black border + soft shadow,
and optional warm gold active-word accent inside the 9:16 UI safe zone.
"""
import argparse
import json
import pathlib

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CapCutClean,Montserrat,78,&H00FFFFFF,&H0082E0FF,&H00000000,&H8C000000,-1,0,0,0,100,100,0,0,1,4.2,2.2,2,70,70,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def fmt_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def chunk_words(words, max_words=3, max_chars=18):
    chunks = []
    cur = []
    chars = 0
    for w in words:
        txt = w["w"]
        if cur and (len(cur) >= max_words or chars + 1 + len(txt) > max_chars or cur[-1]["w"].endswith((".", "!", "?"))):
            chunks.append(cur)
            cur = []
            chars = 0
        cur.append(w)
        chars += len(txt) + (1 if cur else 0)
    if cur:
        chunks.append(cur)
    return chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words_json", help="Path to build/words.json")
    ap.add_argument("out_ass", help="Output .ass subtitle path")
    ap.add_argument("--highlight", action="store_true", help="Highlight active spoken word in warm gold")
    a = ap.parse_args()

    data = json.loads(pathlib.Path(a.words_json).read_text(encoding="utf-8"))
    words = data["words"]
    chunks = chunk_words(words)

    lines = [ASS_HEADER.strip()]
    for idx, ch in enumerate(chunks):
        t_start = ch[0]["t0"]
        t_end = ch[-1]["t1"] + 0.14
        if idx + 1 < len(chunks):
            t_end = min(t_end, chunks[idx + 1][0]["t0"])

        # Snappy 3-frame (100ms) CapCut pop: 86% -> 106% -> 100%
        pop = r"{\fscx86\fscy86\t(0,66,\fscx106\fscy106)\t(66,110,\fscx100\fscy100)}"
        if not a.highlight or len(ch) == 1:
            txt = " ".join(w["w"] for w in ch)
            lines.append(f"Dialogue: 0,{fmt_time(t_start)},{fmt_time(t_end)},CapCutClean,,0,0,0,,{pop}{txt}")
        else:
            # Emit crisp word-by-word accent inside the same 1-3 word chunk
            for k, active_w in enumerate(ch):
                ws = active_w["t0"] if k > 0 else t_start
                we = ch[k + 1]["t0"] if k + 1 < len(ch) else t_end
                parts = []
                for m_idx, item in enumerate(ch):
                    if m_idx == k:
                        parts.append(r"{\c&H82E0FF&}" + item["w"] + r"{\c&HFFFFFF&}")
                    else:
                        parts.append(item["w"])
                anim = pop if k == 0 else ""
                lines.append(f"Dialogue: 0,{fmt_time(ws)},{fmt_time(we)},CapCutClean,,0,0,0,,{anim}{' '.join(parts)}")

    pathlib.Path(a.out_ass).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"captions -> {a.out_ass} ({len(chunks)} clean 1-3 word beats)")


if __name__ == "__main__":
    main()