#!/usr/bin/env python3
"""
Siapkan video raw (orang berbicara di depan kamera) menjadi bahan kerja yang aman dirender.

Yang dilakukan:
  1. Baca metadata: resolusi, rotasi, frame rate (CFR/VFR), HDR, audio, durasi.
  2. Tolak video > --maks-detik (default 600 = 10 menit) setelah trim.
  3. Buat build/sumber.mp4: orientasi sudah benar, CFR, SDR (HDR di-tonemap bila perlu),
     H.264 kualitas tinggi (CRF 12, GOP 1 detik) tanpa audio, supaya bisa dipotong
     per chunk secara frame-akurat.
  4. Buat build/audio_asli.wav: audio 48 kHz, panjang tepat sama dengan video.
  5. Tulis build/info.json (dipakai semua skrip lain).

Pemakaian:
  python siapkan_sumber.py "Video Raw.mp4"
  python siapkan_sumber.py "Video Raw.mov" --fps 30 --trim-awal 1.2 --trim-akhir 0.8
  python siapkan_sumber.py "Video Raw.mp4" --cek        # hanya laporan, tanpa menulis file

Video asli tidak diubah.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from fractions import Fraction

STANDAR = [Fraction(24000, 1001), Fraction(24), Fraction(25), Fraction(30000, 1001), Fraction(30),
           Fraction(50), Fraction(60000, 1001), Fraction(60)]


def sh(cmd, check=True):
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def frac(s):
    try:
        f = Fraction(s)
        return f if f > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def rotasi(vs):
    for sd in vs.get("side_data_list", []) or []:
        if "rotation" in sd:
            return int(round(float(sd["rotation"])))
    tags = vs.get("tags", {}) or {}
    if "rotate" in tags:
        return int(tags["rotate"])
    return 0


def pilih_fps(r, avg):
    """Pilih frame rate standar terdekat dari avg_frame_rate (atau r_frame_rate)."""
    acuan = avg or r or Fraction(30)
    best = min(STANDAR, key=lambda s: abs(float(s) - float(acuan)))
    vfr = bool(r and avg and abs(float(r) - float(avg)) / float(avg) > 0.005)
    if abs(float(best) - float(acuan)) / float(acuan) > 0.02:
        vfr = True  # frame rate tidak standar: perlakukan sebagai VFR dan konversi
    return best, vfr


def fps_str(f):
    return f"{f.numerator}/{f.denominator}" if f.denominator != 1 else str(f.numerator)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out-dir", default="build")
    ap.add_argument("--fps", default="auto", help="auto, atau angka/rasio (30, 60, 30000/1001)")
    ap.add_argument("--trim-awal", type=float, default=0.0, help="buang detik di awal")
    ap.add_argument("--trim-akhir", type=float, default=0.0, help="buang detik di akhir")
    ap.add_argument("--maks-detik", type=float, default=600)
    ap.add_argument("--cek", action="store_true")
    a = ap.parse_args()

    if not os.path.exists(a.video):
        sys.exit(f"File tidak ditemukan: {a.video}")
    meta = json.loads(sh(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json",
                          a.video]).stdout)
    vs = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in meta["streams"] if s["codec_type"] == "audio"), None)
    if vs is None:
        sys.exit("Tidak ada stream video.")
    dur_asli = float(meta["format"].get("duration") or vs.get("duration") or 0)
    rot = rotasi(vs)
    w0, h0 = int(vs["width"]), int(vs["height"])
    W, H = (h0, w0) if abs(rot) % 180 == 90 else (w0, h0)
    r, avg = frac(vs.get("r_frame_rate", "0/1")), frac(vs.get("avg_frame_rate", "0/1"))
    auto_fps, vfr = pilih_fps(r, avg)
    fps = auto_fps if a.fps == "auto" else Fraction(a.fps)
    transfer = vs.get("color_transfer", "")
    hdr = transfer in ("arib-std-b67", "smpte2084") or "10" in vs.get("pix_fmt", "") and \
        vs.get("color_primaries", "") == "bt2020"
    dur = dur_asli - a.trim_awal - a.trim_akhir
    frames = int(math.floor(dur * float(fps) + 1e-6))
    dur = frames / float(fps)

    peringatan = []
    if vfr:
        peringatan.append(f"Video asli VFR/tidak standar (r={vs.get('r_frame_rate')}, "
                          f"avg={vs.get('avg_frame_rate')}); dikonversi ke CFR {fps_str(fps)}.")
    if hdr:
        peringatan.append(f"Video HDR ({transfer or 'bt2020'}); di-tonemap ke SDR bt709.")
    if au is None:
        peringatan.append("Video tidak punya audio: transkripsi dan caption otomatis tidak bisa dibuat.")
    if min(W, H) < 720:
        peringatan.append(f"Resolusi rendah ({W}x{H}); punch-in dan zoom akan cepat terlihat pecah.")
    if dur > a.maks_detik:
        peringatan.append(f"Durasi {dur:.1f} detik melebihi batas {a.maks_detik:.0f} detik: "
                          "trim, pecah menjadi beberapa bagian, atau minta keputusan user.")

    info = {
        "video_asli": os.path.abspath(a.video),
        "video": os.path.join(a.out_dir, "sumber.mp4"),
        "audio": os.path.join(a.out_dir, "audio_asli.wav") if au else None,
        "W": W, "H": H, "orientasi": "portrait" if H > W else ("landscape" if W > H else "persegi"),
        "rotasi_asli": rot,
        "fps": fps_str(fps), "fps_float": round(float(fps), 6),
        "frames": frames, "durasi": round(dur, 6),
        "trim_awal": a.trim_awal, "trim_akhir": a.trim_akhir,
        "vfr_asli": vfr, "hdr_asli": hdr,
        "codec_asli": vs.get("codec_name"), "pix_fmt_asli": vs.get("pix_fmt"),
        "audio_kanal": int(au.get("channels", 0)) if au else 0,
        "peringatan": peringatan,
    }
    print(json.dumps(info, indent=2, ensure_ascii=False))
    if a.cek:
        return
    if dur > a.maks_detik:
        sys.exit(2)

    os.makedirs(a.out_dir, exist_ok=True)
    vf = []
    if hdr:
        vf.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
                  "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv")
    vf.append(f"fps={fps_str(fps)}")
    vf.append("format=yuv420p")
    gop = max(1, int(round(float(fps))))
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if a.trim_awal > 0:
        cmd += ["-ss", f"{a.trim_awal:.6f}"]
    cmd += ["-i", a.video, "-map", "0:v:0", "-vf", ",".join(vf), "-frames:v", str(frames),
            "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-g", str(gop),
            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-r", fps_str(fps), "-an", info["video"]]
    print("membuat", info["video"], "...", flush=True)
    r1 = sh(cmd, check=False)
    if r1.returncode != 0:
        sys.exit("ffmpeg gagal membuat video kerja:\n" + r1.stderr[-1500:])

    if au:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        if a.trim_awal > 0:
            cmd += ["-ss", f"{a.trim_awal:.6f}"]
        cmd += ["-i", a.video, "-map", "0:a:0", "-af",
                f"aresample=48000,apad=whole_dur={dur:.6f},atrim=0:{dur:.6f}",
                "-ar", "48000", "-c:a", "pcm_s24le", info["audio"]]
        r2 = sh(cmd, check=False)
        if r2.returncode != 0:
            sys.exit("ffmpeg gagal mengekstrak audio:\n" + r2.stderr[-1500:])

    n = sh(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
            "stream=nb_read_frames", "-of", "csv=p=0", info["video"]]).stdout.strip()
    info["frames_terverifikasi"] = int(n) if n.isdigit() else -1
    if info["frames_terverifikasi"] != frames:
        peringatan.append(f"Jumlah frame video kerja {n}, seharusnya {frames}.")
    if au:
        ebu = sh(["ffmpeg", "-nostats", "-i", info["audio"], "-af", "ebur128=framelog=quiet:peak=true",
                  "-f", "null", "-"], check=False).stderr
        s = ebu[ebu.rfind("Summary:"):]
        import re
        m = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", s)
        p = re.search(r"Peak:\s+(-?[\d.]+)\s+dBFS", s)
        info["audio_lufs"] = float(m.group(1)) if m else None
        info["audio_true_peak"] = float(p.group(1)) if p else None
    with open(os.path.join(a.out_dir, "info.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2, ensure_ascii=False)
    print(f"selesai: {info['video']} ({frames} frame @ {fps_str(fps)}), info di {a.out_dir}/info.json")
    for p_ in peringatan:
        print("PERINGATAN:", p_)


if __name__ == "__main__":
    main()
