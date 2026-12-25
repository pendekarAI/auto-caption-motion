#!/usr/bin/env python3
"""
Verifikasi otomatis MP4 final video bicara + caption + motion graphics (sampai 10 menit).

Pemakaian:
  python verifikasi_video.py output.mp4 --info build/info.json --width 1080 --height 1920 \
      --chunk-detik 20 --out check
  (atau tanpa --info: --durasi 415 --fps 30000/1001)

Yang diperiksa:
  1. Metadata: durasi container, jumlah frame terbaca, fps (r & avg), codec, resolusi, ukuran.
  2. Satu kali decode video (diperkecil, grayscale) untuk:
     - frame hitam beruntun (>= 0,1 detik)
     - visual diam (frame identik) lebih dari --diam-maks detik (default 6)
     - sambungan chunk: lonjakan perbedaan piksel atau frame dobel tepat di sambungan
  3. Loudness per 30 detik (LUFS terintegrasi per segmen) dan selisih antar segmen.
  4. Contact sheet (1 thumbnail / 5 detik, 30 per lembar), frame awal tiap bab,
     dan frame terakhir.

Status:
  GAGAL       = spesifikasi teknis tidak terpenuhi (durasi, frame, fps, codec, resolusi)
  PERLU DICEK = ada temuan yang mungkin disengaja (transisi tajam, jeda visual, loudness)
  LOLOS       = tidak ada masalah teknis terdeteksi
LOLOS tidak menggantikan pemeriksaan visual: tetap lihat contact sheet dan frame bab.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

from fractions import Fraction

import numpy as np

FPS = 30.0


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    out = sh(["ffprobe", "-v", "error", "-show_entries",
              "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,"
              "avg_frame_rate,sample_rate,channels",
              "-of", "json", path], check=True).stdout
    return json.loads(out)


def count_frames(path):
    out = sh(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
              "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path]).stdout.strip()
    try:
        return int(out)
    except ValueError:
        return -1


def runs(mask, min_len):
    """Kembalikan list (mulai, selesai) indeks untuk run True dengan panjang >= min_len."""
    res, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start >= min_len:
                res.append((start, i))
            start = None
    if start is not None and len(mask) - start >= min_len:
        res.append((start, len(mask)))
    return res


def analisis_frame(path, W, H, chunk, n_expected):
    sw = 160
    sh_ = max(2, int(round(sw * H / W / 2)) * 2)
    size = sw * sh_
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf",
                          f"scale={sw}:{sh_}:flags=area,format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    diffs, dark, prev, n = [], [], None, 0
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        fr = np.frombuffer(buf, dtype=np.uint8).astype(np.int16)
        dark.append(float((fr < 13).mean()))
        diffs.append(0.0 if prev is None else float(np.abs(fr - prev).mean()))
        prev, n = fr, n + 1
    p.wait()
    diffs = np.array(diffs)  # diffs[i] = beda frame i-1 -> i
    dark = np.array(dark)

    black = [(s / FPS, e / FPS) for s, e in runs(dark >= 0.98, int(0.1 * FPS))]

    seams = []
    for c in range(chunk, n, chunk):
        lo, hi = max(1, c - 12), min(n, c + 13)
        nb = np.concatenate([diffs[lo:c], diffs[c + 1:hi]])
        med = float(np.median(nb)) if len(nb) else 0.0
        d = float(diffs[c])
        catatan = None
        if d > max(6.0 * med, 6.0):
            catatan = "lonjakan (cek: transisi disengaja atau lompatan)"
        elif d == 0.0 and med > 0.3:
            catatan = "frame identik di sambungan sementara sekitarnya bergerak (kemungkinan frame dobel)"
        if catatan:
            seams.append({"frame": c, "detik": round(c / FPS, 3), "beda": round(d, 2),
                          "median_sekitar": round(med, 2), "catatan": catatan})
    return n, diffs, black, seams


def loudness_per_segmen(path, dur, seg=30):
    tmp = os.path.join(tempfile.mkdtemp(prefix="ver_"), "a.wav")
    r = sh(["ffmpeg", "-y", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", "48000", tmp])
    if r.returncode != 0 or not os.path.exists(tmp):
        return []
    hasil = []
    s = 0
    while s < dur - 1:
        t = min(seg, dur - s)
        e = sh(["ffmpeg", "-nostats", "-ss", str(s), "-t", str(t), "-i", tmp,
                "-af", "ebur128=framelog=quiet", "-f", "null", "-"]).stderr
        summ = e[e.rfind("Summary:"):]
        m = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", summ)
        val = float(m.group(1)) if m and m.group(1) != "-inf" else None
        hasil.append({"mulai": s, "selesai": round(s + t, 2), "lufs": val})
        s += seg
    return hasil


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--info", default="", help="info.json (mengisi --durasi dan --fps)")
    ap.add_argument("--durasi", type=float, default=0, help="durasi target (detik)")
    ap.add_argument("--fps", default="30", help="frame rate target, mis. 30, 25, 30000/1001")
    ap.add_argument("--width", type=int, required=True)
    ap.add_argument("--height", type=int, required=True)
    ap.add_argument("--bab", default="", help="daftar detik titik penting untuk diambil frame-nya, mis. '0,45.2,98'")
    ap.add_argument("--chunk-detik", type=float, default=20.0, help="panjang chunk saat render (0 = tidak dicek)")
    ap.add_argument("--maks-detik", type=float, default=600)
    ap.add_argument("--diam-maks", type=float, default=6.0, help="batas visual diam (detik)")
    ap.add_argument("--out", default="check")
    ap.add_argument("--tanpa-gambar", action="store_true", help="lewati contact sheet dan frame bab")
    a = ap.parse_args()

    global FPS
    os.makedirs(a.out, exist_ok=True)
    fps_target = a.fps
    if a.info:
        inf = json.load(open(a.info, encoding="utf-8"))
        a.durasi = a.durasi or inf["durasi"]
        fps_target = inf["fps"]
    if not a.durasi:
        sys.exit("Isi --info atau --durasi")
    FPS = float(Fraction(fps_target))
    DUR, FR = a.durasi, int(round(a.durasi * FPS))
    if a.info:
        FR = int(inf["frames"])
    chunk = int(round(a.chunk_detik * FPS)) if a.chunk_detik else 0
    gagal, cek = [], []

    # 1. metadata
    meta = probe(a.video)
    fmt = meta.get("format", {})
    vs = next((s for s in meta["streams"] if s["codec_type"] == "video"), {})
    as_ = next((s for s in meta["streams"] if s["codec_type"] == "audio"), {})
    cont = float(fmt.get("duration", 0))
    nread = count_frames(a.video)
    ukuran_mb = round(int(fmt.get("size", 0)) / 1e6, 1)
    if abs(cont - DUR) > 0.02:
        gagal.append(f"durasi container {cont:.3f} dtk, target {DUR:.3f}")
    if nread != FR:
        gagal.append(f"frame terbaca {nread}, target {FR}")
    if DUR > a.maks_detik + 0.01:
        gagal.append(f"durasi melebihi {a.maks_detik:.0f} detik")
    for k in ("r_frame_rate", "avg_frame_rate"):
        try:
            sama = Fraction(vs.get(k, "0/1")) == Fraction(fps_target)
        except (ValueError, ZeroDivisionError):
            sama = False
        if not sama:
            gagal.append(f"{k} = {vs.get(k)}, seharusnya {fps_target}")
    if vs.get("codec_name") != "h264":
        gagal.append(f"codec video {vs.get('codec_name')}, seharusnya h264")
    if as_ and as_.get("codec_name") != "aac":
        gagal.append(f"codec audio {as_.get('codec_name')}, seharusnya aac")
    if not as_:
        cek.append("tidak ada stream audio (wajar hanya untuk draf tanpa suara)")
    if (vs.get("width"), vs.get("height")) != (a.width, a.height):
        gagal.append(f"resolusi {vs.get('width')}x{vs.get('height')}, seharusnya {a.width}x{a.height}")

    # 2. analisis frame
    n, diffs, black, seams = analisis_frame(a.video, a.width, a.height, chunk or 10 ** 9, FR)
    diam = []
    for s, e in runs(diffs < 0.02, int(a.diam_maks * FPS)):
        diam.append({"mulai": round(s / FPS, 2), "selesai": round(e / FPS, 2),
                     "lama": round((e - s) / FPS, 2)})
    if black:
        cek.append(f"{len(black)} rentang frame hitam: " +
                   ", ".join(f"{s:.2f}-{e:.2f}" for s, e in black[:8]))
    if diam:
        cek.append(f"{len(diam)} rentang visual diam > {a.diam_maks:.0f} dtk: " +
                   ", ".join(f"{d['mulai']}-{d['selesai']}" for d in diam[:8]))
    if seams:
        cek.append(f"{len(seams)} sambungan chunk perlu dilihat: " +
                   ", ".join(f"frame {s['frame']}" for s in seams[:8]))

    # 3. loudness
    loud = loudness_per_segmen(a.video, DUR) if as_ else []
    tengah = [x["lufs"] for x in loud[1:-1] if x["lufs"] is not None and x["selesai"] - x["mulai"] >= 10]
    spread = round(max(tengah) - min(tengah), 2) if len(tengah) >= 2 else 0.0
    if spread > 4.0:
        cek.append(f"selisih loudness antar segmen {spread} LU (target ≤ ±2 LU, kecuali disengaja)")
    vol = sh(["ffmpeg", "-i", a.video, "-vn", "-af", "volumedetect", "-f", "null", "-"]).stderr if as_ else ""
    mx = re.search(r"max_volume:\s+(-?[\d.]+) dB", vol)
    max_vol = float(mx.group(1)) if mx else None
    if max_vol is not None and max_vol > -0.1:
        cek.append(f"max_volume {max_vol} dB: risiko clipping")

    # 4. gambar untuk pemeriksaan visual
    gambar = []
    if not a.tanpa_gambar:
        sh(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf",
            "fps=1/5,scale=320:-2,tile=6x5", os.path.join(a.out, "sheet_%02d.png")])
        gambar += sorted(f for f in os.listdir(a.out) if f.startswith("sheet_"))
        waktu_bab = [float(x) for x in a.bab.split(",") if x.strip()] if a.bab else []
        for i, t in enumerate(waktu_bab, 1):
            ts = min(DUR - 0.1, t)
            fn = f"titik_{i:02d}_{ts:.1f}s.png"
            sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.3f}", "-i", a.video,
                "-frames:v", "1", os.path.join(a.out, fn)])
            gambar.append(fn)
        sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, DUR - 0.1):.3f}", "-i", a.video,
            "-frames:v", "1", os.path.join(a.out, "frame_terakhir.png")])
        gambar.append("frame_terakhir.png")

    status = "GAGAL" if gagal else ("PERLU DICEK" if cek else "LOLOS")
    laporan = {
        "status": status,
        "file": a.video,
        "ukuran_MB": ukuran_mb,
        "durasi_container": round(cont, 3), "durasi_target": DUR,
        "frame_terbaca": nread, "frame_target": FR, "frame_dianalisis": n,
        "fps": [vs.get("r_frame_rate"), vs.get("avg_frame_rate")],
        "video": f"{vs.get('codec_name')} {vs.get('width')}x{vs.get('height')}",
        "audio": f"{as_.get('codec_name')} {as_.get('sample_rate')} Hz {as_.get('channels')} ch" if as_ else None,
        "max_volume_dB": max_vol,
        "loudness_per_30_detik": loud,
        "selisih_loudness_LU": spread,
        "frame_hitam": [{"mulai": round(s, 2), "selesai": round(e, 2)} for s, e in black],
        "visual_diam": diam,
        "sambungan_chunk": seams,
        "masalah_teknis": gagal,
        "perlu_dicek": cek,
        "gambar_pemeriksaan": [os.path.join(a.out, g) for g in gambar],
    }
    with open(os.path.join(a.out, "laporan.json"), "w", encoding="utf-8") as fh:
        json.dump(laporan, fh, indent=2, ensure_ascii=False)

    print(f"STATUS: {status}")
    print(f"durasi {cont:.3f}/{DUR:.3f} dtk | frame {nread}/{FR} | {laporan['video']} | "
          f"fps {vs.get('r_frame_rate')} | {laporan['audio']} | {ukuran_mb} MB")
    print(f"loudness per 30 dtk: selisih {spread} LU | max_volume {max_vol} dB")
    for g in gagal:
        print(f"  GAGAL: {g}")
    for c in cek:
        print(f"  CEK  : {c}")
    print(f"laporan: {os.path.join(a.out, 'laporan.json')}  | gambar: {len(gambar)} file di {a.out}/")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
