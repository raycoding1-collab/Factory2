"""Export master timeline event schedule from anim/takt.py for all 10 shots (exact frame sync)."""
from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from pathlib import Path
from spec.loader import load_spec, REPO_ROOT
from anim.takt import TaktClock


@dataclass(frozen=True)
class ShotAudioSegment:
    shot_id: int
    name: str
    timeline_start_s: float
    duration_s: float
    time_scale: float
    slowmo_split_s: float | None
    slowmo_factor: float
    x_focus_m: float
    events: list[dict]


def build_master_audio_schedule() -> list[ShotAudioSegment]:
    """Build exact synced audio event list for all 10 shots from spec/line_spec.yaml + anim/takt.py."""
    spec = load_spec()
    clock = TaktClock(spec)
    segments: list[ShotAudioSegment] = []
    t_cursor = 0.0

    for sh in spec["shots"]:
        sid = int(sh["id"])
        dur = float(sh["duration_s"])
        end_card = float(sh.get("end_card_duration_s", 0.0))
        ts = float(sh.get("time_scale", 1.0))
        split_s = sh.get("slowmo_split_s")
        sm_fac = float(sh.get("slowmo_factor", 1.0))
        x_foc = float(sh["x_focus_m"])

        # Collect physical events for this shot's active window [0, dur]
        # For slow-mo shots, map sim time -> film timeline time!
        sim_dur = dur if split_s is None else (float(split_s) + (dur - float(split_s)) / sm_fac)
        if split_s is None and ts < 1.0:
            sim_dur = dur * ts

        raw_events = clock.collect_cycle_events(sid, 0.0, max(dur, sim_dur), time_scale=ts)
        mapped_events = []
        for ev in raw_events:
            # Map simulation time -> shot local film time
            if split_s is not None:
                sp = float(split_s)
                if ev.time_s <= sp:
                    t_film = ev.time_s
                    pitch_scale = 1.0
                else:
                    t_film = sp + (ev.time_s - sp) * sm_fac
                    pitch_scale = 1.0 / sm_fac
            elif ts < 1.0:
                t_film = ev.time_s / ts
                pitch_scale = ts
            else:
                t_film = ev.time_s
                pitch_scale = 1.0

            if 0.0 <= t_film <= dur:
                # Stereo pan from horizontal offset relative to shot focus X (-1 left .. +1 right)
                dx = ev.world_pos[0] - x_foc
                pan = max(-0.85, min(0.85, dx / 2.5))
                mapped_events.append({
                    "time_s": round(t_cursor + t_film, 6),
                    "shot_local_s": round(t_film, 6),
                    "shot_id": sid,
                    "station": ev.station,
                    "event_type": ev.event_type,
                    "duration_s": round(ev.duration_s / pitch_scale, 5),
                    "intensity": ev.intensity,
                    "pitch_scale": round(pitch_scale, 4),
                    "pan": round(pan, 3),
                    "meta": ev.meta,
                })

        segments.append(
            ShotAudioSegment(
                shot_id=sid,
                name=sh["name"],
                timeline_start_s=round(t_cursor, 6),
                duration_s=dur + end_card,
                time_scale=ts,
                slowmo_split_s=float(split_s) if split_s is not None else None,
                slowmo_factor=sm_fac,
                x_focus_m=x_foc,
                events=mapped_events,
            )
        )
        t_cursor += dur + end_card

    return segments


def export_master_schedule(out_path: str | Path | None = None) -> Path:
    target = Path(out_path) if out_path else (REPO_ROOT / "out" / "audio_events.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    segs = build_master_audio_schedule()
    with target.open("w", encoding="utf-8") as fh:
        json.dump([asdict(s) for s in segs], fh, indent=2)
    return target
