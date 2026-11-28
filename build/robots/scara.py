"""Procedural 4-axis High-Speed Cleanroom SCARA robot (350 mm reach, 150 mm Z stroke).

Hierarchy strictly matches anim/ik_scara.py:
  root (base on table z=0) -> j1_pivot (rot Z = J1) -> j2_pivot at (+L1, 0, arm2_z) (rot Z = J2)
  -> j3_quill at (+L2, 0, quill_top + J3) -> j4_flange (rot Z = J4).
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from anim.ik_scara import ScaraParams
from build.utils import (
    make_beveled_box,
    make_cylinder,
    make_rounded_plate,
    make_tube_curve,
    make_empty,
)


class ScaraRobotRig:
    """Kinematic Blender rig for a 4-axis SCARA robot."""

    def __init__(
        self,
        name: str,
        mats: dict[str, bpy.types.Material],
        collection: bpy.types.Collection,
        location: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rotation_z_deg: float = 0.0,
    ):
        self.name = name
        self.params = ScaraParams.from_spec()
        r_spec = load_spec()["robots"]["scara"]
        L1 = self.params.l1
        L2 = self.params.l2
        base_h = float(r_spec["base_height_m"])
        arm1_z = float(r_spec["arm1_z_m"])
        arm2_z = float(r_spec["arm2_z_m"])

        self.root = make_empty(
            f"{name}_root",
            location=location,
            rotation=(0.0, 0.0, math.radians(rotation_z_deg)),
            collection=collection,
        )

        # Heavy cleanroom cast base pedestal
        base_plate = make_beveled_box(
            f"{name}_base_plate",
            (0.185, 0.165, 0.022),
            location=(-0.015, 0.0, 0.011),
            bevel=0.002,
            segments=2,
            material=mats["robot_graphite"],
            collection=collection,
        )
        base_plate.parent = self.root

        pedestal = make_beveled_box(
            f"{name}_pedestal",
            (0.145, 0.135, base_h),
            location=(-0.008, 0.0, 0.022 + 0.5 * base_h),
            bevel=0.006,
            segments=3,
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        pedestal.parent = self.root

        # J1 Pivot at (0, 0, arm1_z)
        self.j1 = make_empty(f"{name}_J1", location=(0.0, 0.0, arm1_z), parent=self.root, collection=collection)
        j1_hub = make_cylinder(
            f"{name}_j1_hub",
            radius=0.062,
            depth=0.072,
            vertices=28,
            bevel=0.003,
            location=(0.0, 0.0, 0.0),
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        j1_hub.parent = self.j1

        # Arm 1 link spanning 0 -> +L1
        arm1 = make_rounded_plate(
            f"{name}_arm1",
            L1 + 0.115,
            0.108,
            0.058,
            corner_r=0.052,
            bevel_z=0.003,
            corner_segs=10,
            location=(0.5 * L1, 0.0, 0.0),
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        arm1.parent = self.j1

        # J2 Pivot at (L1, 0, arm2_z - arm1_z)
        self.j2 = make_empty(
            f"{name}_J2",
            location=(L1, 0.0, arm2_z - arm1_z),
            parent=self.j1,
            collection=collection,
        )
        arm2 = make_rounded_plate(
            f"{name}_arm2",
            L2 + 0.110,
            0.098,
            0.066,
            corner_r=0.047,
            bevel_z=0.003,
            corner_segs=10,
            location=(0.5 * L2, 0.0, 0.018),
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        arm2.parent = self.j2

        # Cleanroom dark graphite motor top cover on Arm 2
        cover = make_rounded_plate(
            f"{name}_arm2_cover",
            L2 + 0.072,
            0.082,
            0.042,
            corner_r=0.036,
            bevel_z=0.003,
            corner_segs=8,
            location=(0.5 * L2 + 0.01, 0.0, 0.068),
            material=mats["robot_graphite"],
            collection=collection,
        )
        cover.parent = self.j2

        # Flexible corrugated cleanroom umbilical cable loop from pedestal to Arm 2
        umb = make_tube_curve(
            f"{name}_umbilical",
            [(0.0, 0.0, 0.06), (0.04, 0.03, 0.24), (0.09, 0.01, 0.26), (0.5 * L2, 0.0, 0.09)],
            radius=0.011,
            material=mats["drag_chain_black"],
            collection=collection,
        )
        umb.parent = self.j2

        # J3 Ball-screw spline quill translating along Z inside Arm 2 tip (x = L2)
        self.quill_local_z0 = self.params.quill_top_z - arm2_z
        self.j3 = make_empty(
            f"{name}_J3",
            location=(L2, 0.0, self.quill_local_z0),
            parent=self.j2,
            collection=collection,
        )
        quill_shaft = make_cylinder(
            f"{name}_quill_shaft",
            radius=0.011,
            depth=0.28,
            vertices=24,
            bevel=0.0008,
            location=(0.0, 0.0, 0.14),
            material=mats["stainless_steel"],
            collection=collection,
        )
        quill_shaft.parent = self.j3

        # Cleanroom bellows boot around quill
        bellows = make_cylinder(
            f"{name}_bellows",
            radius=0.020,
            depth=0.085,
            vertices=20,
            bevel=0.001,
            location=(0.0, 0.0, 0.08),
            material=mats["drag_chain_black"],
            collection=collection,
        )
        bellows.parent = self.j3

        # J4 Tool flange
        self.j4 = make_empty(f"{name}_J4", location=(0.0, 0.0, 0.0), parent=self.j3, collection=collection)
        flange = make_cylinder(
            f"{name}_flange",
            radius=0.022,
            depth=0.012,
            vertices=24,
            bevel=0.001,
            location=(0.0, 0.0, 0.006),
            material=mats["anodized_alu_silver"],
            collection=collection,
        )
        flange.parent = self.j4

        self.link_objects = [pedestal, j1_hub, arm1, arm2, cover, quill_shaft, flange]

    def set_joints(self, j1_deg: float, j2_deg: float, j3_m: float, j4_deg: float, frame: int | None = None) -> None:
        self.j1.rotation_euler = (0.0, 0.0, math.radians(j1_deg))
        self.j2.rotation_euler = (0.0, 0.0, math.radians(j2_deg))
        self.j3.location = (self.params.l2, 0.0, self.quill_local_z0 + j3_m)
        self.j4.rotation_euler = (0.0, 0.0, math.radians(j4_deg))

        if frame is not None:
            self.j1.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)
            self.j2.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)
            self.j3.keyframe_insert(data_path="location", index=2, frame=frame)
            self.j4.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)
