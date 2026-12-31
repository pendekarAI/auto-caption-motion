#!/usr/bin/env python3
"""
Pelacak pembicara + masker orang (untuk teks di belakang kepala).

Memakai model segmentasi manusia u2net_human_seg.onnx (onnxruntime, CPU, offline).
Model dicari di: --model, env TH_MODEL, lalu ~/.u2net/u2net_human_seg.onnx.
Kalau model belum ada, skrip berhenti (kode 5) dan mencetak cara mengunduhnya:
  sumber  https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx
  ukuran  +-168 MB, MD5 c09ddc2e0104f800e3e1bb4652583d1f
Agen AI WAJIB minta izin user sebelum mengunduh.

Perintah:
  lacak    sampel frame (default 2 per detik), cari posisi kepala, dagu, bahu
           -> build/subjek.json  (mesin kreator: posisi caption, logo, teks, punch-in)
           -> build/wajah.json   (mesin studio: pusat zoom, reframe, penempatan grafis)
  masker   masker orang per frame untuk rentang yang butuh teks di belakang pembicara
           -> build/masker/000123.png (setengah resolusi, 8-bit)
           rentang diambil dari rencana.json (elemen teks_belakang dan elemen ber-"lapis": "belakang"),
           atau dari --rentang "0-3.5,40.2-42".

Pemakaian:
  python subjek.py lacak --info build/info.json
  python subjek.py masker --info build/info.json --rencana rencana.json
  python subjek.py masker --info build/info.json --rentang 0-3.5

Tanpa model: lacak dan masker tidak bisa jalan. render_kreator.py tetap bisa jalan dengan posisi kepala
perkiraan (--tanpa-subjek), dan teks_belakang otomatis dipindah ke atas kepala (tidak tertutup).
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
MD5 = "c09ddc2e0104f800e3e1bb4652583d1f"
N = 320  # ukuran input model
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def cari_model(p):
    for c in [p, os.environ.get("TH_MODEL"), os.path.expanduser("~/.u2net/u2net_human_seg.onnx")]:
        if c and os.path.exists(c):
            return c
    print("Model segmentasi belum ada.\n"
          f"  Unduh (dengan izin user): {URL}\n"
          f"  Simpan ke: {os.path.expanduser('~/.u2net/u2net_human_seg.onnx')}  (+-168 MB, MD5 {MD5})",
          file=sys.stderr)
    sys.exit(5)


def sesi(model):
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = max(1, min(4, (os.cpu_count() or 4) // 2))
    so.log_severity_level = 3
    s = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
    return s, s.get_inputs()[0].name


def infer(s, nama, rgb320):
    x = (rgb320.astype(np.float32) / 255.0 - MEAN) / STD
    out = s.run(None, {nama: x.transpose(2, 0, 1)[None]})[0][0, 0]
    lo, hi = float(out.min()), float(out.max())
    return (out - lo) / (hi - lo + 1e-6)


def baca_frame(video, fps_ambil=None, mulai=0.0, n=None, ukuran=(N, N)):
    """Generator frame RGB (ukuran x ukuran) dari ffmpeg."""
    vf = [f"scale={ukuran[0]}:{ukuran[1]}:flags=area"]
    if fps_ambil:
        vf.insert(0, f"fps={fps_ambil}")
    cmd = ["ffmpeg", "-v", "error"]
    if mulai > 0:
        cmd += ["-ss", f"{mulai:.4f}"]
    cmd += ["-i", video]
    if n:
        cmd += ["-frames:v", str(n)]
    cmd += ["-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    sz = ukuran[0] * ukuran[1] * 3
    try:
        while True:
            b = p.stdout.read(sz)
            if len(b) < sz:
                break
            yield np.frombuffer(b, np.uint8).reshape(ukuran[1], ukuran[0], 3)
    finally:
        p.stdout.close()
        p.wait()


def cari_detektor(p=""):
    for c in [p, os.environ.get("TH_WAJAH"), os.path.expanduser("~/.u2net/version-RFB-320.onnx")]:
        if c and os.path.exists(c):
            return c
    print("Detektor wajah (version-RFB-320.onnx, +-1,2 MB) tidak ada; dagu diperkirakan dari siluet.\n"
          f"  Unduh (dengan izin user): {URL_WAJAH}\n"
          f"  Simpan ke: {os.path.expanduser('~/.u2net/version-RFB-320.onnx')}", file=sys.stderr)
    return None


URL_WAJAH = ("https://raw.githubusercontent.com/Linzaer/Ultra-Light-Fast-Generic-Face-Detector-1MB/"
             "master/models/onnx/version-RFB-320.onnx")


def deteksi_wajah(sw, nama, img, kotak):
    """img: PIL RGB frame penuh; kotak: (x0, y0, x1, y1) area kepala (rasio 4:3).
    -> [(skor, x0, y0, x1, y1)] dalam piksel frame."""
    x0, y0, x1, y1 = kotak
    c = img.crop((int(x0), int(y0), int(x1), int(y1))).resize((320, 240), Image.BILINEAR)
    x = (np.asarray(c, np.float32) - 127.0) / 128.0
    sc, bx = sw.run(None, {nama: x.transpose(2, 0, 1)[None]})
    sc, bx = sc[0, :, 1], bx[0]
    keep = sc > 0.6
    out = []
    for s, b in sorted(zip(sc[keep], bx[keep]), key=lambda z: -z[0]):
        b = [x0 + b[0] * (x1 - x0), y0 + b[1] * (y1 - y0), x0 + b[2] * (x1 - x0), y0 + b[3] * (y1 - y0)]
        if all(_iou(b, o[1:]) < 0.3 for o in out):
            out.append((float(s), *b))
    return out


def _iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0


def ukur(m, W, H, img=None, det=None):
    """Dari masker (N x N, 0..1) [+ detektor wajah] -> posisi kepala/wajah/dagu dalam piksel video."""
    b = m > 0.5
    baris = b.sum(1)
    ys = np.where(baris >= 3)[0]
    if len(ys) == 0 or b.mean() < 0.01:
        return None
    y0 = int(ys[0])
    kiri = np.array([np.argmax(r) if r.any() else -1 for r in b])
    kanan = np.array([N - 1 - np.argmax(r[::-1]) if r.any() else -1 for r in b])
    lebar = np.where(kiri >= 0, kanan - kiri + 1, 0)
    mx, bahu = 0, None
    for y in range(y0, N):
        e = lebar[y]
        if mx > 0 and e > 1.45 * mx and (y - y0) > 0.6 * mx:
            bahu = y
            break
        mx = max(mx, e)
    hw = max(mx, 4)
    if bahu is None:
        bahu = min(N - 1, int(y0 + 1.6 * hw))
    dagu = min(int(y0 + 1.22 * hw), bahu)
    seg = range(y0, min(N, y0 + int(hw)))
    cx = float(np.mean([(kiri[y] + kanan[y]) / 2 for y in seg if kiri[y] >= 0]))
    yb = min(N - 1, bahu + int(0.3 * hw))
    sx, sy = W / N, H / N
    r = {"atas": round(y0 * sy, 1), "x": round(cx * sx, 1), "lebar": round(hw * sx, 1),
         "dagu": round(dagu * sy, 1), "bahu": round(bahu * sy, 1),
         "badan_kiri": round(float(kiri[yb]) * sx, 1) if kiri[yb] >= 0 else None,
         "badan_kanan": round(float(kanan[yb]) * sx, 1) if kanan[yb] >= 0 else None,
         "luas": round(float(b.mean()), 4), "wajah": None}
    if img is not None and det is not None:
        # area pencarian 4:3 di sekitar kepala (dari siluet), supaya wajah tidak gepeng
        lw = min(W, max(0.35 * W, 2.0 * r["lebar"]))
        lh = lw * 0.75
        kx0 = min(max(0, r["x"] - lw / 2), W - lw)
        ky0 = min(max(0, r["atas"] - 0.08 * lh), max(0, H - lh))
        kandidat = deteksi_wajah(det[0], det[1], img, (kx0, ky0, kx0 + lw, ky0 + lh))
        # buang wajah palsu (tangan, kertas, tampak belakang): wajah harus dekat puncak kepala
        def sah(ks):
            return [k for k in ks if (k[2] - r["atas"]) < 0.5 * (k[4] - k[2])
                    and (k[3] - k[1]) < 1.25 * max(r["lebar"], 1)]
        kandidat = sah(kandidat)
        if ky0 + lh < H and any(k[4] > ky0 + 0.95 * lh for k in kandidat):
            # close-up: wajah lebih tinggi dari area pencarian sehingga dagunya terpotong. Ulangi dengan area
            # 1,8x (bagian di luar frame menjadi hitam) dan terima hanya kalau wajahnya sama
            lw, lh = 1.8 * lw, 1.8 * lh
            kx0, ky0 = r["x"] - lw / 2, r["atas"] - 0.12 * lh
            ulang = sah(deteksi_wajah(det[0], det[1], img, (kx0, ky0, kx0 + lw, ky0 + lh)))
            kandidat = [u for u in ulang if any(_iou(u[1:], k[1:]) > 0.3 for k in kandidat)] or kandidat
        if kandidat:
            s, fx0, fy0, fx1, fy1 = min(kandidat, key=lambda k: abs((k[1] + k[3]) / 2 - r["x"]) - 200 * k[0])
            fw, fh = fx1 - fx0, fy1 - fy0
            r["wajah"] = [round(v, 1) for v in (fx0, fy0, fx1, fy1)]
            r["x"] = round((fx0 + fx1) / 2, 1)
            r["dagu"] = round(fy1, 1)
            r["bahu"] = round(min(H, fy1 + 0.4 * fh), 1)
            r["lebar"] = round(min(r["lebar"], 1.7 * fw), 1)
    return r


def median_filter(vals, k=5):
    out = []
    for i in range(len(vals)):
        w = [v for v in vals[max(0, i - k // 2): i + k // 2 + 1] if v is not None]
        out.append(float(np.median(w)) if w else None)
    return out


def cari_potongan(video, ambang=0.18):
    """Waktu pergantian shot (cut) dari filter scene ffmpeg."""
    import re
    e = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf",
                        f"scale=160:-2,select='gt(scene,{ambang})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    ts = sorted({round(float(x), 3) for x in re.findall(r"pts_time:([\d.]+)", e)})
    out = []
    for t in ts:  # potongan yang berdempetan (< 0,4 dtk) dihitung satu
        if not out or t - out[-1] >= 0.4:
            out.append(t)
    return out


def haluskan(hasil, kunci_list, segmen):
    """Median 5 sampel per segmen (tidak melintasi potongan shot); sampel kosong diisi tetangga."""
    for s0, s1 in segmen:
        grup = [h for h in hasil if s0 <= h["t"] < s1]
        if not grup:
            continue
        for k in kunci_list:
            v = median_filter([h.get(k) for h in grup])
            ada = [x for x in v if x is not None]
            if not ada:
                continue
            last = ada[0]
            for h, x in zip(grup, v):
                last = x if x is not None else last
                h[k] = round(last, 1)


def tulis_wajah(hasil, W, H, fps, persen, segmen, out):
    """wajah.json untuk mesin studio: [t, cx, cy, w, h] relatif 0..1, dihaluskan +-1,2 dtk per shot supaya
    kamera virtual tidak bergetar. Sampel tanpa wajah memakai perkiraan dari siluet kepala. Tinggi dikali 0,79:
    kotak detektor ini setinggi dahi-dagu, sedangkan mesin studio dikalibrasi untuk kotak Haar yang lebih pendek."""
    data = []
    for s0, s1 in segmen:
        grup = [h for h in hasil if s0 <= h["t"] < s1 and h.get("atas") is not None]
        if not grup:
            continue
        kotak = []
        for h in grup:
            w = h.get("wajah")
            if not w:
                hw = 0.75 * h["lebar"]
                w = [h["x"] - hw / 2, h["dagu"] - 1.25 * hw, h["x"] + hw / 2, h["dagu"]]
            kotak.append([(w[0] + w[2]) / 2 / W, (w[1] + w[3]) / 2 / H, (w[2] - w[0]) / W, 0.79 * (w[3] - w[1]) / H])
        ts = np.array([h["t"] for h in grup])
        kotak = np.array(kotak, float)
        for i, t in enumerate(ts):
            data.append([round(float(t), 3)] +
                        [round(float(v), 4) for v in kotak[np.abs(ts - t) <= 0.61].mean(0)])
        # tahan posisi sampai tepat sebelum potongan shot, supaya kamera tidak meluncur melewati cut
        if s1 <= hasil[-1]["t"] and s1 - 0.01 > ts[-1]:
            data.append([round(s1 - 0.01, 3)] + data[-1][1:])
    json.dump({"sampel_per_detik": fps, "terdeteksi_persen": round(persen, 1), "sumber": "subjek.py", "data": data},
              open(out, "w", encoding="utf-8"))


def lacak(a, info):
    s, nama = sesi(cari_model(a.model))
    dp = cari_detektor(a.wajah)
    det = sesi(dp) if dp else None
    W, H, D = info["W"], info["H"], info["durasi"]
    cuts = [c for c in cari_potongan(info["video"]) if 0.2 < c < D - 0.2]
    if cuts:
        print(f"  {len(cuts)} potongan shot terdeteksi: {', '.join(f'{c:.2f}' for c in cuts[:12])}"
              f"{' ...' if len(cuts) > 12 else ''}")
    hasil, t0 = [], time.time()

    def proses(t, fr):
        img = Image.fromarray(fr)
        m = infer(s, nama, np.asarray(img.resize((N, N), Image.BILINEAR)))
        u = ukur(m, W, H, img, det)
        hasil.append(dict(t=round(t, 3), **u) if u else {"t": round(t, 3), "kosong": True})

    for i, fr in enumerate(baca_frame(info["video"], fps_ambil=a.fps, ukuran=(W, H))):
        proses(i / a.fps, fr)
        if i % 20 == 0:
            print(f"  {i / a.fps:6.1f} dtk  ({time.time() - t0:.0f} dtk berjalan)", flush=True)
    for c in cuts:  # satu sampel tepat sesudah tiap potongan, supaya shot pendek tetap terukur
        for fr in baca_frame(info["video"], mulai=c + 0.06, n=1, ukuran=(W, H)):
            proses(c + 0.06, fr)
    hasil.sort(key=lambda h: h["t"])
    ok = [h for h in hasil if not h.get("kosong")]
    if not ok:
        sys.exit("Tidak ada orang terdeteksi di video.")
    wajah_ok = [h for h in ok if h.get("wajah")]
    batas = [0.0] + cuts + [D + 1]
    segmen = list(zip(batas[:-1], batas[1:]))
    kunci = ["atas", "x", "lebar", "dagu", "bahu"]
    for h in hasil:
        if h.get("wajah"):
            h["w0"], h["w1"], h["w2"], h["w3"] = h["wajah"]
    haluskan(hasil, kunci + (["w0", "w1", "w2", "w3"] if wajah_ok else []), segmen)
    for h in hasil:
        if "w0" in h:
            h["wajah"] = [h.pop("w0"), h.pop("w1"), h.pop("w2"), h.pop("w3")]
    ringkas = {k: round(float(np.median([h[k] for h in ok])), 1) for k in kunci}
    data = {"fps_sampel": a.fps, "W": W, "H": H, "median": ringkas, "potongan": cuts,
            "terdeteksi": round(len(ok) / len(hasil), 3),
            "wajah_terdeteksi": round(len(wajah_ok) / len(hasil), 3), "sampel": hasil}
    out = os.path.join(os.path.dirname(a.info), "subjek.json")
    json.dump(data, open(out, "w", encoding="utf-8"), indent=1)
    tulis_wajah(hasil, W, H, a.fps, 100 * data["wajah_terdeteksi"], segmen,
                os.path.join(os.path.dirname(a.info), "wajah.json"))
    r = ringkas
    print(f"selesai: {out} + wajah.json  ({len(hasil)} sampel, orang {data['terdeteksi'] * 100:.0f}%, "
          f"wajah {data['wajah_terdeteksi'] * 100:.0f}%)")
    print(f"  median: atas kepala {r['atas'] / H * 100:.0f}% tinggi, tengah wajah x {r['x'] / W * 100:.0f}%, "
          f"lebar kepala {r['lebar'] / W * 100:.0f}% lebar, dagu {r['dagu'] / H * 100:.0f}%, "
          f"bahu {r['bahu'] / H * 100:.0f}%")
    if r["atas"] / H < 0.1:
        print("  CATATAN: ruang di atas kepala sempit; teks_belakang akan dikecilkan atau dipindah.")
    if data["wajah_terdeteksi"] < 0.6:
        print("  CATATAN: wajah jarang terdeteksi; posisi dagu memakai perkiraan siluet. Cek render uji.")


def butuh_masker(e):
    """Elemen yang tampil di belakang orang, atau yang menggambar siluetnya."""
    j, lapis = e.get("jenis"), e.get("lapis")
    if lapis == "belakang" or j == "teks_belakang":
        return True
    if j == "panggung":       # kepala menembus tepi atas kartu
        return e.get("pembicara", "kartu") == "kartu" and e.get("tembus", True)
    if j == "sketsa":
        return any((b if isinstance(b, dict) else {}).get("jenis") == "siluet" for b in e.get("bentuk") or
                   [{"jenis": "siluet"}])
    return lapis != "depan" and (j == "orbit" or (j == "angka_naik" and e.get("visual", "gelombang") == "gelombang"))


def rentang_dari_rencana(path, durasi):
    R = json.load(open(path, encoding="utf-8"))
    out = []
    babak = sorted(R.get("babak") or [], key=lambda b: float(b.get("mulai", 0)))
    for e in R.get("efek", []):
        tema = R.get("tema")
        for b in babak:                       # beberapa tema dalam satu video: pakai tema babak elemen ini
            if b is babak[0] or float(b.get("mulai", 0)) <= float(e.get("mulai", 0)) + 0.16:
                tema = b.get("tema")
        if tema == "podium" and e.get("jenis") == "panggung":
            e = {"pembicara": "lebar", **e}
        if butuh_masker(e):
            out.append((max(0.0, float(e["mulai"]) - 0.15), min(durasi, float(e["selesai"]) + 0.15)))
    out.sort()
    gabung = []
    for a_, b_ in out:
        if gabung and a_ <= gabung[-1][1] + 0.3:
            gabung[-1] = (gabung[-1][0], max(gabung[-1][1], b_))
        else:
            gabung.append((a_, b_))
    return gabung


def masker(a, info):
    W, H, F = info["W"], info["H"], info["fps_float"]
    if a.rentang:
        rs = [tuple(map(float, x.split("-"))) for x in a.rentang.split(",") if x.strip()]
    elif a.rencana:
        rs = rentang_dari_rencana(a.rencana, info["durasi"])
    else:
        sys.exit("Beri --rencana atau --rentang.")
    if not rs:
        print("Tidak ada elemen yang butuh masker.")
        return
    s, nama = sesi(cari_model(a.model))
    d = os.path.join(os.path.dirname(a.info), "masker")
    os.makedirs(d, exist_ok=True)
    ukuran = (max(2, W // 2), max(2, H // 2))
    total, t0 = 0, time.time()
    for r0, r1 in rs:
        f0, f1 = int(r0 * F), min(info["frames"], int(np.ceil(r1 * F)) + 1)
        perlu = [f for f in range(f0, f1) if a.ulang or not os.path.exists(os.path.join(d, f"{f:06d}.png"))]
        if not perlu:
            print(f"  {r0:.2f}-{r1:.2f}: sudah ada")
            continue
        f0 = perlu[0]
        for i, fr in enumerate(baca_frame(info["video"], mulai=f0 / F, n=f1 - f0)):
            f = f0 + i
            m = infer(s, nama, fr)
            # tepi lebih tegas tapi tetap halus
            m = np.clip((m - 0.3) / 0.4, 0, 1)
            m = m * m * (3 - 2 * m)
            Image.fromarray((m * 255).astype(np.uint8)).resize(ukuran, Image.BILINEAR).save(
                os.path.join(d, f"{f:06d}.png"))
            total += 1
        print(f"  {r0:.2f}-{r1:.2f}: {f1 - f0} frame", flush=True)
    dt = time.time() - t0
    print(f"selesai: {total} masker baru di {d} ({dt:.0f} dtk, {dt / max(total, 1):.2f} dtk/frame)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("perintah", choices=["lacak", "masker"])
    ap.add_argument("--info", default="build/info.json")
    ap.add_argument("--model", default="")
    ap.add_argument("--wajah", default="", help="path version-RFB-320.onnx (detektor wajah)")
    ap.add_argument("--fps", type=float, default=2.0, help="sampel per detik untuk lacak")
    ap.add_argument("--rencana", default="")
    ap.add_argument("--rentang", default="")
    ap.add_argument("--ulang", action="store_true", help="buat ulang masker yang sudah ada")
    a = ap.parse_args()
    info = json.load(open(a.info, encoding="utf-8"))
    if a.perintah == "lacak":
        if info["durasi"] > 240 and a.fps > 1:
            a.fps = 1.0
        lacak(a, info)
    else:
        masker(a, info)


if __name__ == "__main__":
    main()
