"""Procedural PCB (2x2 panelized & depaneled flagship mainboard) with Geometry Nodes SMD instancing.

Includes:
  - Matte black clearcoated soldermask substrate with routed edges
  - ENIG gold pads & fiducials
  - Thousands of 0402 / 0201 metric (0.25 x 0.125 mm) passives instanced via Geometry Nodes
    with realistic +-0.5 deg yaw and +-25 um placement scatter
  - BGA SoC package & stamped stainless-steel EMI shielding cans
  - Solder paste bricks (raw matte paste vs bright reflowed fillets)
"""
from __future__ import annotations

import math
import random
import bpy
import bmesh
from spec.loader import load_spec
from build.utils import (
    make_beveled_box,
    make_empty,
    link_object,
    set_material,
    shade_auto_smooth,
)


def _create_smd_prototype(
    name: str,
    size: tuple[float, float, float],
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a 3-part SMD chip capacitor/resistor (ceramic body + two silver terminations)."""
    if name in bpy.data.objects:
        return bpy.data.objects[name]

    sx, sy, sz = size
    bm = bmesh.new()
    # Center ceramic body (60% of length)
    ret_c = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx * 0.62, sy * 0.96, sz * 0.96), verts=ret_c["verts"])
    for f in bm.faces:
        f.material_index = 0

    # Left & right tinned termination caps
    for side in (-1.0, 1.0):
        ret_e = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx * 0.21, sy, sz), verts=ret_e["verts"])
        bmesh.ops.translate(bm, vec=(side * sx * 0.395, 0.0, 0.0), verts=ret_e["verts"])
        for v in ret_e["verts"]:
            for f in v.link_faces:
                f.material_index = 1

    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.5 * sz), verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["smd_ceramic"])
    mesh.materials.append(mats["solder_reflowed"])

    obj = bpy.data.objects.new(name, mesh)
    obj.hide_render = True
    obj.hide_viewport = True
    link_object(obj, collection)
    return obj


def _attach_geonodes_smd_scatter(
    carrier_obj: bpy.types.Object,
    proto_obj: bpy.types.Object,
    node_group_name: str,
    seed: int = 42,
) -> None:
    """Use Geometry Nodes Instance on Points with +-0.5 deg yaw & +-25 um scatter."""
    if node_group_name in bpy.data.node_groups:
        ng = bpy.data.node_groups[node_group_name]
    else:
        ng = bpy.data.node_groups.new(node_group_name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

        n_in = ng.nodes.new("NodeGroupInput")
        n_out = ng.nodes.new("NodeGroupOutput")
        n_obj = ng.nodes.new("GeometryNodeObjectInfo")
        n_obj.inputs["Object"].default_value = proto_obj
        n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints")

        # Random +-0.5 deg yaw jitter around Z
        n_rand_yaw = ng.nodes.new("FunctionNodeRandomValue")
        n_rand_yaw.data_type = "FLOAT"
        n_rand_yaw.inputs["Min"].default_value = math.radians(-0.5)
        n_rand_yaw.inputs["Max"].default_value = math.radians(0.5)
        n_rand_yaw.inputs["Seed"].default_value = seed

        n_comb_rot = ng.nodes.new("ShaderNodeCombineXYZ")
        ng.links.new(n_rand_yaw.outputs["Value"], n_comb_rot.inputs["Z"])

        # Random +-25 um XY offset (spec: 25 um @ 3 sigma)
        n_rand_pos = ng.nodes.new("FunctionNodeRandomValue")
        n_rand_pos.data_type = "FLOAT_VECTOR"
        n_rand_pos.inputs["Min"].default_value = (-0.000025, -0.000025, 0.0)
        n_rand_pos.inputs["Max"].default_value = (0.000025, 0.000025, 0.0)
        n_rand_pos.inputs["Seed"].default_value = seed + 17

        n_setpos = ng.nodes.new("GeometryNodeSetPosition")
        ng.links.new(n_in.outputs["Geometry"], n_setpos.inputs["Geometry"])
        ng.links.new(n_rand_pos.outputs["Value"], n_setpos.inputs["Offset"])

        ng.links.new(n_setpos.outputs["Geometry"], n_inst.inputs["Points"])
        ng.links.new(n_obj.outputs["Geometry"], n_inst.inputs["Instance"])
        ng.links.new(n_comb_rot.outputs["Vector"], n_inst.inputs["Rotation"])

        ng.links.new(n_inst.outputs["Instances"], n_out.inputs["Geometry"])

    mod = carrier_obj.modifiers.new(name="SMD_Scatter", type="NODES")
    mod.node_group = ng


def build_mainboard(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    populated: bool = True,
    solder_reflowed: bool = True,
    with_shields: bool = True,
    detail: str = "hero",
) -> bpy.types.Object:
    """Build a single depaneled flagship L-shaped mainboard (58 x 60 x 0.85 mm)."""
    spec = load_spec()["phone"]["mainboard"]
    L = float(spec["length_m"])
    W = float(spec["width_m"])
    T = float(spec["thickness_m"])

    root = make_empty(name, location=location, collection=collection)

    # Substrate PCB (black clearcoat soldermask)
    sub = make_beveled_box(
        f"{name}_substrate",
        (L, W, T),
        location=(0.0, 0.0, 0.5 * T),
        bevel=0.00018,
        segments=2,
        material=mats["pcb_soldermask"],
        collection=collection,
    )
    sub.parent = root

    # ENIG Gold perimeter test pads & fiducials
    pad_bm = bmesh.new()
    rng = random.Random(101)
    for ix in range(14):
        px = -0.44 * L + ix * (0.88 * L / 13.0)
        for py in (-0.45 * W, 0.45 * W):
            ret = bmesh.ops.create_cube(pad_bm, size=1.0)
            bmesh.ops.scale(pad_bm, vec=(0.0014, 0.0010, 0.00006), verts=ret["verts"])
            bmesh.ops.translate(pad_bm, vec=(px, py, T + 0.00003), verts=ret["verts"])
    # Internal BGA/SMD gold pad array
    for gx in range(16):
        for gy in range(12):
            px = -0.38 * L + gx * (0.76 * L / 15.0)
            py = -0.36 * W + gy * (0.72 * W / 11.0)
            if abs(px) < 0.011 and abs(py) < 0.011:
                continue  # SoC area
            ret = bmesh.ops.create_cube(pad_bm, size=1.0)
            bmesh.ops.scale(pad_bm, vec=(0.00065, 0.00045, 0.00005), verts=ret["verts"])
            bmesh.ops.translate(pad_bm, vec=(px, py, T + 0.000025), verts=ret["verts"])
    pad_mesh = bpy.data.meshes.new(f"{name}_enig_pads")
    pad_bm.to_mesh(pad_mesh)
    pad_bm.free()
    pad_obj = bpy.data.objects.new(f"{name}_enig_pads", pad_mesh)
    set_material(pad_obj, mats["enig_gold"])
    link_object(pad_obj, collection)
    pad_obj.parent = root

    # Solder bricks / fillets on top of pads
    solder_mat = mats["solder_reflowed"] if solder_reflowed else mats["solder_paste_raw"]
    solder_h = 0.00008 if solder_reflowed else float(spec["solder_paste_thickness_m"])
    sb_bm = bmesh.new()
    for gx in range(16):
        for gy in range(12):
            px = -0.38 * L + gx * (0.76 * L / 15.0)
            py = -0.36 * W + gy * (0.72 * W / 11.0)
            if abs(px) < 0.011 and abs(py) < 0.011:
                continue
            jitter_h = solder_h * rng.uniform(0.92, 1.08)
            ret = bmesh.ops.create_cube(sb_bm, size=1.0)
            bmesh.ops.scale(sb_bm, vec=(0.00055, 0.00038, jitter_h), verts=ret["verts"])
            bmesh.ops.translate(sb_bm, vec=(px, py, T + 0.00005 + 0.5 * jitter_h), verts=ret["verts"])
    sb_mesh = bpy.data.meshes.new(f"{name}_solder")
    sb_bm.to_mesh(sb_mesh)
    sb_bm.free()
    sb_obj = bpy.data.objects.new(f"{name}_solder", sb_mesh)
    set_material(sb_obj, solder_mat)
    link_object(sb_obj, collection)
    sb_obj.parent = root

    if populated:
        # BGA SoC silicon package
        soc_sz = tuple(float(v) for v in spec["soc_size_m"])
        soc = make_beveled_box(
            f"{name}_soc",
            soc_sz,
            location=(0.0, 0.0, T + 0.5 * soc_sz[2]),
            bevel=0.00025,
            segments=2,
            material=mats["silicon_ic"],
            collection=collection,
        )
        soc.parent = root

        # Secondary PMIC / UFS / RF ICs
        for idx, (ix, iy, isx, isy, isz) in enumerate([
            (-0.018, 0.014, 0.009, 0.011, 0.00095),
            (0.017, -0.015, 0.008, 0.008, 0.00085),
            (-0.016, -0.016, 0.007, 0.009, 0.00080),
        ]):
            ic = make_beveled_box(
                f"{name}_ic_{idx}",
                (isx, isy, isz),
                location=(ix, iy, T + 0.5 * isz),
                bevel=0.0002,
                segments=2,
                material=mats["silicon_ic"],
                collection=collection,
            )
            ic.parent = root

        # Stamped stainless EMI shielding cans
        if with_shields:
            sh_h = float(spec["shield_can_height_m"])
            for s_idx, (sx_pos, sy_pos, sw, sd) in enumerate([
                (0.0, 0.0, 0.020, 0.020),
                (-0.018, 0.014, 0.013, 0.015),
            ]):
                can = make_beveled_box(
                    f"{name}_shield_{s_idx}",
                    (sw, sd, sh_h),
                    location=(sx_pos, sy_pos, T + 0.5 * sh_h),
                    bevel=0.00035,
                    segments=2,
                    material=mats["stainless_steel"],
                    collection=collection,
                )
                can.parent = root

        # BTB connector receptacles on mainboard edge (0.35 mm pitch class)
        btb_spec = load_spec()["phone"]["connectors"]
        for b_idx, (bx, by, rot_z) in enumerate([
            (0.021, 0.008, 0.0),
            (0.021, -0.006, 0.0),
            (-0.005, -0.023, math.pi * 0.5),
        ]):
            btb = make_beveled_box(
                f"{name}_btb_receptacle_{b_idx}",
                (float(btb_spec["btb_width_m"]), float(btb_spec["btb_length_m"]), float(btb_spec["btb_height_m"])),
                location=(bx, by, T + 0.5 * float(btb_spec["btb_height_m"])),
                rotation=(0.0, 0.0, rot_z),
                bevel=0.00012,
                segments=2,
                material=mats["btb_housing"],
                collection=collection,
            )
            btb.parent = root

        # Geometry Nodes instanced 0402 & 0201 metric passives (hundreds per board, thousands per panel)
        if detail in ("hero", "standard"):
            pts_0402 = []
            pts_0201 = []
            step_x = 0.0022 if detail == "hero" else 0.0038
            step_y = 0.0018 if detail == "hero" else 0.0032
            x = -0.44 * L
            while x <= 0.44 * L:
                y = -0.42 * W
                while y <= 0.42 * W:
                    # Avoid SoC shield, PMIC shield, and BTB receptacles
                    in_soc = abs(x) < 0.012 and abs(y) < 0.012
                    in_pmic = abs(x + 0.018) < 0.008 and abs(y - 0.014) < 0.009
                    in_btb = x > 0.017 and abs(y) < 0.014
                    if not (in_soc or in_pmic or in_btb):
                        if rng.random() < 0.42:
                            pts_0402.append((x, y, T + 0.00009))
                        elif rng.random() < 0.65:
                            pts_0201.append((x + 0.0007, y + 0.0005, T + 0.00008))
                    y += step_y
                x += step_x

            for tag, pts, sz_key, seed in [
                ("0402", pts_0402, "passive_0402_m", 11),
                ("0201", pts_0201, "passive_0201_m", 29),
            ]:
                if not pts:
                    continue
                proto = _create_smd_prototype(
                    f"Proto_SMD_{tag}",
                    tuple(float(v) for v in spec[sz_key]),
                    mats,
                    collection,
                )
                pmesh = bpy.data.meshes.new(f"{name}_pts_{tag}")
                pmesh.from_pydata(pts, [], [])
                pobj = bpy.data.objects.new(f"{name}_smd_{tag}", pmesh)
                link_object(pobj, collection)
                pobj.parent = root
                _attach_geonodes_smd_scatter(pobj, proto, f"GN_SMD_{tag}", seed=seed)

    return root


def build_pcb_panel(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    populated: bool = True,
    solder_reflowed: bool = False,
    with_shields: bool = False,
    detail: str = "hero",
) -> bpy.types.Object:
    """Build a 2x2 panelized SMT PCB (145 x 140 x 0.85 mm) with breakaway rails."""
    spec = load_spec()["phone"]["mainboard"]
    pL = float(spec["panel_length_m"])
    pW = float(spec["panel_width_m"])
    T = float(spec["thickness_m"])
    rail = float(spec["panel_rail_m"])

    root = make_empty(name, location=location, collection=collection)

    # Outer breakaway frame rails (4 strips)
    for rname, sz, loc in [
        ("rail_l", (pL, rail, T), (0.0, -0.5 * (pW - rail), 0.5 * T)),
        ("rail_r", (pL, rail, T), (0.0, 0.5 * (pW - rail), 0.5 * T)),
        ("rail_f", (rail, pW - 2 * rail, T), (-0.5 * (pL - rail), 0.0, 0.5 * T)),
        ("rail_b", (rail, pW - 2 * rail, T), (0.5 * (pL - rail), 0.0, 0.5 * T)),
    ]:
        ro = make_beveled_box(
            f"{name}_{rname}",
            sz,
            location=loc,
            bevel=0.00015,
            segments=1,
            material=mats["pcb_soldermask"],
            collection=collection,
        )
        ro.parent = root

    # 2x2 mainboards inside panel
    dx = 0.032
    dy = 0.031
    for r in range(2):
        for c in range(2):
            bx = -dx if c == 0 else dx
            by = -dy if r == 0 else dy
            mb = build_mainboard(
                f"{name}_mb_{r}_{c}",
                mats,
                collection,
                location=(bx, by, 0.0),
                populated=populated,
                solder_reflowed=solder_reflowed,
                with_shields=with_shields,
                detail=detail,
            )
            mb.parent = root

    return root
