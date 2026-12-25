#!/usr/bin/env python3
"""
Susun bed musik sepanjang video (sampai 10 menit) dari satu atau beberapa track.

Kenapa tidak -stream_loop: sambungan loop kasar terdengar sebagai "patahan",
dan di video 10 menit dengan musik 1-2 menit sambungan itu muncul 5-10 kali.
Skrip ini menyambung setiap pengulangan dengan crossfade, dan bisa mengganti
track di titik tertentu (misalnya awal tiap babak) dengan crossfade juga.

Pemakaian:
  # satu track, di-loop dengan crossfade 2 detik
  python susun_musik.py --durasi 415 --out build/musik_loop.wav "Musik Latar.mp3"

  # 3 track, ganti di detik 214 dan 431 (waktu VIDEO), crossfade 3 detik
  python susun_musik.py --durasi 598 --xf 3 --titik 214,431 --out build/musik_loop.wav \
      "Musik Latar 1.mp3" "Musik Latar 2.mp3" "Musik Latar 3.mp3"

  # buang intro 4 detik dan outro 6 detik tiap track sebelum di-loop
  python susun_musik.py --durasi 415 --buang-awal 4 --buang-akhir 6 --out build/musik_loop.wav "Musik Latar.mp3"

Aturan:
- --titik memakai waktu video (ambil dari "mulai_di_video" di offset.json).
  Crossfade antar track dimulai tepat di titik itu dan berlangsung --xf detik.
- Kalau jumlah track lebih sedikit dari jumlah segmen, track dipakai bergiliran.
- Hasil: WAV 48 kHz stereo, panjang tepat --durasi detik (diverifikasi).
- Volume, ducking, dan fade-out akhir TIDAK dilakukan di sini; itu bagian
  mixing akhir (references/jalur-bersama.md bagian 6).
"""
import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile

SR = 48000


def run(cmd):
    subprocess.run(cmd, check=True)


def dur_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def decode(src, dst, buang_awal, buang_akhir):
    """Decode ke WAV 48 kHz stereo, buang intro/outro bila diminta."""
    full = dst + ".full.wav"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vn", "-ac", "2", "-ar", str(SR),
         "-c:a", "pcm_s16le", full])
    d = dur_of(full)
    end = d - buang_akhir
    if end - buang_awal <= 1:
        sys.exit(f"Track {src} terlalu pendek setelah dibuang intro/outro ({d:.1f} detik)")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", full, "-af",
         f"atrim={buang_awal}:{end},asetpts=PTS-STARTPTS", "-c:a", "pcm_s16le", dst])
    os.remove(full)
    return dur_of(dst)


def loop_to(base, base_dur, length, xf, dst):
    """Ulang base dengan crossfade sampai minimal `length` detik, lalu potong tepat."""
    if base_dur >= length:
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", base, "-af",
             f"atrim=0:{length:.6f},asetpts=PTS-STARTPTS", "-c:a", "pcm_s16le", dst])
        return
    if base_dur <= 2 * xf + 0.5:
        sys.exit(f"Track terlalu pendek ({base_dur:.1f} detik) untuk crossfade {xf} detik")
    n = math.ceil((length - base_dur) / (base_dur - xf)) + 1
    inputs = []
    for _ in range(n):
        inputs += ["-i", base]
    fc, prev = [], "[0:a]"
    for i in range(1, n):
        fc.append(f"{prev}[{i}:a]acrossfade=d={xf}:c1=tri:c2=tri[m{i}]")
        prev = f"[m{i}]"
    fc.append(f"{prev}atrim=0:{length:.6f},asetpts=PTS-STARTPTS[out]")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc),
         "-map", "[out]", "-c:a", "pcm_s16le", "-ar", str(SR), dst])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tracks", nargs="+", help="file musik, urut sesuai pemakaian")
    ap.add_argument("--durasi", type=float, required=True, help="durasi total video (DUR, detik)")
    ap.add_argument("--titik", default="", help="waktu video ganti track, mis. '214,431'")
    ap.add_argument("--xf", type=float, default=2.0, help="durasi crossfade (detik)")
    ap.add_argument("--buang-awal", type=float, default=0.0)
    ap.add_argument("--buang-akhir", type=float, default=0.0)
    ap.add_argument("--out", default="build/musik_loop.wav")
    a = ap.parse_args()

    D, XF = a.durasi, a.xf
    if D > 600:
        sys.exit("Durasi melebihi 600 detik (10 menit)")
    titik = sorted(float(x) for x in a.titik.split(",") if x.strip()) if a.titik else []
    bounds = [0.0] + titik + [D]
    for i in range(1, len(bounds)):
        if bounds[i] - bounds[i - 1] <= XF + 1:
            sys.exit(f"Segmen {bounds[i - 1]}-{bounds[i]} terlalu pendek untuk crossfade {XF} detik")

    tmp = tempfile.mkdtemp(prefix="musik_")
    try:
        # decode setiap track unik sekali
        bases = {}
        for t in a.tracks:
            if not os.path.exists(t):
                sys.exit(f"File tidak ditemukan: {t}")
            if t not in bases:
                p = os.path.join(tmp, f"base_{len(bases)}.wav")
                bases[t] = (p, decode(t, p, a.buang_awal, a.buang_akhir))

        n_seg = len(bounds) - 1
        segs = []
        for j in range(n_seg):
            track = a.tracks[j % len(a.tracks)]
            base, bdur = bases[track]
            length = bounds[j + 1] - bounds[j] + (XF if j < n_seg - 1 else 0.0)
            sp = os.path.join(tmp, f"seg_{j}.wav")
            loop_to(base, bdur, length, XF, sp)
            segs.append(sp)
            print(f"segmen {j + 1}: {bounds[j]:.2f}-{bounds[j + 1]:.2f} dtk, track '{track}'", flush=True)

        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        if len(segs) == 1:
            fc = f"[0:a]afade=t=in:d=0.5,apad=whole_dur={D},atrim=0:{D},asetpts=PTS-STARTPTS[out]"
        else:
            parts, prev = [], "[0:a]"
            for i in range(1, len(segs)):
                parts.append(f"{prev}[{i}:a]acrossfade=d={XF}:c1=qsin:c2=qsin[j{i}]")
                prev = f"[j{i}]"
            parts.append(f"{prev}afade=t=in:d=0.5,apad=whole_dur={D},atrim=0:{D},asetpts=PTS-STARTPTS[out]")
            fc = ";".join(parts)
        inputs = []
        for s in segs:
            inputs += ["-i", s]
        run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
             "-map", "[out]", "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", a.out])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    hasil = dur_of(a.out)
    print(f"output: {a.out}  durasi {hasil:.3f} detik (target {D:.3f})", flush=True)
    if abs(hasil - D) > 0.02:
        sys.exit("DURASI BED MUSIK TIDAK SESUAI TARGET")


if __name__ == "__main__":
    main()
