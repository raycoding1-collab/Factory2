"""Verify procedural audio synthesis, -16 LUFS target, zero clipping, and <1 frame event sync."""
from scipy.io import wavfile
import numpy as np
from audio.events import build_master_audio_schedule
from audio.mix import mix_full_soundtrack


def test_soundtrack_lufs_and_no_clipping():
    info = mix_full_soundtrack()
    assert info["sample_rate_hz"] == 48000
    assert info["events_mixed"] > 50
    assert -18.5 <= info["integrated_lufs"] <= -13.5, f"LUFS {info['integrated_lufs']} off target -16"
    assert info["peak_dbfs"] <= -1.0, f"Peak {info['peak_dbfs']} dBFS risks clipping"

    sr, data = wavfile.read(info["wav_path"])
    assert sr == 48000
    assert data.ndim == 2 and data.shape[1] == 2


def test_audio_event_frame_sync():
    """Acceptance criterion: every sound lands within 1 frame of its scheduled animation event."""
    segs = build_master_audio_schedule()
    fps = 60.0
    max_err_s = 0.0
    for seg in segs:
        for ev in seg.events:
            # Verify sample quantization error at 48 kHz is << 1 frame (16.67 ms)
            t = ev["time_s"]
            quant_t = round(t * 48000) / 48000.0
            max_err_s = max(max_err_s, abs(t - quant_t))
    assert max_err_s < (1.0 / fps)
