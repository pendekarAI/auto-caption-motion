#!/usr/bin/env python3
"""
Render video bicara + caption + motion graphics + efek kamera, per potongan (chunk).

Setiap worker men-decode potongan video kerja (build/sumber.mp4) frame demi frame, memanggil
scene.render(frame, t, W, H) untuk menyusun frame akhir, lalu mengirimnya ke ffmpeg.
Tidak ada PNG di disk, bisa dilanjutkan kalau terputus, bisa paralel, dan setiap chunk
diverifikasi jumlah frame-nya.

Pemakaian:
  # render uji (awal, tengah, akhir) -> estimasi waktu render penuh
  python render_studio.py --scene scene.py --info build/info.json --only awal,tengah,akhir

  # render penuh (chunk yang sudah lolos dilewati)
  python render_studio.py --scene scene.py --info build/info.json --workers 2

  # render ulang rentang waktu tertentu (detik)
  python render_studio.py --scene scene.py --info build/info.json --ulang 42-55.5

  # pratinjau PNG di detik tertentu -> build/pratinjau/
  python render_studio.py --scene scene.py --info build/info.json --frame 1.2,5.4,9

  # sesudah semua chunk jadi: gabung dengan audio final menjadi MP4 akhir
  python render_studio.py --scene scene.py --info build/info.json --audio build/audio_final.wav --hasil "Judul.mp4"

  # reframe ke ukuran output lain (misalnya landscape -> portrait 1080x1920)
  python render_studio.py --scene scene.py --info build/info.json --width 1080 --height 1920

File scene wajib punya:
  def render(frame, t, W, H) -> PIL.Image RGB (W x H) atau numpy uint8 (H, W, 3)
      frame = frame sumber numpy uint8 (H_src, W_src, 3), t = detik
Opsional:
  def setup(W, H, info)  dipanggil sekali per worker

render() harus deterministik: hasil hanya bergantung pada frame sumber dan t.

Hasil: <out>/chunk_XXXX.mp4 (video saja), <out>/list.txt, <out>/progress.json
"""
import argparse
import importlib.util
import inspect
import json
import os
import subprocess
import sys
import time
from fractions import Fraction
from multiprocessing import Pool

import numpy as np

_scene = None
_a = None
_info = None


def load_scene(path):
    spec = importlib.util.spec_from_file_location("scene", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    if not hasattr(mod, "render"):
        raise SystemExit("File scene harus punya fungsi render(frame, t, W, H)")
    return mod


def init_worker(scene_path, a, info):
    global _scene, _a, _info
    _a, _info = a, info
    _scene = load_scene(scene_path)
    if hasattr(_scene, "setup"):
        n = len(inspect.signature(_scene.setup).parameters)
        _scene.setup(a.width, a.height, info) if n >= 3 else _scene.setup(a.width, a.height)


def count_frames(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                              "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path],
                             capture_output=True, text=True, check=True).stdout.strip()
        return int(out)
    except Exception:
        return -1


def to_bytes(img, W, H):
    if isinstance(img, np.ndarray):
        if img.shape != (H, W, 3) or img.dtype != np.uint8:
            raise ValueError(f"frame harus uint8 {(H, W, 3)}, dapat {img.shape} {img.dtype}")
        return np.ascontiguousarray(img).tobytes()
    if img.size != (W, H):
        raise ValueError(f"ukuran frame harus {W}x{H}, dapat {img.size}")
    return (img if img.mode == "RGB" else img.convert("RGB")).tobytes()


def chunk_path(d, i):
    return os.path.join(d, f"chunk_{i:04d}.mp4")


def render_chunk(job):
    idx, start, end = job
    a, info = _a, _info
    W, H = a.width, a.height
    Ws, Hs = info["W"], info["H"]
    fps = Fraction(info["fps"])
    out = chunk_path(a.out, idx)
    ok = out + ".ok"
    n = end - start
    if os.path.exists(ok) and os.path.exists(out) and count_frames(out) == n:
        return idx, n, None, "skip (sudah ada)"
    # seek frame-akurat: video kerja CFR, mulai seperempat frame sebelum frame target
    ss = max(0.0, (start - 0.25) / float(fps))
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.6f}", "-i", info["video"],
                            "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    tmp = out + ".part.mp4"
    enc = subprocess.Popen([
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", info["fps"], "-i", "-",
        "-an", "-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf), "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-r", info["fps"], "-g", str(int(round(float(fps) * 2))), "-video_track_timescale", "90000",
        "-threads", str(a.threads), "-frames:v", str(n), tmp], stdin=subprocess.PIPE)
    size = Ws * Hs * 3
    t0 = time.time()
    got = 0
    try:
        for f in range(start, end):
            buf = dec.stdout.read(size)
            if len(buf) < size:
                break
            src = np.frombuffer(buf, np.uint8).reshape(Hs, Ws, 3)
            enc.stdin.write(to_bytes(_scene.render(src, f / float(fps), W, H), W, H))
            got += 1
    finally:
        enc.stdin.close()
        enc.wait()
        dec.stdout.close()
        dec.wait()
    if got != n:
        raise RuntimeError(f"chunk {idx}: hanya {got} frame sumber terbaca dari {n}")
    if enc.returncode != 0:
        raise RuntimeError(f"ffmpeg encode gagal di chunk {idx}")
    c = count_frames(tmp)
    if c != n:
        raise RuntimeError(f"chunk {idx}: frame {c}, seharusnya {n}")
    os.replace(tmp, out)
    open(ok, "w", encoding="utf-8").write(str(n))
    fps_r = n / max(time.time() - t0, 1e-6)
    return idx, n, fps_r, f"{fps_r:.1f} fps"


def pratinjau(a, info):
    """PNG di detik tertentu + lembar.png, supaya hasil bisa dilihat sebelum render."""
    from PIL import Image
    init_worker(a.scene, a, info)
    fps, Ws, Hs = Fraction(info["fps"]), info["W"], info["H"]
    d = os.path.join("build", "pratinjau")
    os.makedirs(d, exist_ok=True)
    ims = []
    for x in a.frame.split(","):
        f = min(int(info["frames"]) - 1, int(round(float(x) * float(fps))))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, (f - 0.25) / float(fps)):.6f}",
                              "-i", info["video"], "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout
        im = _scene.render(np.frombuffer(raw, np.uint8).reshape(Hs, Ws, 3), f / float(fps), a.width, a.height)
        im = (im if isinstance(im, Image.Image) else Image.fromarray(im)).convert("RGB")
        p = os.path.join(d, f"f_{float(x):07.2f}.png")
        im.save(p)
        ims.append(im.resize((int(im.width * 640 / im.height), 640)))
        print(p)
    lembar = Image.new("RGB", (sum(i.width + 8 for i in ims) - 8, 640), (20, 20, 20))
    x = 0
    for i in ims:
        lembar.paste(i, (x, 0))
        x += i.width + 8
    lembar.save(os.path.join(d, "lembar.png"))
    print(os.path.join(d, "lembar.png"))


def gabung(a, info):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(a.out, "list.txt"),
                        "-i", a.audio, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-ar", "48000", "-t", f"{info['durasi']:.6f}", "-movflags", "+faststart", a.hasil],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("gagal menggabung audio:\n" + r.stderr[-1500:])
    print("selesai:", a.hasil)


def fmt(s):
    s = int(round(s))
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return f"{h} jam {m} menit" if h else f"{m} menit {s} detik"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--info", default="build/info.json")
    ap.add_argument("--width", type=int, default=0, help="lebar output (default = sumber)")
    ap.add_argument("--height", type=int, default=0, help="tinggi output (default = sumber)")
    ap.add_argument("--out", default="build/chunks")
    ap.add_argument("--chunk-detik", type=float, default=20.0)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="slow")
    ap.add_argument("--only", default="", help="'awal,tengah,akhir' atau nomor chunk '0,3'")
    ap.add_argument("--ulang", default="", help="render ulang rentang detik, mis. '42-55.5,120-130'")
    ap.add_argument("--maks-detik", type=float, default=600)
    ap.add_argument("--frame", default="", help="daftar detik untuk pratinjau PNG, mis. 1.2,5,9.5")
    ap.add_argument("--audio", default="", help="audio final untuk digabung sesudah semua chunk jadi")
    ap.add_argument("--hasil", default="hasil.mp4", help="nama MP4 akhir (dengan --audio)")
    a = ap.parse_args()

    info = json.load(open(a.info, encoding="utf-8"))
    a.width = a.width or info["W"]
    a.height = a.height or info["H"]
    if a.width % 2 or a.height % 2:
        sys.exit("Lebar dan tinggi output harus genap.")
    fps = Fraction(info["fps"])
    frames = int(info["frames"])
    if frames / float(fps) > a.maks_detik + 0.01:
        sys.exit(f"Video {frames / float(fps):.1f} detik melebihi batas {a.maks_detik:.0f} detik.")
    if a.frame:
        pratinjau(a, info)
        return
    os.makedirs(a.out, exist_ok=True)
    per = max(1, int(round(a.chunk_detik * float(fps))))
    jobs_all = [(i, s, min(s + per, frames)) for i, s in enumerate(range(0, frames, per))]
    nchunk = len(jobs_all)

    if a.ulang:
        hapus = set()
        for rng in a.ulang.split(","):
            x, y = rng.split("-")
            fa, fb = int(float(x) * float(fps)), int(float(y) * float(fps)) + 1
            hapus |= {i for i, s, e in jobs_all if s < fb and e > fa}
        for i in hapus:
            for suf in (".ok", ""):
                if os.path.exists(chunk_path(a.out, i) + suf):
                    os.remove(chunk_path(a.out, i) + suf)
        print(f"render ulang chunk: {sorted(hapus)}", flush=True)

    jobs = jobs_all
    if a.only:
        keep = set()
        for x in a.only.split(","):
            x = x.strip().lower()
            nama = {"awal": 0, "tengah": nchunk // 2, "akhir": nchunk - 1}
            keep.add(nama[x] if x in nama else int(x))
        jobs = [j for j in jobs_all if j[0] in keep]

    print(f"{frames} frame @ {info['fps']} ({frames / float(fps):.1f} dtk) -> {a.width}x{a.height}, "
          f"{nchunk} chunk, {len(jobs)} dijadwalkan, {a.workers} worker", flush=True)
    prog = os.path.join(a.out, "progress.json")
    t0 = time.time()
    done, fps_list, baru = 0, [], 0
    todo = sum(e - s for _, s, e in jobs)
    with Pool(a.workers, initializer=init_worker, initargs=(a.scene, a, info)) as pool:
        for idx, n, fr, msg in pool.imap_unordered(render_chunk, jobs):
            done += 1
            if fr is None:
                todo -= n
            else:
                fps_list.append(fr)
                baru += n
            el = time.time() - t0
            sisa = (todo - baru) / (baru / el) if baru else None
            print(f"chunk {idx:04d}: {n} frame, {msg} [{done}/{len(jobs)}]"
                  + (f" sisa ±{fmt(sisa)}" if sisa and done < len(jobs) else ""), flush=True)
            json.dump({"chunk_selesai": done, "chunk_dijadwalkan": len(jobs), "chunk_total": nchunk,
                       "fps_rata_per_worker": round(sum(fps_list) / len(fps_list), 2) if fps_list else None,
                       "detik_berjalan": round(el, 1),
                       "estimasi_sisa_detik": round(sisa, 1) if sisa is not None else None,
                       "selesai": done == len(jobs)}, open(prog, "w", encoding="utf-8"), indent=2)
    if fps_list:
        avg = sum(fps_list) / len(fps_list)
        print(f"fps rata-rata per worker {avg:.1f} -> estimasi render penuh {frames} frame "
              f"dengan {a.workers} worker: ±{fmt(frames / (avg * max(1, min(a.workers, nchunk))))}",
              flush=True)
    if not a.only:
        with open(os.path.join(a.out, "list.txt"), "w", encoding="utf-8") as fh:
            for i, _, _ in jobs_all:
                fh.write(f"file 'chunk_{i:04d}.mp4'\n")
        total = sum(count_frames(chunk_path(a.out, i)) for i, _, _ in jobs_all)
        print(f"total frame semua chunk: {total} (target {frames})", flush=True)
        if total != frames:
            sys.exit("JUMLAH FRAME TIDAK SAMA: jangan lanjut ke ekspor")
        if a.audio:
            gabung(a, info)
    print(f"selesai dalam {fmt(time.time() - t0)}", flush=True)


if __name__ == "__main__":
    main()
