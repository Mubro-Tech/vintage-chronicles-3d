"""
Vintage Chronicles 3D — Master Blender 4.5 LTS Library.
Enforces: 30 fps, 9:16 Shorts safe framing, AgX color science (zero #000000 black),
unified warm/cool world lighting, matching Freestyle subtle ink contours,
mandatory bevels, surface snapping, real glass thickness, wood/brick/metal shaders,
floating & settled dust, 2.5D storybook characters casting real 3D shadows,
and 30 fps 3D spatial audio telemetry export!
"""
import json
import math
import os
import random
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Euler

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import storybook_char as sb_char

FPS = 30


def sec_to_frame(t_sec: float) -> int:
    """Deterministic frame mapping (prevents Python banker's round() ON/OFF collisions)."""
    return math.floor(t_sec * FPS) + 1


def reset_scene(fps: int = FPS):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = fps
    return scene


def setup_render_engine(scene, profile="HERO", samples=None):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035 if profile == "DRAFT" else 0.022
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.use_light_tree = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 5
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.render.use_persistent_data = True

    if samples is not None:
        scene.cycles.samples = int(samples)
    else:
        scene.cycles.samples = 14 if profile == "DRAFT" else 36

    # Physical 180-degree shutter motion blur
    scene.render.use_motion_blur = (profile != "QA")
    scene.render.motion_blur_shutter = 0.5

    # Locked 9:16 Shorts resolution
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 50 if profile == "DRAFT" else 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'

    # AgX Color Management
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = 0.0

    # Compositor: warm optical bloom & subtle lens dispersion
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    rl = tree.nodes.new('CompositorNodeRLayers')
    glare = tree.nodes.new('CompositorNodeGlare')
    for _prop, _val in (('glare_type', 'FOG_GLOW'), ('quality', 'MEDIUM'),
                        ('threshold', 1.35), ('size', 7), ('mix', -0.82)):
        if hasattr(glare, _prop):
            try:
                setattr(glare, _prop, _val)
            except Exception:
                pass

    lens = tree.nodes.new('CompositorNodeLensdist')
    # Blender 4.5 renamed/removed the Distort/Dispersion sockets; set only what exists.
    for _name, _val in (('Distort', -0.005), ('Dispersion', 0.0025),
                        ('Distortion', -0.005)):
        if _name in lens.inputs:
            try:
                lens.inputs[_name].default_value = _val
            except Exception:
                pass
    for _prop, _val in (('distortion', -0.005), ('dispersion', 0.0025)):
        if hasattr(lens, _prop):
            try:
                setattr(lens, _prop, _val)
            except Exception:
                pass

    comp = tree.nodes.new('CompositorNodeComposite')
    tree.links.new(rl.outputs['Image'], glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'], lens.inputs['Image'])
    tree.links.new(lens.outputs['Image'], comp.inputs['Image'])


def enable_storybook_ink_lines(scene, thickness=1.5, crease_deg=128.0):
    """
    Adds crisp dark warm-charcoal ink contours across the 3D world using Cycles Freestyle
    (excludes DustMotes and Atmosphere_Haze_Box cleanly so air stays clean).
    """
    ink_col = bpy.data.collections.get("InkWorld")
    if not ink_col:
        ink_col = bpy.data.collections.new("InkWorld")
        scene.collection.children.link(ink_col)

    for obj in scene.objects:
        if obj.type == 'MESH' and obj.get("cine3d_role") not in ("atmosphere_volume", "cutout_character"):
            if not obj.name.startswith("DustMote") and obj.name not in ink_col.objects:
                ink_col.objects.link(obj)

    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    vl.freestyle_settings.crease_angle = math.radians(crease_deg)

    if not vl.freestyle_settings.linesets:
        ls = vl.freestyle_settings.linesets.new("StorybookInk")
    else:
        ls = vl.freestyle_settings.linesets[0]
    ls.select_silhouette = True
    ls.select_crease = True
    ls.select_border = True
    ls.select_by_collection = True
    ls.collection = ink_col
    if getattr(ls, "linestyle", None) is None:
        # Blender 4.5 does not auto-create a FreestyleLineStyle via the Python API.
        ls.linestyle = bpy.data.linestyles.new("StorybookInkStyle")
    ls.linestyle.color = (0.045, 0.045, 0.065)  # never pure #000000 black
    ls.linestyle.thickness = thickness


def build_unified_world(scene, sun_azimuth_deg=44.0, sun_elevation_deg=30.0,
                        sun_strength=4.8, sun_color=(1.0, 0.89, 0.74),
                        hdri_path=None, sky_strength=0.75, fog_density=0.0032):
    """Creates ONE locked World Sky + Primary Key Sun + Cool Bounce + Subtle Depth Haze."""
    world = bpy.data.worlds.new("Chronicle_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if hdri_path and os.path.exists(hdri_path):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value[2] = math.radians(sun_azimuth_deg)
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = 'NISHITA'
        sky.sun_disc = False
        sky.sun_elevation = math.radians(sun_elevation_deg)
        sky.sun_rotation = math.radians(sun_azimuth_deg)
        sky.air_density = 1.25
        sky.dust_density = 1.6
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])

    sun_data = bpy.data.lights.new("Master_Key_Sun", type='SUN')
    sun_data.energy = sun_strength
    sun_data.color = sun_color
    sun_data.angle = math.radians(2.5)
    sun_obj = bpy.data.objects.new("Master_Key_Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((
        math.radians(90.0 - sun_elevation_deg),
        0.0,
        math.radians(sun_azimuth_deg)
    ), 'XYZ')
    sun_obj["cine3d_role"] = "master_key_light"

    if fog_density > 0:
        bpy.ops.mesh.primitive_cube_add(size=180.0, location=(0, 0, 25.0))
        fog_box = bpy.context.active_object
        fog_box.name = "Atmosphere_Haze_Box"
        fog_box.display_type = 'WIRE'
        fog_box["cine3d_role"] = "atmosphere_volume"
        mat = bpy.data.materials.new("Atmosphere_Haze_Mat")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value = (0.86, 0.90, 0.96, 1.0)
        vol.inputs["Density"].default_value = fog_density
        vol.inputs["Anisotropy"].default_value = 0.65
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        fog_box.data.materials.append(mat)
    return sun_obj


def add_bevel(obj, width=0.003, segments=2):
    if obj.type != 'MESH':
        return
    mod = obj.modifiers.new(name="RealBevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(30.0)


def get_world_bbox(obj):
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def snap_to_surface(obj, surface_z=0.0):
    bmin, _ = get_world_bbox(obj)
    obj.location.z += (surface_z - bmin.z)
    bpy.context.view_layer.update()


def safe_rgb(rgba):
    """Prevents #000000 pure black dead pixels."""
    return tuple(max(0.035, float(c)) if i < 3 else float(c) for i, c in enumerate(rgba))


def make_pbr_material(name, base_color=(0.45, 0.45, 0.45, 1.0), metallic=0.0,
                      roughness=0.52, noise_scale=24.0, bump_strength=0.06,
                      coat=0.0, subsurface=0.0, ao_darken=0.25,
                      dust_top=0.14, tex_maps=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Subsurface Weight"].default_value = subsurface
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])

    if tex_maps and "diffuse" in tex_maps and os.path.exists(tex_maps["diffuse"]):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(tex_maps["diffuse"])
        nt.links.new(coord.outputs["UV"], tex.inputs["Vector"])
        col_out = tex.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = safe_rgb(base_color)
        col_out = rgb.outputs[0]

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.25
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = 'RGBA'
    ao_mix.blend_type = 'MULTIPLY'
    ao_mix.inputs["Factor"].default_value = ao_darken
    nt.links.new(col_out, ao_mix.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.70
    ramp.color_ramp.elements[1].position = 0.95
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    dust_fac = nt.nodes.new("ShaderNodeMath")
    dust_fac.operation = 'MULTIPLY'
    dust_fac.inputs[1].default_value = dust_top
    nt.links.new(ramp.outputs["Color"], dust_fac.inputs[0])

    dust_mix = nt.nodes.new("ShaderNodeMix")
    dust_mix.data_type = 'RGBA'
    dust_mix.inputs[7].default_value = (0.48, 0.44, 0.39, 1.0)
    nt.links.new(dust_fac.outputs["Value"], dust_mix.inputs["Factor"])
    nt.links.new(ao_mix.outputs[2], dust_mix.inputs[6])
    nt.links.new(dust_mix.outputs[2], bsdf.inputs["Base Color"])

    if tex_maps and "roughness" in tex_maps and os.path.exists(tex_maps["roughness"]):
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = bpy.data.images.load(tex_maps["roughness"])
        rtex.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(coord.outputs["UV"], rtex.inputs["Vector"])
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs["From Min"].default_value = 0.25
        rmap.inputs["From Max"].default_value = 0.75
        rmap.inputs["To Min"].default_value = max(0.03, roughness - 0.12)
        rmap.inputs["To Max"].default_value = min(0.96, roughness + 0.12)
        nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
        nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    if tex_maps and "normal" in tex_maps and os.path.exists(tex_maps["normal"]):
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(tex_maps["normal"])
        ntex.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(coord.outputs["UV"], ntex.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.7
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    elif bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_realistic_wood(name="VintageWood", color_a=(0.30, 0.14, 0.06, 1.0),
                        color_b=(0.17, 0.08, 0.03, 1.0), roughness=0.44):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Coat Weight"].default_value = 0.12
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.5, 14.0, 1.5)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Distortion"].default_value = 1.5
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = safe_rgb(color_a)
    ramp.color_ramp.elements[1].color = safe_rgb(color_b)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = max(0.2, roughness - 0.14)
    rmap.inputs["To Max"].default_value = min(0.85, roughness + 0.14)
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_realistic_glass(name="ArchGlass", tint=(0.90, 0.97, 0.94, 1.0), smudge=0.03):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["IOR"].default_value = 1.51
    bsdf.inputs["Transmission Weight"].default_value = 0.96

    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = 0.005
    rmap.inputs["To Max"].default_value = smudge
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value = (0.82, 0.96, 0.91, 1.0)
    vol_abs.inputs["Density"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])
    return mat


def create_glass_wall(name, location, width=3.5, height=2.6, thickness=0.010, rot_z=0.0, mat=None):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location)
    glass = bpy.context.active_object
    glass.name = name
    glass.scale = (width, height, 1.0)
    glass.rotation_euler = (math.radians(90.0), 0.0, math.radians(rot_z))
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    sol = glass.modifiers.new("GlassThickness", type='SOLIDIFY')
    sol.thickness = thickness
    sol.offset = 0.0
    add_bevel(glass, width=0.001, segments=2)
    glass.data.materials.append(mat or make_realistic_glass())
    glass["cine3d_role"] = "glass_wall"
    return glass


def create_dust_motes(name="DustMotes", center=(0, 0, 1.6), bounds=(8.0, 8.0, 3.0), count=130, seed=42):
    rng = random.Random(seed)
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    mat = bpy.data.materials.new("DustMoteMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.95, 0.85, 1.0)
    bsdf.inputs["Alpha"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.8

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0022)
    proto = bpy.context.active_object
    proto.data.materials.append(mat)
    mesh_data = proto.data
    bpy.data.objects.remove(proto, do_unlink=True)

    motes = []
    for i in range(count):
        x = center[0] + rng.uniform(-bounds[0] / 2, bounds[0] / 2)
        y = center[1] + rng.uniform(-bounds[1] / 2, bounds[1] / 2)
        z = center[2] + rng.uniform(-bounds[2] / 2, bounds[2] / 2)
        m = bpy.data.objects.new(f"DustMote_{i:03d}", mesh_data)
        m.location = (x, y, z)
        s = rng.uniform(0.5, 1.4)
        m.scale = (s, s, s)
        col.objects.link(m)
        motes.append((m, rng.uniform(0, 6.28), rng.uniform(0.03, 0.08)))
    return motes


def animate_dust_motes(motes, frame_start=1, frame_end=900):
    for m, phase, amp in motes:
        base = m.location.copy()
        step = max(30, (frame_end - frame_start) // 6)
        for f in range(frame_start, frame_end + 1, step):
            t = (f - frame_start) / max(1, (frame_end - frame_start))
            m.location.x = base.x + math.sin(t * math.pi * 2 + phase) * amp
            m.location.z = base.z + math.cos(t * math.pi * 2 + phase) * amp * 0.65
            m.keyframe_insert(data_path="location", frame=f)


def create_storybook_character(name, location=(0, 0, 0), rot_z=0.0, custom_dir=None,
                               cache_dir=Path("build/chars"), **style_kwargs):
    """
    Creates a unique story-matched inked character cutout inside the 3D world
    with 2.5mm depth, real 3D cast shadows, and expression-swap ready shader!
    """
    if custom_dir and Path(custom_dir).exists():
        meta = sb_char.load_custom_character(Path(custom_dir))
    else:
        meta = sb_char.build_character_set(name, Path(cache_dir), **style_kwargs)

    height = meta["height_m"]
    img_path = meta["expressions"].get("neutral") or list(meta["expressions"].values())[0]

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location)
    char = bpy.context.active_object
    char.name = name
    char.rotation_euler = (math.radians(90.0), 0.0, math.radians(rot_z))
    char.scale = (height * 0.50, height, 1.0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    snap_to_surface(char, location[2])
    char["cine3d_role"] = "cutout_character"
    char["cine3d_ground_expected"] = True
    char["expressions_json"] = json.dumps(meta["expressions"])

    sol = char.modifiers.new("PaperDepth", type='SOLIDIFY')
    sol.thickness = 0.0025

    mat = bpy.data.materials.new(f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Emission Strength"].default_value = 0.05  # keeps ink/face readable in shade without glowing

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    char.data.materials.append(mat)
    return char


def setup_shorts_camera(scene, name="Shorts_Camera", location=(0, -4.5, 1.65),
                        target_location=(0, 0, 1.25), lens_mm=42.0, fstop=4.0):
    target = bpy.data.objects.new(f"{name}_FocusTarget", None)
    target.empty_display_type = 'SPHERE'
    target.empty_display_size = 0.15
    target.location = target_location
    scene.collection.objects.link(target)

    cam_data = bpy.data.cameras.new(name)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 5000.0
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.sensor_height = 36.0
    cam_data.lens = lens_mm
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = fstop

    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = location
    scene.collection.objects.link(cam_obj)

    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    scene.camera = cam_obj
    return cam_obj, target


def set_bezier_easing(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'


def export_audio_telemetry(scene, out_path: Path, source_objs: dict, events: list,
                           default_ambience="outdoor_wind", door_obj=None):
    """
    Exports 30 fps 3D spatial positions, velocities, camera vectors, and wall/glass occlusion
    so audio_engine.py computes true distance, air LPF, stereo pan, Doppler & wall muffling!
    """
    cam = scene.camera
    depsgraph = bpy.context.evaluated_depsgraph_get()
    frames = []
    prev_pos = {}

    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        depsgraph.update()
        c_pos = cam.matrix_world.translation.copy()
        c_right = (cam.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()

        door_open = 1.0
        if door_obj is not None:
            door_open = min(1.0, abs(door_obj.rotation_euler.z) / math.radians(75.0))

        sources_frame = {}
        for sid, obj in source_objs.items():
            if not obj:
                continue
            sp = obj.matrix_world.translation.copy()
            vel = ((sp - prev_pos[sid]) * FPS) if sid in prev_pos else Vector((0, 0, 0))
            prev_pos[sid] = sp.copy()

            # Raycast camera -> source to detect closed walls/glass occlusion
            diff = sp - c_pos
            dist = diff.length
            occluded = False
            if dist > 0.2:
                hit, _, _, _, hit_obj, _ = scene.ray_cast(depsgraph, c_pos, diff.normalized(), distance=dist - 0.15)
                if hit and hit_obj and hit_obj.name != obj.name and hit_obj.get("cine3d_role") != "atmosphere_volume":
                    occluded = True

            sources_frame[sid] = {
                "pos": [round(sp.x, 3), round(sp.y, 3), round(sp.z, 3)],
                "vel": [round(vel.x, 3), round(vel.y, 3), round(vel.z, 3)],
                "occluded": occluded,
                "door_open": round(door_open, 3),
            }

        frames.append({
            "frame": f,
            "cam_pos": [round(c_pos.x, 3), round(c_pos.y, 3), round(c_pos.z, 3)],
            "cam_right": [round(c_right.x, 3), round(c_right.y, 3), round(c_right.z, 3)],
            "sources": sources_frame,
        })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"fps": FPS, "default_ambience": default_ambience, "frames": frames, "events": events}, indent=1),
        encoding="utf-8",
    )