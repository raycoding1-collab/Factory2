"""Lighting and Cycles / AgX lookdev setup supporting `lights_out` and `lit` modes."""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from build.utils import get_or_create_collection


def configure_render_engine(
    scene: bpy.types.Scene,
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
) -> None:
    """Configure Cycles CPU, AgX Medium-High Contrast, motion blur (180 deg shutter), and OIDN."""
    spec = load_spec()
    prof = spec["render_profiles"][profile_name]
    look = spec["lookdev"]
    mode = lighting_mode or spec["project"]["lighting_mode"]

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(prof["samples"])
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = max(0.05, float(prof["adaptive_threshold"]))
    scene.cycles.adaptive_min_samples = 4
    scene.cycles.use_denoising = bool(prof["use_denoising"])
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_prefilter = "FAST"
    scene.cycles.use_fast_gi = True
    scene.cycles.ao_bounces = 1
    scene.cycles.ao_bounces_render = 1
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 3
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_direct = 12.0
    scene.cycles.sample_clamp_indirect = 5.0
    scene.render.use_persistent_data = True

    if threads is not None and threads > 0:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = int(threads)
    else:
        scene.render.threads_mode = "AUTO"

    scene.render.resolution_x = int(prof["width"])
    scene.render.resolution_y = int(prof["height"])
    scene.render.resolution_percentage = 100
    scene.render.fps = int(prof["fps"])

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = str(int(prof["bit_depth"]))

    # 180-degree shutter motion blur
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = float(look["shutter_angle_deg"]) / 360.0

    # AgX color management
    scene.view_settings.view_transform = str(look["view_transform"])
    scene.view_settings.look = str(look["look"])
    scene.view_settings.exposure = (
        float(look["exposure_lights_out"]) if mode == "lights_out" else float(look["exposure_lit"])
    )


def setup_world_and_hall_lighting(
    scene: bpy.types.Scene,
    x_focus_m: float = 148.0,
    lighting_mode: str | None = None,
    span_m: float = 60.0,
) -> bpy.types.Collection:
    """Create cleanroom ambient world + either lights-out machine accents or lit HEPA ceiling lights."""
    spec = load_spec()
    mode = lighting_mode or spec["project"]["lighting_mode"]
    col = get_or_create_collection("Lighting")

    world = bpy.data.worlds.new("FactoryWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if mode == "lights_out":
        # Deep cool industrial dark — keeps silhouette & floor specular detail without crushing blacks
        bg.inputs["Color"].default_value = (0.012, 0.018, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.35
    else:
        bg.inputs["Color"].default_value = (0.85, 0.90, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    ceil_z = float(spec["factory"]["hall"]["ceiling_height_m"]) - 0.15

    if mode == "lit":
        # Bright cleanroom HEPA LED ceiling panels across the focused span
        x0 = max(-10.0, x_focus_m - span_m)
        x1 = min(320.0, x_focus_m + span_m)
        x = x0
        idx = 0
        while x <= x1:
            for y in (-6.0, 0.0, 6.0):
                ld = bpy.data.lights.new(f"HEPA_Lit_{idx}", type="AREA")
                ld.shape = "RECTANGLE"
                ld.size = 2.4
                ld.size_y = 1.2
                ld.energy = 850.0
                ld.color = (0.94, 0.97, 1.0)
                lo = bpy.data.objects.new(f"HEPA_Lit_{idx}", ld)
                lo.location = (x, y, ceil_z)
                col.objects.link(lo)
                idx += 1
            x += 6.0
    else:
        # Lights-out: subtle cold overhead safety/spill strips along corridor + crisp enclosure task lights
        x0 = max(-10.0, x_focus_m - span_m)
        x1 = min(320.0, x_focus_m + span_m)
        x = x0
        idx = 0
        while x <= x1:
            # Faint blue-white aisle guidance spill from distant control ceiling strips
            ld = bpy.data.lights.new(f"DarkHall_Rim_{idx}", type="AREA")
            ld.shape = "RECTANGLE"
            ld.size = 4.2
            ld.size_y = 0.30
            ld.energy = 85.0
            ld.color = (0.58, 0.80, 1.0)
            ld.spread = math.radians(115.0)
            lo = bpy.data.objects.new(f"DarkHall_Rim_{idx}", ld)
            lo.location = (x, 2.8, ceil_z)
            col.objects.link(lo)
            idx += 1
            x += 18.0

    return col


def add_cell_vision_light(
    name: str,
    location: tuple[float, float, float],
    energy: float = 28.0,
    size: float = 0.45,
    color: tuple[float, float, float] = (0.72, 0.93, 1.0),
    spread_deg: float = 75.0,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Add an enclosure-internal machine-vision bar/ring/coaxial light."""
    col = collection or get_or_create_collection("Lighting")
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size * 0.45
    ld.energy = energy
    ld.color = color
    ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location = location
    lo.rotation_euler = rotation
    col.objects.link(lo)
    return lo
