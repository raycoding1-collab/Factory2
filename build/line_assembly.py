"""Complete 310 m smartphone production line assembler (supports full line or focused shot spans)."""
from __future__ import annotations

import bpy
from spec.loader import load_spec, get_stage
from build.utils import get_or_create_collection, make_beveled_box, make_empty
from build.hall import build_hall
from build.conveyor import build_conveyor_span
from build.smt_printer import build_solder_printer_and_spi
from build.placement import build_placement_bank
from build.reflow import build_reflow_oven
from build.aoi import build_aoi_and_depanel, build_modular_cell_enclosure
from build.testers import build_board_testers, build_checks_stage, build_final_test_stage
from build.aging import build_aging_chambers
from build.packaging import build_packaging_and_exit
from build.agv import build_agv


def build_full_line(
    mats: dict[str, bpy.types.Material],
    x_focus_m: float = 148.0,
    span_m: float = 170.0,
    include_neighbor_lines: bool = True,
    aging_detail: str = "lod",
    placement_detail: str = "lod",
) -> dict[str, object]:
    """Assemble the full 310.0 m production line with all 7 stages at exact spec X ranges."""
    spec = load_spec()
    refs: dict[str, object] = {}

    # 1. Cleanroom Hall + 10 receding parallel lines
    build_hall(mats, x_focus_m=x_focus_m, detail_span_m=span_m, include_neighbor_lines=include_neighbor_lines)

    # 2. Continuous SMEMA precision conveyor spine from x=0.0 to x=310.0 m (z=0.90 m)
    conv_col = get_or_create_collection("Conveyor")
    # Build in 30 m spans for clean BVH culling
    for xs in range(0, 310, 30):
        xe = min(310, xs + 30)
        if xe < x_focus_m - span_m or xs > x_focus_m + span_m:
            continue
        build_conveyor_span(f"Conveyor_{xs:03d}_{xe:03d}", float(xs), float(xe), mats, conv_col)

    def in_span(a: float, b: float) -> bool:
        return not (b < x_focus_m - span_m or a > x_focus_m + span_m)

    # Stage 1: SMT (0..64 m)
    if in_span(0.0, 64.0):
        refs["smt_printer"] = build_solder_printer_and_spi(mats)
        refs["placement"] = build_placement_bank(mats, detail=placement_detail)
        refs["reflow"] = build_reflow_oven(mats)
        refs["aoi_depanel"] = build_aoi_and_depanel(mats)
        # Side-B SMT & bare loader modular enclosures
        s1_col = get_or_create_collection("Stage1_Extra")
        build_modular_cell_enclosure("PCB_Loader", 2.0, mats, s1_col, length_m=3.2, open_front_window=False, vision_energy=0.0)
        for sx in (42.0, 46.0, 50.0, 54.0):
            build_modular_cell_enclosure(f"SideB_SMT_{int(sx)}", sx, mats, s1_col, length_m=3.2, open_front_window=False, vision_energy=0.0)

    # Stage 2: Board Test (64..96 m)
    if in_span(64.0, 96.0):
        refs["board_test"] = build_board_testers(mats)

    # Stage 3: Reinforcement (96..122 m)
    if in_span(96.0, 122.0):
        s3_col = get_or_create_collection("Stage3_Reinforcement")
        for idx, rx in enumerate(range(98, 122, 3)):
            build_modular_cell_enclosure(
                f"Reinforce_Cell_{idx:02d}", float(rx), mats, s3_col,
                length_m=2.4, open_front_window=False, vision_energy=14.0 if abs(rx - x_focus_m) < 20 else 0.0,
                stack_color="stack_green" if idx % 3 != 0 else "stack_cyan",
            )

    # Stage 4: Assembly & Back Cover (122..176 m)
    if in_span(122.0, 176.0):
        s4_col = get_or_create_collection("Stage4_Assembly")
        hero_xs = {130.0, 148.0, 152.0, 156.0, 160.0}
        for ax in range(124, 176, 4):
            is_hero = float(ax) in hero_xs
            build_modular_cell_enclosure(
                f"Assembly_Cell_{ax}", float(ax), mats, s4_col,
                length_m=3.2 if not is_hero else 3.4,
                open_front_window=is_hero,
                vision_energy=36.0 if (is_hero or abs(ax - x_focus_m) < 18) else 0.0,
                stack_color="stack_cyan" if is_hero else "stack_green",
            )

    # Stage 5: Checks (176..198 m)
    if in_span(176.0, 198.0):
        refs["checks"] = build_checks_stage(mats)

    # Stage 6: Final Test (198..258 m)
    if in_span(198.0, 258.0):
        refs["final_test"] = build_final_test_stage(mats, x_focus_m=x_focus_m)

    # Stage 7: Aging Chamber + Packaging + Exit (258..310 m)
    if in_span(258.0, 310.0):
        refs["aging"] = build_aging_chambers(mats, detail=aging_detail)
        refs["packaging"] = build_packaging_and_exit(mats)

    # Autonomous AGVs gliding in the 5G logistics aisle (y = +3.4 m)
    agv_col = get_or_create_collection("Logistics_AGV")
    agv_y = float(spec["factory"]["hall"]["agv_lane_offset_y_m"])
    agvs = []
    for idx, ax in enumerate((22.0, 82.0, 138.0, 154.0, 212.0, 311.5)):
        if in_span(ax - 5.0, ax + 5.0):
            agvs.append(build_agv(f"AGV_{idx:02d}", mats, agv_col, location=(ax, agv_y, 0.0), with_rack=(idx != 5)))
    refs["agvs"] = agvs

    return refs
