"""Audio DSP feature extraction using numpy FFT with pure-Python Goertzel fallback."""

from __future__ import annotations

import array
import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass

try:
    import numpy as np

    HAS_NUMPY = True
except ImportError:  # pragma: no cover - fallback active in minimal VM
    np = None
    HAS_NUMPY = False

SAMPLE_RATE = 16000
BLOCK_SIZE = 512  # 32 ms at 16 kHz

# Representative probe frequencies for the pure-Python Goertzel fallback
_LOW_FREQS = (150.0, 280.0, 420.0, 580.0, 740.0)
_HIGH_FREQS = (1650.0, 2150.0, 2750.0, 3450.0, 4250.0, 5200.0)
_HANN_CACHE: dict[int, list[float]] = {}
_HANN_NP_CACHE: dict[int, object] = {}


@dataclass(frozen=True)
class FrameFeatures:
    """Acoustic features extracted from one audio frame."""

    rms: float
    peak: float
    crest_factor: float
    zcr: float
    low_energy: float
    high_energy: float
    high_low_ratio: float
    db: float

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


def _get_hann(n: int) -> list[float]:
    win = _HANN_CACHE.get(n)
    if win is None:
        if n <= 1:
            win = [1.0] * n
        else:
            win = [0.5 - 0.5 * math.cos((2.0 * math.pi * i) / (n - 1)) for i in range(n)]
        _HANN_CACHE[n] = win
    return win


def _goertzel_power(windowed: list[float], freq: float, sample_rate: int) -> float:
    n = len(windowed)
    if n == 0:
        return 0.0
    omega = (2.0 * math.pi * freq) / sample_rate
    coeff = 2.0 * math.cos(omega)
    s_prev = 0.0
    s_prev2 = 0.0
    for sample in windowed:
        s = sample + coeff * s_prev - s_prev2
        s_prev2 = s_prev
        s_prev = s
    power = s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2
    return max(0.0, power) / (n * n)


def pcm16_bytes_to_floats(data: bytes) -> list[float]:
    """Convert little-endian signed 16-bit PCM bytes into normalized [-1, 1] floats."""
    usable = len(data) - (len(data) % 2)
    if usable <= 0:
        return []
    arr = array.array("h")
    arr.frombytes(data[:usable])
    inv = 1.0 / 32768.0
    return [x * inv for x in arr]


def analyze_frame(samples: Sequence[float], sample_rate: int = SAMPLE_RATE) -> FrameFeatures:
    """Compute time-domain and spectral-band features for a mono audio frame."""
    n = len(samples)
    if n == 0:
        return FrameFeatures(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -96.0)

    if HAS_NUMPY and np is not None:
        arr = np.asarray(samples, dtype=np.float32)
        if arr.size == 0:
            return FrameFeatures(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -96.0)
        mean_sq = float(np.mean(arr * arr))
        rms = math.sqrt(mean_sq)
        peak = float(np.max(np.abs(arr)))
        crest = peak / (rms + 1e-9)
        signs = np.signbit(arr)
        zcr = float(np.mean(signs[1:] != signs[:-1])) if arr.size > 1 else 0.0

        centered = arr - np.mean(arr)
        spec = np.abs(np.fft.rfft(centered)) ** 2
        freqs = np.fft.rfftfreq(arr.size, d=1.0 / sample_rate)
        low_mask = (freqs >= 100.0) & (freqs <= 850.0)
        high_mask = (freqs >= 1500.0) & (freqs <= 6000.0)
        low_energy = float(np.mean(spec[low_mask])) if np.any(low_mask) else 0.0
        high_energy = float(np.mean(spec[high_mask])) if np.any(high_mask) else 0.0
        ratio = math.sqrt((high_energy + 1e-12) / (low_energy + 1e-12))
        db = max(-96.0, 20.0 * math.log10(max(rms, 1e-5)))
        return FrameFeatures(
            rms=rms,
            peak=peak,
            crest_factor=crest,
            zcr=zcr,
            low_energy=low_energy,
            high_energy=high_energy,
            high_low_ratio=ratio,
            db=db,
        )

    # Pure-Python fallback
    sum_sq = 0.0
    sum_val = 0.0
    peak = 0.0
    crossings = 0
    prev_neg = samples[0] < 0.0
    for idx, s in enumerate(samples):
        a = abs(s)
        if a > peak:
            peak = a
        sum_sq += s * s
        sum_val += s
        if idx > 0:
            neg = s < 0.0
            if neg != prev_neg:
                crossings += 1
            prev_neg = neg

    rms = math.sqrt(sum_sq / n)
    mean_val = sum_val / n
    crest = peak / (rms + 1e-9)
    zcr = crossings / (n - 1) if n > 1 else 0.0

    # Use DC-removed rectangular frame so crisp snaps near frame edges are never tapered away
    centered_py = [s - mean_val for s in samples]
    low_energy = sum(_goertzel_power(centered_py, f, sample_rate) for f in _LOW_FREQS) / len(_LOW_FREQS)
    high_energy = sum(_goertzel_power(centered_py, f, sample_rate) for f in _HIGH_FREQS) / len(
        _HIGH_FREQS
    )
    ratio = math.sqrt((high_energy + 1e-12) / (low_energy + 1e-12))
    db = max(-96.0, 20.0 * math.log10(max(rms, 1e-5)))
    return FrameFeatures(
        rms=rms,
        peak=peak,
        crest_factor=crest,
        zcr=zcr,
        low_energy=low_energy,
        high_energy=high_energy,
        high_low_ratio=ratio,
        db=db,
    )
