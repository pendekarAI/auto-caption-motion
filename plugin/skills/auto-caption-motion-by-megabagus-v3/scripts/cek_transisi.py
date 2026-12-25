#!/usr/bin/env python3
"""
Cek transisi: render frame-frame di SETIAP batas transisi (layout, adegan penuh, grafis masuk/keluar)
langsung lewat scene.render(), lalu susun menjadi contact sheet bertanda waktu. Dipakai sebelum render
penuh untuk menangkap elemen yang tertinggal, muncul di posisi salah, atau saling menimpa saat
tampilan berganti. Juga mencetak daftar penyesuaian jadwal otomatis dari scene (laporan_jadwal).

Pemakaian:
  python cek_transisi.py --scene scene.py --info build/info_potong.json
  python cek_transisi.py --scene scene.py --info build/info_potong.json --hanya layout,adegan
  python cek_transisi.py --scene scene.py --info build/info_potong.json --width 1080 --height 1920

Hasil: build/cek_transisi/lembar_XX.png (satu baris = satu batas transisi) + ringkasan.txt

Yang harus dicek di setiap baris (dari kiri ke kanan waktu berjalan):
  - grafis lama sudah hilang sepenuhnya SEBELUM kartu pembicara/adegan mulai bergerak
  - selama kartu pembicara mengecil/membesar tidak ada kartu/teks yang muncul di atas video penuh
  - grafis adegan hanya terlihat di dalam bentuk transisi (lingkaran/wipe), tidak mendahului
  - caption tidak meloncat posisi (boleh memudar sebentar di tengah transisi)
  - frame paling kanan (sesudah transisi) bersih: hanya elemen milik tampilan baru
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def load_scene(path):
    spec = importlib.util.spec_from_file_location("scene", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    return mod


def frame_sumber(info, f, fps):
    Ws, Hs = info["W"], info["H"]
    ss = max(0.0, (f - 0.25) / float(fps))
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ss:.6f}", "-i", info["video"], "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(out) < Ws * Hs * 3:
        return None
    return np.frombuffer(out[:Ws * Hs * 3], np.uint8).reshape(Hs, Ws, 3)


def kejadian(S, jenis):
    """Daftar (label, [waktu...]) untuk setiap batas transisi."""
    ev = []
    if "layout" in jenis:
        for i, (m, sel, mode, tr, *_) in enumerate(S["layout"]):
            gt = S.get("layout_info", [{}] * (i + 1))[i].get("transisi", "")
            ev.append((f"layout {mode} {gt} MASUK {m:.2f}", [m - 0.15, m + tr * 0.25, m + tr * 0.5, m + tr * 0.75,
                                                       m + tr + 0.05, m + tr + 0.35]))
            ev.append((f"layout {mode} KELUAR {sel:.2f}", [sel - tr - 0.35, sel - tr - 0.05, sel - tr * 0.75,
                                                          sel - tr * 0.5, sel - tr * 0.25, sel + 0.05]))
    if "adegan" in jenis:
        for i, A in enumerate(S.get("adegan", [])):
            m, sel, tr = A["mulai"], A["selesai"], A.get("durasi_transisi", 0.5)
            ev.append((f"adegan {A.get('_transisi', A.get('transisi', 'bentuk'))} MASUK {m:.2f}",
                       [m - 0.15, m + tr * 0.25, m + tr * 0.5, m + tr * 0.75, m + tr + 0.05, m + tr + 0.4]))
            ev.append((f"adegan KELUAR {sel:.2f}", [sel - tr - 0.3, sel - tr * 0.75, sel - tr * 0.5,
                                                    sel - tr * 0.25, sel + 0.05, sel + 0.3]))
    if "kreator" in jenis:
        for a, b in S.get("kreator_rentang", []):
            ev.append((f"mode kreator {a:.2f}-{b:.2f}", [a - 0.05, a + 0.1, a + 0.5, b - 0.3, b - 0.05, b + 0.05]))
    if "grafis" in jenis:
        for g in S["grafis"]:
            a, b = g["mulai"], g["selesai"]
            ev.append((f"{g['jenis']} {a:.2f}-{b:.2f}", [a - 0.05, a + 0.15, a + 0.5, b - 0.3, b - 0.12, b + 0.05]))
    return ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--info", default="build/info.json")
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--height", type=int, default=0)
    ap.add_argument("--out", default="build/cek_transisi")
    ap.add_argument("--hanya", default="layout,adegan,kreator,grafis")
    ap.add_argument("--thumb", type=int, default=270, help="lebar thumbnail per frame (px)")
    ap.add_argument("--baris", type=int, default=6, help="baris (kejadian) per lembar")
    a = ap.parse_args()

    info = json.load(open(a.info, encoding="utf-8"))
    W, H = a.width or info["W"], a.height or info["H"]
    fps = Fraction(info["fps"])
    dur = int(info["frames"]) / float(fps)
    sc = load_scene(a.scene)
    if hasattr(sc, "setup"):
        sc.setup(W, H, info)
    S = getattr(sc, "S", {})
    os.makedirs(a.out, exist_ok=True)
    laporan = sc.laporan_jadwal() if hasattr(sc, "laporan_jadwal") else []
    ev = kejadian(S, set(a.hanya.split(",")))
    tw = a.thumb
    th = int(round(H * tw / W))
    lab_h = 26
    try:
        fnt = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "dm-sans-tebal.ttf"), 15)
    except Exception:
        fnt = ImageFont.load_default()
    lembar, no = [], 0
    for li in range(0, len(ev), a.baris):
        grup = ev[li:li + a.baris]
        kol = max(len(ts) for _, ts in grup)
        sheet = Image.new("RGB", (kol * tw, len(grup) * (th + lab_h)), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for r, (label, ts) in enumerate(grup):
            y0 = r * (th + lab_h)
            d.text((6, y0 + 4), label, font=fnt, fill=(255, 220, 90))
            for c, t in enumerate(ts):
                t = min(max(0.0, t), dur - 1.0 / float(fps))
                f = int(round(t * float(fps)))
                src = frame_sumber(info, f, fps)
                if src is None:
                    continue
                im = sc.render(src, f / float(fps), W, H)
                im = im if isinstance(im, Image.Image) else Image.fromarray(im)
                im = im.convert("RGB").resize((tw, th), Image.BILINEAR)
                sheet.paste(im, (c * tw, y0 + lab_h))
                d.text((c * tw + 4, y0 + lab_h + 3), f"{f / float(fps):.2f}s", font=fnt, fill=(255, 60, 60))
        p = os.path.join(a.out, f"lembar_{no:02d}.png")
        sheet.save(p)
        lembar.append(p)
        no += 1
    with open(os.path.join(a.out, "ringkasan.txt"), "w", encoding="utf-8") as fh:
        fh.write("Penyesuaian jadwal otomatis:\n" + ("\n".join("- " + x for x in laporan) or "- (tidak ada)") + "\n")
        fh.write(f"\n{len(ev)} batas transisi diperiksa, {len(lembar)} lembar:\n" + "\n".join(lembar) + "\n")
    print("Penyesuaian jadwal otomatis:")
    for x in laporan or ["(tidak ada)"]:
        print("  -", x)
    print(f"{len(ev)} batas transisi -> {len(lembar)} lembar di {a.out}/")


if __name__ == "__main__":
    main()
