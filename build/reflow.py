"""Stage 1 SMT: 10-heating + 3-cooling zone SAC305 lead-free reflow oven (6.5 m length)."""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec, get_substation
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_cylinder,
    make_uv_plane,
    make_empty,
)


def build_reflow_oven(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build the 6.5 m multi-zone SAC305 reflow oven with warm glowing tunnel & exhaust stacks."""
    col = collection or get_or_create_collection("Stage1_Reflow")
    spec = load_spec()
    sub = get_substation("reflow_oven")
    rm = spec["machines"]["reflow_oven"]
    z_work = float(spec["conveyor"]["working_height_m"])

    xc = 0.5 * (float(sub["x_start_m"]) + float(sub["x_end_m"]))
    L = float(rm["length_m"])
    D = float(rm["depth_m"])
    H = float(rm["height_m"])

    root = make_empty("ReflowOven_root", location=(xc, 0.0, 0.0), collection=col)

    # Lower insulated plenum base
    make_beveled_box(
        "Reflow_Base", (L, D, z_work - 0.04), location=(0.0, 0.0, 0.5 * (z_work - 0.04)),
        bevel=0.010, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = root

    # Upper clamshell thermal hood (split into front/rear walls + top so conveyor tunnel is open!)
    hood_h = H - z_work - 0.08
    for stag, sy in [("front", -0.34 * D), ("rear", 0.34 * D)]:
        make_beveled_box(
            f"Reflow_SideWall_{stag}", (L, 0.32 * D, hood_h + 0.12),
            location=(0.0, sy, z_work - 0.04 + 0.5 * (hood_h + 0.12)),
            bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
        ).parent = root

    make_beveled_box(
        "Reflow_TopHood", (L, D, 0.36), location=(0.0, 0.0, H - 0.18),
        bevel=0.012, segments=2, material=mats["powder_steel_light"], collection=col,
    ).parent = root

    # 10 heating zone blower manifolds + glowing thermal indicator ribs + 3 cooling modules
    n_heat = int(rm["heating_zones"])
    n_cool = int(rm["cooling_zones"])
    n_tot = n_heat + n_cool
    z_pitch = (L - 0.6) / n_tot
    for i in range(n_tot):
        zx = -0.5 * L + 0.3 + (i + 0.5) * z_pitch
        is_heat = i < n_heat
        # Top zone blower fan housing
        make_cylinder(
            f"Reflow_ZoneBlower_{i:02d}", radius=0.14, depth=0.18, vertices=18, bevel=0.006,
            location=(zx, 0.0, H + 0.09), material=mats["anodized_alu_dark"], collection=col,
        ).parent = root
        # Subtle warm amber thermal strip inside heating zones (soak -> 242 C peak in zones 8-9)
        if is_heat:
            make_beveled_box(
                f"Reflow_HeaterBar_{i:02d}", (z_pitch * 0.72, 0.38, 0.018),
                location=(zx, 0.0, z_work + 0.14), bevel=0.002, segments=1,
                material=mats["reflow_glow_amber"], collection=col,
            ).parent = root

    # Warm amber area lights inside tunnel entrance & peak zone (the only warm accent in lights-out!)
    for idx, (lx, energy) in enumerate([(-0.46 * L, 22.0), (0.0, 38.0), (0.28 * L, 45.0)]):
        ld = bpy.data.lights.new(f"Reflow_WarmLight_{idx}", type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = 0.85
        ld.size_y = 0.32
        ld.energy = energy
        ld.color = (1.0, 0.42, 0.12)
        lo = bpy.data.objects.new(f"Reflow_WarmLight_{idx}", ld)
        lo.location = (xc + lx, 0.0, z_work + 0.13)
        col.objects.link(lo)

    # Twin stainless exhaust stacks rising to ceiling duct
    for ex_i, ex_x in enumerate((-0.36 * L, 0.36 * L)):
        make_cylinder(
            f"Reflow_Exhaust_{ex_i}", radius=0.11, depth=4.6, vertices=18, bevel=0.003,
            location=(ex_x, 0.28 * D, H + 2.3), material=mats["stainless_steel"], collection=col,
        ).parent = root

    # Front HMI control panel & amber status stack light
    make_uv_plane(
        "Reflow_HMI", 0.38, 0.24, location=(-0.38 * L, -0.5 * D - 0.015, 1.32),
        rotation=(math.radians(78.0), 0.0, 0.0), material=mats["hmi_dashboard"], collection=col,
    ).parent = root
    make_cylinder(
        "Reflow_StackAmber", radius=0.030, depth=0.26, vertices=16, bevel=0.002,
        location=(-0.44 * L, -0.45 * D, H + 0.13), material=mats["stack_amber"], collection=col,
    ).parent = root

    return {"root": root}
