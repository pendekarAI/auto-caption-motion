#!/usr/bin/env python3
"""
Campur audio akhir video bicara: suara asli + musik latar (opsional, di-duck) + SFX (opsional).

Aturan (sama dengan skill motion graphics):
- Suara pembicara tetap dominan dan tidak diubah tempo/isinya. Pemrosesan suara hanya:
  high-pass ringan (buang dengung rendah) dan gain LINEAR ke target loudness.
- Musik diturunkan jauh di bawah suara dan di-duck (sidechain) saat ada suara.
- SFX dipakai hemat, level di bawah suara.
- Limiter di akhir mencegah clipping. Panjang audio = tepat durasi video.

Pemakaian:
  python campur_audio.py --info build/info.json --out build/audio_final.wav
  python campur_audio.py --info build/info.json --musik build/musik_loop.wav \
      --rencana rencana.json --sfx-dir build/sfx --target -14 --out build/audio_final.wav

SFX diambil dari rencana.json (mesin studio) dan/atau build/sfx_otomatis.json (mesin kreator):
  "sfx": [{"t": 3.20, "file": "pop", "db": -6}, {"t": 12.0, "file": "whoosh"}]
  "file" = nama SFX di --sfx-dir (tanpa .wav) atau path file. "db" = gain relatif (default -4).
  Variasi "pop~2.wav", "pop~3.wav" (dari pustaka_sfx.py) digilir tiap kali "pop" dipakai.
  "sampai": 14.5 (opsional) = detik selesai, untuk suasana latar; masuk dan keluarnya memudar.

Target loudness default -14 LUFS (Reels, TikTok, YouTube menormalkan di sekitar angka ini).
Untuk video yang diputar di ruang pelatihan/LMS, -16 LUFS juga wajar.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def lufs(path):
    e = sh(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=framelog=quiet:peak=true", "-f", "null", "-"]).stderr
    s = e[e.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", s)
    p = re.search(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", s)
    f = lambda m: float(m.group(1)) if m and m.group(1) != "-inf" else None
    return f(i), f(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--info", default="build/info.json")
    ap.add_argument("--musik", default="", help="bed musik (sebaiknya dari susun_musik.py, panjang = durasi)")
    ap.add_argument("--musik-db", type=float, default=-20.0, help="level musik relatif terhadap suara (dB)")
    ap.add_argument("--rencana", action="append", default=[],
                    help="JSON berisi daftar sfx; boleh diulang (mis. rencana.json dan build/sfx_otomatis.json)")
    ap.add_argument("--sfx-dir", default="build/sfx")
    ap.add_argument("--target", type=float, default=-14.0, help="target loudness akhir (LUFS)")
    ap.add_argument("--tp", type=float, default=-1.0, help="batas true peak (dBTP)")
    ap.add_argument("--highpass", type=float, default=80.0, help="0 untuk mematikan")
    ap.add_argument("--out", default="build/audio_final.wav")
    a = ap.parse_args()

    info = json.load(open(a.info, encoding="utf-8"))
    D = info["durasi"]
    if not info.get("audio"):
        sys.exit("Video tidak punya audio.")
    vo_l, _ = lufs(info["audio"])
    if vo_l is None:
        sys.exit("Audio suara hening.")
    gain = a.target - vo_l
    inputs = ["-i", info["audio"]]
    fc = []
    hp = f"highpass=f={a.highpass}," if a.highpass > 0 else ""
    fc.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,{hp}volume={gain:.2f}dB,"
              f"apad=whole_dur={D},atrim=0:{D},asetpts=PTS-STARTPTS,asplit=2[vo][sc]")
    mix = ["[vo]"]
    idx = 1
    if a.musik:
        inputs += ["-i", a.musik]
        fade = max(0.0, D - 2.5)
        m_l, _ = lufs(a.musik)
        m_gain = (a.target + a.musik_db) - (m_l if m_l is not None else -14.0)
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{D},asetpts=PTS-STARTPTS,"
                  f"volume={m_gain:.2f}dB,afade=t=out:st={fade:.3f}:d=2.5[bg]")
        fc.append("[bg][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350[duck]")
        mix.append("[duck]")
        idx += 1
    else:
        fc.append("[sc]anullsink")
    sfx = []
    for rp in a.rencana:
        isi = json.load(open(rp, encoding="utf-8")).get("sfx", [])
        sfx += isi if isinstance(isi, list) else []      # "otomatis"/"mati" (mesin kreator) bukan daftar
    sfx.sort(key=lambda s: s["t"])
    ke = {}
    for k, s in enumerate(sfx):
        f = s["file"]
        if f == "glitch" and not os.path.exists(os.path.join(a.sfx_dir, "glitch.wav")):
            f = "swoosh"                      # folder SFX dari versi lama
        path = f if os.path.isfile(f) else os.path.join(a.sfx_dir, f + ".wav")
        if path != f:
            var = [path]
            while os.path.exists(os.path.join(a.sfx_dir, f"{f}~{len(var) + 1}.wav")):
                var.append(os.path.join(a.sfx_dir, f"{f}~{len(var) + 1}.wav"))
            path = var[ke.get(f, 0) % len(var)]
            ke[f] = ke.get(f, 0) + 1
        if not os.path.exists(path):
            sys.exit(f"SFX tidak ditemukan: {f} (jalankan buat_sfx.py atau beri path)")
        if s["t"] >= D:
            continue
        inputs += ["-i", path]
        ms = max(0, int(round(s["t"] * 1000)))
        g = a.target - (-14) + s.get("db", -4.0)
        potong = ""
        if s.get("sampai"):
            lama = min(float(s["sampai"]), D) - s["t"]
            if lama < 0.5:
                sys.exit(f"SFX {s['file']} di {s['t']}: \"sampai\" harus >= 0,5 dtk sesudah \"t\"")
            fd = min(1.0, lama / 3)
            potong = f"atrim=0:{lama:.3f},afade=t=in:d={fd:.3f},afade=t=out:st={lama - fd:.3f}:d={fd:.3f},"
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,{potong}volume={g:.2f}dB,"
                  f"adelay={ms}|{ms}[s{k}]")
        mix.append(f"[s{k}]")
        idx += 1
    n = len(mix)
    if n > 1:
        # ffmpeg 6.x: amix selalu membagi volume dengan jumlah input -> kembalikan dengan volume=n
        fc.append(f"{''.join(mix)}amix=inputs={n}:duration=first:dropout_transition=0,volume={n}[m]")
    else:
        fc.append("[vo]anull[m]")
    lim = 10 ** (a.tp / 20)
    fc.append(f"[m]alimiter=limit={lim:.4f}:level=disabled,apad=whole_dur={D},atrim=0:{D}[out]")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp.wav"
    r = sh(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[out]",
            "-ar", "48000", "-c:a", "pcm_s24le", tmp])
    if r.returncode != 0:
        sys.exit("ffmpeg gagal:\n" + r.stderr[-2000:])
    # koreksi akhir: gain linear supaya loudness campuran tepat di target
    l2, _ = lufs(tmp)
    koreksi = a.target - l2 if l2 is not None else 0.0
    r = sh(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af",
            f"volume={koreksi:.2f}dB,alimiter=limit={lim:.4f}:level=disabled,atrim=0:{D}",
            "-ar", "48000", "-c:a", "pcm_s24le", a.out])
    os.remove(tmp)
    if r.returncode != 0:
        sys.exit("ffmpeg gagal (koreksi):\n" + r.stderr[-1500:])
    l3, p3 = lufs(a.out)
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                    a.out]).stdout.strip())
    print(json.dumps({"output": a.out, "durasi": round(dur, 3), "target_durasi": D,
                      "loudness_suara_asli": vo_l, "gain_suara_dB": round(gain, 2),
                      "loudness_akhir": l3, "true_peak_akhir": p3, "jumlah_sfx": len(sfx),
                      "musik": bool(a.musik)}, indent=2))
    if abs(dur - D) > 0.01:
        sys.exit("DURASI AUDIO TIDAK SAMA DENGAN VIDEO")


if __name__ == "__main__":
    main()
