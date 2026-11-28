"""Unit tests proving 6.0 s takt cadence, 310 m line geometry sum, and line-balance parallel slots."""
from spec.loader import load_spec
from anim.takt import TaktClock, compute_parallel_slots


def test_line_length_and_stages_sum_to_310m():
    spec = load_spec()
    stages = spec["stages"]
    assert len(stages) == 7
    assert stages[0]["x_start_m"] == 0.0
    assert stages[-1]["x_end_m"] == float(spec["factory"]["line_length_m"]) == 310.0
    for i in range(len(stages) - 1):
        assert abs(stages[i]["x_end_m"] - stages[i + 1]["x_start_m"]) < 1e-9
    # Verify 49 final test stations
    final_test = [s for s in stages if s["id"] == 6][0]
    total_test_stations = sum(sub["station_count"] for sub in final_test["sub_stations"])
    assert total_test_stations == 49


def test_takt_exit_cadence():
    """Acceptance criterion: finished phone exits every 6.0 s (+-1 frame at 60 fps = 16.7 ms)."""
    clock = TaktClock()
    exits = clock.phone_exit_times(0.0, 60.0)
    assert len(exits) == 11  # 0, 6, 12, ..., 60
    for a, b in zip(exits, exits[1:]):
        assert abs((b - a) - 6.0) < 1e-6


def test_parallel_slots_meet_takt():
    clock = TaktClock()
    for name, info in clock.parallel_slots.items():
        assert info["installed"] >= info["required"], (
            f"{name} installed {info['installed']} < required {info['required']} for 6.0 s takt"
        )
    assert clock.parallel_slots["board_tester"]["installed"] == 40
    assert clock.parallel_slots["aging_chamber"]["installed"] >= 2400
    assert compute_parallel_slots(36.0, 6.0) == 6
