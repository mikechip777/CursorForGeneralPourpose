#!/usr/bin/env python3
"""
Render mathematically exact 180-frame (2° step) holographic turntables in Blender.
Camera, projector, lights, and environment are locked. Only the hologram root rotates on Z.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

OUT_ROOT = os.environ.get(
    "HOLO_OUT", "/workspace/holographic-turntables"
)
RES = int(os.environ.get("HOLO_RES", "1024"))
SAMPLES = int(os.environ.get("HOLO_SAMPLES", "32"))
SCENES = os.environ.get("HOLO_SCENES", "all")  # comma list or all

CYAN = (0.05, 0.85, 1.0, 1.0)
CYAN_EMIT = (0.2, 0.95, 1.0, 1.0)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for b in list(block):
            block.remove(b)


def make_emissive(name, strength=12.0, alpha=0.35, wire=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    mat.shadow_method = "NONE"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = CYAN_EMIT
    emit.inputs["Strength"].default_value = strength
    trans = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 1.0 - alpha
    links.new(trans.outputs["BSDF"], mix.inputs[1])
    links.new(emit.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_wire_mat(name, strength=20.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = CYAN_EMIT
    emit.inputs["Strength"].default_value = strength
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_metal(name, color=(0.02, 0.02, 0.025, 1.0), rough=0.35):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def link_parent(obj, parent):
    obj.parent = parent


def add_cube(size, loc, name, mat, parent=None, scale=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    if isinstance(size, (int, float)):
        obj.scale = (size, size, size)
    else:
        obj.scale = size
    if scale:
        obj.scale = (
            obj.scale[0] * scale[0],
            obj.scale[1] * scale[1],
            obj.scale[2] * scale[2],
        )
    obj.data.materials.append(mat)
    if parent:
        link_parent(obj, parent)
    return obj


def add_cylinder(r, depth, loc, name, mat, parent=None, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=r, depth=depth, location=loc, vertices=vertices
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent:
        link_parent(obj, parent)
    return obj


def add_uv_sphere(r, loc, name, mat, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent:
        link_parent(obj, parent)
    return obj


def add_wireframe_modifier(obj, thickness=0.012):
    mod = obj.modifiers.new(name="Wire", type="WIREFRAME")
    mod.thickness = thickness
    mod.use_replace = False
    return mod


def setup_world_and_floor():
    world = bpy.data.worlds["World"]
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.005, 0.006, 0.01, 1.0)
    bg.inputs["Strength"].default_value = 0.3

    floor_mat = make_metal("FloorMetal", (0.03, 0.035, 0.04, 1.0), 0.25)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(floor_mat)

    # Accent lights (static)
    bpy.ops.object.light_add(type="AREA", location=(-3.5, -1.5, 0.15))
    mag = bpy.context.active_object
    mag.data.color = (1.0, 0.15, 0.55)
    mag.data.energy = 80
    mag.data.size = 2.5
    mag.name = "MagentaAccent"

    bpy.ops.object.light_add(type="AREA", location=(3.2, 1.2, 0.15))
    blu = bpy.context.active_object
    blu.data.color = (0.2, 0.5, 1.0)
    blu.data.energy = 40
    blu.data.size = 2.0
    blu.name = "BlueAccent"

    return floor


def setup_projector():
    mat = make_metal("ProjectorMetal", (0.01, 0.012, 0.015, 1.0), 0.4)
    glow = make_wire_mat("ProjectorGlow", 30.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.12))
    box = bpy.context.active_object
    box.name = "Projector"
    box.scale = (0.55, 0.55, 0.24)
    box.data.materials.append(mat)

    lens = add_cylinder(0.12, 0.02, (0, 0, 0.25), "ProjectorLens", glow)
    # Point light for cone-ish illumination
    bpy.ops.object.light_add(type="SPOT", location=(0, 0, 0.28))
    spot = bpy.context.active_object
    spot.name = "ProjectorSpot"
    spot.rotation_euler = (0, 0, 0)
    spot.data.color = (0.4, 0.95, 1.0)
    spot.data.energy = 250
    spot.data.spot_size = math.radians(55)
    spot.data.spot_blend = 0.45
    spot.data.shadow_soft_size = 0.05
    return box


def setup_camera():
    bpy.ops.object.camera_add(location=(2.6, -2.8, 1.55))
    cam = bpy.context.active_object
    cam.name = "Cam"
    cam.data.lens = 35
    # Aim at hologram center ~ (0,0,1.0)
    direction = Vector((0, 0, 1.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def new_root(name="HoloRoot"):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.85))
    root = bpy.context.active_object
    root.name = name
    return root


# -------------------- Scene builders --------------------

def build_control_console(root, body, wire):
    # Tilted console panel
    panel = add_cube((1.2, 0.7, 0.08), (0, 0, 0.15), "Panel", body, root)
    panel.rotation_euler = (math.radians(40), 0, 0)
    # Handles
    for x in (-0.7, 0.7):
        h = add_cube((0.08, 0.12, 0.45), (x, 0.05, 0.25), f"Handle_{x}", wire, root)
        h.rotation_euler = (math.radians(40), 0, 0)
    # Joysticks
    for x in (-0.35, 0.35):
        base = add_cylinder(0.08, 0.05, (x, 0.05, 0.28), f"JoyBase_{x}", wire, root)
        stick = add_cylinder(0.03, 0.18, (x, 0.0, 0.38), f"JoyStick_{x}", wire, root)
        tip = add_uv_sphere(0.06, (x, -0.02, 0.48), f"JoyTip_{x}", body, root)
        for o in (base, stick, tip):
            o.rotation_euler = (math.radians(40), 0, 0)
    # Gauges
    for x in (-0.25, 0.25):
        g = add_cylinder(0.1, 0.03, (x, 0.18, 0.42), f"Gauge_{x}", wire, root)
        g.rotation_euler = (math.radians(130), 0, 0)
    # Knobs
    for i, x in enumerate((-0.15, 0, 0.15)):
        k = add_cylinder(0.05, 0.04, (x, 0.1, 0.35), f"Knob_{i}", wire, root)
        k.rotation_euler = (math.radians(40), 0, 0)
    # Faders
    for i, x in enumerate((-0.18, -0.06, 0.06, 0.18)):
        f = add_cube((0.04, 0.2, 0.03), (x, -0.05, 0.22), f"Fader_{i}", wire, root)
        f.rotation_euler = (math.radians(40), 0, 0)


def build_smart_door_lock(root, body, wire):
    plate = add_cube((0.35, 0.08, 0.85), (0, 0, 0.2), "Plate", body, root)
    cam = add_cylinder(0.08, 0.04, (0, -0.06, 0.48), "CamLens", wire, root)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sensor = add_cylinder(0.045, 0.03, (0, -0.06, 0.32), "Sensor", wire, root)
    sensor.rotation_euler = (math.radians(90), 0, 0)
    handle = add_cylinder(0.04, 0.55, (0.35, -0.05, 0.05), "Handle", body, root)
    handle.rotation_euler = (0, math.radians(90), 0)
    latch = add_cube((0.12, 0.06, 0.18), (-0.25, 0, 0.05), "Latch", wire, root)


def build_greenhouse(root, body, wire):
    # Base plate
    add_cube((1.3, 0.9, 0.04), (0, 0, -0.05), "BasePlate", wire, root)
    # Walls
    for y, name in ((-0.4, "WallF"), (0.4, "WallB")):
        w = add_cube((1.2, 0.03, 0.7), (0, y, 0.3), name, body, root)
        add_wireframe_modifier(w, 0.01)
    for x, name in ((-0.6, "WallL"), (0.6, "WallR")):
        w = add_cube((0.03, 0.8, 0.7), (x, 0, 0.3), name, body, root)
        add_wireframe_modifier(w, 0.01)
    # Roof panes
    for sign, name in ((-1, "RoofL"), (1, "RoofR")):
        r = add_cube((0.7, 0.85, 0.03), (sign * 0.28, 0, 0.8), name, body, root)
        r.rotation_euler = (0, sign * math.radians(-35), 0)
        add_wireframe_modifier(r, 0.01)
    # Plant beds
    for x in (-0.3, 0.3):
        add_cube((0.4, 0.5, 0.12), (x, 0, 0.05), f"Bed_{x}", wire, root)
        for i in range(3):
            add_uv_sphere(0.06, (x - 0.1 + i * 0.1, 0, 0.2), f"Plant_{x}_{i}", body, root)
    # Hanging lights
    for x in (-0.25, 0, 0.25):
        add_uv_sphere(0.04, (x, 0, 0.55), f"Bulb_{x}", wire, root)


def build_smart_home(root, body, wire):
    # Main house body
    house = add_cube((1.2, 0.8, 0.7), (0, 0, 0.15), "House", body, root)
    add_wireframe_modifier(house, 0.012)
    # Garage
    garage = add_cube((0.45, 0.7, 0.35), (-0.55, 0, -0.05), "Garage", body, root)
    add_wireframe_modifier(garage, 0.01)
    # Roof
    roof = add_cube((1.3, 0.9, 0.08), (0, 0, 0.55), "Roof", wire, root)
    # Windows
    for z in (0.05, 0.35):
        w = add_cube((0.5, 0.02, 0.25), (0.25, -0.41, z), f"Win_{z}", wire, root)
    # Floating icon hexes (as small discs)
    icons = [
        (-1.0, 0.2, 0.2),
        (-0.8, 0.3, 0.7),
        (-0.3, 0.4, 1.0),
        (0.0, 0.5, 1.15),
        (0.4, 0.4, 1.0),
        (1.0, 0.2, 0.5),
        (0.9, -0.1, 0.1),
    ]
    for i, (x, y, z) in enumerate(icons):
        d = add_cylinder(0.1, 0.02, (x, y, z), f"Icon_{i}", wire, root)
        d.rotation_euler = (math.radians(90), 0, 0)


def build_lighting_kit(root, body, wire):
    # Puck light
    puck = add_cylinder(0.35, 0.12, (0, 0, 0.55), "Puck", body, root)
    add_wireframe_modifier(puck, 0.01)
    # Coiled LED spirals (approx as tori / stacked rings)
    for side, sx in (("L", -0.55), ("R", 0.55)):
        for i in range(5):
            r = 0.12 - i * 0.015
            c = add_cylinder(r, 0.03, (sx, 0, 0.15 + i * 0.05), f"Coil_{side}_{i}", wire, root)
    # Straight strips
    for i, (x, y) in enumerate([(-0.25, -0.45), (0, -0.55), (0.25, -0.45)]):
        s = add_cube((0.08, 0.7, 0.04), (x, y, 0.05), f"Strip_{i}", body, root)
        s.rotation_euler = (math.radians(15), 0, math.radians((i - 1) * 12))
        tip = add_cube((0.1, 0.08, 0.06), (x, y - 0.4, 0.0), f"Plug_{i}", wire, root)
    # Cable
    cable = add_cylinder(0.025, 0.25, (0.45, -0.2, 0.0), "Cable", wire, root)
    cable.rotation_euler = (0, math.radians(70), math.radians(30))


def build_solar_power_unit(root, body, wire):
    base = add_cube((1.1, 0.7, 0.35), (0, 0, 0.0), "Inverter", body, root)
    add_wireframe_modifier(base, 0.012)
    # Struts
    for x in (-0.25, 0.25):
        s = add_cube((0.06, 0.06, 0.45), (x, 0, 0.35), f"Strut_{x}", wire, root)
        s.rotation_euler = (math.radians(-25), 0, 0)
    # Panels
    for i, x in enumerate((-0.4, 0, 0.4)):
        p = add_cube((0.35, 0.55, 0.03), (x, -0.05, 0.65), f"Panel_{i}", body, root)
        p.rotation_euler = (math.radians(-40), 0, 0)
        add_wireframe_modifier(p, 0.008)


def build_storage_tank(root, body, wire):
    tank = add_cylinder(0.4, 1.1, (0, 0, 0.35), "Tank", body, root, vertices=48)
    add_wireframe_modifier(tank, 0.01)
    # Ribs
    for i, z in enumerate((-0.05, 0.2, 0.45, 0.7)):
        add_cylinder(0.42, 0.03, (0, 0, z), f"Rib_{i}", wire, root, vertices=48)
    # Hatch
    add_cylinder(0.12, 0.06, (0, 0, 0.95), "Hatch", wire, root)
    # Pipe / ladder
    add_cylinder(0.04, 1.0, (0.45, 0, 0.35), "Pipe", wire, root)
    for i in range(6):
        add_cube((0.12, 0.03, 0.03), (0.5, 0, -0.05 + i * 0.18), f"Rung_{i}", wire, root)
    # Legs
    for x, y in ((-0.35, -0.35), (-0.35, 0.35), (0.35, -0.35), (0.35, 0.35)):
        add_cube((0.06, 0.06, 0.35), (x, y, -0.35), f"Leg_{x}_{y}", wire, root)
    # Cross braces
    for y in (-0.35, 0.35):
        b = add_cube((0.7, 0.03, 0.03), (0, y, -0.4), f"Brace_{y}", wire, root)


BUILDERS = {
    "control-console": build_control_console,
    "smart-door-lock": build_smart_door_lock,
    "greenhouse": build_greenhouse,
    "smart-home": build_smart_home,
    "lighting-kit": build_lighting_kit,
    "solar-power-unit": build_solar_power_unit,
    "storage-tank": build_storage_tank,
}


def configure_render(out_dir):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = SAMPLES
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 0.4
    scene.eevee.bloom_intensity = 0.35
    scene.eevee.bloom_radius = 5.0
    scene.eevee.use_gtao = True
    scene.eevee.use_ssr = True
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    scene.render.filepath = os.path.join(out_dir, "")
    scene.render.fps = 30
    scene.frame_start = 0
    scene.frame_end = 179


def render_scene(scene_name):
    out_dir = os.path.join(OUT_ROOT, scene_name, "frames")
    os.makedirs(out_dir, exist_ok=True)

    clear_scene()
    setup_world_and_floor()
    setup_projector()
    setup_camera()

    body = make_emissive(f"{scene_name}_body", strength=10.0, alpha=0.32)
    wire = make_wire_mat(f"{scene_name}_wire", strength=22.0)
    root = new_root("HoloRoot")

    BUILDERS[scene_name](root, body, wire)

    # Normalize hologram height slightly per scene
    configure_render(out_dir)

    # Animate exact 2° Z rotation, constant velocity
    root.rotation_mode = "XYZ"
    root.rotation_euler = (0.0, 0.0, 0.0)
    root.keyframe_insert(data_path="rotation_euler", frame=0)
    root.rotation_euler = (0.0, 0.0, math.radians(358))
    root.keyframe_insert(data_path="rotation_euler", frame=179)

    # Linear interpolation, no easing
    if root.animation_data and root.animation_data.action:
        for fcurve in root.animation_data.action.fcurves:
            for kp in fcurve.keyframe_points:
                kp.interpolation = "LINEAR"

    # Render each frame to zero-padded name NNN.png
    scene = bpy.context.scene
    for frame in range(180):
        scene.frame_set(frame)
        # Enforce exact angle each frame (avoid float drift)
        root.rotation_euler = (0.0, 0.0, math.radians(frame * 2.0))
        path = os.path.join(out_dir, f"{frame:03d}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if frame % 30 == 0:
            print(f"[{scene_name}] frame {frame:03d} / 179 ({frame*2}°)", flush=True)

    print(f"[{scene_name}] DONE -> {out_dir}", flush=True)


def main():
    names = list(BUILDERS.keys()) if SCENES == "all" else [
        s.strip() for s in SCENES.split(",") if s.strip()
    ]
    for name in names:
        if name not in BUILDERS:
            print(f"Unknown scene: {name}", file=sys.stderr)
            continue
        render_scene(name)


if __name__ == "__main__":
    main()
