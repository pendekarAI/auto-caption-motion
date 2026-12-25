#!/usr/bin/env python3
"""
Potong bagian hening dari video bicara (otomatis, default aktif di skill ini), lalu petakan
ulang timing kata. Hasilnya video tanpa "dead air": tidak ada jeda kosong di awal, di tengah,
maupun di akhir.

Kenapa tetap ada sisa beberapa puluh milidetik di tiap potongan:
  Awal dan akhir kata (konsonan seperti p, t, k, s) sangat pelan dan sering berada di bawah
  ambang hening. Memotong tepat di ambang akan memangkas bunyi itu sehingga kata terdengar
  terpotong. Sisa 60-180 ms per sisi tidak terdengar sebagai jeda, tetapi menjaga kata tetap utuh.

Mode (bisa ditimpa dengan --min-jeda dan --sisa):
  rapat    (default) hening > 0,30 dtk dipotong, sisa 0,06 dtk per sisi  -> padat, gaya Reels/TikTok
  natural            hening > 0,50 dtk dipotong, sisa 0,10 dtk per sisi  -> padat tapi tetap bernapas
  kalem              hening > 0,80 dtk dipotong, sisa 0,18 dtk per sisi  -> pelatihan/LMS, pembicara tenang

Ambang hening otomatis (--ambang auto, default): dihitung dari audio itu sendiri
(lantai noise = persentil ke-10 energi per 20 ms, level bicara = persentil ke-95), sehingga
tetap bekerja di ruangan yang agak bising. Bisa dipaksa, misalnya --ambang -38.

Kata tidak pernah dibuang: segmen bicara sangat pendek (< --min-segmen) hanya dibuang kalau
tidak ada satu kata pun di kata.json yang jatuh di dalamnya (artinya klik/derau, bukan ucapan).

Pemakaian:
  python potong_hening.py --info build/info.json --kata build/kata.json            # mode rapat
  python potong_hening.py --info build/info.json --kata build/kata.json --mode natural
  python potong_hening.py --info build/info.json --cek                              # laporan saja

Keluaran (file di build/ yang lama tidak diubah):
  build/sumber_potong.mp4, build/audio_potong.wav
  build/info_potong.json   -> pakai sebagai --info untuk langkah berikutnya
  build/kata_potong.json   -> timing kata di linimasa baru (kalau --kata diberikan)
  build/peta_potong.json   -> segmen yang dipertahankan dan titik potong di linimasa baru
"""
import argparse
import json
import math
import os
import subprocess
import sys
from fractions import Fraction

import numpy as np

MODE = {"rapat": (0.30, 0.06), "natural": (0.50, 0.10), "kalem": (0.80, 0.18)}


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


HOP = 0.010   # detik
WIN = 0.020


def energi_db(audio):
    """Energi RMS (dBFS) per jendela 20 ms dengan langkah 10 ms."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    sr, hop, win = 16000, int(HOP * 16000), int(WIN * 16000)
    if len(x) < win * 4:
        return np.array([-120.0])
    c = np.concatenate([[0.0], np.cumsum(x * x)])
    idx = np.arange(0, len(x) - win + 1, hop)
    rms = np.sqrt((c[idx + win] - c[idx]) / win)
    return 20 * np.log10(rms + 1e-9)


def ambang_otomatis(db):
    """Ambang hening dari distribusi energi: di atas lantai noise, jauh di bawah level bicara."""
    lantai, bicara = float(np.percentile(db, 10)), float(np.percentile(db, 95))
    thr = lantai + 0.35 * (bicara - lantai)
    thr = max(lantai + 8, min(bicara - 18, thr))
    return round(thr, 1), round(lantai, 1), round(bicara, 1)


def cari_hening(db, ambang, min_jeda, dur):
    """Rentang (mulai, selesai) di mana energi RMS < ambang selama >= min_jeda detik."""
    diam = db < ambang
    hasil, mulai = [], None
    for i, v in enumerate(diam):
        if v and mulai is None:
            mulai = i
        elif not v and mulai is not None:
            s, e = mulai * HOP, i * HOP + (WIN - HOP)
            if e - s >= min_jeda:
                hasil.append((s, min(e, dur)))
            mulai = None
    if mulai is not None:
        s = mulai * HOP
        if dur - s >= min_jeda:
            hasil.append((s, dur))
    return hasil


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--info", default="build/info.json")
    ap.add_argument("--kata", default="")
    ap.add_argument("--mode", choices=list(MODE), default="rapat")
    ap.add_argument("--min-jeda", type=float, default=None, help="hening minimum yang dipotong (detik)")
    ap.add_argument("--sisa", type=float, default=None, help="hening yang disisakan di tiap sisi (detik)")
    ap.add_argument("--ambang", default="auto", help="'auto' atau angka dBFS, mis. -38")
    ap.add_argument("--min-segmen", type=float, default=0.12,
                    help="segmen bersuara lebih pendek dari ini dibuang HANYA jika tidak berisi kata")
    ap.add_argument("--cek", action="store_true")
    a = ap.parse_args()

    info = json.load(open(a.info, encoding="utf-8"))
    if not info.get("audio"):
        sys.exit("Video tidak punya audio.")
    min_jeda, sisa = MODE[a.mode]
    min_jeda = a.min_jeda if a.min_jeda is not None else min_jeda
    sisa = a.sisa if a.sisa is not None else sisa
    if 2 * sisa >= min_jeda:
        sys.exit("--sisa terlalu besar dibanding --min-jeda (2 x sisa harus < min-jeda)")
    d = os.path.dirname(os.path.abspath(a.info))
    F = float(Fraction(info["fps"]))
    dur = info["durasi"]
    total = int(info["frames"])

    db = energi_db(info["audio"])
    if a.ambang == "auto":
        ambang, lantai, bicara = ambang_otomatis(db)
    else:
        ambang, lantai, bicara = float(a.ambang), None, None
    sil = cari_hening(db, ambang, min_jeda, dur)

    kj = json.load(open(a.kata, encoding="utf-8")) if a.kata else {}
    kata = kj.get("kata")
    # Latar ramai (musik/keramaian): ambang otomatis terdesak ke dekat level bicara, sehingga suku kata pelan
    # terbaca sebagai hening. Di kondisi itu rentang kata dari ASR tidak boleh ikut terpotong.
    dilindungi = 0
    if kata and kj.get("presisi", "kata") == "kata" and bicara is not None and ambang > bicara - 18:
        aman = []
        for s, e in sil:
            cur = s
            for k in sorted(kata, key=lambda k: k["s"]):
                if k["e"] <= cur or k["s"] >= e:
                    continue
                dilindungi += 1
                if k["s"] - cur >= min_jeda:
                    aman.append((cur, k["s"]))
                cur = max(cur, k["e"])
            if e - cur >= min_jeda:
                aman.append((cur, e))
        sil = aman
        print(f"PERINGATAN: latar ramai (jarak suara ke derau hanya {bicara - lantai:.0f} dB). {dilindungi} kata "
              "dilindungi dari potongan; jeda yang tersisa bisa lebih panjang dari batas mode.", file=sys.stderr)

    # bagian yang dibuang, dibulatkan ke grid frame
    buang = []
    for s, e in sil:
        cs = s + sisa if s > 0.01 else 0.0             # hening di awal video: buang sampai sisa sebelum suara
        ce = e - sisa if e < dur - 0.01 else dur       # hening di akhir video: buang seluruhnya setelah sisa
        if s <= 0.01:
            cs = 0.0
        fa, fb = int(math.ceil(cs * F)), int(math.floor(ce * F))
        if fb - fa >= 1:
            buang.append((fa, fb))
    simpan, cur = [], 0
    for fa, fb in buang:
        if fa > cur:
            simpan.append([cur, fa])
        cur = max(cur, fb)
    if cur < total:
        simpan.append([cur, total])

    # segmen sangat pendek: buang hanya kalau tidak berisi kata (klik/derau)
    def ada_kata(fa, fb):
        if kata is None:
            return True  # tanpa transkrip, jangan ambil risiko membuang ucapan
        ta, tb = fa / F, fb / F
        return any(k["s"] < tb and k["e"] > ta for k in kata)

    dibuang_pendek = 0
    hasil = []
    for fa, fb in simpan:
        if (fb - fa) / F < a.min_segmen and not ada_kata(fa, fb):
            dibuang_pendek += 1
            continue
        hasil.append([fa, fb])
    simpan = hasil or [[0, total]]

    baru = sum(fb - fa for fa, fb in simpan)
    lap = {"mode": a.mode, "min_jeda": min_jeda, "sisa": sisa,
           "ambang_dB": ambang, "lantai_noise_dB": lantai, "level_bicara_dB": bicara,
           "potongan": len(simpan) - 1, "segmen_derau_dibuang": dibuang_pendek, "kata_dilindungi": dilindungi,
           "durasi_lama": round(dur, 3), "durasi_baru": round(baru / F, 3),
           "hemat_detik": round(dur - baru / F, 3),
           "hemat_persen": round(100 * (1 - baru / max(1, total)), 1)}
    print(json.dumps(lap, indent=2))
    if a.cek:
        return
    if len(simpan) == 1 and simpan[0] == [0, total]:
        print("Tidak ada hening yang perlu dipotong.")

    peta, acc = [], 0
    for fa, fb in simpan:
        peta.append({"lama_mulai": round(fa / F, 6), "lama_selesai": round(fb / F, 6),
                     "baru_mulai": round(acc / F, 6)})
        acc += fb - fa
    titik = [p["baru_mulai"] for p in peta[1:]]

    def ke_baru(t):
        for p in peta:
            if p["lama_mulai"] - 1e-6 <= t <= p["lama_selesai"] + 1e-6:
                return p["baru_mulai"] + (t - p["lama_mulai"])
        return None

    # trim + concat; fade audio 6 ms di tiap sambungan supaya tidak terdengar "klik"
    fc, lab = [], []
    for i, (fa, fb) in enumerate(simpan):
        ta, tb = fa / F, fb / F
        fc.append(f"[0:v]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[1:a]atrim={ta:.6f}:{tb:.6f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.006,afade=t=out:st={max(0, tb - ta - 0.006):.6f}:d=0.006[a{i}]")
        lab.append(f"[v{i}][a{i}]")
    fc.append(f"{''.join(lab)}concat=n={len(simpan)}:v=1:a=1[v][a]")
    script = os.path.join(d, "potong_filter.txt")
    open(script, "w", encoding="utf-8").write(";\n".join(fc))
    vout, aout = os.path.join(d, "sumber_potong.mp4"), os.path.join(d, "audio_potong.wav")
    # ffmpeg >= 7: "-/filter_complex <file>"; versi lama: "-filter_complex_script <file>" (dihapus di versi baru)
    for opsi in ("-/filter_complex", "-filter_complex_script"):
        r = sh(["ffmpeg", "-y", "-v", "error", "-i", info["video"], "-i", info["audio"],
                opsi, script, "-map", "[v]", "-c:v", "libx264", "-preset", "medium",
                "-crf", "12", "-g", str(max(1, int(round(F)))), "-pix_fmt", "yuv420p", "-r", info["fps"],
                "-frames:v", str(baru), "-an", vout,
                "-map", "[a]", "-ar", "48000", "-c:a", "pcm_s24le", aout])
        if r.returncode == 0 or "Unrecognized option" not in r.stderr:
            break
    if r.returncode != 0:
        sys.exit("ffmpeg gagal:\n" + r.stderr[-1500:])

    # cek ulang: hening terpanjang yang tersisa di audio hasil
    sisa_hening = cari_hening(energi_db(aout), ambang, 0.05, baru / F)
    terpanjang = max([e - s for s, e in sisa_hening] or [0.0])

    info2 = dict(info)
    info2.update({"video": vout, "audio": aout, "frames": baru, "durasi": round(baru / F, 6),
                  "dipotong_dari": os.path.abspath(a.info), "potong_hening": lap})
    json.dump(info2, open(os.path.join(d, "info_potong.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    json.dump({"segmen": peta, "titik_potong": titik}, open(os.path.join(d, "peta_potong.json"), "w", encoding="utf-8"), indent=2)

    if kata is not None:
        out = []
        for k in kata:
            s, e = ke_baru(k["s"]), ke_baru(k["e"])
            if s is None and e is None:
                # kata jatuh di bagian yang dibuang: pertahankan di titik potong terdekat
                lama = min(peta, key=lambda p: min(abs(k["s"] - p["lama_mulai"]), abs(k["s"] - p["lama_selesai"])))
                s = lama["baru_mulai"] if abs(k["s"] - lama["lama_mulai"]) < abs(k["s"] - lama["lama_selesai"]) \
                    else lama["baru_mulai"] + lama["lama_selesai"] - lama["lama_mulai"] - 0.05
                e = s + 0.05
            s = s if s is not None else e - (k["e"] - k["s"])
            e = e if e is not None else s + (k["e"] - k["s"])
            out.append({**k, "s": round(max(0, s), 3), "e": round(max(s + 0.03, e), 3)})
        data = json.load(open(a.kata, encoding="utf-8"))
        # kata yang jatuh tepat di potongan bisa terpetakan mundur: jaga urutan waktunya
        for x, y in zip(out, out[1:]):
            if y["s"] < x["s"]:
                y["s"] = x["s"]
                y["e"] = round(max(y["e"], y["s"] + 0.03), 3)
        data["kata"], data["jumlah_kata"] = out, len(out)
        json.dump(data, open(os.path.join(d, "kata_potong.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"kata dipetakan ulang: {len(out)} -> {os.path.join(d, 'kata_potong.json')}")
    print(f"selesai: {vout} ({baru} frame, {baru / F:.2f} dtk), {len(titik)} potongan; "
          f"hening terpanjang tersisa {terpanjang:.2f} dtk (batas mode {min_jeda:.2f} dtk). "
          f"Pakai --info {os.path.join(d, 'info_potong.json')}")


if __name__ == "__main__":
    main()
