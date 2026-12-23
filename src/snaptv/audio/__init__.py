"""Acoustic finger-snap detection, DSP analysis, and guided calibration."""

from .detector import CalibrationSession, GestureEvent, SnapGestureDetector
from .dsp import BLOCK_SIZE, SAMPLE_RATE, FrameFeatures, analyze_frame, pcm16_bytes_to_floats
from .listener import AudioListenerService

__all__ = [
    "AudioListenerService",
    "BLOCK_SIZE",
    "CalibrationSession",
    "FrameFeatures",
    "GestureEvent",
    "SAMPLE_RATE",
    "SnapGestureDetector",
    "analyze_frame",
    "pcm16_bytes_to_floats",
]
