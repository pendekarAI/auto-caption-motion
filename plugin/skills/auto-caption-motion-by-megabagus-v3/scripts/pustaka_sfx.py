#!/usr/bin/env python3
"""
Siapkan SFX untuk video ini: rekaman asli bawaan skill (100 SFX), ditambah sintetis untuk yang tidak ada.

Katalog: assets/pustaka_sfx.json (id, file, kapan dipakai, titik potong). Audio: assets/sfx/<id>.ogg.

Pemakaian (folder kerja, sesudah rencana final dan sebelum campur_audio.py):
  python pustaka_sfx.py siapkan --rencana rencana.json --rencana build/sfx_otomatis.json --out build/sfx
  python pustaka_sfx.py cari "hujan"          # id yang cocok dengan satu kata ucapan
  python pustaka_sfx.py daftar                # semua id

Hasil di --out:
  whoosh, swoosh, pop, klik, impact, ding, riser, glitch  -> SFX peran (dipakai otomatis kedua mesin). Beberapa
      variasi ditulis sebagai whoosh~2.wav dst.; campur_audio.py menggilirnya supaya tidak terdengar berulang.
  <id>.wav                                    -> SFX katalog yang disebut di rencana ("file": "ketik", "sfx": "kamera").
  sumber.json                                 -> asal setiap file, untuk laporan ke user.

Rasa SFX peran (tenang/bersih/meledak) mengikuti tema di rencana; paksa dengan --rasa.
"""
import argparse
import difflib
import json
import os
import subprocess
import sys

import numpy as np

SINI = os.path.dirname(os.path.abspath(__file__))
KATALOG = os.path.join(SINI, "..", "assets", "pustaka_sfx.json")
AUDIO = os.path.join(SINI, "..", "assets", "sfx")
SR = 48000
PERAN = ("whoosh", "swoosh", "pop", "klik", "impact", "ding", "riser", "glitch")
# RMS 50 ms tertinggi yang dituju (dBFS); setara SFX sintetis, supaya "db" di rencana berarti sama untuk keduanya
LEVEL = {"whoosh": -17.5, "swoosh": -20, "klik": -24, "impact": -10, "ding": -15, "riser": -20, "glitch": -20,
         "aksen": -16, "latar": -20}
RASA = {"tenang": {"dokumenter", "puitis", "emas", "kisah", "eksekutif", "minimal", "akademik", "kesehatan", "religi",
                   "mewah", "alam", "kecantikan", "podcast", "pelatihan"},
        "meledak": {"elektrik", "neon", "bara", "pop", "promo", "gaming", "olahraga"}}


def baca(path, mulai=0.0, lama=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{mulai:.3f}"] + (["-t", f"{lama:.3f}"] if lama else []) + \
          ["-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        sys.exit(f"gagal membaca {path}: {r.stderr.decode(errors='replace')[-400:]}")
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def tulis(path, x):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-c:a", "pcm_s16le", path], input=x.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode:
        sys.exit(f"gagal menulis {path}: {r.stderr.decode(errors='replace')[-400:]}")


def ratakan(x, target, puncak=-3.0):
    """Gain linear ke target RMS 50 ms tertinggi, dibatasi puncak."""
    h = SR // 20
    k = np.concatenate([[0.0], np.cumsum((x.astype(np.float64) ** 2).mean(1))])
    r = ((k[h:] - k[:-h]) / h).max() if len(x) > h else k[-1] / h
    g = min(target - 10 * np.log10(r + 1e-12), puncak - 20 * np.log10(np.abs(x).max() + 1e-9))
    return x * 10 ** (min(g, 30) / 20)


def pudar(x, masuk, keluar):
    a, b = min(len(x), int(masuk * SR)), min(len(x), int(keluar * SR))
    if a:
        x[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        x[-b:] *= (np.linspace(1, 0, b) ** 1.5)[:, None]
    return x


def berkas(i):
    return os.path.join(AUDIO, i + ".ogg")


def potongan(i, d, k, level):
    m, l = d["potong"][k]
    x = baca(berkas(i), m, l)
    # "naik" = memuncak di akhir (riser, drum roll): ekornya tidak boleh dipudarkan panjang
    return ratakan(pudar(x, 0.006, 0.08 if d.get("naik") else min(0.45, l * 0.4)), level)


def tema_utama(rencana):
    """Tema yang menentukan rasa: tema Studio, tema utama, atau babak terpanjang."""
    for R in rencana:
        t = (R.get("gaya") or {}).get("tema") or R.get("tema")
        if t:
            return t
        bb = sorted(R.get("babak") or [], key=lambda b: float(b.get("mulai", 0)))
        if bb:
            lama = {}
            for a, b in zip(bb, bb[1:] + [{"mulai": float(bb[-1].get("mulai", 0)) + 10}]):
                lama[a.get("tema")] = lama.get(a.get("tema"), 0) + float(b["mulai"]) - float(a.get("mulai", 0))
            return max(lama, key=lama.get)
    return ""


def dipakai(rencana):
    """{nama: lama terpanjang yang diminta (detik) atau 0} dari semua daftar SFX di rencana."""
    out = {}
    for R in rencana:
        for kunci in ("sfx", "sfx_manual"):
            for s in R[kunci] if isinstance(R.get(kunci), list) else []:
                lama = float(s["sampai"]) - float(s["t"]) if s.get("sampai") else 0.0
                out[s["file"]] = max(out.get(s["file"], 0.0), lama)
        for e in R.get("efek") or []:
            if isinstance(e.get("sfx"), str):
                out.setdefault(e["sfx"], 0.0)
    return out


def siapkan(a, kat):
    ada = os.path.isdir(AUDIO)
    rencana = [json.load(open(p, encoding="utf-8")) for p in a.rencana]
    os.makedirs(a.out, exist_ok=True)
    catatan = os.path.join(a.out, "sumber.json")
    if os.path.exists(catatan):               # buang hasil lama supaya variasi rasa sebelumnya tidak tertinggal
        for n in json.load(open(catatan, encoding="utf-8")):
            if os.path.exists(os.path.join(a.out, n + ".wav")):
                os.remove(os.path.join(a.out, n + ".wav"))
    r = subprocess.run([sys.executable, os.path.join(SINI, "buat_sfx.py"), "--out", a.out], capture_output=True, text=True)
    if r.returncode:
        sys.exit("buat_sfx.py gagal:\n" + r.stderr[-1500:])
    sumber = {n: "sintetis" for n in PERAN}
    tema = tema_utama(rencana)
    rasa = a.rasa or next((k for k, v in RASA.items() if tema in v), "bersih")
    hilang = []
    if ada:
        for n, set_ in kat["peran"].items():
            isi = [(i, k) for i, k in set_.get(rasa) or set_.get("*") or [] if os.path.exists(berkas(i))]
            for j, (i, k) in enumerate(isi):
                nama = n if j == 0 else f"{n}~{j + 1}"
                tulis(os.path.join(a.out, nama + ".wav"), potongan(i, kat["sfx"][i], k, LEVEL[n]))
                sumber[nama] = kat["sfx"][i]["file"]
    for n, lama in dipakai(rencana).items():
        if n in PERAN or os.path.exists(n):
            continue
        d = kat["sfx"].get(n)
        if d is None:
            if os.path.exists(os.path.join(a.out, n + ".wav")):
                continue
            mirip = difflib.get_close_matches(n, kat["sfx"], 3, 0.5)
            hilang.append(f"'{n}' tidak ada di katalog" + (f"; mungkin {', '.join(mirip)}" if mirip else ""))
            continue
        p = berkas(n)
        if not os.path.exists(p):
            hilang.append(f"'{n}' filenya tidak ditemukan: {p}")
            continue
        if d["jenis"] == "latar":
            if not lama:
                hilang.append(f"'{n}' adalah suasana; beri \"sampai\" (detik selesai) di rencana")
                continue
            x = ratakan(baca(p, d["mulai"], lama + 0.5), LEVEL["latar"], -6.0)
            tulis(os.path.join(a.out, n + ".wav"), x)
            sumber[n] = d["file"]
            if lama > d["durasi"] - d["mulai"]:
                print(f"PERINGATAN: {n} hanya {d['durasi'] - d['mulai']:.1f} dtk, diminta {lama:.1f} dtk", file=sys.stderr)
        else:
            for j in range(len(d["potong"])):
                nama = n if j == 0 else f"{n}~{j + 1}"
                tulis(os.path.join(a.out, nama + ".wav"), potongan(n, d, j, LEVEL["aksen"]))
                sumber[nama] = d["file"]
        if d.get("sensitif"):
            print(f"PERINGATAN: {n} bersifat sensitif; pakai hanya kalau isi video memang tentang itu", file=sys.stderr)
    json.dump(sumber, open(catatan, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    asli = sorted({n.split("~")[0] for n, s in sumber.items() if s != "sintetis"})
    if not ada:
        print("assets/sfx tidak ditemukan: semua SFX peran sintetis")
    if ada:
        print(f"Rasa: {rasa} (tema {tema or '-'}) | rekaman asli: {', '.join(asli)}")
    print("Sintetis: " + (", ".join(n for n, s in sumber.items() if s == "sintetis") or "-"))
    if hilang:
        sys.exit("SFX TIDAK SIAP:\n  " + "\n  ".join(hilang))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("perintah", choices=["siapkan", "cari", "daftar"])
    ap.add_argument("kata", nargs="?", default="")
    ap.add_argument("--rencana", action="append", default=[], help="boleh diulang; tema dan nama SFX dibaca dari sini")
    ap.add_argument("--out", default="build/sfx")
    ap.add_argument("--rasa", default="", choices=["", "tenang", "bersih", "meledak"])
    a = ap.parse_args()
    kat = json.load(open(KATALOG, encoding="utf-8"))
    if a.perintah == "siapkan":
        return siapkan(a, kat)
    q = [w for w in a.kata.lower().split() if w]
    for i, d in kat["sfx"].items():
        teks = f"{i} {d['kapan']} {d['file']}".lower()
        if not q or any(w in teks for w in q):
            lama = f"{d['durasi']:g} dtk" if d["jenis"] == "latar" else "/".join(f"{p[1]:g}" for p in d["potong"]) + " dtk"
            print(f"{i:<20} {d['jenis']:<6} {lama:<18} {d['kapan']}{'  [SENSITIF]' if d.get('sensitif') else ''}")


if __name__ == "__main__":
    main()
