#!/usr/bin/env python3
"""
Lacak posisi wajah pembicara sepanjang video (offline, tanpa unduhan model).

Hasil dipakai template untuk:
  - pusat zoom/punch-in (wajah tetap terbingkai saat kamera virtual zoom),
  - reframe landscape -> portrait (crop mengikuti wajah),
  - menempatkan caption dan grafis supaya tidak menutupi wajah.

Metode: OpenCV Haar cascade (frontal, cadangan profil) pada frame yang diperkecil,
diambil --sampel kali per detik. Hasil dihaluskan (median + rata-rata bergerak) supaya
kamera virtual tidak bergetar, lalu disimpan sebagai sampel ternormalisasi (0..1).

Butuh: pip install --break-system-packages "opencv-python-headless<5"
(OpenCV 5.x dari pip tidak menyertakan file cascade.)

Pemakaian:
  python deteksi_wajah.py --info build/info.json
  python deteksi_wajah.py --info build/info.json --sampel 6 --halus 1.5

Keluaran build/wajah.json:
  {"sampel_per_detik": 5, "terdeteksi_persen": 97.4,
   "data": [[t, cx, cy, w, h], ...]}   # cx,cy = pusat wajah, w,h = ukuran; semua relatif 0..1
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

try:
    import cv2
except ImportError:
    sys.exit('OpenCV belum terpasang: pip install --break-system-packages "opencv-python-headless<5"')


def cascade(nama):
    p = os.path.join(cv2.data.haarcascades, nama)
    if not os.path.exists(p):
        sys.exit(f"File cascade tidak ada ({p}). Pasang: pip install --break-system-packages "
                 '"opencv-python-headless<5"')
    return cv2.CascadeClassifier(p)


def haluskan(arr, win):
    if win <= 1 or len(arr) < 3:
        return arr
    pad = win // 2
    ext = np.pad(arr, (pad, pad), mode="edge")
    med = np.array([np.median(ext[i:i + win]) for i in range(len(arr))])
    ext = np.pad(med, (pad, pad), mode="edge")
    k = np.ones(win) / win
    return np.convolve(ext, k, mode="valid")[:len(arr)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--info", default="build/info.json")
    ap.add_argument("--sampel", type=float, default=5.0, help="sampel per detik")
    ap.add_argument("--halus", type=float, default=1.2, help="jendela penghalusan (detik)")
    ap.add_argument("--lebar", type=int, default=480, help="lebar frame analisis (px)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    info = json.load(open(a.info, encoding="utf-8"))
    W, H = info["W"], info["H"]
    lw = a.lebar
    lh = int(round(lw * H / W / 2)) * 2
    depan = cascade("haarcascade_frontalface_default.xml")
    samping = cascade("haarcascade_profileface.xml")

    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", info["video"], "-vf",
                          f"fps={a.sampel},scale={lw}:{lh},format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    size = lw * lh
    raw, prev = [], None
    i = 0
    min_face = max(24, int(min(lw, lh) * 0.08))
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        g = np.frombuffer(buf, np.uint8).reshape(lh, lw)
        g = cv2.equalizeHist(g)
        f = depan.detectMultiScale(g, scaleFactor=1.1, minNeighbors=5, minSize=(min_face, min_face))
        if len(f) == 0:
            f = samping.detectMultiScale(g, scaleFactor=1.1, minNeighbors=4, minSize=(min_face, min_face))
        t = i / a.sampel
        if len(f):
            # pilih wajah terbesar; kalau ada wajah sebelumnya, utamakan yang terdekat
            cand = [(x + w / 2, y + h / 2, w, h) for x, y, w, h in f]
            if prev is not None:
                cand.sort(key=lambda c: (abs(c[0] - prev[0]) + abs(c[1] - prev[1])) - c[2] * 0.5)
            else:
                cand.sort(key=lambda c: -c[2])
            cx, cy, w, h = cand[0]
            prev = (cx, cy)
            raw.append([t, cx / lw, cy / lh, w / lw, h / lh])
        else:
            raw.append([t, None, None, None, None])
        i += 1
    p.wait()
    if not raw:
        sys.exit("Tidak ada frame terbaca.")

    n = len(raw)
    ok = [r for r in raw if r[1] is not None]
    persen = 100.0 * len(ok) / n
    if not ok:
        # fallback: wajah diasumsikan di tengah sepertiga atas
        data = [[r[0], 0.5, 0.38 if H > W else 0.40, 0.30 if H > W else 0.18, 0.18] for r in raw]
    else:
        arr = np.array([[np.nan if v is None else v for v in r] for r in raw], dtype=float)
        t = arr[:, 0]
        for c in range(1, 5):
            col = arr[:, c]
            m = ~np.isnan(col)
            arr[:, c] = np.interp(t, t[m], col[m])
        win = max(1, int(round(a.halus * a.sampel)) | 1)
        for c in range(1, 5):
            arr[:, c] = haluskan(arr[:, c], win)
        data = [[round(float(x), 4) for x in r] for r in arr]

    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.info)), "wajah.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"sampel_per_detik": a.sampel, "terdeteksi_persen": round(persen, 1), "data": data}, fh)
    print(f"{n} sampel, wajah terdeteksi {persen:.1f}% -> {out}")
    if persen < 60:
        print("PERINGATAN: wajah jarang terdeteksi (cahaya gelap, wajah menyamping, atau tidak ada orang). "
              "Zoom akan memakai posisi tengah; cek framing di render uji.")


if __name__ == "__main__":
    main()
