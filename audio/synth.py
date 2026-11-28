"""Realistic procedural industrial machine foley & servo synthesizer (pure numpy/scipy, 48 kHz).

Strictly documentary-grade, grounded industrial acoustics — zero cartoon sirens, zero arcade beeps,
zero music. Modeled from mechanical bearing/belt noise, muted AC servo PWM hum, crisp pneumatic
air valves, micro-relay clicks, and cleanroom HEPA airflow.
"""
from __future__ import annotations

import math
import numpy as np
from scipy import signal


def _bandpass(x: np.ndarray, sr: int, lo_hz: float, hi_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * sr
    lo = max(20.0, min(lo_hz, nyq * 0.90)) / nyq
    hi = max(lo + 0.01, min(hi_hz, nyq * 0.98)) / nyq
    sos = signal.butter(order, [lo, hi], btype="bandpass", output="sos")
    return signal.sosfilt(sos, x)


def _lowpass(x: np.ndarray, sr: int, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * sr
    wn = max(25.0, min(cutoff_hz, nyq * 0.98)) / nyq
    sos = signal.butter(order, wn, btype="lowpass", output="sos")
    return signal.sosfilt(sos, x)


def synth_cleanroom_bed(duration_s: float, sr: int = 48000, seed: int = 7) -> np.ndarray:
    """Continuous cleanroom HEPA HVAC air-handling bed + subtle low conveyor belt rumble (stereo)."""
    rng = np.random.default_rng(seed)
    n = int(round(duration_s * sr))
    t = np.arange(n, dtype=np.float64) / sr

    out = np.zeros((n, 2), dtype=np.float64)
    for ch in range(2):
        white = rng.standard_normal(n)
        air = _bandpass(white, sr, 110.0, 520.0, order=2) * 0.045
        rumble = _lowpass(rng.standard_normal(n), sr, 95.0, order=3) * 0.055
        # Subtle 50 Hz / 100 Hz industrial HVAC fan fundamental
        hum = (
            0.012 * np.sin(2.0 * math.pi * 50.0 * t + ch * 0.5)
            + 0.006 * np.sin(2.0 * math.pi * 100.0 * t + ch * 1.1)
        )
        out[:, ch] = air + rumble + hum
    return out


def synth_event(
    event_type: str,
    duration_s: float,
    sr: int = 48000,
    pitch_scale: float = 1.0,
    meta: dict | None = None,
    seed: int = 1,
) -> np.ndarray:
    """Synthesize realistic grounded industrial foley for a single physical factory event."""
    meta = meta or {}
    rng = np.random.default_rng(seed)
    dur = max(0.025, float(duration_s))
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float64) / sr
    ps = max(0.25, min(1.25, float(pitch_scale)))

    # Smooth anti-click fade envelope
    env = np.ones(n, dtype=np.float64)
    fade = min(n // 4, int(0.010 * sr))
    if fade > 1:
        env[:fade] = np.linspace(0.0, 1.0, fade)
        env[-fade:] = np.linspace(1.0, 0.0, fade)

    if event_type == "servo_move":
        # Real industrial robot arm acoustics: linear-guide / harmonic-drive / belt rolling texture
        # (broadband mechanical friction shaped by velocity profile — ZERO vocal pitch-bend!)
        spd = min(1.3, float(meta.get("speed", 1.0)))
        bell = np.sin(math.pi * t / dur) ** 0.85
        # Dominant mechanical belt + ball-screw rolling sound
        mech_mid = _bandpass(rng.standard_normal(n), sr, 360.0 * ps, 2200.0 * ps, order=2) * 0.45
        mech_low = _bandpass(rng.standard_normal(n), sr, 110.0 * ps, 340.0 * ps, order=2) * 0.30
        # Very faint high-frequency brushless PWM whine (barely audible, non-tonal feel)
        pwm = _bandpass(rng.standard_normal(n), sr, 2600.0 * ps, 4800.0 * ps, order=2) * 0.12
        return (mech_mid + mech_low + pwm) * bell * (0.20 + 0.08 * spd) * env

    if event_type == "precision_settle":
        # Soft damped mechanical brake stop thud
        decay = np.exp(-t / (0.015 / ps))
        thump = _lowpass(rng.standard_normal(n), sr, 240.0 * ps, order=3) * 0.65
        click = _bandpass(rng.standard_normal(n), sr, 900.0 * ps, 2600.0 * ps, order=2) * np.exp(-t / (0.004 / ps)) * 0.28
        return (thump + click) * decay * 0.24 * env

    if event_type in ("vacuum_pick", "vacuum_release", "pneumatic_release", "dispenser_hiss", "air_pressurize"):
        # Clean, crisp compressed-air / Venturi micro-valve puff
        white = rng.standard_normal(n)
        lo = 2800.0 * ps if event_type != "air_pressurize" else 1100.0 * ps
        hi = 9500.0 * ps if event_type != "air_pressurize" else 4400.0 * ps
        hiss = _bandpass(white, sr, lo, hi, order=2)
        if event_type in ("vacuum_pick", "vacuum_release", "pneumatic_release"):
            shape = np.exp(-t / (0.022 / ps)) * (1.0 - np.exp(-t / 0.0025))
            gain = 0.16
        else:
            shape = np.sin(math.pi * t / dur) ** 0.65
            gain = 0.14
        return hiss * shape * gain * env

    if event_type == "btb_click":
        # Crisp tactile 0.35 mm pitch BTB connector micro-snap (clean dry impulse)
        decay_fast = np.exp(-t / (0.0025 / ps))
        decay_body = np.exp(-t / (0.0065 / ps))
        snap = _bandpass(rng.standard_normal(n), sr, 2000.0 * ps, 8000.0 * ps, order=2) * decay_fast * 0.90
        body = _bandpass(rng.standard_normal(n), sr, 480.0 * ps, 1500.0 * ps, order=2) * decay_body * 0.42
        return (snap + body) * 0.48 * env

    if event_type == "screwdriver_whir":
        # Brushless micro-torque spindle: crisp mechanical planetary-gear texture (no tonal squeal)
        ramp = np.minimum(1.0, t / (0.035 / ps)) * np.minimum(1.0, (dur - t) / (0.025 / ps))
        gear_hi = _bandpass(rng.standard_normal(n), sr, 1400.0 * ps, 4600.0 * ps, order=2) * 0.34
        gear_mid = _bandpass(rng.standard_normal(n), sr, 450.0 * ps, 1200.0 * ps, order=2) * 0.22
        return (gear_hi + gear_mid) * ramp * 0.18 * env

    if event_type in ("torque_tick", "relay_tick", "feeder_click", "aoi_strobe_tick"):
        # Dry electromechanical micro-solenoid / clutch click
        decay = np.exp(-t / (0.0030 / ps))
        lo = {"torque_tick": 2200.0, "relay_tick": 950.0, "feeder_click": 1400.0, "aoi_strobe_tick": 3200.0}[event_type]
        click = _bandpass(rng.standard_normal(n), sr, lo * ps, min(11000.0, lo * 3.0 * ps), order=2) * decay
        return click * 0.30 * env

    if event_type == "placement_tap":
        # High-speed revolver nozzle rapid mechanical chatter (realistic dry pneumatic/ceramic tap)
        decay_hi = np.exp(-t / (0.0035 / ps))
        decay_lo = np.exp(-t / (0.010 / ps))
        tap = _bandpass(rng.standard_normal(n), sr, 1100.0 * ps, 5800.0 * ps, order=2) * decay_hi * 0.65
        thump = _lowpass(rng.standard_normal(n), sr, 240.0 * ps, order=2) * decay_lo * 0.45
        return (tap + thump) * 0.30 * env

    if event_type == "squeegee_drag":
        # Stainless doctor blade gliding smoothly across stencil & solder paste
        scrape = _bandpass(rng.standard_normal(n), sr, 380.0 * ps, 1900.0 * ps, order=2)
        bell = np.sin(math.pi * t / dur) ** 0.5
        return scrape * 0.22 * bell * env

    if event_type == "spi_scan":
        # Quiet precision linear actuator glide
        bell = np.sin(math.pi * t / dur) ** 0.6
        glide = _bandpass(rng.standard_normal(n), sr, 340.0 * ps, 1500.0 * ps, order=2) * 0.16
        return glide * bell * env

    if event_type == "drawer_slide":
        # Heavy precision ball-bearing drawer rail rolling shut
        bell = np.sin(math.pi * t / dur) ** 0.7
        roll = _bandpass(rng.standard_normal(n), sr, 150.0 * ps, 1150.0 * ps, order=2) * 0.32
        low = _lowpass(rng.standard_normal(n), sr, 180.0 * ps, order=2) * 0.24
        return (roll + low) * bell * 0.26 * env

    if event_type in ("drawer_latch", "pneumatic_clamp"):
        # Solid damped metallic latch / pneumatic cylinder end-stop
        d_low = np.exp(-t / (0.018 / ps))
        d_clack = np.exp(-t / (0.0045 / ps))
        thud = _lowpass(rng.standard_normal(n), sr, 190.0 * ps, order=3) * d_low * 0.72
        clack = _bandpass(rng.standard_normal(n), sr, 800.0 * ps, 3400.0 * ps, order=2) * d_clack * 0.45
        puff = _bandpass(rng.standard_normal(n), sr, 2400.0 * ps, 7000.0 * ps, order=2) * np.exp(-t / (0.025 / ps)) * 0.10
        return (thud + clack + puff) * 0.38 * env

    if event_type == "tester_beep":
        # Dry muted electromechanical relay confirmation tick (realistic RF/ICT rack, no arcade beep)
        decay = np.exp(-t / (0.0045 / ps))
        tick = _bandpass(rng.standard_normal(n), sr, 1500.0 * ps, 4200.0 * ps, order=2) * decay * 0.26
        ping = 0.025 * np.sin(2.0 * math.pi * 1750.0 * ps * t) * np.exp(-t / (0.016 / ps))
        return (tick + ping) * env

    if event_type in ("agv_hum", "reflow_blower", "conveyor_index"):
        # Grounded low-frequency electric traction motor / oven convection blower / belt drive
        base_f = {"agv_hum": 150.0, "reflow_blower": 105.0, "conveyor_index": 130.0}[event_type] * ps
        bell = np.sin(math.pi * t / dur) ** 0.55
        air = 0.28 * _bandpass(rng.standard_normal(n), sr, base_f * 0.55, base_f * 3.4, order=2)
        low = 0.14 * _lowpass(rng.standard_normal(n), sr, base_f * 1.1, order=3)
        return (air + low) * bell * 0.20 * env

    return np.zeros(n, dtype=np.float64)
