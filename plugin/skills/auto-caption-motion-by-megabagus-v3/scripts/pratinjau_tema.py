#!/usr/bin/env python3
"""
Pratinjau tema desain di atas frame video USER (bukan contoh generik), untuk membantu user memilih tema
di Tahap 2. Setiap tema dirender dalam tiga cuplikan: (1) layar pembicara dengan kata kunci + caption,
(2) layout dengan kartu perbandingan, (3) adegan penuh dengan daftar poin. Hasilnya satu lembar katalog PNG
bertanda nama tema dan saran pemakaiannya.

Pemakaian (dari folder kerja yang berisi scene.py, caption_util.py, dan fonts/):
  python pratinjau_tema.py --scene scene.py --video build/sumber.mp4
  python pratinjau_tema.py --scene scene.py --video build/sumber.mp4 --tema korporat,tekno,podcast
  python pratinjau_tema.py --scene scene.py --video build/sumber.mp4 --variasi bervariasi --t 12.5

Tanpa --video, dipakai latar netral (abu-abu) sebagai pengganti frame.
Hasil: build/pratinjau_tema.png (atau --out)
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def load_scene(path):
    spec = importlib.util.spec_from_file_location("scene_pratinjau", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    return mod


def ambil_frame(video, t):
    meta = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height", "-of", "json", video], capture_output=True, text=True).stdout
    st = json.loads(meta)["streams"][0]
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    # ffmpeg menerapkan rotasi otomatis; ukuran asli dihitung ulang dari jumlah byte
    w, h = st["width"], st["height"]
    if len(out) != w * h * 3:
        w, h = h, w
    return np.frombuffer(out[:w * h * 3], np.uint8).reshape(h, w, 3)


def kata_contoh():
    kal = [(1.2, "Ini contoh caption untuk tema ini."), (11.2, "Kartu dan warna mengikuti tema."),
           (21.2, "Adegan penuh juga ikut tema.")]
    kata = []
    for t0, teks in kal:
        t = t0
        for w in teks.split():
            d = 0.16 + 0.03 * len(w)
            kata.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)})
            t += d + 0.06
    return {"sumber": "pratinjau", "presisi": "kata", "kata": kata}


def rencana(tema, variasi, potret):
    mode = "split_atas" if potret else "kartu_kanan"
    return {
        "gaya": {"tema": tema, "variasi": variasi, "melayang": False},
        "kamera": [{"jenis": "layout", "mulai": 10.0, "selesai": 19.0, "mode": mode}],
        "grafis": [
            {"jenis": "kata_kunci", "mulai": 0.0, "selesai": 9.0, "teks": "Data yang rapi bikin keputusan tepat",
             "sorot": ["keputusan"]},
            {"jenis": "perbandingan", "mulai": 10.5, "selesai": 18.5,
             "kiri": {"judul": "Sebelum", "poin": ["Manual", "Lambat"]},
             "kanan": {"judul": "Sesudah", "poin": ["Otomatis", "Cepat"]}},
        ],
        "adegan": [{"mulai": 20.0, "selesai": 29.0, "grafis": [
            {"jenis": "poin", "mulai": 20.3, "selesai": 28.7, "judul": "Tiga langkah",
             "poin": ["Kumpulkan data", "Bersihkan", "Analisis"], "poin_t": [0.2, 0.3, 0.4]}]}],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--video", default="")
    ap.add_argument("--t", type=float, default=-1, help="detik frame yang dipakai (default: tengah video)")
    ap.add_argument("--tema", default="semua", help="'semua' atau daftar kunci dipisah koma")
    ap.add_argument("--variasi", default="konsisten", help="konsisten | bervariasi")
    ap.add_argument("--kolom", type=int, default=4)
    ap.add_argument("--thumb", type=int, default=0, help="lebar satu cuplikan (px); 0 = otomatis")
    ap.add_argument("--out", default="build/pratinjau_tema.png")
    a = ap.parse_args()

    sc = load_scene(a.scene)
    daftar = list(sc.TEMA) if a.tema == "semua" else [x.strip() for x in a.tema.split(",") if x.strip()]
    if a.video:
        if a.t < 0:
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", a.video], capture_output=True, text=True).stdout or 10)
            a.t = dur / 2
        src = ambil_frame(a.video, a.t)
    else:
        src = np.full((1920, 1080, 3), 110, np.uint8)
    Hs, Ws = src.shape[:2]
    potret = Hs > Ws
    W, H = Ws - Ws % 2, Hs - Hs % 2
    src = src[:H, :W]
    info = {"W": W, "H": H, "fps": "30", "frames": 900, "durasi": 30.0, "video": a.video}
    tw = a.thumb or (150 if potret else 300)
    th = int(round(H * tw / W))
    kata = kata_contoh()
    with open(os.path.join(os.path.dirname(os.path.abspath(a.scene)), "_kata_pratinjau.json"), "w", encoding="utf-8") as fh:
        json.dump(kata, fh)
    waktu = [2.6, 13.6, 23.4]
    label_h = 58
    sel_w, sel_h = tw * 3 + 12, th + label_h + 10
    kol = max(1, min(a.kolom, len(daftar)))
    baris = (len(daftar) + kol - 1) // kol
    lembar = Image.new("RGB", (kol * sel_w + 12, baris * sel_h + 12), (18, 18, 20))
    d = ImageDraw.Draw(lembar)
    fc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "dm-sans-tebal.ttf")
    try:
        f1, f2 = ImageFont.truetype(fc, 17), ImageFont.truetype(fc.replace("-tebal", "-biasa"), 12)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    for n, key in enumerate(daftar):
        mod = load_scene(a.scene)               # modul baru per tema supaya GAYA tidak tercampur
        R = rencana(key, a.variasi, potret)
        R["kata"] = "_kata_pratinjau.json"
        mod.setup(W, H, info, rencana=R)
        x0 = 12 + (n % kol) * sel_w
        y0 = 12 + (n // kol) * sel_h
        T = mod.TEMA.get(key, {})
        d.text((x0, y0), f"{key}  ·  {T.get('nama', key)}", font=f1, fill=(255, 214, 90))
        import textwrap
        baris_c = textwrap.wrap("Cocok: " + T.get("cocok", ""), width=max(20, sel_w // 7))[:2]
        for i, b in enumerate(baris_c):
            d.text((x0, y0 + 22 + i * 15), b, font=f2, fill=(200, 200, 205))
        for c, t in enumerate(waktu):
            im = mod.render(src.copy(), t, W, H)
            im = (im if isinstance(im, Image.Image) else Image.fromarray(im)).convert("RGB")
            lembar.paste(im.resize((tw, th), Image.BILINEAR), (x0 + c * (tw + 4), y0 + label_h))
        print(f"{key}: ok", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    lembar.save(a.out)
    try:
        os.remove(os.path.join(os.path.dirname(os.path.abspath(a.scene)), "_kata_pratinjau.json"))
    except OSError:
        pass
    print(f"{len(daftar)} tema -> {a.out} ({lembar.size[0]}x{lembar.size[1]})")


if __name__ == "__main__":
    main()
