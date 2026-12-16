#!/usr/bin/env python3
"""
Gate 4 Headless Mathematical & Motion Visual QA Inspector.
Verifies:
  - 30 fps locked, AgX color management, single Sun key light
  - Zero floating objects (>5mm), mandatory bevels, zero camera wall occlusion
  - Camera pitch <= 58 degrees over 2.5D character cutouts (no edge-on sliver vanishing)
  - Renders Front, Side, Top, Camera 9:16, Hero Cycles, AND a 1.5s Motion Contact Strip!
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import cine3d_lib as c3d


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True)
    p.add_argument("--out", default="qa_out")
    return p.parse_args(argv)


def check_scene(scene, out_dir: Path):
    errors, warnings = [], []
    if scene.render.fps != 30:
        errors.append(f"FPS must be 30, got {scene.render.fps}")
    if scene.view_settings.view_transform != 'AgX':
        warnings.append(f"View transform is {scene.view_settings.view_transform}, recommended 'AgX'.")

    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if len(suns) != 1:
        errors.append(f"Expected exactly 1 Master Sun light for same-side shadows, found {len(suns)}.")

    floor_objs = [o for o in scene.objects if o.get("cine3d_role") == "floor"]
    floor_z = c3d.get_world_bbox(floor_objs[0])[1].z if floor_objs else 0.0

    unbeveled, floating = [], []
    chars = []
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.get("cine3d_role") in ("atmosphere_volume", "sky_dome"):
            continue
        if obj.get("cine3d_role") == "cutout_character":
            chars.append(obj)
            continue
        if not obj.name.startswith("DustMote"):
            if not any(m.type == 'BEVEL' for m in obj.modifiers) and obj.get("cine3d_role") not in ("terrain", "floor", "ground"):
                unbeveled.append(obj.name)
        if obj.get("cine3d_ground_expected"):
            gap = abs(c3d.get_world_bbox(obj)[0].z - floor_z)
            if gap > 0.005:
                floating.append({"name": obj.name, "gap_m": round(gap, 4)})

    if unbeveled:
        warnings.append(f"Meshes missing Bevel modifier: {unbeveled[:8]}")
    if floating:
        errors.append(f"Floating grounded objects (>5mm gap): {floating}")

    # Check camera pitch over 2.5D cards & raycast wall occlusion across animation
    cam = scene.camera
    if not cam:
        errors.append("No active scene.camera found.")
    else:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        steep_frames = []
        occluded_frames = []
        target = next((c.target for c in cam.constraints if c.type == 'TRACK_TO' and c.target), None)

        for f in range(scene.frame_start, scene.frame_end + 1, 15):
            scene.frame_set(f)
            depsgraph.update()
            c_dir = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            pitch_deg = math.degrees(math.asin(max(-1.0, min(1.0, -c_dir.z))))
            if chars and pitch_deg > 58.0:
                steep_frames.append({"frame": f, "pitch_deg": round(pitch_deg, 1)})

            if target:
                orig = cam.matrix_world.translation
                dest = target.matrix_world.translation
                vec = dest - orig
                if vec.length > 0.1:
                    hit, _, _, _, hit_obj, _ = scene.ray_cast(depsgraph, orig, vec.normalized(), distance=vec.length - 0.15)
                    if hit and hit_obj and hit_obj.get("cine3d_role") not in ("atmosphere_volume", "glass_wall"):
                        occluded_frames.append({"frame": f, "blocked_by": hit_obj.name})

        if steep_frames:
            warnings.append(f"Steep overhead pitch (>58 deg) may flatten 2.5D characters: {steep_frames[:5]}")
        if occluded_frames:
            errors.append(f"Camera occluded by solid wall/prop: {occluded_frames[:5]}")

    report = {"status": "FAIL" if errors else "PASS", "errors": errors, "warnings": warnings}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


def render_previews(scene, out_dir: Path):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.render.use_motion_blur = False
    orig_cam = scene.camera

    # 1. Camera 9:16 + Hero Cycles Test at 25% mark
    mid = max(scene.frame_start, (scene.frame_start + scene.frame_end) // 4)
    scene.frame_set(mid)
    scene.render.resolution_x, scene.render.resolution_y = 540, 960
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 12
    scene.render.filepath = str(out_dir / "view_camera_9x16.png")
    bpy.ops.render.render(write_still=True)

    scene.cycles.samples = 28
    scene.render.filepath = str(out_dir / "hero_cycles_test.png")
    bpy.ops.render.render(write_still=True)

    # 2. Orthographic Front / Side / Top sanity checks
    scene.cycles.samples = 8
    scene.render.resolution_x, scene.render.resolution_y = 512, 512
    for fname, (loc, rot) in {
        "view_front.png": ((0, -16, 2.2), (math.radians(90), 0, 0)),
        "view_side.png": ((16, 0, 2.2), (math.radians(90), 0, math.radians(90))),
        "view_top.png": ((0, 0, 22.0), (0, 0, 0)),
    }.items():
        d = bpy.data.cameras.new("QA_Ortho")
        d.type = 'ORTHO'
        d.ortho_scale = 14.0
        c = bpy.data.objects.new("QA_Ortho", d)
        c.location, c.rotation_euler = loc, rot
        scene.collection.objects.link(c)
        scene.camera = c
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(c, do_unlink=True)

    # 3. 1.5s Motion Contact Strip (catches camera drift & motion bugs)
    scene.camera = orig_cam
    scene.cycles.samples = 6
    scene.render.resolution_x, scene.render.resolution_y = 270, 480
    strip_dir = out_dir / "strip_frames"
    strip_dir.mkdir(exist_ok=True)
    step = 45  # every 1.5s @ 30fps
    idx = 1
    for f in range(scene.frame_start, scene.frame_end + 1, step):
        scene.frame_set(f)
        scene.render.filepath = str(strip_dir / f"s_{idx:03d}.png")
        bpy.ops.render.render(write_still=True)
        idx += 1

    try:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(strip_dir / "s_%03d.png"), "-vf", "tile=6x3:padding=4:color=black", "-frames:v", "1", str(out_dir / "motion_contact_sheet.jpg")],
            check=False,
        )
    except FileNotFoundError:
        pass


def main():
    args = parse_args()
    proj_path = Path(args.project).resolve()
    proj = json.loads(proj_path.read_text(encoding="utf-8"))
    sys.path.insert(0, str(proj_path.parent))
    import build_scene

    scene = build_scene.build(proj, profile="QA")
    out_dir = Path(args.out)
    rep = check_scene(scene, out_dir)
    render_previews(scene, out_dir)
    if rep["status"] == "FAIL":
        sys.exit(1)


if __name__ == "__main__":
    main()