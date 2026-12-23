"""Tests for DSP features, finger-snap detection, speech/noise rejection, and 3-step calibration."""

from __future__ import annotations

import math
import random

from snaptv.audio.detector import CalibrationSession, SnapGestureDetector
from snaptv.audio.dsp import BLOCK_SIZE, SAMPLE_RATE, analyze_frame
from snaptv.config import AudioConfig


def _gen_quiet(frames: int, amp: float = 0.003, seed: int = 1) -> list[list[float]]:
    rng = random.Random(seed)
    return [[rng.uniform(-amp, amp) for _ in range(BLOCK_SIZE)] for _ in range(frames)]


def _gen_speech_frame(idx: int, amp: float = 0.16) -> list[float]:
    # Low-mid harmonic vocal energy (210 Hz + 420 Hz + 630 Hz) sustained across frames
    out = []
    base_n = idx * BLOCK_SIZE
    for i in range(BLOCK_SIZE):
        t = (base_n + i) / SAMPLE_RATE
        s = (
            0.55 * math.sin(2 * math.pi * 210 * t)
            + 0.30 * math.sin(2 * math.pi * 420 * t)
            + 0.15 * math.sin(2 * math.pi * 630 * t)
        )
        out.append(amp * s)
    return out


def _gen_snap_frame(amp: float = 0.92, seed: int = 7) -> list[float]:
    # Crisp high-frequency exponentially decaying impulse (~3 kHz resonance + transient click)
    rng = random.Random(seed)
    out = []
    for i in range(BLOCK_SIZE):
        t = i / SAMPLE_RATE
        if i < 18:
            out.append(0.0)
        else:
            dt_s = (i - 18) / SAMPLE_RATE
            env = math.exp(-dt_s / 0.0028)
            tone = math.sin(2 * math.pi * 2900 * t) * 0.6 + math.sin(2 * math.pi * 4100 * t) * 0.4
            click = rng.uniform(-0.3, 0.3)
            out.append(max(-1.0, min(1.0, amp * env * (tone + click))))
    return out


def _feed(detector: SnapGestureDetector, frames: list[list[float]], start_ts: float = 0.0):
    dt_frame = BLOCK_SIZE / SAMPLE_RATE
    events = []
    ts = start_ts
    for frame in frames:
        ev = detector.process_frame(analyze_frame(frame, SAMPLE_RATE), ts)
        if ev is not None:
            events.append(ev)
        ts += dt_frame
    return events, ts


def test_snap_vs_speech_features() -> None:
    snap_f = analyze_frame(_gen_snap_frame(), SAMPLE_RATE)
    speech_f = analyze_frame(_gen_speech_frame(0), SAMPLE_RATE)
    quiet_f = analyze_frame(_gen_quiet(1)[0], SAMPLE_RATE)

    assert snap_f.rms > quiet_f.rms * 10
    assert snap_f.high_low_ratio > 1.5
    assert snap_f.high_low_ratio > speech_f.high_low_ratio * 10
    assert snap_f.crest_factor > 3.5
    assert speech_f.high_low_ratio < 0.4


def test_single_double_triple_snap_and_rejection() -> None:
    det = SnapGestureDetector(AudioConfig())
    # Quiet warm-up
    events, ts = _feed(det, _gen_quiet(25))
    assert events == []

    # Speech burst (15 frames) -> MUST be rejected!
    speech = [_gen_speech_frame(i, amp=0.18) for i in range(15)] + _gen_quiet(25)
    events, ts = _feed(det, speech, start_ts=ts)
    assert events == []

    # Single snap -> play_pause
    single = [_gen_snap_frame(seed=1)] + _gen_quiet(30)
    events, ts = _feed(det, single, start_ts=ts)
    assert len(events) == 1
    assert events[0].snap_count == 1
    assert events[0].action == "play_pause"

    # Wait out cooldown
    events, ts = _feed(det, _gen_quiet(30), start_ts=ts)
    assert events == []

    # Double snap (8 frames = 256 ms apart) -> power_toggle
    double = [_gen_snap_frame(seed=2)] + _gen_quiet(8) + [_gen_snap_frame(seed=3)] + _gen_quiet(30)
    events, ts = _feed(det, double, start_ts=ts)
    assert len(events) == 1
    assert events[0].snap_count == 2
    assert events[0].action == "power_toggle"

    # Wait out cooldown
    events, ts = _feed(det, _gen_quiet(30), start_ts=ts)

    # Triple snap -> mute_toggle
    triple = (
        [_gen_snap_frame(seed=4)]
        + _gen_quiet(7)
        + [_gen_snap_frame(seed=5)]
        + _gen_quiet(7)
        + [_gen_snap_frame(seed=6)]
        + _gen_quiet(10)
    )
    events, ts = _feed(det, triple, start_ts=ts)
    assert len(events) == 1
    assert events[0].snap_count == 3
    assert events[0].action == "mute_toggle"


def test_echo_gap_rejection() -> None:
    det = SnapGestureDetector(AudioConfig(min_gap_ms=140))
    _, ts = _feed(det, _gen_quiet(20))
    # Two snaps only 64ms apart (2 frames) -> echo merged into 1 snap
    echo_pair = [_gen_snap_frame(seed=10)] + _gen_quiet(1) + [_gen_snap_frame(seed=11)] + _gen_quiet(30)
    events, _ = _feed(det, echo_pair, start_ts=ts)
    assert len(events) == 1
    assert events[0].snap_count == 1


def test_calibration_session_computes_profile() -> None:
    sess = CalibrationSession()
    sess.start_phase("ambient")
    for f in _gen_quiet(20, amp=0.004):
        sess.add_frame(analyze_frame(f, SAMPLE_RATE))

    sess.start_phase("speech")
    for i in range(20):
        sess.add_frame(analyze_frame(_gen_speech_frame(i, amp=0.14), SAMPLE_RATE))

    sess.start_phase("snaps")
    for s in range(5):
        sess.add_frame(analyze_frame(_gen_snap_frame(amp=0.9, seed=20 + s), SAMPLE_RATE))
        for q in _gen_quiet(4):
            sess.add_frame(analyze_frame(q, SAMPLE_RATE))

    profile, report = sess.compute_profile()
    assert profile.calibrated is True
    assert profile.min_high_low_ratio > 1.2
    assert profile.min_rms > profile.noise_floor * 3
    assert report["quality_score"] >= 70
