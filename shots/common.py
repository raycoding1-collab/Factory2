"""Shared camera rig, Cycles/AgX initialization, and exact per-frame S-curve keyframing helpers."""
from __future__ import annotations

import math
import bpy
from mathutils import Vector
from spec.loader import load_spec, get_shot
from build.utils import reset_scene, get_or_create_collection, make_empty
from build.materials import build_material_library
from build.lighting import configure_render_engine, setup_world_and_hall_lighting
from build.compositor import setup_compositor


def init_shot_scene(
    shot_id: int,
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
    span_m: float = 55.0,
) -> tuple[bpy.types.Scene, dict[str, bpy.types.Material], dict]:
    """Reset scene, build PBR materials, configure Cycles/AgX/Compositor & frame range for shot_id."""
    spec = load_spec()
    shot = get_shot(shot_id)
    scene = reset_scene()
    mats = build_material_library()
    mode = lighting_mode or spec["project"]["lighting_mode"]

    configure_render_engine(scene, profile_name=profile_name, lighting_mode=mode, threads=threads)
    if fps_override is not None:
        scene.render.fps = int(fps_override)
    if samples_override is not None:
        scene.cycles.samples = int(samples_override)

    fps = scene.render.fps
    n_frames = max(1, int(round(float(shot["duration_s"]) * fps)))
    scene.frame_start = 1
    scene.frame_end = n_frames

    setup_world_and_hall_lighting(
        scene,
        x_focus_m=float(shot["x_focus_m"]),
        lighting_mode=mode,
        span_m=span_m,
    )
    setup_compositor(scene)
    return scene, mats, shot


def smooth_u(frame: int, f_start: int, f_end: int) -> float:
    """Quintic C2 motion-control ease-in-out in [0, 1]."""
    if f_end <= f_start:
        return 0.0
    u = max(0.0, min(1.0, (frame - f_start) / float(f_end - f_start)))
    return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))


def create_motion_control_camera(
    scene: bpy.types.Scene,
    name: str,
    pos_start: tuple[float, float, float],
    pos_end: tuple[float, float, float],
    target_start: tuple[float, float, float],
    target_end: tuple[float, float, float],
    lens_mm: float = 35.0,
    fstop: float = 5.6,
    use_dof: bool = True,
    f_start: int | None = None,
    f_end: int | None = None,
) -> bpy.types.Object:
    """Create a 36 mm full-frame motion-control camera with smooth Bezier-eased crane/dolly move."""
    col = get_or_create_collection("Cameras")
    cam_data = bpy.data.cameras.new(name)
    cam_data.sensor_width = float(load_spec()["lookdev"]["sensor_width_mm"])
    cam_data.lens = float(lens_mm)
    cam_data.clip_start = 0.01
    cam_data.clip_end = 450.0

    cam = bpy.data.objects.new(name, cam_data)
    col.objects.link(cam)
    scene.camera = cam

    target = make_empty(f"{name}_Target", location=target_start, collection=col)

    # Track-To constraint for rock-solid motion-control framing
    tr = cam.constraints.new(type="TRACK_TO")
    tr.target = target
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"

    if use_dof:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = target
        cam_data.dof.aperture_fstop = float(fstop)

    fs = f_start if f_start is not None else scene.frame_start
    fe = f_end if f_end is not None else scene.frame_end
    p0, p1 = Vector(pos_start), Vector(pos_end)
    t0, t1 = Vector(target_start), Vector(target_end)

    for fr in range(fs, fe + 1):
        u = smooth_u(fr, fs, fe)
        cam.location = p0.lerp(p1, u)
        target.location = t0.lerp(t1, u)
        cam.keyframe_insert(data_path="location", frame=fr)
        target.keyframe_insert(data_path="location", frame=fr)

    return cam


def keyframe_object_loc(obj: bpy.types.Object, loc: tuple[float, float, float], frame: int) -> None:
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def keyframe_object_rot(obj: bpy.types.Object, rot: tuple[float, float, float], frame: int) -> None:
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)
