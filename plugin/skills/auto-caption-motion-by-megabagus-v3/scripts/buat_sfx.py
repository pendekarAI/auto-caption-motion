#!/usr/bin/env python3
"""
Buat efek suara (SFX) sintetis sederhana untuk aksen motion graphics, tanpa unduhan.

Efek: whoosh (transisi/whip), swoosh (masuk grafis), pop (kata/ikon muncul), klik (poin daftar),
impact (angka/kalimat kunci), ding (kesimpulan), riser (membangun ketegangan, 1,2 detik),
glitch (pergantian topik dengan layar bergeser).
Semua WAV 48 kHz stereo 16-bit, puncak ±-6 dBFS, deterministik (seed tetap).

Ini SFX sintetis yang sederhana. Biasanya dijalankan lewat pustaka_sfx.py, yang memakai rekaman di
assets/sfx kalau ada dan hanya mengambil dari sini untuk yang tidak ada.

Pemakaian:
  python buat_sfx.py --out build/sfx
"""
import argparse
import os
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def env(n, a, r):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(r, 1e-4))
    return e


def bandnoise(n, f0, f1, q=6):
    """Noise yang disapu filter band-pass sederhana dari f0 ke f1 (resonator 2-kutub)."""
    x = rng.standard_normal(n)
    y = np.zeros(n)
    y1 = y2 = 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        w = 2 * np.pi * f / SR
        r = np.exp(-w / (2 * q))
        b1, b2 = 2 * r * np.cos(w), -r * r
        v = (1 - r) * x[i] + b1 * y1 + b2 * y2
        y2, y1 = y1, v
        y[i] = v
    return y


def norm(x, db=-6):
    p = np.max(np.abs(x)) or 1
    return x / p * 10 ** (db / 20)


def tulis(path, mono, lebar=0.0):
    n = len(mono)
    l = mono.copy()
    r = mono.copy()
    if lebar:
        d = int(lebar * SR)
        r = np.concatenate([np.zeros(d), mono[:n - d]])
    st = np.stack([l, r], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/sfx")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t = lambda d: np.arange(int(d * SR)) / SR

    n = int(0.45 * SR)
    wh = bandnoise(n, 300, 3500, 3) * np.sin(np.pi * np.arange(n) / n) ** 1.5
    tulis(os.path.join(a.out, "whoosh.wav"), norm(wh, -8), 0.004)

    n = int(0.3 * SR)
    sw = bandnoise(n, 2500, 900, 4) * np.sin(np.pi * np.arange(n) / n) ** 2
    tulis(os.path.join(a.out, "swoosh.wav"), norm(sw, -10), 0.003)

    tt = t(0.12)
    f = 900 * np.exp(-tt * 18) + 300
    pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(tt), 0.002, 0.035)
    tulis(os.path.join(a.out, "pop.wav"), norm(pop, -8))

    tt = t(0.04)
    kl = (rng.standard_normal(len(tt)) * 0.4 + np.sin(2 * np.pi * 2200 * tt)) * env(len(tt), 0.0005, 0.006)
    tulis(os.path.join(a.out, "klik.wav"), norm(kl, -12))

    tt = t(0.5)
    f = 110 * np.exp(-tt * 6) + 45
    imp = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(tt), 0.003, 0.16)
    imp += bandnoise(len(tt), 1500, 300, 2) * env(len(tt), 0.001, 0.03) * 0.3
    tulis(os.path.join(a.out, "impact.wav"), norm(imp, -6))

    tt = t(1.2)
    ding = (np.sin(2 * np.pi * 1318.5 * tt) + 0.5 * np.sin(2 * np.pi * 2637 * tt) +
            0.25 * np.sin(2 * np.pi * 3955.5 * tt)) * env(len(tt), 0.002, 0.35)
    tulis(os.path.join(a.out, "ding.wav"), norm(ding, -12))

    n = int(1.2 * SR)
    ri = bandnoise(n, 400, 5000, 5) * (np.arange(n) / n) ** 2
    ri *= np.concatenate([np.ones(n - 2400), np.linspace(1, 0, 2400)])
    tulis(os.path.join(a.out, "riser.wav"), norm(ri, -10), 0.006)

    n = int(0.3 * SR)                         # bunyi patah-patah: potongan 20 ms dibuat datar, acak nyala/mati
    gl = np.repeat(rng.uniform(-1, 1, n // 24 + 1), 24)[:n] * 0.6 + np.sign(np.sin(2 * np.pi * 180 * t(0.3))) * 0.4
    gl *= np.repeat(rng.random(n // 960 + 1) > 0.35, 960)[:n] * np.linspace(1, 0.3, n)
    tulis(os.path.join(a.out, "glitch.wav"), norm(gl, -14), 0.002)

    print("SFX dibuat di", a.out, ":", ", ".join(sorted(os.listdir(a.out))))


if __name__ == "__main__":
    main()
