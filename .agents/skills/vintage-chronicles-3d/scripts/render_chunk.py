#!/usr/bin/env python3
"""Renders assigned 30fps frame chunk on each parallel GitHub Actions / GPU runner."""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True)
    p.add_argument("--profile", choices=["DRAFT", "HERO"], default="HERO")
    p.add_argument("--chunk", type=int, default=0)
    p.add_argument("--total-chunks", type=int, default=1)
    p.add_argument("--out", default="frames_out")
    p.add_argument("--export-telemetry", action="store_true")
    return p.parse_args(argv)


def main():
    args = parse_args()
    proj_path = Path(args.project).resolve()
    proj = json.loads(proj_path.read_text(encoding="utf-8"))
    proj_dir = proj_path.parent
    sys.path.insert(0, str(proj_dir))
    import build_scene

    scene = build_scene.build(proj, profile=args.profile)

    # Sync frame range cleanly from words.json if present
    words_json = proj_dir / "build" / "words.json"
    if words_json.exists():
        wdata = json.loads(words_json.read_text(encoding="utf-8"))
        scene.frame_start = 1
        scene.frame_end = int(wdata["total_frames"])

    if args.export_telemetry:
        if hasattr(build_scene, "export_telemetry"):
            build_scene.export_telemetry(scene, proj_dir / "build" / "audio_telemetry.json")
        return

    f0, f1 = scene.frame_start, scene.frame_end
    total = f1 - f0 + 1
    per_chunk = math.ceil(total / max(1, args.total_chunks))
    my_start = f0 + args.chunk * per_chunk
    my_end = min(f1, my_start + per_chunk - 1)

    if my_start > f1:
        print(f"[chunk {args.chunk}] No frames to render ({my_start} > {f1}). Skipping.")
        return

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_dir / "frame_####.png")
    scene.frame_start = my_start
    scene.frame_end = my_end
    print(f"[chunk {args.chunk}/{args.total_chunks}] Rendering 9:16 30fps frames {my_start}..{my_end}")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()