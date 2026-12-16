import math
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / ".agents/skills/vintage-chronicles-3d/scripts"))
import cine3d_lib as c3d


def build(proj, profile="HERO"):
    scene = c3d.reset_scene(fps=30)
    scene.frame_start = int(proj.get("frame_start", 1))
    scene.frame_end = int(proj.get("frame_end", 180))
    samples = proj.get("samples_draft", 14) if profile == "DRAFT" else proj.get("samples_hero", 36)
    c3d.setup_render_engine(scene, profile=profile, samples=samples)

    # 1. Single Unified Sun + Sky + Thin Atmosphere Haze
    c3d.build_unified_world(scene, sun_azimuth_deg=48.0, sun_elevation_deg=28.0, fog_density=0.0028)

    # Materials (Zero #000000 pure black!)
    platform_mat = c3d.make_pbr_material("PlatformStone", base_color=(0.66, 0.58, 0.48, 1), roughness=0.78, bump_strength=0.10)
    brick_mat = c3d.make_pbr_material("StationBrick", base_color=(0.56, 0.24, 0.16, 1), roughness=0.82, noise_scale=18.0, bump_strength=0.14)
    blue_steel = c3d.make_pbr_material("LocoBlue", base_color=(0.14, 0.36, 0.58, 1), metallic=0.65, roughness=0.34, coat=0.25)
    boiler_iron = c3d.make_pbr_material("BoilerIron", base_color=(0.09, 0.10, 0.12, 1), metallic=0.85, roughness=0.38)
    red_beam = c3d.make_pbr_material("BufferRed", base_color=(0.68, 0.12, 0.10, 1), roughness=0.45)
    brass_mat = c3d.make_pbr_material("LampBrass", base_color=(0.82, 0.64, 0.24, 1), metallic=0.95, roughness=0.25)
    wood_mat = c3d.make_realistic_wood("TieWood", roughness=0.58)
    glass_mat = c3d.make_realistic_glass("BoothGlass")
    hill_mat = c3d.make_pbr_material("ValleyHills", base_color=(0.24, 0.36, 0.20, 1), roughness=0.92, ao_darken=0.08)

    # 2. Continuous 360-Degree Stitched World
    bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0, 0, -0.25))
    ground = bpy.context.active_object
    ground.name = "Valley_Ground"
    ground["cine3d_role"] = "terrain"
    ground.data.materials.append(hill_mat)

    # Stone Station Platform (z=0.0 surface)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.4, 0.0, -0.15))
    plat = bpy.context.active_object
    plat.name = "Station_Platform"
    plat.scale = (3.6, 26.0, 0.30)
    bpy.ops.object.transform_apply(scale=True)
    c3d.add_bevel(plat, 0.015)
    plat["cine3d_role"] = "floor"
    plat.data.materials.append(platform_mat)

    # Red-Brick Station Building + Glass Ticket Booth Wall
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-4.8, 3.0, 1.8))
    station = bpy.context.active_object
    station.name = "Brick_Station"
    station.scale = (2.8, 8.0, 3.6)
    bpy.ops.object.transform_apply(scale=True)
    c3d.add_bevel(station, 0.01)
    station.data.materials.append(brick_mat)

    c3d.create_glass_wall("Station_Booth_Glass", location=(-3.38, 1.0, 1.3), width=2.4, height=2.2, thickness=0.010, rot_z=90.0, mat=glass_mat)

    # Railway Track + Wooden Sleepers
    for rx in (0.75, 2.15):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, 0.0, -0.12))
        rail = bpy.context.active_object
        rail.name = f"Rail_{rx}"
        rail.scale = (0.08, 80.0, 0.14)
        bpy.ops.object.transform_apply(scale=True)
        c3d.add_bevel(rail, 0.005)
        rail.data.materials.append(boiler_iron)

    for sy in range(-28, 32, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.45, sy * 0.75, -0.21))
        tie = bpy.context.active_object
        tie.name = f"Tie_{sy}"
        tie.scale = (2.2, 0.24, 0.10)
        bpy.ops.object.transform_apply(scale=True)
        c3d.add_bevel(tie, 0.006)
        tie.data.materials.append(wood_mat)

    # 3. Animated Vintage Blue Steam Locomotive (1:1 Metric Scale)
    loco = bpy.data.objects.new("Vintage_Locomotive", None)
    scene.collection.objects.link(loco)
    loco.location = (1.45, 22.0, 0.55)

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.82, depth=4.4, location=(0, 0, 1.15))
    boiler = bpy.context.active_object
    boiler.name = "Loco_Boiler"
    boiler.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    c3d.add_bevel(boiler, 0.01)
    boiler.data.materials.append(blue_steel)
    boiler.parent = loco

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.84, depth=1.35, location=(0, -2.15, 1.15))
    smokebox = bpy.context.active_object
    smokebox.name = "Loco_Smokebox"
    smokebox.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    c3d.add_bevel(smokebox, 0.008)
    smokebox.data.materials.append(boiler_iron)
    smokebox.parent = loco

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -2.75, 0.35))
    beam = bpy.context.active_object
    beam.name = "Loco_BufferBeam"
    beam.scale = (2.15, 0.28, 0.36)
    bpy.ops.object.transform_apply(scale=True)
    c3d.add_bevel(beam, 0.008)
    beam.data.materials.append(red_beam)
    beam.parent = loco

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.20, depth=0.95, location=(0, -2.15, 2.35))
    chimney = bpy.context.active_object
    chimney.name = "Loco_Chimney"
    c3d.add_bevel(chimney, 0.008)
    chimney.data.materials.append(boiler_iron)
    chimney.parent = loco

    for lx in (-0.65, 0.65):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.14, depth=0.22, location=(lx, -2.85, 0.68))
        lamp = bpy.context.active_object
        lamp.name = f"Headlamp_{lx}"
        lamp.rotation_euler = (math.radians(90), 0, 0)
        bpy.ops.object.transform_apply(rotation=True)
        c3d.add_bevel(lamp, 0.005)
        lamp.data.materials.append(brass_mat)
        lamp.parent = loco

    # Animate locomotive gliding smoothly into station
    loco.location = (1.45, 26.0, 0.55)
    loco.keyframe_insert("location", frame=1)
    loco.location = (1.45, 4.2, 0.55)
    loco.keyframe_insert("location", frame=scene.frame_end)
    c3d.set_bezier_easing(loco)

    # 4. Bespoke Story Characters (Storybook Inked Style!)
    chief = c3d.create_storybook_character(
        "Chief_Inspector", location=(-1.45, -1.2, 0.0), rot_z=-20.0,
        cache_dir=ROOT / "projects/demo_railway/build/chars",
        coat_color=(68, 118, 166), hat_style="bowler", mustache=True
    )
    clerk = c3d.create_storybook_character(
        "Junior_Clerk", location=(-2.15, 0.4, 0.0), rot_z=-12.0,
        cache_dir=ROOT / "projects/demo_railway/build/chars",
        coat_color=(162, 132, 92), tie_color=(45, 65, 95), hair_color=(62, 46, 36),
        hat_style="cap", hat_color=(122, 96, 68), mustache=False
    )

    # 5. Sunbeam Dust + Freestyle Storybook Ink Lines
    motes = c3d.create_dust_motes("StationDust", center=(-0.8, 0, 1.5), bounds=(6.0, 8.0, 2.8), count=110)
    c3d.animate_dust_motes(motes, scene.frame_start, scene.frame_end)
    c3d.enable_storybook_ink_lines(scene, thickness=1.4)

    # 6. Dynamic 9:16 Camera (Never Sleeps, Dense Spline Keys, <=58 deg pitch)
    cam, focus = c3d.setup_shorts_camera(
        scene, location=(-0.4, -7.2, 1.75), target_location=(-1.1, 1.0, 1.25), lens_mm=40.0
    )
    cam.location = (-0.4, -7.2, 1.75)
    cam.keyframe_insert("location", frame=1)
    cam.location = (-0.85, -5.0, 1.55)
    cam.keyframe_insert("location", frame=90)
    cam.location = (-1.15, -3.9, 1.45)
    cam.keyframe_insert("location", frame=scene.frame_end)
    c3d.set_bezier_easing(cam)

    focus.location = (-1.45, -1.2, 1.25)
    focus.keyframe_insert("location", frame=1)
    focus.location = (0.3, 2.5, 1.35)
    focus.keyframe_insert("location", frame=scene.frame_end)
    c3d.set_bezier_easing(focus)

    scene["demo_loco_obj"] = loco.name
    return scene


def export_telemetry(scene, out_path: Path):
    loco = bpy.data.objects.get(scene.get("demo_loco_obj", "Vintage_Locomotive"))
    events = [
        {"t": 0.1, "dur": 5.8, "type": "rail_clack", "gain": 0.55, "speed": 10.5, "obj": "loco"},
        {"t": 3.8, "dur": 1.6, "type": "brake_screech", "gain": 0.42, "speed": 5.0, "obj": "loco"},
        {"t": 4.2, "dur": 1.4, "type": "steam_hiss", "gain": 0.48, "speed": 3.0, "obj": "loco"},
    ]
    c3d.export_audio_telemetry(scene, out_path, {"loco": loco}, events, default_ambience="outdoor_wind")