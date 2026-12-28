"""python3 tools/audio/analyse.py <out-dir> [name ...]

Levels, spectral balance, standing offset and clicks for rendered WAV files,
and their spectrograms as spectra-N.png beside them.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

out = Path(sys.argv[1])
want = sys.argv[2:]
BANDS = [(20, 80), (80, 250), (250, 1000), (1000, 4000), (4000, 16000)]


def db(x):
    return 20 * np.log10(max(float(x), 1e-9))


def clicks(x, rate):
    """Times where the top octave leaps far above its own surroundings for a couple of milliseconds."""
    h = signal.sosfilt(signal.butter(4, 9000, "highpass", fs=rate, output="sos"), x)
    n = int(rate * 0.002)
    e = np.sqrt((h[: len(h) // n * n].reshape(-1, n) ** 2).mean(axis=1))
    around = signal.medfilt(e, 51)
    hits = np.where((e > 12 * around + 2e-5) & (e > 1e-4))[0]
    return [round(i * n / rate, 3) for i in hits if i > 25]


rows = []
for path in sorted(out.glob("*.wav")):
    if want and not any(w in path.stem for w in want):
        continue
    rate, x = wavfile.read(path)
    m = x.mean(axis=1)
    skip = 0 if path.stem.startswith("shot") else min(int(rate * 1.5), len(m) // 3)
    body = x[skip:]
    f, p = signal.welch(m[skip:], rate, nperseg=8192)
    bands = [10 * np.log10(max(p[(f >= a) & (f < b)].sum() / p.sum(), 1e-9)) for a, b in BANDS]
    win = int(rate * 0.4)
    short = [np.sqrt((body[i : i + win] ** 2).mean()) for i in range(0, max(1, len(body) - win), win // 2)]
    rows.append((path.stem, db(np.abs(x).max()), db(np.sqrt((body**2).mean())), db(max(short)), db(min(short)),
                 float(x.mean()), float(np.abs(np.diff(x, axis=0)).max()), bands, clicks(m, rate)))

print(f"{'name':28s} {'peak':>6s} {'rms':>6s} {'loud':>6s} {'quiet':>6s} {'offset':>8s} {'jump':>6s} | {'<80':>6s} {'-250':>6s} {'-1k':>6s} {'-4k':>6s} {'>4k':>6s} | clicks")
for n, pk, rms, hi, lo, dc, j, b, c in rows:
    print(f"{n:28s} {pk:6.1f} {rms:6.1f} {hi:6.1f} {lo:6.1f} {dc:8.0e} {j:6.3f} | " + " ".join(f"{v:6.1f}" for v in b) + f" | {len(c)} {c[:6] if c else ''}")


def pictures(names, file, cols=3):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots((len(names) + cols - 1) // cols, cols, figsize=(cols * 6, -(-len(names) // cols) * 2.7), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, n in zip(axes.flat, names):
        rate, x = wavfile.read(out / f"{n}.wav")
        f, t, s = signal.spectrogram(x.mean(axis=1), rate, nperseg=4096, noverlap=2048, scaling="spectrum")
        ax.axis("on")
        ax.pcolormesh(t, f[1:], 10 * np.log10(s[1:] + 1e-12), vmin=-105, vmax=-30, cmap="magma", shading="auto")
        ax.set_yscale("log")
        ax.set_ylim(25, 16000)
        ax.set_title(n, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / file, dpi=70)


names = [r[0] for r in rows if not r[0].startswith("tone")]
for k in range(0, len(names), 12):
    pictures(names[k : k + 12], f"spectra-{k // 12 + 1}.png")
