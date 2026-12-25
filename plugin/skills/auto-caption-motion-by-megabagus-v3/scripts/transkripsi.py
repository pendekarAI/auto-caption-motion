#!/usr/bin/env python3
"""
Buat timing per kata (build/kata.json) dari audio video bicara.

Agen AI tidak mendengar audio secara langsung, jadi timing kata berasal dari salah satu sumber
berikut (urut dari yang paling akurat):

  --whisper   ASR lokal (faster-whisper) dengan timestamp per kata. Butuh paket faster-whisper
              DAN model yang bisa dimuat (folder model lokal, atau unduhan model diizinkan).
              Kalau model tidak bisa dimuat, skrip berhenti dengan kode 3 dan pesan jelas.
  --srt       File SRT/VTT dari user (misalnya ekspor auto-caption CapCut, YouTube Studio,
              Premiere, Descript). Timing per cue akurat; timing per kata di dalam cue
              diperkirakan dari jumlah huruf.
  --teks      Transkrip polos tanpa timing. Kata disebar ke bagian audio yang berisi suara
              (hasil silencedetect) secara proporsional menurut jumlah huruf. Perkiraan kasar:
              wajib diberi label perkiraan dan dicek di render uji.

Perintah tambahan:
  --koreksi FILE      Terapkan transkrip yang sudah dikoreksi user (teks polos) ke kata.json
                      yang ada, dengan mempertahankan timing (pencocokan urutan kata).
  --ekspor-srt FILE   Tulis SRT dari kata.json memakai pengelompokan caption yang sama
                      dengan render (caption_util.kelompokkan).

Pemakaian:
  python transkripsi.py --info build/info.json --whisper --model small --bahasa id
  python transkripsi.py --info build/info.json --srt "Caption.srt"
  python transkripsi.py --info build/info.json --teks "Transkrip.txt"
  python transkripsi.py --info build/info.json --koreksi "transkrip_koreksi.txt"
  python transkripsi.py --info build/info.json --ekspor-srt caption.srt --maks-kata 4

Keluaran:
  build/kata.json            {"sumber", "presisi", "kata": [{"w","s","e"}]}
  build/transkrip.txt        per kalimat dengan timestamp, untuk dicek user
  build/transkrip_polos.txt  teks polos satu paragraf per kalimat, untuk dikoreksi user
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from caption_util import kelompokkan, ke_srt  # noqa: E402


def muat_info(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def ts_ke_detik(s):
    s = s.strip().replace(",", ".")
    parts = s.split(":")
    parts = [float(x) for x in parts]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def bobot(w):
    return max(1, len(re.sub(r"[^\w]", "", w))) + 1


def sebar(words, s, e):
    """Sebar daftar kata ke rentang [s, e] proporsional jumlah huruf."""
    tot = sum(bobot(w) for w in words) or 1
    out, t = [], s
    for w in words:
        d = (e - s) * bobot(w) / tot
        out.append({"w": w, "s": round(t, 3), "e": round(t + d * 0.92, 3)})
        t += d
    return out


def dari_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    blok = re.split(r"\n\s*\n", txt.replace("\r", ""))
    kata = []
    for b in blok:
        m = re.search(r"([\d:.,]+)\s*-->\s*([\d:.,]+)", b)
        if not m:
            continue
        s, e = ts_ke_detik(m.group(1)), ts_ke_detik(m.group(2))
        sisa = b[m.end():].strip()
        sisa = re.sub(r"<[^>]+>", "", sisa)          # tag VTT/HTML
        sisa = re.sub(r"\{[^}]+\}", "", sisa)        # tag ASS
        words = sisa.split()
        if words:
            kata += sebar(words, s, e)
    return kata


def bagian_bersuara(audio, dur, noise="-35dB", d=0.25):
    err = subprocess.run(["ffmpeg", "-nostats", "-i", audio, "-af", f"silencedetect=noise={noise}:d={d}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    sil = list(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    bunyi, t = [], 0.0
    for s, e in sil:
        if s > t + 0.05:
            bunyi.append((t, s))
        t = max(t, e)
    if dur > t + 0.05:
        bunyi.append((t, dur))
    return bunyi


def dari_teks(path, audio, dur):
    words = open(path, encoding="utf-8").read().split()
    if not words:
        sys.exit("Transkrip kosong.")
    seg = bagian_bersuara(audio, dur)
    total = sum(e - s for s, e in seg)
    if total <= 0:
        sys.exit("Tidak ditemukan bagian bersuara di audio.")
    # waktu-bicara kumulatif -> waktu asli
    tot_b = sum(bobot(w) for w in words)
    kata, acc = [], 0.0

    def peta(x):
        for s, e in seg:
            if x <= e - s:
                return s + x
            x -= e - s
        return seg[-1][1]

    for w in words:
        d = total * bobot(w) / tot_b
        s0, e0 = peta(acc), peta(acc + d * 0.92)
        kata.append({"w": w, "s": round(s0, 3), "e": round(max(e0, s0 + 0.05), 3)})
        acc += d
    return kata


def dari_whisper(audio, model, bahasa, perangkat):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper belum terpasang. Coba: pip install --break-system-packages faster-whisper",
              file=sys.stderr)
        sys.exit(3)
    m = None
    # model yang sudah ada di cache dipakai offline dulu (token HF kedaluwarsa bisa membuat unduhan 401)
    for lokal in (True, False):
        try:
            m = WhisperModel(model, device=perangkat, compute_type="int8", cpu_threads=2,
                             local_files_only=lokal)
            break
        except Exception as ex:
            err = ex
            if "malloc" in str(ex) or isinstance(ex, MemoryError):
                print("Memori tidak cukup untuk memuat model whisper (mkl_malloc). Tutup aplikasi berat "
                      "(browser, Zoom, dsb.) lalu ulangi; atau pakai --srt / --teks.", file=sys.stderr)
                sys.exit(4)
    if m is None:
        print(f"Model whisper '{model}' tidak bisa dimuat: {err}\n"
              "Kemungkinan unduhan model diblokir. Pakai --srt (ekspor caption dari CapCut/YouTube "
              "Studio) atau --teks (transkrip polos), atau beri path folder model lokal.", file=sys.stderr)
        sys.exit(3)
    # decode sendiri dengan ffmpeg: memberi path langsung ke transcribe() bisa gagal (PyAV tidak cocok)
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language=bahasa, word_timestamps=True,
                           vad_filter=True, condition_on_previous_text=False)
    kata = []
    for sg in segs:
        for w in sg.words or []:
            t = w.word.strip()
            if not t:
                continue
            if t.startswith("-") and kata and not kata[-1]["w"].endswith((".", "?", "!", ",")):
                # kata ulang dipecah whisper ("pura" + "-pura"): gabungkan jadi "pura-pura"
                kata[-1]["w"] += t
                kata[-1]["e"] = round(w.end, 3)
                continue
            kata.append({"w": t, "s": round(w.start, 3), "e": round(w.end, 3),
                         "p": round(w.probability, 3)})
    return kata


def terapkan_koreksi(kata, path):
    baru = open(path, encoding="utf-8").read().split()
    lama = [k["w"] for k in kata]
    norm = lambda x: re.sub(r"[^\w]", "", x.lower())
    sm = difflib.SequenceMatcher(a=[norm(x) for x in lama], b=[norm(x) for x in baru], autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k, j in zip(range(i1, i2), range(j1, j2)):
                out.append({**kata[k], "w": baru[j]})       # tanda baca/huruf besar dari koreksi
        elif op == "replace" or op == "insert":
            if i2 > i1:
                s, e = kata[i1]["s"], kata[i2 - 1]["e"]
            else:  # sisipan: pakai celah antara kata sebelum dan sesudah
                s = kata[i1 - 1]["e"] if i1 > 0 else (kata[0]["s"] if kata else 0.0)
                e = kata[i1]["s"] if i1 < len(kata) else s + 0.3 * (j2 - j1)
                if e <= s:
                    e = s + 0.2 * (j2 - j1)
            out += sebar(baru[j1:j2], s, e)
        # delete: kata lama dibuang
    return out


def tulis_review(kata, d):
    kal, cur = [], []
    for k in kata:
        cur.append(k)
        if re.search(r"[.?!…]$", k["w"]):
            kal.append(cur)
            cur = []
    if cur:
        kal.append(cur)
    with open(os.path.join(d, "transkrip.txt"), "w", encoding="utf-8") as fh:
        for c in kal:
            m, s = divmod(c[0]["s"], 60)
            fh.write(f"[{int(m):02d}:{s:05.2f}] " + " ".join(x["w"] for x in c) + "\n")
    with open(os.path.join(d, "transkrip_polos.txt"), "w", encoding="utf-8") as fh:
        for c in kal:
            fh.write(" ".join(x["w"] for x in c) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--info", default="build/info.json")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--whisper", action="store_true")
    g.add_argument("--srt")
    g.add_argument("--teks")
    g.add_argument("--koreksi")
    g.add_argument("--ekspor-srt")
    ap.add_argument("--model", default="small", help="nama model atau path folder model lokal")
    ap.add_argument("--bahasa", default="id")
    ap.add_argument("--perangkat", default="cpu")
    ap.add_argument("--kata", default="", help="path kata.json (default <dir info>/kata.json)")
    ap.add_argument("--maks-kata", type=int, default=4)
    ap.add_argument("--maks-karakter", type=int, default=22)
    ap.add_argument("--buang-filler", action="store_true")
    a = ap.parse_args()

    info = muat_info(a.info)
    d = os.path.dirname(os.path.abspath(a.info))
    kpath = a.kata or os.path.join(d, "kata.json")

    if a.ekspor_srt:
        data = json.load(open(kpath, encoding="utf-8"))
        grup = kelompokkan(data["kata"], a.maks_kata, a.maks_karakter, buang_filler=a.buang_filler)
        open(a.ekspor_srt, "w", encoding="utf-8").write(ke_srt(grup))
        print(f"SRT: {a.ekspor_srt} ({len(grup)} caption)")
        return

    if a.koreksi:
        data = json.load(open(kpath, encoding="utf-8"))
        kata = terapkan_koreksi(data["kata"], a.koreksi)
        sumber, presisi = data["sumber"] + "+koreksi", data["presisi"]
    else:
        if not info.get("audio"):
            sys.exit("Video tidak punya audio.")
        if a.whisper:
            kata, sumber, presisi = dari_whisper(info["audio"], a.model, a.bahasa, a.perangkat), "whisper", "kata"
        elif a.srt:
            kata, sumber, presisi = dari_srt(a.srt), "srt", "cue"
        else:
            kata, sumber, presisi = dari_teks(a.teks, info["audio"], info["durasi"]), "teks", "perkiraan"

    dur = info["durasi"]
    kata = [k for k in kata if k["s"] < dur]
    for k in kata:
        k["e"] = min(k["e"], dur)
    kata.sort(key=lambda k: k["s"])
    out = {"sumber": sumber, "presisi": presisi, "jumlah_kata": len(kata), "kata": kata}
    with open(kpath, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    tulis_review(kata, d)
    print(f"{len(kata)} kata ({sumber}, presisi {presisi}) -> {kpath}")
    print(f"untuk dicek user: {os.path.join(d, 'transkrip.txt')} dan transkrip_polos.txt")
    if presisi != "kata":
        print("CATATAN: timing per kata adalah perkiraan; periksa sinkron caption di render uji.")


if __name__ == "__main__":
    main()
