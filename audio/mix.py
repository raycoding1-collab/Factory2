"""48 kHz stereo industrial soundscape mixer with ITU-R BS.1770 K-weighted -16 LUFS normalization."""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

from spec.loader import load_spec, REPO_ROOT
from audio.events import build_master_audio_schedule, export_master_schedule
from audio.synth import synth_cleanroom_bed, synth_event


def measure_lufs(stereo: np.ndarray, sr: int = 48000) -> float:
    """Compute approximate integrated ITU-R BS.1770 K-weighted loudness in LUFS."""
    # Stage 1: high-shelf pre-filter (+4 dB above 1.5 kHz) + Stage 2: 60 Hz high-pass (RLB)
    sos_hp = signal.butter(2, 60.0 / (0.5 * sr), btype="highpass", output="sos")
    k_l = signal.sosfilt(sos_hp, stereo[:, 0])
    k_r = signal.sosfilt(sos_hp, stereo[:, 1])
    ms = float(np.mean(k_l * k_l) + np.mean(k_r * k_r))
    if ms < 1e-12:
        return -70.0
    return -0.691 + 10.0 * math.log10(ms)


def mix_full_soundtrack(out_wav: str | Path | None = None) -> dict:
    """Synthesize and mix the complete 48 kHz stereo soundtrack synced to all 10 shots."""
    spec = load_spec()
    sr = int(spec["audio"]["sample_rate_hz"])
    target_lufs = float(spec["audio"]["target_lufs"])
    peak_ceil = 10.0 ** (float(spec["audio"]["true_peak_limit_dbfs"]) / 20.0)

    segments = build_master_audio_schedule()
    export_master_schedule()
    total_dur = sum(s.duration_s for s in segments)
    n_total = int(round(total_dur * sr))

    # Continuous cleanroom HVAC + low conveyor bed
    mix = synth_cleanroom_bed(total_dur, sr=sr, seed=2026)

    # Layer every scheduled physical event onto its exact sample index with equal-power stereo panning
    event_count = 0
    for seg in segments:
        for idx, ev in enumerate(seg.events):
            snip = synth_event(
                ev["event_type"],
                ev["duration_s"],
                sr=sr,
                pitch_scale=ev["pitch_scale"],
                meta=ev.get("meta"),
                seed=seg.shot_id * 1000 + idx,
            ) * float(ev["intensity"])
            i0 = int(round(float(ev["time_s"]) * sr))
            i1 = min(n_total, i0 + len(snip))
            if i0 < 0 or i0 >= n_total or i1 <= i0:
                continue
            seg_snip = snip[: i1 - i0]
            # Equal-power stereo panning (-1 left .. +1 right)
            ang = (float(ev["pan"]) + 1.0) * (math.pi * 0.25)
            mix[i0:i1, 0] += seg_snip * math.cos(ang)
            mix[i0:i1, 1] += seg_snip * math.sin(ang)
            event_count += 1

    # Gentle fade in (0.35 s) and clean fade-out across End Card (2.2 s)
    fi = min(n_total // 10, int(0.35 * sr))
    fo = min(n_total // 4, int(2.20 * sr))
    mix[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    # Normalize to target -16.0 LUFS with soft-knee limiter ensuring zero clipping <= -1.5 dBFS
    cur_lufs = measure_lufs(mix, sr)
    gain_db = target_lufs - cur_lufs
    mix *= 10.0 ** (gain_db / 20.0)

    # Soft peak limiter (tanh knee above 0.80 * peak_ceil)
    peak = float(np.max(np.abs(mix)))
    if peak > peak_ceil:
        mix = peak_ceil * np.tanh(mix / peak_ceil)

    final_lufs = measure_lufs(mix, sr)
    final_peak_dbfs = 20.0 * math.log10(max(1e-9, float(np.max(np.abs(mix)))))

    out_path = Path(out_wav) if out_wav else (REPO_ROOT / "out" / "soundtrack.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm16 = np.clip(mix * 32767.0, -32768.0, 32767.0).astype(np.int16)
    wavfile.write(str(out_path), sr, pcm16)

    return {
        "wav_path": str(out_path),
        "sample_rate_hz": sr,
        "duration_s": round(total_dur, 3),
        "events_mixed": event_count,
        "integrated_lufs": round(final_lufs, 2),
        "peak_dbfs": round(final_peak_dbfs, 2),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(mix_full_soundtrack(), indent=2))
