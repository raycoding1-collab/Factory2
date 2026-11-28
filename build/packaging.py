"""Stage 7 Packaging & Line Exit (x = 292..310.0 m): automated gift-box kitting & 6.0 s exit gate."""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec, get_substation
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_cylinder,
    make_empty,
)
from build.aoi import build_modular_cell_enclosure
from build.lighting import add_cell_vision_light


def build_packaging_and_exit(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build Stage 7 packaging cells (292..304 m) and line exit gate at x = 310.0 m."""
    col = collection or get_or_create_collection("Stage7_PackagingExit")
    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])

    # Automated box kitting & lid-press cells
    for idx, xc in enumerate((294.0, 297.5, 301.0, 304.2)):
        build_modular_cell_enclosure(
            f"Packaging_Cell_{idx}", xc, mats, col, length_m=2.8, depth_m=1.65, height_m=2.12,
            open_front_window=(idx >= 2), vision_energy=32.0 if idx >= 2 else 18.0,
            stack_color="stack_green",
        )

    # Line Exit Optical Counter Arch at EXACT x = 310.0 m!
    exit_x = float(spec["factory"]["line_length_m"])
    gate = make_empty("LineExit_Gate_310m", location=(exit_x, 0.0, 0.0), collection=col)
    for stag, sy in [("L", -0.34), ("R", 0.34)]:
        make_beveled_box(
            f"ExitGate_Post_{stag}", (0.065, 0.065, 1.55),
            location=(0.0, sy, 0.775), bevel=0.004, segments=2,
            material=mats["extrusion_alu"], collection=col,
        ).parent = gate
    make_beveled_box(
        "ExitGate_Bridge", (0.10, 0.78, 0.12), location=(0.0, 0.0, 1.55),
        bevel=0.005, segments=2, material=mats["anodized_alu_dark"], collection=col,
    ).parent = gate
    # Optical photo-eye sensor bar pulsing green every 6.0 s when finished boxed phone exits
    exit_led = make_beveled_box(
        "ExitGate_PulseLED", (0.04, 0.62, 0.025), location=(0.04, 0.0, 1.48),
        bevel=0.002, segments=1, material=mats["led_pass_green"], collection=col,
    )
    exit_led.parent = gate

    # Finished-goods runout conveyor past x=310.0 m to AGV palletizer (zero floating boxes!)
    from build.conveyor import build_conveyor_span
    build_conveyor_span("Exit_Runout_Conveyor", exit_x, exit_x + 4.5, mats, col)

    # Overhead spot illuminating the exit conveyor & AGV palletizer apron
    add_cell_vision_light("ExitGate_Spot", (exit_x - 1.2, 0.0, 2.35), energy=55.0, size=1.4, color=(0.82, 0.95, 1.0))

    return {"gate": gate, "exit_led": exit_led, "exit_x": exit_x}
