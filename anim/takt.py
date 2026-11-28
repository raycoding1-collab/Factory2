"""Master 6.0 s Takt Clock, Line-Balance Parallel Slot Scheduler & Event Bus.

Every station on the 310 m line is driven from this master clock with deterministic
phase offsets. Both Blender animation and procedural audio consume events from
this exact scheduler so audio hits land within <1 ms of visual contact frames.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import json
import math
from pathlib import Path
from typing import Any
from spec.loader import load_spec


@dataclass(frozen=True)
class TaktEvent:
    """Single physical event occurring on the line (used for animation & audio sync)."""

    time_s: float
    station: str
    event_type: str
    world_pos: tuple[float, float, float]
    duration_s: float = 0.0
    intensity: float = 1.0
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["world_pos"] = list(self.world_pos)
        return d


def compute_parallel_slots(process_duration_s: float, takt_s: float | None = None) -> int:
    """Line-balance formula: minimum parallel stations needed to sustain takt_s."""
    T = float(takt_s if takt_s is not None else load_spec()["factory"]["takt_s"])
    return max(1, math.ceil(float(process_duration_s) / T))


class TaktClock:
    """Master production heartbeat (TAKT = 6.0 s -> 600 phones/hour)."""

    def __init__(self, spec: dict | None = None):
        self.spec = spec or load_spec()
        self.takt_s: float = float(self.spec["factory"]["takt_s"])
        self.line_length_m: float = float(self.spec["factory"]["line_length_m"])
        self.conveyor_z: float = float(self.spec["conveyor"]["working_height_m"])

        # Line-balance parallel slot counts verified from spec
        m = self.spec["machines"]
        self.parallel_slots = {
            "board_tester": {
                "required": compute_parallel_slots(m["board_tester"]["test_duration_s"], self.takt_s),
                "installed": int(self.spec["factory"]["board_tester_slots"]),
            },
            "back_cover_press": {
                "required": compute_parallel_slots(60.0, self.takt_s),
                "installed": 12,
            },
            "leak_tester": {
                "required": compute_parallel_slots(m["leak_tester"]["test_duration_s"], self.takt_s),
                "installed": 8,
            },
            "rf_chamber": {
                "required": compute_parallel_slots(m["rf_chamber"]["test_duration_s"], self.takt_s),
                "installed": 14,
            },
            "aging_chamber": {
                "required": compute_parallel_slots(m["aging_chamber"]["aging_duration_s"], self.takt_s),
                "installed": int(self.spec["factory"]["aging_chamber_capacity"]),
            },
        }

    def phase_for_x(self, x_m: float) -> float:
        """Deterministic phase offset (s) along the 310 m line."""
        # Each 6.0 m pitch corresponds to ~1 takt beat along the pipeline
        return (x_m / 6.0) * 0.65

    def local_time(self, t_world: float, phase_s: float = 0.0) -> tuple[int, float]:
        """Return (cycle_index, t_in_cycle in [0, takt_s))."""
        t_shifted = t_world + phase_s
        cycle = int(math.floor(t_shifted / self.takt_s))
        t_local = t_shifted - cycle * self.takt_s
        return cycle, t_local

    def active_slot(self, t_world: float, num_slots: int, phase_s: float = 0.0) -> int:
        cycle, _ = self.local_time(t_world, phase_s)
        return cycle % num_slots

    def phone_exit_times(self, t_start: float, t_end: float) -> list[float]:
        """Exact timestamps when finished boxed phones exit x = 310.0 m."""
        # Exit happens at exact multiples of TAKT (0.0, 6.0, 12.0, ...)
        k0 = math.ceil(t_start / self.takt_s - 1e-9)
        k1 = math.floor(t_end / self.takt_s + 1e-9)
        return [round(k * self.takt_s, 6) for k in range(k0, k1 + 1)]

    def conveyor_step_progress(self, t_local: float, index_start_s: float = 5.05, index_dur_s: float = 0.85) -> float:
        """Smooth S-curve conveyor index progress in [0, 1] during the transfer window."""
        if t_local <= index_start_s:
            return 0.0
        if t_local >= index_start_s + index_dur_s:
            return 1.0
        u = (t_local - index_start_s) / index_dur_s
        # Quintic C2 smoothstep (zero vel & acc at endpoints)
        return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))

    def collect_cycle_events(
        self,
        shot_id: int,
        t_world_start: float,
        duration_s: float,
        time_scale: float = 1.0,
    ) -> list[TaktEvent]:
        """Generate exact physical/audio events for a shot time window."""
        events: list[TaktEvent] = []
        z = self.conveyor_z
        T = self.takt_s

        # Determine how many takt cycles overlap [t_world_start, t_world_start + duration_s]
        c0 = int(math.floor((t_world_start - T) / T))
        c1 = int(math.ceil((t_world_start + duration_s + T) / T))

        def add_if_in_window(ev: TaktEvent):
            if t_world_start - 0.5 <= ev.time_s <= t_world_start + duration_s + 0.5:
                events.append(ev)

        for c in range(c0, c1 + 1):
            base = c * T
            # Shot 1 / Hall: AGV glide & stack lights
            if shot_id == 1:
                add_if_in_window(TaktEvent(base + 0.2, "hall_agv", "agv_hum", (145.0, 3.4, 0.2), duration_s=4.5, intensity=0.6))
                add_if_in_window(TaktEvent(base + 1.0, "line_stack", "relay_tick", (148.0, 0.0, 2.2), duration_s=0.05, intensity=0.35))
            # Shot 2: Solder paste printing + SPI scan
            elif shot_id == 2:
                add_if_in_window(TaktEvent(base + 0.35, "solder_printer", "pneumatic_clamp", (5.1, 0.0, z), duration_s=0.18, intensity=0.75))
                add_if_in_window(TaktEvent(base + 0.70, "solder_printer", "squeegee_drag", (5.1, 0.0, z + 0.05), duration_s=2.10, intensity=0.85))
                add_if_in_window(TaktEvent(base + 2.95, "solder_printer", "pneumatic_release", (5.1, 0.0, z), duration_s=0.15, intensity=0.65))
                add_if_in_window(TaktEvent(base + 3.20, "spi_3d", "spi_scan", (7.1, 0.0, z + 0.12), duration_s=0.75, intensity=0.6))
            # Shot 3: High-speed placement (27 Hz chatter, then 8x slow-mo single 0201 placement)
            elif shot_id == 3:
                # Rapid placement pulses at 26.67 Hz during real-time segment
                dt_place = 1.0 / 26.67
                t_p = base + 0.05
                while t_p < base + 5.8:
                    add_if_in_window(TaktEvent(t_p, "placement_head", "placement_tap", (14.5, 0.0, z + 0.08), duration_s=0.02, intensity=0.75))
                    t_p += dt_place
                # Feeder tape index every 0.3 s
                for k in range(18):
                    add_if_in_window(TaktEvent(base + k * 0.32, "tape_feeder", "feeder_click", (14.5, -0.55, z), duration_s=0.025, intensity=0.45))
            # Shot 4: Reflow + AOI strobe
            elif shot_id == 4:
                add_if_in_window(TaktEvent(base + 0.1, "reflow_oven", "reflow_blower", (29.0, 0.0, z), duration_s=5.8, intensity=0.7))
                for k in range(10):
                    add_if_in_window(TaktEvent(base + 2.2 + k * 0.18, "aoi_3d", "aoi_strobe_tick", (34.0, 0.0, z + 0.15), duration_s=0.03, intensity=0.55))
            # Shot 5: Board test 40-slot drawers + robot loading
            elif shot_id == 5:
                add_if_in_window(TaktEvent(base + 0.20, "board_test_robot", "servo_move", (67.2, 0.0, z + 0.3), duration_s=0.55, intensity=0.85, meta={"speed": 1.0}))
                add_if_in_window(TaktEvent(base + 0.78, "board_test_robot", "vacuum_release", (68.0, 0.25, z + 0.15), duration_s=0.14, intensity=0.7))
                add_if_in_window(TaktEvent(base + 1.15, "board_test_drawer", "drawer_slide", (68.0, 0.55, z + 0.20), duration_s=0.95, intensity=0.9))
                add_if_in_window(TaktEvent(base + 2.15, "board_test_drawer", "drawer_latch", (68.0, 0.55, z + 0.20), duration_s=0.08, intensity=0.85))
                for k in range(8):
                    add_if_in_window(TaktEvent(base + 2.40 + k * 0.16, "board_tester", "tester_beep", (68.0 + (k - 4) * 0.08, 0.55, z + 0.4), duration_s=0.06, intensity=0.55, meta={"freq": 1800 + k * 90}))
            # Shot 6: Hero assembly (SCARA MLB drop -> 6-axis BTB buckle -> screwdriver -> adhesive -> back glass)
            elif shot_id == 6:
                # 0.0..1.7 s: SCARA picks & drops mainboard into frame
                add_if_in_window(TaktEvent(base + 0.10, "scara_mlb", "vacuum_pick", (130.0, -0.22, z + 0.02), duration_s=0.12, intensity=0.75))
                add_if_in_window(TaktEvent(base + 0.22, "scara_mlb", "servo_move", (130.0, 0.0, z + 0.18), duration_s=0.45, intensity=0.9, meta={"speed": 1.2}))
                add_if_in_window(TaktEvent(base + 0.76, "scara_mlb", "precision_settle", (130.0, 0.0, z + 0.01), duration_s=0.09, intensity=0.5))
                add_if_in_window(TaktEvent(base + 0.90, "scara_mlb", "vacuum_release", (130.0, 0.0, z + 0.01), duration_s=0.14, intensity=0.75))
                # 1.6..3.6 s: 6-axis robot buckles BTB connector with <=10 N force control
                add_if_in_window(TaktEvent(base + 1.65, "six_axis_btb", "servo_move", (148.0, 0.0, z + 0.22), duration_s=0.52, intensity=0.85, meta={"speed": 1.0}))
                add_if_in_window(TaktEvent(base + 2.26, "six_axis_btb", "precision_settle", (148.0, 0.0, z + 0.02), duration_s=0.09, intensity=0.55))
                add_if_in_window(TaktEvent(base + 2.45, "six_axis_btb", "btb_click", (148.0, 0.0, z + 0.01), duration_s=0.04, intensity=1.0))
                add_if_in_window(TaktEvent(base + 2.65, "six_axis_btb", "servo_move", (148.0, 0.12, z + 0.24), duration_s=0.38, intensity=0.75, meta={"speed": 0.9}))
                # 3.6..4.8 s: Electric torque screwdriver (2 screws visible in burst)
                add_if_in_window(TaktEvent(base + 3.65, "screwdriver", "screwdriver_whir", (152.0, 0.0, z + 0.03), duration_s=0.42, intensity=0.85))
                add_if_in_window(TaktEvent(base + 4.07, "screwdriver", "torque_tick", (152.0, 0.0, z + 0.02), duration_s=0.03, intensity=0.9))
                add_if_in_window(TaktEvent(base + 4.22, "screwdriver", "screwdriver_whir", (152.0, 0.03, z + 0.03), duration_s=0.38, intensity=0.85))
                add_if_in_window(TaktEvent(base + 4.60, "screwdriver", "torque_tick", (152.0, 0.03, z + 0.02), duration_s=0.03, intensity=0.9))
                # 4.8..6.0 s: Adhesive dispenser hiss + back glass placement & press
                add_if_in_window(TaktEvent(base + 4.85, "dispenser", "dispenser_hiss", (156.0, 0.0, z + 0.02), duration_s=0.95, intensity=0.72))
                add_if_in_window(TaktEvent(base + 5.85, "back_glass_press", "vacuum_release", (160.0, 0.0, z + 0.02), duration_s=0.14, intensity=0.8))
                add_if_in_window(TaktEvent(base + 6.02, "back_glass_press", "pneumatic_clamp", (160.0, 0.0, z + 0.02), duration_s=0.22, intensity=0.9))
            # Shot 7: Leak test + dome cosmetic inspection
            elif shot_id == 7:
                add_if_in_window(TaktEvent(base + 0.25, "leak_tester", "pneumatic_clamp", (182.0, 0.0, z + 0.05), duration_s=0.25, intensity=0.8))
                add_if_in_window(TaktEvent(base + 0.65, "leak_tester", "air_pressurize", (182.0, 0.0, z + 0.05), duration_s=0.70, intensity=0.7))
                add_if_in_window(TaktEvent(base + 1.55, "cosmetic_dome", "aoi_strobe_tick", (192.0, 0.0, z + 0.25), duration_s=0.04, intensity=0.6))
                add_if_in_window(TaktEvent(base + 2.05, "cosmetic_dome", "tester_beep", (192.0, 0.0, z + 0.25), duration_s=0.08, intensity=0.6, meta={"freq": 2200}))
            # Shot 8: Final test (camera AF, display patterns, RF chamber door)
            elif shot_id == 8:
                add_if_in_window(TaktEvent(base + 0.30, "rf_chamber", "drawer_slide", (218.0, 0.0, z + 0.20), duration_s=0.65, intensity=0.85))
                add_if_in_window(TaktEvent(base + 0.96, "rf_chamber", "pneumatic_clamp", (218.0, 0.0, z + 0.20), duration_s=0.18, intensity=0.9))
                add_if_in_window(TaktEvent(base + 1.60, "camera_af", "relay_tick", (234.0, 0.0, z + 0.20), duration_s=0.05, intensity=0.65))
                add_if_in_window(TaktEvent(base + 2.20, "display_test", "tester_beep", (246.0, 0.0, z + 0.20), duration_s=0.09, intensity=0.6, meta={"freq": 2400}))
            # Shot 9: Aging chamber dolly
            elif shot_id == 9:
                add_if_in_window(TaktEvent(base + 0.10, "aging_chamber", "reflow_blower", (270.0, 0.0, 1.5), duration_s=4.5, intensity=0.45))
                add_if_in_window(TaktEvent(base + 1.80, "aging_shuttle", "servo_move", (270.0, 0.0, 1.2), duration_s=1.2, intensity=0.55, meta={"speed": 0.6}))
            # Shot 10: Packaging & 6.0 s line exit
            elif shot_id == 10:
                add_if_in_window(TaktEvent(base + 0.40, "packager", "vacuum_release", (302.0, 0.0, z + 0.06), duration_s=0.14, intensity=0.7))
                add_if_in_window(TaktEvent(base + 0.80, "exit_conveyor", "conveyor_index", (307.0, 0.0, z), duration_s=0.90, intensity=0.75))
                add_if_in_window(TaktEvent(base + 1.80, "exit_sensor", "tester_beep", (310.0, 0.0, z + 0.08), duration_s=0.07, intensity=0.65, meta={"freq": 2000}))
                add_if_in_window(TaktEvent(base + 2.10, "exit_agv", "agv_hum", (311.5, 1.2, 0.2), duration_s=2.5, intensity=0.55))

        events.sort(key=lambda e: e.time_s)
        return events


def export_events_json(events: list[TaktEvent], out_path: str | Path) -> Path:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        json.dump([e.to_dict() for e in events], fh, indent=2)
    return p
