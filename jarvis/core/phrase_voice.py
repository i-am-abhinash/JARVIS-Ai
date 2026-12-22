"""Speaker-enrolled phrases. No audio files or external services."""

import json
from pathlib import Path
import numpy as np

RATE = 16000


def features(audio):
    x = np.asarray(audio, dtype=float).reshape(-1)
    if len(x) < 3200 or not np.isfinite(x).all():
        raise ValueError("Record a longer phrase.")
    x = x - x.mean()
    frames = np.lib.stride_tricks.sliding_window_view(x, 480)[::240]
    energy = np.sqrt(np.mean(frames**2, axis=1))
    active = np.flatnonzero(
        energy > max(0.004, energy.max() * 0.12, np.percentile(energy, 10) * 1.6)
    )
    if len(active) < 9:
        raise ValueError("No clear speech. Leave a short pause before speaking.")
    frames = frames[active[0] : active[-1] + 1]
    spectrum = abs(np.fft.rfft(frames * np.hanning(480), n=512)) ** 2
    # Broadband noise has a relatively flat spectrum. Measure only active frames.
    power = spectrum[active - active[0], 3:195] + 1e-12
    flatness = np.exp(np.log(power).mean(axis=1)) / power.mean(axis=1)
    if np.median(flatness) > 0.47:
        raise ValueError("Too much broadband noise. Try recording in a quieter place.")
    bands = np.stack(
        [part.sum(axis=1) for part in np.array_split(spectrum[:, 3:195], 24, axis=1)],
        axis=1,
    )
    bands = np.log1p(1000 * bands / (bands.sum(axis=1, keepdims=True) + 1e-9))
    return bands / np.maximum(np.linalg.norm(bands, axis=1, keepdims=True), 1e-8)


def distance(a, b):
    if max(len(a), len(b)) > 2 * min(len(a), len(b)):
        return 1.0
    cost = 1 - a @ b.T
    prev = np.full(len(b) + 1, np.inf)
    prev[0] = 0
    for row in cost:
        curr = np.full_like(prev, np.inf)
        for j, c in enumerate(row, 1):
            curr[j] = c + min(prev[j - 1], prev[j] + 0.025, curr[j - 1] + 0.025)
        prev = curr
    return prev[-1] / max(len(a), len(b))


class PhraseBank:
    def __init__(self, folder):
        self.path = Path(folder) / "voice-phrases.json"

    def read(self):
        if not self.path.exists():
            return {}
        if self.path.stat().st_size > 8_000_000:
            raise ValueError("Voice profile too large.")
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if not isinstance(data, dict) or len(data) > 20:
                raise ValueError
            for label, samples in data.items():
                if (
                    not 1 <= len(label.strip()) <= 160
                    or not isinstance(samples, list)
                    or not 1 <= len(samples) <= 3
                ):
                    raise ValueError
                for sample in samples:
                    x = np.asarray(sample, dtype=float)
                    if (
                        x.ndim != 2
                        or x.shape[1] != 24
                        or not 9 <= len(x) <= 200
                        or not np.isfinite(x).all()
                        or np.any(x < 0)
                        or np.any(x > 1)
                    ):
                        raise ValueError
            return data
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                "Invalid voice profile. Restore a backup or use Forget voice to reset."
            ) from exc

    def teach(self, label, audio):
        if not 1 <= len(label.strip()) <= 160:
            raise ValueError("Type a phrase of 1 to 160 characters first.")
        data = self.read()
        if label not in data and len(data) >= 20:
            raise ValueError("Limit of 20 phrases reached.")
        data[label] = (data.get(label, []) + [features(audio).round(5).tolist()])[-3:]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf8")
        tmp.replace(self.path)

    def recognize(self, audio):
        x = features(audio)
        results = sorted(
            (min(distance(x, np.asarray(v)) for v in samples), label)
            for label, samples in self.read().items()
        )
        if (
            not results
            or results[0][0] > 0.24
            or (len(results) > 1 and results[1][0] - results[0][0] < 0.035)
        ):
            return None
        return results[0][1]
