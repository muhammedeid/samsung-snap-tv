"""Finger-snap transient detector, multi-snap state machine, and 3-step calibration."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from snaptv.config import AudioConfig, CalibrationConfig

from .dsp import FrameFeatures


@dataclass(frozen=True)
class GestureEvent:
    """Emitted when a 1-, 2-, or 3-snap gesture completes."""

    snap_count: int
    action: str
    confidence: float
    timestamp: float
    features: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "snap_count": self.snap_count,
            "action": self.action,
            "confidence": round(self.confidence, 2),
            "timestamp": self.timestamp,
            "features": {k: round(v, 5) for k, v in self.features.items()},
        }


@dataclass
class _PendingImpulse:
    timestamp: float
    features: FrameFeatures
    sustain_frames: int = 1
    peak_rms: float = 0.0
    confidence: float = 0.0


class SnapGestureDetector:
    """Detects crisp finger snaps while rejecting speech, room noise, and sustained TV audio."""

    def __init__(self, config: AudioConfig) -> None:
        self.config = config
        self._noise_floor = max(1e-4, config.calibration.noise_floor)
        self._prev_rms = 0.0
        self._pending_impulse: _PendingImpulse | None = None
        self._snaps: list[_PendingImpulse] = []
        self._cooldown_until = 0.0

    def update_config(self, config: AudioConfig) -> None:
        self.config = config
        self._noise_floor = max(1e-4, config.calibration.noise_floor)

    def reset(self) -> None:
        self._pending_impulse = None
        self._snaps.clear()
        self._cooldown_until = 0.0
        self._prev_rms = 0.0

    @property
    def noise_floor(self) -> float:
        return self._noise_floor

    def process_frame(self, features: FrameFeatures, timestamp: float) -> GestureEvent | None:
        """Feed one analyzed frame at `timestamp` (seconds) and return GestureEvent if complete."""
        cal = self.config.calibration
        min_gap_s = max(0.08, self.config.min_gap_ms / 1000.0)
        window_s = max(0.35, self.config.snap_window_ms / 1000.0)
        cooldown_s = max(0.25, self.config.cooldown_ms / 1000.0)

        # In cooldown after firing a gesture, still keep ambient noise tracker sane
        if timestamp < self._cooldown_until:
            if features.rms < cal.min_rms:
                self._noise_floor = 0.96 * self._noise_floor + 0.04 * max(features.rms, 1e-4)
            self._prev_rms = features.rms
            return None

        rms_threshold = max(cal.min_rms, self._noise_floor * cal.onset_ratio)
        is_loud = features.rms >= rms_threshold
        is_sharp_attack = features.rms >= max(self._prev_rms * 1.9, rms_threshold)
        is_transient = (
            is_loud
            and is_sharp_attack
            and features.crest_factor >= cal.min_crest
            and features.high_low_ratio >= cal.min_high_low_ratio
        )

        # Verify decay of any pending candidate impulse to reject vowels / music bursts
        if self._pending_impulse is not None:
            cand = self._pending_impulse
            sustain_threshold = max(cand.peak_rms * 0.45, rms_threshold * 0.72)
            if features.rms >= sustain_threshold:
                cand.sustain_frames += 1
                if cand.sustain_frames > cal.max_sustain_frames:
                    # Energy stayed elevated too long -> speech/music, discard!
                    self._pending_impulse = None
            else:
                # Decayed cleanly -> confirmed finger snap!
                if not self._snaps or (cand.timestamp - self._snaps[-1].timestamp) >= min_gap_s:
                    self._snaps.append(cand)
                self._pending_impulse = None

        # Check for new candidate snap onset
        if is_transient and self._pending_impulse is None:
            # Ensure we respect minimum gap from the previously confirmed snap
            if not self._snaps or (timestamp - self._snaps[-1].timestamp) >= min_gap_s:
                snr = features.rms / max(self._noise_floor, 1e-4)
                conf = min(
                    0.99,
                    0.45
                    + 0.20 * min(1.0, (features.high_low_ratio / max(cal.min_high_low_ratio, 0.5)) - 0.5)
                    + 0.20 * min(1.0, features.crest_factor / max(cal.min_crest * 1.5, 1.0))
                    + 0.15 * min(1.0, math.log10(max(snr, 1.0)) / 2.0),
                )
                self._pending_impulse = _PendingImpulse(
                    timestamp=timestamp,
                    features=features,
                    sustain_frames=1,
                    peak_rms=features.rms,
                    confidence=max(0.5, conf),
                )
        elif not is_loud:
            # Update ambient noise floor slowly on quiet frames only
            self._noise_floor = 0.96 * self._noise_floor + 0.04 * max(features.rms, 1e-4)

        self._prev_rms = features.rms

        # Emit gesture when 3 snaps collected or snap grouping window elapsed
        if self._snaps:
            elapsed = timestamp - self._snaps[-1].timestamp
            if len(self._snaps) >= 3 or (self._pending_impulse is None and elapsed >= window_s):
                return self._finalize_gesture(timestamp, cooldown_s)
        return None

    def flush(self, timestamp: float) -> GestureEvent | None:
        """Force-evaluate any buffered snaps at the end of a quiet window."""
        if self._pending_impulse is not None:
            cal = self.config.calibration
            min_gap_s = max(0.08, self.config.min_gap_ms / 1000.0)
            if self._pending_impulse.sustain_frames <= cal.max_sustain_frames:
                if not self._snaps or (
                    self._pending_impulse.timestamp - self._snaps[-1].timestamp
                ) >= min_gap_s:
                    self._snaps.append(self._pending_impulse)
            self._pending_impulse = None

        if self._snaps:
            window_s = max(0.35, self.config.snap_window_ms / 1000.0)
            if (timestamp - self._snaps[-1].timestamp) >= window_s:
                cooldown_s = max(0.25, self.config.cooldown_ms / 1000.0)
                return self._finalize_gesture(timestamp, cooldown_s)
        return None

    def _finalize_gesture(self, timestamp: float, cooldown_s: float) -> GestureEvent | None:
        count = min(3, len(self._snaps))
        avg_conf = sum(s.confidence for s in self._snaps[:count]) / count
        peak_feat = max(self._snaps[:count], key=lambda s: s.peak_rms).features
        self._snaps.clear()
        self._cooldown_until = timestamp + cooldown_s
        action = self.config.gesture_map.get(str(count), "")
        if not action:
            return None
        return GestureEvent(
            snap_count=count,
            action=action,
            confidence=avg_conf,
            timestamp=timestamp,
            features=peak_feat.to_dict(),
        )


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * max(0.0, min(1.0, pct))
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return ordered[lo]
    frac = idx - lo
    return ordered[lo] * (1.0 - frac) + ordered[hi] * frac


@dataclass
class CalibrationSession:
    """Collects ambient, speech, and snap frames to compute personalized thresholds."""

    phase: str | None = None
    samples: dict[str, list[FrameFeatures]] = field(
        default_factory=lambda: {"ambient": [], "speech": [], "snaps": []}
    )

    def start_phase(self, phase: str) -> None:
        if phase not in self.samples:
            raise ValueError(f"Unknown calibration phase: {phase}")
        self.phase = phase
        self.samples[phase].clear()

    def stop_phase(self) -> None:
        self.phase = None

    def add_frame(self, features: FrameFeatures) -> None:
        if self.phase in self.samples:
            self.samples[self.phase].append(features)

    def status(self) -> dict[str, Any]:
        return {
            "active_phase": self.phase,
            "counts": {k: len(v) for k, v in self.samples.items()},
        }

    def compute_profile(self, base: CalibrationConfig | None = None) -> tuple[CalibrationConfig, dict[str, Any]]:
        """Derive tuned snap thresholds separating snaps from room noise & speech."""
        cur = base or CalibrationConfig()
        ambient = self.samples["ambient"]
        speech = self.samples["speech"]
        snaps = self.samples["snaps"]

        noise_floor = _percentile([f.rms for f in ambient], 0.75) if ambient else cur.noise_floor
        noise_floor = max(0.001, min(0.05, noise_floor))

        # Pick top impulse frames from the snap phase
        snap_sorted = sorted(snaps, key=lambda f: f.rms * max(f.high_low_ratio, 0.5), reverse=True)
        top_snaps = snap_sorted[: max(3, min(12, len(snap_sorted) // 6 or len(snap_sorted)))]
        snap_rms_vals = [f.rms for f in top_snaps if f.rms > noise_floor * 2.0]
        snap_ratio_vals = [f.high_low_ratio for f in top_snaps if f.rms > noise_floor * 2.0]
        snap_crest_vals = [f.crest_factor for f in top_snaps if f.rms > noise_floor * 2.0]

        speech_rms_p90 = _percentile([f.rms for f in speech], 0.90) if speech else 0.0
        speech_ratio_p90 = _percentile([f.high_low_ratio for f in speech], 0.90) if speech else 0.9

        if snap_rms_vals:
            snap_p25_rms = _percentile(snap_rms_vals, 0.25)
            min_rms = max(noise_floor * 3.5, min(snap_p25_rms * 0.65, max(0.02, snap_p25_rms)))
        else:
            min_rms = max(noise_floor * 4.5, speech_rms_p90 * 1.15, 0.04)
        min_rms = max(0.018, min(0.35, min_rms))

        if snap_ratio_vals:
            snap_ratio_p25 = _percentile(snap_ratio_vals, 0.25)
            if snap_ratio_p25 > speech_ratio_p90:
                min_ratio = speech_ratio_p90 + 0.55 * (snap_ratio_p25 - speech_ratio_p90)
            else:
                min_ratio = max(1.15, snap_ratio_p25 * 0.85)
        else:
            min_ratio = max(1.3, speech_ratio_p90 * 1.15)
        min_ratio = max(1.1, min(4.5, min_ratio))

        if snap_crest_vals:
            min_crest = max(2.0, min(4.8, _percentile(snap_crest_vals, 0.25) * 0.85))
        else:
            min_crest = cur.min_crest

        onset_ratio = max(3.0, min(8.0, min_rms / max(noise_floor, 0.001)))
        calibrated = bool(ambient or speech or snap_rms_vals)

        profile = CalibrationConfig(
            noise_floor=round(noise_floor, 5),
            min_rms=round(min_rms, 4),
            onset_ratio=round(onset_ratio, 2),
            min_crest=round(min_crest, 2),
            min_high_low_ratio=round(min_ratio, 2),
            max_sustain_frames=cur.max_sustain_frames,
            calibrated=calibrated,
        )

        # Compute separation quality score (0–100)
        separation = (
            (_percentile(snap_ratio_vals, 0.5) / max(speech_ratio_p90, 0.3))
            if snap_ratio_vals
            else 1.0
        )
        quality = int(max(40, min(99, 40 + separation * 22))) if calibrated else 50

        report = {
            "quality_score": quality,
            "ambient_frames": len(ambient),
            "speech_frames": len(speech),
            "snap_frames": len(snaps),
            "detected_snap_peaks": len(snap_rms_vals),
            "noise_floor_db": round(20.0 * math.log10(max(noise_floor, 1e-5)), 1),
            "speech_ratio_p90": round(speech_ratio_p90, 2),
            "snap_ratio_median": round(_percentile(snap_ratio_vals, 0.5), 2)
            if snap_ratio_vals
            else 0.0,
        }
        return profile, report
