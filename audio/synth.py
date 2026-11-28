"""Procedural industrial machine foley & servo synthesizer (pure numpy/scipy, 48 kHz).

Zero music, zero stock samples — every machine sound is physically modeled from filtered noise,
harmonic FM servo sweeps, damped mechanical transients, and pneumatic resonances.
Slow-motion shots automatically lower pitch and stretch envelopes via `pitch_scale`.
"""
from __future__ import annotations

import math
import numpy as np
from scipy import signal


def _bandpass(x: np.ndarray, sr: int, lo_hz: float, hi_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * sr
    lo = max(15.0, min(lo_hz, nyq * 0.92)) / nyq
    hi = max(lo + 0.01, min(hi_hz, nyq * 0.98)) / nyq
    sos = signal.butter(order, [lo, hi], btype="bandpass", output="sos")
    return signal.sosfilt(sos, x)


def _lowpass(x: np.ndarray, sr: int, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * sr
    wn = max(20.0, min(cutoff_hz, nyq * 0.98)) / nyq
    sos = signal.butter(order, wn, btype="lowpass", output="sos")
    return signal.sosfilt(sos, x)


def synth_cleanroom_bed(duration_s: float, sr: int = 48000, seed: int = 7) -> np.ndarray:
    """Continuous cleanroom HEPA HVAC hum + subtle low conveyor belt rumble (stereo)."""
    rng = np.random.default_rng(seed)
    n = int(round(duration_s * sr))
    t = np.arange(n, dtype=np.float64) / sr

    # Decorrelated stereo HEPA air-handling pink-ish airflow
    out = np.zeros((n, 2), dtype=np.float64)
    for ch in range(2):
        white = rng.standard_normal(n)
        air = _bandpass(white, sr, 90.0, 620.0, order=2) * 0.022
        rumble = _lowpass(rng.standard_normal(n), sr, 115.0, order=3) * 0.030
        # Subtle 50 Hz / 100 Hz / 150 Hz China-grid (50 Hz!) transformer & blower fundamental
        hum = (
            0.008 * np.sin(2.0 * math.pi * 50.0 * t + ch * 0.4)
            + 0.005 * np.sin(2.0 * math.pi * 100.0 * t + ch * 0.9)
            + 0.002 * np.sin(2.0 * math.pi * 150.0 * t)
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
    """Synthesize a mono sound snippet for a single physical factory event."""
    meta = meta or {}
    rng = np.random.default_rng(seed)
    dur = max(0.025, float(duration_s))
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float64) / sr
    ps = max(0.12, min(1.5, float(pitch_scale)))

    # Smooth anti-click fade envelope
    env = np.ones(n, dtype=np.float64)
    fade = min(n // 4, int(0.008 * sr))
    if fade > 1:
        env[:fade] = np.linspace(0.0, 1.0, fade)
        env[-fade:] = np.linspace(1.0, 0.0, fade)

    if event_type == "servo_move":
        # Industrial AC servo whine: pitch & amplitude follow bell-shaped S-curve speed!
        spd = float(meta.get("speed", 1.0))
        bell = np.sin(math.pi * t / dur) ** 1.4
        f_inst = (340.0 + 980.0 * spd * bell) * ps
        phase = 2.0 * math.pi * np.cumsum(f_inst) / sr
        sig = (
            0.55 * np.sin(phase)
            + 0.25 * np.sin(2.0 * phase)
            + 0.12 * np.sin(3.0 * phase)
            + 0.06 * _bandpass(rng.standard_normal(n), sr, 800 * ps, 3200 * ps)
        ) * bell * 0.24
        return sig * env

    if event_type == "precision_settle":
        # Soft servo brake/damping settle thump on precision stop
        f0 = 185.0 * ps
        decay = np.exp(-t / (0.022 / ps))
        sig = (0.45 * np.sin(2.0 * math.pi * f0 * t) + 0.18 * _lowpass(rng.standard_normal(n), sr, 420 * ps)) * decay * 0.28
        return sig * env

    if event_type in ("vacuum_pick", "vacuum_release", "pneumatic_release", "dispenser_hiss", "air_pressurize"):
        # High-frequency compressed-air / Venturi vacuum hiss
        white = rng.standard_normal(n)
        lo = 1800.0 * ps if event_type != "air_pressurize" else 900.0 * ps
        hi = 9500.0 * ps if event_type != "air_pressurize" else 5200.0 * ps
        hiss = _bandpass(white, sr, lo, hi, order=2)
        if event_type in ("vacuum_pick", "vacuum_release", "pneumatic_release"):
            shape = np.exp(-t / (0.045 / ps)) * (1.0 - np.exp(-t / 0.004))
        else:
            shape = np.sin(math.pi * t / dur) ** 0.5
        return hiss * shape * 0.32 * env

    if event_type == "btb_click":
        # Crisp tactile 0.35 mm pitch BTB connector buckle snap (<=10 N click!)
        decay_hi = np.exp(-t / (0.0045 / ps))
        decay_lo = np.exp(-t / (0.011 / ps))
        click = (
            0.65 * np.sin(2.0 * math.pi * 3400.0 * ps * t) * decay_hi
            + 0.45 * np.sin(2.0 * math.pi * 1650.0 * ps * t) * decay_lo
            + 0.40 * _bandpass(rng.standard_normal(n), sr, 2400 * ps, 8500 * ps) * decay_hi
        )
        return click * 0.65 * env

    if event_type == "screwdriver_whir":
        # Brushless micro-torque spindle ramp up -> steady high RPM -> crisp stop
        ramp = np.minimum(1.0, t / (0.06 / ps)) * np.minimum(1.0, (dur - t) / (0.04 / ps))
        f_inst = (920.0 + 1180.0 * ramp) * ps
        phase = 2.0 * math.pi * np.cumsum(f_inst) / sr
        whir = (
            0.48 * np.sin(phase)
            + 0.28 * np.sin(2.0 * phase)
            + 0.14 * np.sin(4.0 * phase)
            + 0.08 * _bandpass(rng.standard_normal(n), sr, 1800 * ps, 6000 * ps)
        ) * ramp * 0.22
        return whir * env

    if event_type in ("torque_tick", "relay_tick", "feeder_click", "aoi_strobe_tick"):
        # Crisp electromechanical solenoid/clutch tick
        f_base = {"torque_tick": 4200.0, "relay_tick": 2100.0, "feeder_click": 2800.0, "aoi_strobe_tick": 5400.0}[event_type]
        decay = np.exp(-t / (0.005 / ps))
        sig = (0.55 * np.sin(2.0 * math.pi * f_base * ps * t) + 0.35 * _bandpass(rng.standard_normal(n), sr, 1500 * ps, 7000 * ps)) * decay * 0.38
        return sig * env

    if event_type == "placement_tap":
        # High-speed revolver nozzle rapid mechanical chatter (at real speed) -> deep thud in 8x slow-mo!
        decay = np.exp(-t / (0.006 / ps))
        thump = 0.55 * np.sin(2.0 * math.pi * 420.0 * ps * t) + 0.40 * np.sin(2.0 * math.pi * 1850.0 * ps * t)
        air = 0.25 * _bandpass(rng.standard_normal(n), sr, 1400 * ps, 6500 * ps)
        return (thump + air) * decay * 0.34 * env

    if event_type == "squeegee_drag":
        # Stainless blade gliding smoothly across perforated stencil & paste
        white = rng.standard_normal(n)
        scrape = _bandpass(white, sr, 420.0 * ps, 2200.0 * ps, order=2)
        bell = np.sin(math.pi * t / dur) ** 0.45
        motor = 0.18 * np.sin(2.0 * math.pi * 240.0 * ps * t)
        return (scrape * 0.28 + motor) * bell * env

    if event_type == "spi_scan":
        # Structured-light linear actuator glide + subtle piezo scan buzz
        bell = np.sin(math.pi * t / dur)
        sig = (0.35 * np.sin(2.0 * math.pi * 620.0 * ps * t) + 0.15 * np.sin(2.0 * math.pi * 1240.0 * ps * t)) * bell * 0.16
        return sig * env

    if event_type == "drawer_slide":
        # Heavy precision ball-bearing linear rail slide
        bell = np.sin(math.pi * t / dur) ** 0.7
        roll = _bandpass(rng.standard_normal(n), sr, 160.0 * ps, 1400.0 * ps, order=2) * 0.32
        whine = 0.20 * np.sin(2.0 * math.pi * (280.0 + 180.0 * bell) * ps * t)
        return (roll + whine) * bell * 0.30 * env

    if event_type in ("drawer_latch", "pneumatic_clamp"):
        # Solid metallic latch / pneumatic cylinder end-stop thud + air puff
        d_low = np.exp(-t / (0.025 / ps))
        d_air = np.exp(-t / (0.06 / ps))
        thud = 0.65 * np.sin(2.0 * math.pi * 135.0 * ps * t) * d_low
        clack = 0.35 * np.sin(2.0 * math.pi * 920.0 * ps * t) * np.exp(-t / (0.008 / ps))
        puff = 0.22 * _bandpass(rng.standard_normal(n), sr, 1600 * ps, 6500 * ps) * d_air
        return (thud + clack + puff) * 0.45 * env

    if event_type == "tester_beep":
        # Clean automated pass indicator chirp
        freq = float(meta.get("freq", 2000.0)) * ps
        sig = 0.22 * np.sin(2.0 * math.pi * freq * t) * np.exp(-t / (0.045 / ps))
        return sig * env

    if event_type in ("agv_hum", "reflow_blower", "conveyor_index"):
        # Electric traction motor / thermal convection fan / conveyor belt motor
        base_f = {"agv_hum": 310.0, "reflow_blower": 125.0, "conveyor_index": 210.0}[event_type] * ps
        bell = np.sin(math.pi * t / dur) ** 0.5
        tone = 0.25 * np.sin(2.0 * math.pi * base_f * t) + 0.12 * np.sin(2.0 * math.pi * 2.0 * base_f * t)
        air = 0.20 * _bandpass(rng.standard_normal(n), sr, base_f * 0.7, base_f * 4.5, order=2)
        return (tone + air) * bell * 0.20 * env

    return np.zeros(n, dtype=np.float64)
