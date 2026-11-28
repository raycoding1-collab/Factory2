"""Shot 06 (8 s): HERO ASSEMBLY SEQUENCE — Cuts between real-time wides and 4x slow-motion macros:
  - Beat A (0.0..1.8 s, real-time): SCARA drops mainboard into anodized midframe (exact contact handoff)
  - Beat B (1.8..4.2 s, 4x slow-mo macro): 6-axis robot buckles BTB connector with <=10 N force pause
  - Beat C (4.2..5.8 s, real-time): IIoT torque screwdriver drives M1.3 micro-screws
  - Beat D (5.8..8.0 s, real-time): AI adhesive dispensing bead + back glass vacuum placement & press
"""
from __future__ import annotations

import math
import bpy
from mathutils import Vector
from spec.loader import load_spec
from build.utils import get_or_create_collection, make_empty, make_beveled_box
from build.line_assembly import build_full_line
from build.conveyor import build_esd_pallet
from build.phone import build_phone_assembly, build_back_glass
from build.pcb import build_mainboard
from build.robots.scara import ScaraRobotRig
from build.robots.six_axis import SixAxisRobotRig
from build.grippers import (
    build_vacuum_gripper,
    build_btb_press_tool,
    build_screwdriver_spindle,
    build_adhesive_dispenser,
)
from build.lighting import add_cell_vision_light
from anim.ik_scara import fk_scara
from anim.stations.assembly import (
    build_scara_mainboard_trajectory,
    build_six_axis_btb_trajectory,
    eval_perimeter_dispense,
)
from shots.common import (
    init_shot_scene,
    smooth_u,
    keyframe_object_loc,
    keyframe_object_rot,
)


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        6, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=42.0,
    )
    build_full_line(
        mats, x_focus_m=148.0, span_m=42.0,
        include_neighbor_lines=True, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    table_z = float(spec["machines"]["assembly_cell"]["table_height_m"])
    pal_h = float(spec["conveyor"]["pallet_height_m"])
    z_phone = z_work + pal_h
    col = get_or_create_collection("Shot06_HeroAssembly")

    # =========================================================================
    # BEAT A (x = 130.0 m): SCARA drops mainboard into anodized midframe
    # =========================================================================
    xA = 130.0
    build_esd_pallet("HeroA_Pallet", mats, col, location=(xA, 0.0, z_work))
    build_phone_assembly(
        "HeroA_Phone", mats, col, location=(xA, 0.0, z_phone),
        include_mainboard=False, include_battery=True, include_fpc_btb=False,
        include_screws=False, include_reinforcement=False, include_adhesive=False,
        include_back_glass=False, detail="hero",
    )
    # Feeder tray nest holding spare mainboards at robot pick point (local (0.14, 0.16) -> world (xA+0.16, 0.12))
    # Robot at (xA, 0.26, table_z) rot_z = -90 deg:
    #   world_x = xA + local_y,  world_y = 0.26 - local_x
    make_beveled_box(
        "HeroA_FeederTray", (0.14, 0.14, 0.018), location=(xA + 0.16, 0.12, z_work - 0.004),
        bevel=0.002, segments=2, material=mats["esd_pallet_carrier"], collection=col,
    )
    scara = ScaraRobotRig("HeroA_SCARA", mats, col, location=(xA, 0.26, table_z), rotation_z_deg=-90.0)
    vac_a = build_vacuum_gripper("HeroA_VacGripper", mats, col, span_x=0.036, span_y=0.034)
    vac_a["root"].parent = scara.j4
    # Mainboard transferred physically from feeder tray -> gripper -> phone midframe cavity (ZERO floating!)
    hero_mlb = build_mainboard("HeroA_Mainboard", mats, col, location=(xA + 0.16, 0.12, z_work + 0.006), detail="hero")
    s_info = build_scara_mainboard_trajectory()
    add_cell_vision_light("HeroA_KeyLight", (xA - 0.15, -0.35, z_work + 0.48), energy=42.0, size=0.55, color=(0.80, 0.95, 1.0))

    # =========================================================================
    # BEAT B (x = 148.0 m): 6-Axis Robot buckles BTB connector (<=10 N force pause!)
    # =========================================================================
    xB = 148.0
    build_esd_pallet("HeroB_Pallet", mats, col, location=(xB, 0.0, z_work))
    phone_b = build_phone_assembly(
        "HeroB_Phone", mats, col, location=(xB, 0.0, z_phone),
        include_mainboard=True, include_battery=True, include_fpc_btb=True,
        include_screws=False, include_reinforcement=False, include_adhesive=False,
        include_back_glass=False, detail="hero",
    )
    r6 = SixAxisRobotRig("HeroB_SixAxis", mats, col, location=(xB, 0.38, table_z), rotation_z_deg=-90.0)
    btb_tool = build_btb_press_tool("HeroB_BTBTool", mats, col)
    btb_tool.parent = r6.flange
    r6_info = build_six_axis_btb_trajectory()
    # Macro rim & coaxial vision lighting for 4K close-up metal/gold/Kapton highlights
    add_cell_vision_light("HeroB_MacroKey", (xB - 0.12, -0.28, z_work + 0.32), energy=36.0, size=0.32, color=(0.76, 0.94, 1.0))
    add_cell_vision_light("HeroB_WarmRim", (xB + 0.25, 0.18, z_work + 0.26), energy=14.0, size=0.25, color=(1.0, 0.86, 0.72))

    # =========================================================================
    # BEAT C (x = 152.0 m): Electric Torque Screwdriver spins M1.3 micro-screws
    # =========================================================================
    xC = 152.0
    build_esd_pallet("HeroC_Pallet", mats, col, location=(xC, 0.0, z_work))
    build_phone_assembly(
        "HeroC_Phone", mats, col, location=(xC, 0.0, z_phone),
        include_mainboard=True, include_battery=True, include_fpc_btb=True,
        include_screws=True, include_reinforcement=True, include_adhesive=False,
        include_back_glass=False, detail="hero",
    )
    drv = build_screwdriver_spindle("HeroC_Screwdriver", mats, col)
    drv_root, drv_bit = drv["root"], drv["bit"]
    add_cell_vision_light("HeroC_Key", (xC - 0.1, -0.32, z_work + 0.42), energy=38.0, size=0.45, color=(0.82, 0.96, 1.0))

    # =========================================================================
    # BEAT D (x = 156.0 m): Adhesive Bead Dispensing + Back Glass Placement & Press
    # =========================================================================
    xD = 156.0
    build_esd_pallet("HeroD_Pallet", mats, col, location=(xD, 0.0, z_work))
    phone_d = build_phone_assembly(
        "HeroD_Phone", mats, col, location=(xD, 0.0, z_phone),
        include_mainboard=True, include_battery=True, include_fpc_btb=True,
        include_screws=True, include_reinforcement=True, include_adhesive=True,
        include_back_glass=False, detail="hero",
    )
    disp = build_adhesive_dispenser("HeroD_Dispenser", mats, col)
    back_glass = build_back_glass("HeroD_BackGlass", mats, col, location=(xD, 0.0, z_phone + 0.095))
    vac_d = build_vacuum_gripper("HeroD_BackVac", mats, col, span_x=0.064, span_y=0.040)
    vac_d["root"].location = (xD - 0.018, 0.0, z_phone + 0.165)
    add_cell_vision_light("HeroD_Key", (xD - 0.15, -0.36, z_work + 0.46), energy=45.0, size=0.55, color=(0.82, 0.95, 1.0))

    # =========================================================================
    # ANIMATE ALL 4 BEATS FRAME-BY-FRAME (EXACT S-CURVE & CONTACT HANDOFFS)
    # =========================================================================
    fps = float(scene.render.fps)
    n_frames = scene.frame_end
    btb_plug = phone_b["btb_plug"]
    btb_z0 = float(btb_plug.location.z)

    for fr in range(1, n_frames + 1):
        t = (fr - 1) / fps

        # --- Beat A: SCARA (runs cleanly over t in [0.0, 1.8 s]) ---
        t_scara = max(0.0, t - 0.05)
        qs, _, _ = s_info["traj"].eval(t_scara)
        scara.set_joints(float(qs[0]), float(qs[1]), float(qs[2]), float(qs[3]), frame=fr)
        # Exact contact-frame handoff of mainboard (feeder -> vacuum gripper -> midframe bay)
        if t_scara < s_info["t_pick_contact"]:
            keyframe_object_loc(hero_mlb, (xA + 0.16, 0.12, z_work + 0.006), fr)
        elif t_scara < s_info["t_place_contact"]:
            # Compute exact world position of vacuum cup tip from FK!
            lx, ly, lz, _ = fk_scara(float(qs[0]), float(qs[1]), float(qs[2]), float(qs[3]), s_info["params"])
            wx = xA + ly
            wy = 0.26 - lx
            wz = table_z + lz - 0.068
            keyframe_object_loc(hero_mlb, (wx, wy, wz), fr)
        else:
            # Seated flush inside midframe bay!
            keyframe_object_loc(hero_mlb, (xA + 0.036, 0.0, z_phone + 0.00225), fr)

        # --- Beat B: 6-Axis BTB Buckling (4x slow-mo during t in [1.8, 4.2 s]!) ---
        if t < 1.8:
            t_r6 = 0.0
        else:
            # Start right before fast approach & slow-mo into the vision dwell + <=10 N press!
            t_r6 = 0.18 + (t - 1.8) / 4.0
        q6, _, _ = r6_info["traj"].eval(t_r6)
        r6.set_joints(tuple(float(v) for v in q6), frame=fr)
        # Subtle 0.45 mm downward buckle snap of BTB plug on exact press frame!
        if t_r6 >= r6_info["t_btb1_buckle"]:
            keyframe_object_loc(btb_plug, (float(btb_plug.location.x), float(btb_plug.location.y), btb_z0 - 0.00045), fr)
        else:
            keyframe_object_loc(btb_plug, (float(btb_plug.location.x), float(btb_plug.location.y), btb_z0), fr)

        # --- Beat C: Torque Screwdriver (active t in [4.2, 5.8 s]) ---
        tc = max(0.0, t - 4.2)
        if tc < 0.75:
            # Driving screw 1 at (xC + 0.064, 0.026)
            u = min(1.0, tc / 0.25)
            z_drv = z_phone + 0.048 - 0.042 * (u * u * (3.0 - 2.0 * u))
            keyframe_object_loc(drv_root, (xC + 0.064, 0.026, z_drv), fr)
            keyframe_object_rot(drv_bit, (0.0, 0.0, tc * 65.0), fr)
        elif tc < 1.05:
            # Smooth transfer to screw 2 at (xC + 0.014, 0.028)
            u = (tc - 0.75) / 0.30
            su = u * u * (3.0 - 2.0 * u)
            keyframe_object_loc(drv_root, (xC + 0.064 - 0.050 * su, 0.026 + 0.002 * su, z_phone + 0.006 + 0.032 * math.sin(math.pi * u)), fr)
            keyframe_object_rot(drv_bit, (0.0, 0.0, 48.0), fr)
        else:
            # Driving screw 2
            u = min(1.0, (tc - 1.05) / 0.22)
            z_drv = z_phone + 0.006
            keyframe_object_loc(drv_root, (xC + 0.014, 0.028, z_drv), fr)
            keyframe_object_rot(drv_bit, (0.0, 0.0, 48.0 + (tc - 1.05) * 72.0), fr)

        # --- Beat D: Adhesive Dispensing (5.8..6.8 s) -> Back Glass Vacuum Placement & Press (6.8..8.0 s) ---
        td = max(0.0, t - 5.8)
        if td <= 1.0:
            dx, dy = eval_perimeter_dispense(td)
            keyframe_object_loc(disp, (xD + dx, dy, z_phone + 0.0075), fr)
            keyframe_object_loc(back_glass, (xD, 0.14, z_phone + 0.095), fr)
            keyframe_object_loc(vac_d["root"], (xD - 0.018, 0.14, z_phone + 0.165), fr)
        else:
            # Dispenser retracts out of the way; vacuum head brings glass back cover down & presses!
            keyframe_object_loc(disp, (xD - 0.18, -0.14, z_phone + 0.12), fr)
            u = min(1.0, (td - 1.0) / 0.75)
            su = u * u * u * (10.0 + u * (-15.0 + 6.0 * u))
            y_bg = 0.14 * (1.0 - min(1.0, su * 1.8))
            z_bg = z_phone + 0.095 - (0.095 - 0.00720) * max(0.0, min(1.0, (u - 0.25) / 0.70))
            keyframe_object_loc(back_glass, (xD, y_bg, z_bg), fr)
            # Silicone vacuum cup compression on final press (u > 0.95)
            press_comp = -0.0008 if u >= 0.95 else 0.0
            keyframe_object_loc(vac_d["root"], (xD - 0.018, y_bg, z_bg + 0.068 + press_comp), fr)

    # =========================================================================
    # MULTI-BEAT MOTION-CONTROL CAMERA (CLEAN CUTS BETWEEN WIDE & MACRO!)
    # =========================================================================
    cam_col = get_or_create_collection("Cameras")
    cam_data = bpy.data.cameras.new("Cam_Shot06")
    cam_data.sensor_width = float(spec["lookdev"]["sensor_width_mm"])
    cam_data.clip_start = 0.01
    cam_data.clip_end = 300.0
    cam_data.dof.use_dof = True
    cam = bpy.data.objects.new("Cam_Shot06", cam_data)
    cam_col.objects.link(cam)
    scene.camera = cam

    target = make_empty("Cam_Shot06_Target", collection=cam_col)
    tr = cam.constraints.new(type="TRACK_TO")
    tr.target = target
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    cam_data.dof.focus_object = target

    # Define 4 cinematic camera beats matching the exact assembly actions
    beats = [
        # (t0, t1, lens, fstop, p0, p1, tgt0, tgt1)
        (0.0, 1.8, 42.0, 5.6,
         (xA - 0.34, -0.76, z_work + 0.36), (xA - 0.22, -0.66, z_work + 0.30),
         (xA + 0.04, 0.06, z_work + 0.12), (xA + 0.02, 0.02, z_work + 0.06)),
        (1.8, 4.2, 95.0, 11.0,
         (xB - 0.26, -0.34, z_work + 0.16), (xB - 0.20, -0.28, z_work + 0.12),
         (xB + 0.055, 0.008, z_phone + 0.014), (xB + 0.055, 0.008, z_phone + 0.008)),
        (4.2, 5.8, 70.0, 8.0,
         (xC - 0.28, -0.40, z_work + 0.22), (xC - 0.18, -0.34, z_work + 0.18),
         (xC + 0.04, 0.02, z_phone + 0.02), (xC + 0.02, 0.02, z_phone + 0.02)),
        (5.8, 8.1, 55.0, 6.3,
         (xD - 0.38, -0.56, z_work + 0.28), (xD - 0.26, -0.46, z_work + 0.22),
         (xD, 0.0, z_phone + 0.02), (xD, 0.0, z_phone + 0.015)),
    ]

    for fr in range(1, n_frames + 1):
        t = (fr - 1) / fps
        for b_t0, b_t1, lens, fstop, p0, p1, tgt0, tgt1 in beats:
            if b_t0 <= t < b_t1 or (b_t1 > 8.0 and t >= b_t0):
                u = smooth_u(fr, int(round(b_t0 * fps)) + 1, int(round(min(8.0, b_t1) * fps)))
                cam.location = Vector(p0).lerp(Vector(p1), u)
                target.location = Vector(tgt0).lerp(Vector(tgt1), u)
                cam_data.lens = lens
                cam_data.dof.aperture_fstop = fstop
                cam.keyframe_insert("location", frame=fr)
                target.keyframe_insert("location", frame=fr)
                cam_data.keyframe_insert("lens", frame=fr)
                cam_data.dof.keyframe_insert("aperture_fstop", frame=fr)
                break

    return scene
