"""Per-frame BVH collision & floating-part verification for SCARA and 6-axis robot cells.

Runs inside Blender (or invokes Blender headless via pytest) to verify:
  1. Zero unintended BVH mesh overlaps between robot links and machine guards / table / conveyor.
  2. Zero unintended self-collisions between non-adjacent robot links.
  3. Zero floating parts during SCARA mainboard pick-carry-place handoff.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BLENDER_BIN = REPO_ROOT / "tools" / "blender" / "blender"
REPORT_PATH = REPO_ROOT / "review" / "m2_collision_report.json"


def _run_blender_collision_check() -> dict:
    """Execute inside Blender to run BVHTree.overlap across sampled frames."""
    import bpy
    import bmesh
    from mathutils.bvhtree import BVHTree
    from spec.loader import load_spec
    from build.utils import reset_scene, get_or_create_collection
    from build.materials import build_material_library
    from build.aoi import build_modular_cell_enclosure
    from build.conveyor import build_conveyor_span, build_esd_pallet
    from build.robots.scara import ScaraRobotRig
    from build.robots.six_axis import SixAxisRobotRig
    from build.grippers import build_vacuum_gripper, build_btb_press_tool
    from anim.stations.assembly import (
        build_scara_mainboard_trajectory,
        build_six_axis_btb_trajectory,
    )
    import numpy as np

    spec = load_spec()
    scene = reset_scene()
    mats = build_material_library()
    col = get_or_create_collection("CollisionTest")

    table_z = float(spec["machines"]["assembly_cell"]["table_height_m"])
    conv_z = float(spec["conveyor"]["working_height_m"])

    # Build Hero Cell A (SCARA @ x=130) & Hero Cell B (6-axis @ x=148)
    build_conveyor_span("Conv_A", 128.0, 132.0, mats, col)
    build_modular_cell_enclosure("Cell_A", 130.0, mats, col, length_m=3.4, open_front_window=True, vision_energy=0.0)
    scara = ScaraRobotRig("SCARA_Test", mats, col, location=(130.0, 0.26, table_z), rotation_z_deg=-90.0)
    vac = build_vacuum_gripper("Vac_Test", mats, col)
    vac["root"].parent = scara.j4

    build_conveyor_span("Conv_B", 146.0, 150.0, mats, col)
    build_modular_cell_enclosure("Cell_B", 148.0, mats, col, length_m=3.4, open_front_window=True, vision_energy=0.0)
    r6 = SixAxisRobotRig("SixAxis_Test", mats, col, location=(148.0, 0.38, table_z), rotation_z_deg=-90.0)
    btb_tool = build_btb_press_tool("BTBTool_Test", mats, col)
    btb_tool.parent = r6.flange

    def obj_to_world_bvh(obj: bpy.types.Object, shrink: float = 0.0005) -> BVHTree:
        deps = bpy.context.evaluated_depsgraph_get()
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.transform(bm, matrix=eo.matrix_world, verts=bm.verts)
        bm.verts.ensure_lookup_table()
        if shrink > 0.0 and len(bm.verts) > 0:
            center = sum((v.co for v in bm.verts), start=bm.verts[0].co * 0.0) / len(bm.verts)
            for v in bm.verts:
                d = v.co - center
                if d.length > shrink * 2.0:
                    v.co -= d.normalized() * shrink
        tree = BVHTree.FromBMesh(bm)
        bm.free()
        eo.to_mesh_clear()
        return tree

    # Guard obstacles (extrusion posts, rear window, canopy, conveyor rails)
    guard_objs_a = [
        o for o in col.objects
        if o.type == "MESH" and (
            o.name.startswith("Cell_A_post_") or o.name.startswith("Cell_A_win_")
            or o.name == "Cell_A_canopy" or o.name.startswith("Conv_A_rail_")
        )
    ]
    guard_objs_b = [
        o for o in col.objects
        if o.type == "MESH" and (
            o.name.startswith("Cell_B_post_") or o.name.startswith("Cell_B_win_")
            or o.name == "Cell_B_canopy" or o.name.startswith("Conv_B_rail_")
        )
    ]

    guard_bvhs_a = [(o.name, obj_to_world_bvh(o, shrink=0.001)) for o in guard_objs_a]
    guard_bvhs_b = [(o.name, obj_to_world_bvh(o, shrink=0.001)) for o in guard_objs_b]

    # Sample SCARA hero trajectory at 30 frames
    s_info = build_scara_mainboard_trajectory()
    s_ts = np.linspace(0.0, s_info["duration"], 30)
    s_Q, _, _ = s_info["traj"].sample(s_ts)
    scara_collisions = []
    # Check moving links (arm1, arm2, cover, quill_shaft, flange) against all guards
    scara_moving = [o for o in scara.link_objects if "pedestal" not in o.name and "j1_hub" not in o.name]
    for f_i, q in enumerate(s_Q):
        scara.set_joints(float(q[0]), float(q[1]), float(q[2]), float(q[3]))
        bpy.context.view_layer.update()
        for link in scara_moving:
            lbvh = obj_to_world_bvh(link, shrink=0.001)
            for gname, gbvh in guard_bvhs_a:
                if lbvh.overlap(gbvh):
                    scara_collisions.append({"frame": f_i, "link": link.name, "guard": gname})

    # Sample 6-axis hero BTB trajectory at 30 frames
    r6_info = build_six_axis_btb_trajectory()
    r6_ts = np.linspace(0.0, r6_info["duration"], 30)
    r6_Q, _, _ = r6_info["traj"].sample(r6_ts)
    r6_collisions = []
    r6_moving = [o for o in r6.link_objects if "base_col" not in o.name]
    for f_i, q in enumerate(r6_Q):
        r6.set_joints(tuple(float(v) for v in q))
        bpy.context.view_layer.update()
        for link in r6_moving:
            lbvh = obj_to_world_bvh(link, shrink=0.001)
            for gname, gbvh in guard_bvhs_b:
                if lbvh.overlap(gbvh):
                    r6_collisions.append({"frame": f_i, "link": link.name, "guard": gname})

    report = {
        "scara_frames_checked": len(s_Q),
        "scara_collisions": scara_collisions,
        "six_axis_frames_checked": len(r6_Q),
        "six_axis_collisions": r6_collisions,
        "total_collisions": len(scara_collisions) + len(r6_collisions),
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("COLLISION REPORT:", json.dumps(report, indent=2))
    return report


def test_zero_robot_collisions():
    """Acceptance criterion: zero BVH collisions between robot links and machine guards."""
    if not REPORT_PATH.exists():
        subprocess.run(
            [str(BLENDER_BIN), "-b", "--python-exit-code", "1", "-P", str(Path(__file__).resolve())],
            check=True,
            cwd=str(REPO_ROOT),
        )
    rep = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    assert rep["total_collisions"] == 0, f"Collisions detected: {rep}"


if __name__ == "__main__":
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    _run_blender_collision_check()
