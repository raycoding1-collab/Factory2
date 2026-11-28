"""Procedural Compact 6-Axis Articulated Robot (580 mm reach, 160x160 mm base, 21 kg class).

Hierarchy strictly matches anim/ik_6axis.py frames:
  root -> J1 (rot Z at z=d1) -> J2 (rot Y at shoulder) -> J3 (rot Y at elbow z=+a2)
       -> J4 (rot X along forearm at (d4,0,a3)) -> J5 (rot Y at wrist) -> J6 (rot X) -> flange (+d6 along X).
"""
from __future__ import annotations

import math
import bpy
from anim.ik_6axis import SixAxisParams
from build.utils import (
    make_beveled_box,
    make_cylinder,
    make_rounded_plate,
    make_tube_curve,
    make_empty,
)


class SixAxisRobotRig:
    """Kinematic Blender rig for a compact 6-axis industrial robot."""

    def __init__(
        self,
        name: str,
        mats: dict[str, bpy.types.Material],
        collection: bpy.types.Collection,
        location: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rotation_z_deg: float = 0.0,
    ):
        self.name = name
        self.params = SixAxisParams.from_spec()
        p = self.params

        self.root = make_empty(
            f"{name}_root",
            location=location,
            rotation=(0.0, 0.0, math.radians(rotation_z_deg)),
            collection=collection,
        )

        # 160 x 160 mm compact cast base (exact spec)
        base_plate = make_beveled_box(
            f"{name}_base",
            (0.160, 0.160, 0.028),
            location=(0.0, 0.0, 0.014),
            bevel=0.003,
            segments=2,
            material=mats["robot_graphite"],
            collection=collection,
        )
        base_plate.parent = self.root

        base_col = make_cylinder(
            f"{name}_base_col",
            radius=0.072,
            depth=p.d1 * 0.52,
            vertices=28,
            bevel=0.003,
            location=(0.0, 0.0, 0.028 + 0.26 * p.d1),
            material=mats["robot_graphite"],
            collection=collection,
        )
        base_col.parent = self.root

        # J1 Turret rotating around Z at z = d1
        self.j1 = make_empty(f"{name}_J1", location=(0.0, 0.0, p.d1), parent=self.root, collection=collection)
        turret = make_beveled_box(
            f"{name}_turret",
            (0.140, 0.135, 0.155),
            location=(-0.010, 0.0, -0.055),
            bevel=0.012,
            segments=3,
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        turret.parent = self.j1

        j2_motor = make_cylinder(
            f"{name}_j2_motor",
            radius=0.052,
            depth=0.165,
            vertices=28,
            bevel=0.004,
            location=(0.0, 0.0, 0.0),
            rotation=(math.pi * 0.5, 0.0, 0.0),
            material=mats["robot_graphite"],
            collection=collection,
        )
        j2_motor.parent = self.j1

        # J2 Shoulder pitching around +Y (upper arm extends along +Z by a2)
        self.j2 = make_empty(f"{name}_J2", location=(p.a1, 0.0, 0.0), parent=self.j1, collection=collection)
        upper_arm = make_beveled_box(
            f"{name}_upper_arm",
            (0.082, 0.096, p.a2 + 0.070),
            location=(0.0, 0.0, 0.5 * p.a2),
            bevel=0.012,
            segments=3,
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        upper_arm.parent = self.j2

        # J3 Elbow pitching around +Y at (0, 0, a2)
        self.j3 = make_empty(f"{name}_J3", location=(0.0, 0.0, p.a2), parent=self.j2, collection=collection)
        elbow_hub = make_cylinder(
            f"{name}_elbow_hub",
            radius=0.046,
            depth=0.132,
            vertices=24,
            bevel=0.004,
            location=(0.0, 0.0, 0.0),
            rotation=(math.pi * 0.5, 0.0, 0.0),
            material=mats["robot_graphite"],
            collection=collection,
        )
        elbow_hub.parent = self.j3

        elbow_housing = make_beveled_box(
            f"{name}_elbow_housing",
            (0.115, 0.092, 0.088),
            location=(0.015, 0.0, p.a3),
            bevel=0.010,
            segments=3,
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        elbow_housing.parent = self.j3

        # Forearm tube extending along +X from elbow to spherical wrist center (d4, 0, a3)
        forearm = make_cylinder(
            f"{name}_forearm",
            radius=0.034,
            depth=p.d4 - 0.065,
            vertices=24,
            bevel=0.003,
            location=(0.5 * p.d4 + 0.012, 0.0, p.a3),
            rotation=(0.0, math.pi * 0.5, 0.0),
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        forearm.parent = self.j3

        # Flexible pneumatic dress-pack hose riding along forearm
        hose = make_tube_curve(
            f"{name}_dress_hose",
            [(-0.02, 0.052, 0.02), (0.06, 0.058, p.a3 + 0.045), (0.20, 0.048, p.a3 + 0.032), (p.d4 - 0.02, 0.035, p.a3 + 0.02)],
            radius=0.0055,
            material=mats["pneumatic_hose_blue"],
            collection=collection,
        )
        hose.parent = self.j3

        # J4 Wrist roll around +X at wrist center (d4, 0, a3)
        self.j4 = make_empty(f"{name}_J4", location=(p.d4, 0.0, p.a3), parent=self.j3, collection=collection)
        wrist_clevis = make_beveled_box(
            f"{name}_wrist_clevis",
            (0.062, 0.066, 0.056),
            location=(-0.012, 0.0, 0.0),
            bevel=0.006,
            segments=2,
            material=mats["robot_graphite"],
            collection=collection,
        )
        wrist_clevis.parent = self.j4

        # J5 Wrist pitch around +Y at wrist center
        self.j5 = make_empty(f"{name}_J5", location=(0.0, 0.0, 0.0), parent=self.j4, collection=collection)
        wrist_knuckle = make_cylinder(
            f"{name}_wrist_knuckle",
            radius=0.028,
            depth=0.068,
            vertices=24,
            bevel=0.003,
            location=(0.0, 0.0, 0.0),
            rotation=(math.pi * 0.5, 0.0, 0.0),
            material=mats["robot_white_cleanroom"],
            collection=collection,
        )
        wrist_knuckle.parent = self.j5

        # J6 Flange roll around +X at wrist center; flange face is at (+d6, 0, 0)
        self.j6 = make_empty(f"{name}_J6", location=(0.0, 0.0, 0.0), parent=self.j5, collection=collection)
        wrist_neck = make_cylinder(
            f"{name}_wrist_neck",
            radius=0.022,
            depth=p.d6 - 0.012,
            vertices=24,
            bevel=0.002,
            location=(0.5 * (p.d6 - 0.012), 0.0, 0.0),
            rotation=(0.0, math.pi * 0.5, 0.0),
            material=mats["robot_graphite"],
            collection=collection,
        )
        wrist_neck.parent = self.j6

        self.flange = make_empty(f"{name}_flange", location=(p.d6, 0.0, 0.0), parent=self.j6, collection=collection)
        flange_disc = make_cylinder(
            f"{name}_flange_disc",
            radius=0.024,
            depth=0.010,
            vertices=24,
            bevel=0.001,
            location=(-0.005, 0.0, 0.0),
            rotation=(0.0, math.pi * 0.5, 0.0),
            material=mats["anodized_alu_silver"],
            collection=collection,
        )
        flange_disc.parent = self.flange

        self.link_objects = [base_col, turret, upper_arm, elbow_housing, forearm, wrist_clevis, wrist_knuckle, flange_disc]

    def set_joints(self, joints_deg: tuple[float, float, float, float, float, float], frame: int | None = None) -> None:
        q1, q2, q3, q4, q5, q6 = [math.radians(float(a)) for a in joints_deg]
        self.j1.rotation_euler = (0.0, 0.0, q1)
        self.j2.rotation_euler = (0.0, q2, 0.0)
        self.j3.rotation_euler = (0.0, q3, 0.0)
        self.j4.rotation_euler = (q4, 0.0, 0.0)
        self.j5.rotation_euler = (0.0, q5, 0.0)
        self.j6.rotation_euler = (q6, 0.0, 0.0)

        if frame is not None:
            self.j1.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)
            self.j2.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
            self.j3.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
            self.j4.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)
            self.j5.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
            self.j6.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)
