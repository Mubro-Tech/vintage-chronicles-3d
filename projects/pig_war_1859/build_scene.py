import math
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / ".agents/skills/vintage-chronicles-3d/scripts"))
import cine3d_lib as c3d

CHARS = ROOT / "projects/pig_war_1859/build/chars"


def box(name, loc, scale, mat, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    if bevel:
        c3d.add_bevel(o, bevel)
    if mat:
        o.data.materials.append(mat)
    return o


def cyl(name, loc, radius, depth, mat, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(rotation=True)
    c3d.add_bevel(o, 0.006)
    if mat:
        o.data.materials.append(mat)
    return o


def cone(name, loc, r1, depth, mat, verts=20):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=0.0, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    c3d.add_bevel(o, 0.01)
    if mat:
        o.data.materials.append(mat)
    return o


def sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    c3d.add_bevel(o, 0.008)
    if mat:
        o.data.materials.append(mat)
    return o


def build(proj, profile="HERO"):
    scene = c3d.reset_scene(fps=30)
    scene.frame_start = int(proj.get("frame_start", 1))
    scene.frame_end = int(proj.get("frame_end", 1237))
    samples = proj.get("samples_draft", 14) if profile == "DRAFT" else proj.get("samples_hero", 36)
    c3d.setup_render_engine(scene, profile=profile, samples=samples)
    c3d.build_unified_world(scene, sun_azimuth_deg=52.0, sun_elevation_deg=30.0, fog_density=0.0016, sky_strength=0.85, sun_strength=5.4)

    scene.view_settings.exposure = -0.18
    grass = c3d.make_pbr_material("IslandGrass", base_color=(0.035, 0.21, 0.03, 1), roughness=0.92, ao_darken=0.0, dust_top=0.0)
    soil = c3d.make_pbr_material("PotatoSoil", base_color=(0.16, 0.08, 0.035, 1), roughness=0.95, bump_strength=0.16)
    water = c3d.make_pbr_material("StraitWater", base_color=(0.015, 0.13, 0.34, 1), roughness=0.08, metallic=0.1)
    wood = c3d.make_realistic_wood("CabinWood", roughness=0.62)
    dark_wood = c3d.make_realistic_wood("DarkWood", color_a=(0.20, 0.10, 0.05, 1), roughness=0.66)
    roof_mat = c3d.make_pbr_material("RoofShingle", base_color=(0.28, 0.09, 0.04, 1), roughness=0.85)
    white_mat = c3d.make_pbr_material("FarmWhite", base_color=(0.72, 0.64, 0.46, 1), roughness=0.8)
    pig_mat = c3d.make_pbr_material("PigHide", base_color=(0.30, 0.14, 0.12, 1), roughness=0.72, dust_top=0.0, ao_darken=0.1)
    pink_mat = c3d.make_pbr_material("PigSnout", base_color=(0.62, 0.22, 0.24, 1), dust_top=0.0, roughness=0.6)
    potato_mat = c3d.make_pbr_material("Potato", base_color=(0.40, 0.26, 0.11, 1), roughness=0.9)
    leaf_mat = c3d.make_pbr_material("PotatoLeaf", base_color=(0.03, 0.26, 0.05, 1), roughness=0.85, dust_top=0.0)
    us_blue = c3d.make_pbr_material("USBlue", base_color=(0.02, 0.06, 0.42, 1), dust_top=0.0, roughness=0.7)
    uk_red = c3d.make_pbr_material("UKRed", base_color=(0.48, 0.02, 0.03, 1), dust_top=0.0, roughness=0.7)
    canvas = c3d.make_pbr_material("TentCanvas", base_color=(0.55, 0.44, 0.24, 1), dust_top=0.0, roughness=0.9)
    iron = c3d.make_pbr_material("CannonIron", base_color=(0.10, 0.11, 0.13, 1), metallic=0.85, roughness=0.38)
    sail_mat = c3d.make_pbr_material("SailCloth", base_color=(0.90, 0.86, 0.76, 1), roughness=0.88)
    hill_mat = c3d.make_pbr_material("FarHills", base_color=(0.025, 0.13, 0.12, 1), dust_top=0.0, roughness=0.95)

    # --- One stitched island world: water, island, hills horizon ---
    bpy.ops.mesh.primitive_plane_add(size=900.0, location=(0, 60, -0.55))
    sea = bpy.context.active_object
    sea.name = "Strait_Water"
    sea["cine3d_role"] = "terrain"
    sea.data.materials.append(water)

    for _n in grass.node_tree.nodes:  # shadow side never pure black
        if _n.type == 'BSDF_PRINCIPLED':
            _n.inputs["Emission Color"].default_value = (0.03, 0.13, 0.03, 1)
            _n.inputs["Emission Strength"].default_value = 0.85
    island = cyl("SanJuan_Island", (0, 6, -0.17), 34.0, 0.35, grass, verts=48)
    island["cine3d_role"] = "terrain"
    for i, (hx, hy, hr, hh) in enumerate([(-70, 95, 42, 17), (10, 120, 55, 22), (85, 90, 40, 15), (-95, 20, 36, 13), (100, 15, 38, 14)]):
        cone(f"FarHill_{i}", (hx, hy, hh / 2 - 0.6), hr, hh, hill_mat, verts=28)
    for i in range(26):  # pine ring, midground living layer
        ang = i / 26 * math.tau
        tx, ty = math.cos(ang) * 27, 6 + math.sin(ang) * 24
        if -8 < tx < 8 and ty < 2:
            continue
        cyl(f"PineTrunk_{i}", (tx, ty, 0.8), 0.14, 1.6, dark_wood, verts=10)
        cone(f"PineTop_{i}", (tx, ty, 3.4), 1.5, 4.2, leaf_mat, verts=14)

    # --- Foreground: potato patch, cabin, map board ---
    patch = box("Potato_Patch", (0.4, 0.6, 0.06), (4.6, 3.4, 0.12), soil, bevel=0.02)
    patch["cine3d_role"] = "floor"
    for r in range(4):
        for c in range(6):
            px, py = -1.5 + c * 0.75, -0.6 + r * 0.8
            sphere(f"PotatoPlant_{r}_{c}", (px, py, 0.30), (0.30, 0.30, 0.20), leaf_mat)
            sphere(f"Potato_{r}_{c}", (px + 0.22, py + 0.18, 0.16), (0.10, 0.08, 0.07), potato_mat)
    for i in range(9):  # split-rail fence with a gap the pig used
        fx = -3.4 + i * 0.85
        if i == 5:
            continue
        box(f"FencePost_{i}", (fx, -1.55, 0.45), (0.10, 0.10, 0.90), wood)
    box("FenceRail_Top", (-1.2, -1.55, 0.72), (4.4, 0.06, 0.12), wood)
    box("FenceRail_Top_R", (2.9, -1.55, 0.72), (1.8, 0.06, 0.12), wood)

    box("Farmer_Cabin", (-4.6, 3.4, 1.35), (3.4, 3.0, 2.7), wood, bevel=0.015)
    box("Cabin_Roof_F", (-4.6, 2.62, 3.12), (3.9, 1.78, 0.14), roof_mat, rot=(math.radians(28), 0, 0))
    box("Cabin_Roof_B", (-4.6, 4.18, 3.12), (3.9, 1.78, 0.14), roof_mat, rot=(math.radians(-28), 0, 0))
    box("Cabin_Door", (-4.6, 1.86, 1.05), (0.85, 0.08, 2.05), dark_wood)
    map_board = box("Island_Map_Board", (-3.05, 2.2, 1.55), (0.06, 1.5, 1.05), white_mat, bevel=0.005)
    border_line = box("Border_Line", (-2.99, 2.2, 1.55), (0.03, 0.05, 0.95), uk_red, bevel=0.004)
    border_line.location.y = 1.85
    border_line.keyframe_insert("location", frame=964)
    border_line.location.y = 2.45
    border_line.keyframe_insert("location", frame=1055)
    c3d.set_bezier_easing(border_line)

    # --- Midground: British company farm ---
    box("Company_Farmhouse", (6.4, 7.5, 1.6), (4.4, 3.6, 3.2), white_mat, bevel=0.015)
    box("Farm_Roof_F", (6.4, 6.58, 3.70), (4.9, 2.12, 0.14), roof_mat, rot=(math.radians(28), 0, 0))
    box("Farm_Roof_B", (6.4, 8.42, 3.70), (4.9, 2.12, 0.14), roof_mat, rot=(math.radians(-28), 0, 0))
    box("Farm_Door", (6.4, 5.66, 1.05), (0.9, 0.08, 2.05), dark_wood)
    for i in range(7):
        box(f"SheepFence_{i}", (3.6 + i * 0.9, 4.6, 0.4), (0.09, 0.09, 0.8), wood)
    box("SheepFence_Rail", (6.3, 4.6, 0.62), (5.6, 0.05, 0.10), wood)
    for i, (sx, sy) in enumerate([(5.2, 6.0), (7.4, 6.3), (6.3, 5.6)]):
        sphere(f"Sheep_{i}", (sx, sy, 0.48), (0.52, 0.36, 0.36), sail_mat)
        sphere(f"SheepHead_{i}", (sx + 0.55, sy, 0.55), (0.16, 0.14, 0.14), pig_mat)

    # --- The pig (hero prop, persistent state after the shot) ---
    pig = bpy.data.objects.new("The_Pig", None)
    scene.collection.objects.link(pig)
    pig.location = (0.55, 0.45, 0.0)
    body = sphere("Pig_Body", (0, 0, 0.52), (0.62, 0.40, 0.38), pig_mat)
    body.parent = pig
    head = sphere("Pig_Head", (0.68, 0, 0.46), (0.30, 0.27, 0.27), pig_mat)
    head.parent = pig
    snout = cyl("Pig_Snout", (0.97, 0, 0.40), 0.13, 0.16, pink_mat, rot=(0, math.radians(90), 0))
    snout.parent = pig
    for ey in (-0.16, 0.16):
        ear = cone(f"Pig_Ear_{ey}", (0.58, ey, 0.78), 0.10, 0.22, pig_mat, verts=10)
        ear.parent = pig
    for lx in (-0.42, 0.42):
        for ly in (-0.22, 0.22):
            leg = cyl(f"Pig_Leg_{lx}_{ly}", (lx, ly, 0.18), 0.075, 0.36, pig_mat, verts=12)
            leg.parent = pig
    # rooting bob, then tip over at the rifle shot (~9.5 s = frame 286) and stay down
    for f, rz, lz in [(1, 0.0, 0.0), (60, 0.06, 0.02), (120, -0.05, 0.0), (180, 0.06, 0.02), (246, 0.0, 0.0)]:
        pig.rotation_euler = (rz, 0, 0)
        pig.location = (0.55, 0.45, lz)
        pig.keyframe_insert("rotation_euler", frame=f)
        pig.keyframe_insert("location", frame=f)
    pig.rotation_euler = (math.radians(82), 0, 0)
    pig.location = (0.55, 0.45, 0.10)
    pig.keyframe_insert("rotation_euler", frame=258)
    pig.keyframe_insert("location", frame=258)
    pig.keyframe_insert("rotation_euler", frame=scene.frame_end)
    c3d.set_bezier_easing(pig)

    # --- Camps, flags, tents ---
    def flag(name, x, y, mat, raise_frame):
        cyl(f"{name}_Pole", (x, y, 3.0), 0.06, 6.0, dark_wood, verts=12)
        cloth = box(f"{name}_Flag", (x + 1.0, y, 1.2), (2.0, 0.03, 1.15), mat, bevel=0.004)
        cloth.location.z = 1.2
        cloth.keyframe_insert("location", frame=max(1, raise_frame - 60))
        cloth.location.z = 5.3
        cloth.keyframe_insert("location", frame=raise_frame)
        cloth.keyframe_insert("location", frame=scene.frame_end)
        c3d.set_bezier_easing(cloth)
        return cloth

    us_flag = flag("US", -4.8, 9.5, us_blue, 602)      # raised on "raised their flag"
    for i, dz in enumerate((-0.38, 0.0, 0.38)):  # white stripes, z-keyframed with cloth
        st = box(f"US_Stripe_{i}", (-3.8, 9.465, 1.2 + dz), (1.96, 0.02, 0.17), sail_mat, bevel=0.004)
        st.location.z = 1.2 + dz; st.keyframe_insert("location", frame=542)
        st.location.z = 5.3 + dz; st.keyframe_insert("location", frame=602)
        st.keyframe_insert("location", frame=scene.frame_end)
        c3d.set_bezier_easing(st)
    uk_flag = flag("UK", 5.2, 10.0, uk_red, 660)
    for i, (sx, sz) in enumerate([(1.96, 0.24), (0.30, 1.11)]):  # white cross
        st = box(f"UK_Cross_{i}", (6.2, 9.965, 1.2), (sx, 0.02, sz), sail_mat, bevel=0.004)
        st.location.z = 1.2; st.keyframe_insert("location", frame=600)
        st.location.z = 5.3; st.keyframe_insert("location", frame=660)
        st.keyframe_insert("location", frame=1055)
        st.location.z = 1.6; st.keyframe_insert("location", frame=1137)
        c3d.set_bezier_easing(st)
    uk_flag.location.z = 5.3
    uk_flag.keyframe_insert("location", frame=1055)
    uk_flag.location.z = 1.6
    uk_flag.keyframe_insert("location", frame=1137)  # lowered as Britain sails home
    c3d.set_bezier_easing(uk_flag)

    tents = []
    for i, (tx, ty) in enumerate([(-4.4, 10.8), (-2.6, 11.6), (-3.8, 12.6), (2.8, 11.8), (4.6, 11.2), (3.9, 12.8)]):
        t = cone(f"Tent_{i}", (tx, ty, 1.3), 1.9, 2.6, canvas, verts=4)
        t.rotation_euler = (0, 0, math.radians(45))
        t.scale = (0.01, 0.01, 0.01)
        t.keyframe_insert("scale", frame=872)
        t.scale = (1.0, 1.0, 1.0)
        t.keyframe_insert("scale", frame=930)
        t.keyframe_insert("scale", frame=scene.frame_end)
        c3d.set_bezier_easing(t)
        tents.append(t)

    # --- British warship on the water (horizon layer, sails away at the end) ---
    ship = bpy.data.objects.new("Warship", None)
    scene.collection.objects.link(ship)
    ship.location = (16.0, 34.0, 0.0)
    hull = box("Ship_Hull", (0, 0, 0.9), (11.0, 2.6, 1.9), dark_wood, bevel=0.05)
    hull.parent = ship
    box("Ship_Stripe", (0, -1.33, 1.25), (10.6, 0.05, 0.35), white_mat, bevel=0.004).parent = ship
    for i, mx in enumerate((-3.4, 0.0, 3.4)):
        mast = cyl(f"Ship_Mast_{i}", (mx, 0, 5.2), 0.09, 7.6, dark_wood, verts=10)
        mast.parent = ship
        sail = box(f"Ship_Sail_{i}", (mx, 0.12, 5.6), (2.5, 0.04, 3.6), sail_mat, bevel=0.004)
        sail.parent = ship
    for i in range(5):
        gun = cyl(f"Ship_Cannon_{i}", (-4 + i * 2.0, -1.55, 1.15), 0.11, 0.9, iron,
                  rot=(math.radians(90), 0, 0), verts=12)
        gun.parent = ship
    ship.scale = (1.3, 1.3, 1.3)
    ship.location = (20.0, 32.0, 0.0)
    ship.keyframe_insert("location", frame=535)
    ship.location = (11.0, 26.0, 0.0)
    ship.keyframe_insert("location", frame=660)
    ship.keyframe_insert("location", frame=1055)
    ship.location = (27.0, 43.0, 0.0)
    ship.keyframe_insert("location", frame=scene.frame_end)
    c3d.set_bezier_easing(ship)

    # --- Bespoke 1859 characters (new cast, storybook inked) ---
    c3d.create_storybook_character(
        "Farmer", location=(-1.25, -0.55, 0.0), rot_z=18.0, cache_dir=CHARS,
        coat_color=(122, 88, 58), hat_style="cap", hat_color=(96, 70, 46),
        hair_color=(70, 50, 34), mustache=True)
    rifle = cyl("Farmer_Rifle", (-0.95, -0.32, 1.05), 0.035, 1.25, iron,
                rot=(math.radians(65), 0, math.radians(-18)), verts=10)
    box("Rifle_Stock", (-1.2, -0.58, 0.72), (0.07, 0.30, 0.14), dark_wood,
        rot=(math.radians(28), 0, 0))
    c3d.create_storybook_character(
        "Farm_Manager", location=(5.4, 4.9, 0.0), rot_z=-24.0, cache_dir=CHARS,
        coat_color=(84, 44, 48), hat_style="bowler", hat_color=(40, 36, 40),
        hair_color=(38, 32, 28), mustache=True)
    c3d.create_storybook_character(
        "US_Soldier", location=(-4.0, 8.7, 0.0), rot_z=10.0, cache_dir=CHARS,
        coat_color=(38, 58, 118), hat_style="cap", hat_color=(30, 44, 96),
        hair_color=(52, 40, 30), mustache=False)
    c3d.create_storybook_character(
        "UK_Soldier", location=(4.4, 9.2, 0.0), rot_z=-12.0, cache_dir=CHARS,
        coat_color=(156, 34, 36), hat_style="cap", hat_color=(40, 36, 40),
        hair_color=(66, 48, 34), mustache=True)

    motes = c3d.create_dust_motes("IslandDust", center=(0, 2, 1.6), bounds=(10.0, 10.0, 3.0), count=120)
    c3d.animate_dust_motes(motes, scene.frame_start, scene.frame_end)
    c3d.enable_storybook_ink_lines(scene, thickness=1.5)

    # --- Camera: dense keys tied to script lines, never sleeps, pitch guard respected ---
    cam, focus = c3d.setup_shorts_camera(
        scene, location=(-0.5, -4.9, 1.35), target_location=(-0.41, -2.6, 1.1), lens_mm=32.0)
    cam_keys = [
        (1, (-0.5, -4.9, 1.35), (-0.41, -2.6, 1.1)),
        (121, (-3.4, -2.4, 1.5), (-2.23, -1.28, 1.19)),
        (210, (-2.2, -3.6, 1.45), (-0.96, -1.78, 1.07)),
        (280, (-0.6, -4.2, 2.2), (-1.64, -1.32, 1.89)),
        (364, (2.2, -0.6, 1.7), (3.73, 2.01, 1.48)),
        (447, (2.8, 1.4, 1.55), (3.88, 2.98, 1.3)),
        (535, (-1.4, 2.2, 2.0), (-2.84, 5.4, 2.36)),
        (625, (0.5, 2.6, 2.8), (4.33, 12.23, 2.71)),
        (710, (0.0, 2.2, 2.6), (0.09, 5.53, 2.33)),
        (791, (0.0, 4.2, 1.9), (0.09, 6.36, 1.63)),
        (872, (0.0, 2.5, 4.8), (0.0, 6.42, 3.18)),
        (964, (-1.2, -0.8, 1.8), (-2.01, 0.55, 1.67)),
        (1055, (1.5, 1.5, 2.8), (6.23, 14.33, 2.62)),
        (1137, (-0.5, -4.9, 1.35), (-0.41, -2.6, 1.1)),
        (scene.frame_end, (-0.5, -4.7, 1.35), (-0.41, -2.45, 1.1)),
    ]
    for f, loc, tgt in cam_keys:
        cam.location = loc
        cam.keyframe_insert("location", frame=f)
        focus.location = tgt
        focus.keyframe_insert("location", frame=f)
    c3d.set_bezier_easing(cam)
    c3d.set_bezier_easing(focus)

    scene["pig_obj"] = pig.name
    scene["ship_obj"] = ship.name
    scene["rifle_obj"] = rifle.name
    return scene


def export_telemetry(scene, out_path: Path):
    pig = bpy.data.objects.get(scene.get("pig_obj", "The_Pig"))
    ship = bpy.data.objects.get(scene.get("ship_obj", "Warship"))
    rifle = bpy.data.objects.get(scene.get("rifle_obj", "Farmer_Rifle"))
    events = [
        {"t": 0.2, "dur": 3.5, "type": "outdoor_wind", "gain": 0.35, "speed": 2.0, "obj": "pig"},
        {"t": 4.4, "dur": 0.5, "type": "wood_knock", "gain": 0.5, "speed": 1.0, "obj": "pig"},
        {"t": 8.32, "dur": 0.7, "type": "air_burst", "gain": 0.85, "speed": 12.0, "obj": "rifle"},
        {"t": 9.33, "dur": 0.6, "type": "whip_whoosh", "gain": 0.5, "speed": 8.0, "obj": "pig"},
        {"t": 14.9, "dur": 0.4, "type": "door_slam", "gain": 0.45, "speed": 2.0, "obj": "pig"},
        {"t": 19.0, "dur": 1.2, "type": "metal_rip", "gain": 0.30, "speed": 3.0, "obj": "ship"},
        {"t": 23.66, "dur": 2.5, "type": "outdoor_wind", "gain": 0.28, "speed": 3.0, "obj": "ship"},
        {"t": 35.14, "dur": 1.4, "type": "whip_whoosh", "gain": 0.45, "speed": 6.0, "obj": "ship"},
        {"t": 37.9, "dur": 3.5, "type": "outdoor_wind", "gain": 0.32, "speed": 2.0, "obj": "pig"},
    ]
    c3d.export_audio_telemetry(
        scene, out_path, {"pig": pig, "ship": ship, "rifle": rifle}, events,
        default_ambience="outdoor_wind")
