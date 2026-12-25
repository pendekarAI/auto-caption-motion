#!/usr/bin/env python3
"""
Mesin KREATOR auto-caption-motion-by-megabagus-v3: menempelkan motion graphics gaya kreator + caption
ke video talking head, frame demi frame (PIL + numpy), lalu menyandikan dengan ffmpeg.

Masukan (semua dari folder kerja):
  rencana.json        rencana efek (format lengkap di references/kreator-rencana.md)
  build/info.json     dari siapkan_sumber.py (atau build/info_potong.json dari potong_hening.py)
  build/kata.json     dari transkripsi.py (atau build/kata_potong.json)
  build/subjek.json   dari subjek.py lacak (posisi kepala, wajah, dagu). Opsional tapi sangat disarankan.
  build/masker/       dari subjek.py masker (untuk teks_belakang). Opsional.

Pemakaian:
  python render_kreator.py --rencana rencana.json --cek                 # validasi + linimasa, tanpa render
  python render_kreator.py --rencana rencana.json --frame 1.2,5.4,9      # PNG pratinjau di build/pratinjau/
  python render_kreator.py --rencana rencana.json --only 0-6,20-26       # render uji -> build/uji_*.mp4
  python render_kreator.py --rencana rencana.json                        # render penuh per chunk (bisa dilanjutkan)
  python render_kreator.py --rencana rencana.json --audio build/audio_final.wav --out "Final.mp4"

Chunk yang sudah jadi dan isinya tidak berubah dilewati otomatis (sidik per chunk).
--paksa merender ulang semua chunk.
"""
import argparse
import difflib
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "assets", "fonts"))
sys.path.insert(0, HERE)
from caption_util import kelompokkan  # noqa: E402

GAYA = {
    "font_besar": "anton", "font_ui": "plus-jakarta-sans", "font_judul": "archivo-black",
    "font_stempel": "dm-serif-display", "font_tangan": "caveat",
    "teks": "#FFFFFF", "aksen": "#FFD84D", "kartu": "#14161FF0", "kartu_garis": "#FFFFFF1F",
    "sub": "#A7ACB8", "pil": "#0A0A0A99", "krem": "#FBF7EE", "tinta": "#141414",
    "ikon": [["#7B5CFF", "#FF5CA8"], ["#2F80ED", "#56CCF2"], ["#F2C94C", "#F2994A"], ["#27AE60", "#6FCF97"],
             ["#EB5757", "#F2994A"]],
    "tag": ["#67D4F0", "#F07DC0", "#7BD88F", "#F7C948", "#B69CFF"],
    "label_hijau": "#7ED957", "kertas": "#D9BB8F", "strip": ["#F2C94C", "#F28AB2"],
    "font_kunci": "plus-jakarta-sans", "sorot": "#3BE15A", "latar_sisipan": "kertas",
}
CAPTION = {"aktif": True, "gaya": "pil", "maks_kata": 2, "maks_huruf": 16, "huruf": "asli", "ukuran": 46,
           "font": None, "posisi": "dagu", "tekan": [], "warna": "#FFFFFF", "warna_tekan": None,
           "buang_filler": False, "font_kunci": None, "warna_kunci": None, "gaya_kunci": "polos",
           "gaya_tekan": None, "animasi_kunci": "pop", "warna_aktif": None}
# preset caption: nilai yang dipakai kalau tema/rencana tidak mengisinya sendiri
CAP_PRESET = {
    "pil": {"maks_kata": 2, "maks_huruf": 16},
    "polos": {"maks_kata": 3, "maks_huruf": 20},
    "bertingkat": {"maks_kata": 5, "maks_huruf": 34},
    "karaoke": {"maks_kata": 4, "maks_huruf": 24, "posisi": "bawah"},
    "campur": {"maks_kata": 3, "maks_huruf": 22},
}
# tema = gaya yang dipelajari dari video referensi (lihat references/kreator-tema.md)
TEMA = {
    "kreator": {},
    "tipografi": {  # kertas putih, pita merah, caption bertingkat (ref: Motion Typography)
        "gaya": {"aksen": "#E3262E", "font_kunci": "montserrat", "latar_sisipan": "kertas"},
        "caption": {"gaya": "bertingkat", "warna_kunci": "#FFFFFF", "gaya_kunci": "polos", "gaya_tekan": "pita",
                    "animasi_kunci": "pop"},
        "efek": {"teks_besar": {"gaya_teks": "pita", "font": "montserrat"}, "sisipan": {"latar": "kertas"},
                 "daftar_poin": {"latar": "kertas"}}},
    "elektrik": {  # biru elektrik + putih, kartu satu kata, caption karaoke (ref: 100 reels)
        "gaya": {"aksen": "#1F3BFF", "sorot": "#3BE15A", "font_kunci": "archivo-black", "font_besar": "archivo-black",
                 "latar_sisipan": "putih"},
        "caption": {"gaya": "karaoke"},
        "efek": {"layar_kata": {"latar": ["#1F3BFF", "#FFFFFF"], "warna_teks": ["#FFFFFF", "#1F3BFF"],
                                "gaya_teks": "neon"},
                 "sisipan": {"latar": "putih", "gaya_teks": "neon"}, "bandingkan": {"zoom": 1.5}}},
    "neon": {  # ruang gelap, teks neon hijau, B-roll bertekstur cetak (ref: Apple/psikologi)
        "gaya": {"aksen": "#39FF88", "font_kunci": "oswald", "latar_sisipan": "gelap"},
        "caption": {"gaya": "campur"},
        "efek": {"teks_besar": {"gaya_teks": "neon", "warna": "#39FF88", "font": "oswald", "animasi": "blur"},
                 "teks_belakang": {"gaya_teks": "neon", "warna": "#39FF88"},
                 "kata_tersebar": {"gaya_teks": "neon", "warna": "#39FF88"},
                 "broll": {"tekstur": "cetak"}, "sisipan": {"latar": "gelap"},
                 "kartu_penutup": {"latar": ["#14E07A", "#05592F"]}}},
    "agensi": {  # cyan timbul, chip, daftar poin gelap (ref: Text animation Reels)
        "gaya": {"aksen": "#1EC8F0", "font_kunci": "plus-jakarta-sans", "latar_sisipan": "gelap"},
        "caption": {"gaya": "bertingkat", "gaya_kunci": "timbul", "animasi_kunci": "blur"},
        "efek": {"teks_besar": {"gaya_teks": "timbul", "warna": "#1EC8F0", "animasi": "blur",
                                "font": "plus-jakarta-sans"},
                 "sisipan": {"latar": "gelap"}, "daftar_poin": {"latar": "gelap"}, "chip": {"gaya": "putih"}}},
}
STOP = set("""yang dan di ke dari untuk dengan ini itu ada adalah akan pada juga tidak bukan saya aku kamu kita
kami mereka dia ia sudah belum bisa kalau jika karena agar supaya atau tapi tetapi namun jadi lalu kemudian
sangat lebih paling saja hanya pun lah kah nya si sang para oleh bagi dalam atas bawah sini situ the a an and
or but if of to in on at for with is are was were be been this that these those it its you your we our they
their i me my he she his her not no do does did so as by from just than then there here what when how why who
um uma de do da dos das em no na que o os as e é se por com para ele ela kenapa mengapa bagaimana apa siapa kapan\ndimana mana begitu begini sekali banget aja dong deh kok sih ya juga lagi masih belum tentu""".split())
DEF_WAKTU = {  # (masuk, keluar) detik
    "teks_belakang": (0.16, 0.18), "teks_besar": (0.16, 0.18), "kata_tersebar": (0.14, 0.18),
    "kartu": (0.35, 0.22), "logo": (0.35, 0.2), "judul_carousel": (0.35, 0.25), "kolase": (0.4, 0.25),
    "broll": (0.22, 0.18), "split": (0.4, 0.35), "bingkai": (0.38, 0.3), "grade": (0.18, 0.18),
    "sisipan": (0.06, 0.06), "layar_kata": (0.04, 0.04), "daftar_poin": (0.12, 0.15), "chip": (0.2, 0.18),
    "bandingkan": (0.3, 0.25), "kartu_penutup": (0.3, 0.2), "glitch": (0.04, 0.04),
}
TANPA_CAPTION = {"teks_belakang", "teks_besar", "kata_tersebar", "sisipan", "layar_kata", "daftar_poin",
                 "kartu_penutup"}
BLUR_DEFAULT = {"kartu", "judul_carousel", "kolase"}
LAYOUT = {"split", "bingkai"}
LAYAR_PENUH = ["broll", "bandingkan", "sisipan", "layar_kata", "daftar_poin", "kartu_penutup"]
SFX_DEFAULT = {"teks_besar": ("impact", -9), "teks_belakang": ("pop", -10), "kartu": ("whoosh", -9),
               "kolase": ("whoosh", -9), "judul_carousel": ("whoosh", -9), "logo": ("pop", -7),
               "split": ("swoosh", -8), "bingkai": ("swoosh", -8), "broll": ("swoosh", -9),
               "sisipan": ("swoosh", -9), "bandingkan": ("whoosh", -9), "kartu_penutup": ("ding", -10),
               "glitch": ("swoosh", -11)}
SFX_ITEM = {"layar_kata": ("klik", -12), "daftar_poin": ("klik", -11), "chip": ("pop", -12)}


# ------------------------------------------------------------------------------------------ util
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, p):
    return a + (b - a) * p


def e_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def e_in(x):
    x = clamp(x)
    return x ** 3


def e_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def e_back(x, s=1.7):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def warna(c, alpha=None):
    if isinstance(c, (list, tuple)):
        r = tuple(int(v) for v in c) + ((255,) if len(c) == 3 else ())
    else:
        c = str(c).strip()
        m = re.match(r"rgba?\(([^)]*)\)", c)
        if m:
            p = [float(v) for v in m.group(1).split(",")]
            r = (int(p[0]), int(p[1]), int(p[2]), int(round((p[3] if len(p) > 3 else 1) * 255)))
        else:
            h = c.lstrip("#")
            if len(h) == 3:
                h = "".join(ch * 2 for ch in h)
            r = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16) if len(h) >= 8 else 255)
    if alpha is not None:
        r = r[:3] + (int(alpha * 255),)
    return r


def norm_kata(w):
    return re.sub(r"[^0-9a-zà-ÿ%]", "", str(w).lower())


@lru_cache(maxsize=256)
def font(nama, px, tebal=True):
    px = max(6, int(round(px)))
    for f in ([f"{nama}-{'tebal' if tebal else 'biasa'}.ttf", f"{nama}-tebal.ttf", f"{nama}-biasa.ttf"]):
        p = os.path.join(FONT_DIR, f)
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    if nama and os.path.exists(nama):
        return ImageFont.truetype(nama, px)
    for p in ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def set_alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def tempel(cv, im, x, y, alpha=1.0):
    """Tempel RGBA im ke kanvas RGBA cv di (x, y) kiri-atas; aman untuk posisi di luar kanvas."""
    if im is None or alpha <= 0.004:
        return
    im = set_alpha(im, alpha)
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(cv.width, x + im.width), min(cv.height, y + im.height)
    if x1 <= x0 or y1 <= y0:
        return
    cv.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def tempel_tengah(cv, im, cx, cy, alpha=1.0, skala=1.0, putar=0.0):
    if im is None or alpha <= 0.004 or skala <= 0.01:
        return
    if abs(skala - 1) > 0.003:
        im = im.resize((max(1, int(im.width * skala)), max(1, int(im.height * skala))), Image.BICUBIC)
    if abs(putar) > 0.05:
        im = im.rotate(putar, Image.BICUBIC, expand=True)
    tempel(cv, im, cx - im.width / 2, cy - im.height / 2, alpha)


def kotak(w, h, r, isi, garis=None, tebal=0, bayang=None):
    """Kotak bulat RGBA. bayang = (offset_x, offset_y, blur, warna) -> gambar lebih besar, kembalikan (im, pad)."""
    w, h = max(1, int(w)), max(1, int(h))
    pad = 0
    if bayang:
        ox, oy, bl, bc = bayang
        pad = int(bl * 2 + max(abs(ox), abs(oy)))
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if bayang:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad + ox, pad + oy, pad + ox + w - 1, pad + oy + h - 1], r,
                                             fill=warna(bc))
        if bl > 0:
            sh = sh.filter(ImageFilter.GaussianBlur(bl))
        im.alpha_composite(sh)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], r, fill=warna(isi),
                                          outline=warna(garis) if garis else None, width=int(tebal))
    im.alpha_composite(lay)
    return im, pad


def gradien(w, h, c1, c2, r=0):
    a, b = np.array(warna(c1), np.float32), np.array(warna(c2), np.float32)
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = (a * (1 - t) + b * t).repeat(w, 1).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    if r:
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
        im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


def cover(im, w, h, fx=0.5, fy=0.5):
    """Potong-isi (cover) im ke ukuran w x h, titik fokus (fx, fy) relatif."""
    w, h = max(1, int(w)), max(1, int(h))
    s = max(w / im.width, h / im.height)
    sw, sh = w / s, h / s
    x0 = clamp(fx * im.width - sw / 2, 0, im.width - sw)
    y0 = clamp(fy * im.height - sh / 2, 0, im.height - sh)
    return im.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh))


def bulatkan(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], int(r), fill=255)
    im = im.convert("RGBA")
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


def blur_cepat(im, r):
    if r < 0.6:
        return im
    k = 4 if r > 6 else 2
    sm = im.resize((max(1, im.width // k), max(1, im.height // k)), Image.BILINEAR)
    sm = sm.filter(ImageFilter.GaussianBlur(r / k))
    return sm.resize(im.size, Image.BILINEAR)


TEKS_CACHE = {}


def teks_im(teks, fnt, isi, bayang=0.45, blur=None, geser=None, garis=0, warna_garis="#000000"):
    """Render teks ke RGBA dengan bayangan lembut. Kembalikan (im, (ox, oy_baseline))."""
    key = (teks, fnt.path if hasattr(fnt, "path") else id(fnt), fnt.size, str(isi), bayang, blur, geser, garis)
    if key in TEKS_CACHE:
        return TEKS_CACHE[key]
    asc, desc = fnt.getmetrics()
    lebar = int(math.ceil(fnt.getlength(teks))) + 2 * garis
    blur = fnt.size * 0.08 if blur is None else blur
    geser = (0, fnt.size * 0.04) if geser is None else geser
    pad = int(blur * 2.5 + abs(geser[1]) + garis + 4)
    im = Image.new("RGBA", (lebar + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    if bayang > 0:
        sh = Image.new("L", im.size, 0)
        ImageDraw.Draw(sh).text((pad + garis + geser[0], pad + geser[1]), teks, font=fnt, fill=255,
                                stroke_width=garis)
        sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * bayang))
        im.paste((0, 0, 0, 255), (0, 0), sh)
        im.putalpha(sh)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((pad + garis, pad), teks, font=fnt, fill=warna(isi), stroke_width=garis,
                             stroke_fill=warna(warna_garis))
    im.alpha_composite(lay)
    r = (im, (pad + garis, pad + asc))
    if len(TEKS_CACHE) > 4000:
        TEKS_CACHE.clear()
    TEKS_CACHE[key] = r
    return r


def tinggi_kapital(fnt):
    b = fnt.getbbox("H")
    return b[3] - b[1], b[1]  # tinggi huruf kapital, jarak dari atas (anchor la) ke puncak kapital


def bungkus(teks, fnt, maks_lebar):
    kata, baris, cur = teks.split(), [], ""
    for k in kata:
        c = (cur + " " + k).strip()
        if cur and fnt.getlength(c) > maks_lebar:
            baris.append(cur)
            cur = k
        else:
            cur = c
    if cur:
        baris.append(cur)
    return baris


def gelapkan(c, k=0.45):
    r = warna(c)
    return (int(r[0] * k), int(r[1] * k), int(r[2] * k), r[3])


def terang(c):
    r = warna(c)
    return (0.299 * r[0] + 0.587 * r[1] + 0.114 * r[2]) / 255 > 0.6


def teks_gaya(teks, fnt, isi, gaya="polos", aksen=None):
    """Teks bergaya. gaya: polos | neon (bercahaya) | timbul (ekstrusi 3D) | pita (pita warna di belakang)
    | garis (garis tepi hitam). Kembalikan (im, (ox, oy_baseline)) seperti teks_im."""
    if gaya in (None, "polos"):
        return teks_im(teks, fnt, isi, bayang=0.35)
    if gaya == "garis":
        return teks_im(teks, fnt, isi, bayang=0.5, garis=max(2, int(fnt.size * 0.07)))
    key = ("gaya", teks, getattr(fnt, "path", id(fnt)), fnt.size, str(isi), gaya, str(aksen))
    if key in TEKS_CACHE:
        return TEKS_CACHE[key]
    asc, desc = fnt.getmetrics()
    L = int(math.ceil(fnt.getlength(teks)))
    s = fnt.size
    c = warna(isi)
    if gaya == "neon":
        pad = int(s * 1.25)  # cukup lebar supaya cahaya tidak terpotong menjadi kotak
        im = Image.new("RGBA", (L + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).text((pad, pad), teks, font=fnt, fill=255)
        for r, k in ((s * 0.38, 0.6), (s * 0.13, 1.3)):
            g = m.filter(ImageFilter.GaussianBlur(r)).point(lambda v, k=k: 0 if v < 5 else min(255, int(v * k * 1.5)))
            lay = Image.new("RGBA", im.size, c[:3] + (0,))
            lay.putalpha(g)
            im.alpha_composite(lay)
        inti = tuple(int(lerp(v, 255, 0.5)) for v in c[:3]) + (255,)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((pad, pad), teks, font=fnt, fill=inti)
        im.alpha_composite(lay)
        r = (im, (pad, pad + asc))
    elif gaya == "timbul":
        d = max(2, int(s * 0.06))
        pad = int(s * 0.3) + d
        im = Image.new("RGBA", (L + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
        sh = Image.new("L", im.size, 0)
        ImageDraw.Draw(sh).text((pad + d * 0.6, pad + d * 2.2), teks, font=fnt, fill=170)
        sh = sh.filter(ImageFilter.GaussianBlur(s * 0.09))
        im.paste((0, 0, 0, 255), (0, 0), sh)
        im.putalpha(sh)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        gl = gelapkan(isi, 0.5)
        for k in range(d, 0, -1):
            dl.text((pad, pad + k), teks, font=fnt, fill=gl)
        dl.text((pad, pad), teks, font=fnt, fill=c)
        im.alpha_composite(lay)
        r = (im, (pad, pad + asc))
    elif gaya == "pita":
        cap_h, cap_top = tinggi_kapital(fnt)
        px, d = s * 0.14, max(2, int(s * 0.07))
        pad = int(s * 0.35) + d
        im = Image.new("RGBA", (L + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        y0, y1 = pad + cap_top - s * 0.1, pad + asc + s * 0.06
        ak = aksen or "#E3262E"
        dr.rectangle([pad - px + d, y0 + d, pad + L + px + d, y1 + d], fill=gelapkan(ak, 0.55))
        dr.rectangle([pad - px, y0, pad + L + px, y1], fill=warna(ak))
        tx, (ox, oy) = teks_im(teks, fnt, isi, bayang=0.45)
        tempel(im, tx, pad - ox, pad + asc - oy)
        r = (im, (pad, pad + asc))
    else:
        return teks_im(teks, fnt, isi, bayang=0.35)
    if len(TEKS_CACHE) > 4000:
        TEKS_CACHE.clear()
    TEKS_CACHE[key] = r
    return r


def gambar_kata(cv, w, fnt, x, baseline, t, tw, a_luar=1.0, isi="#FFFFFF", gaya="polos", animasi="pop", pop=1.3,
                aksen=None, dur=0.16):
    """Gambar satu kata dengan tepi kiri x dan garis dasar baseline, muncul di waktu tw."""
    if t < tw - 1e-6 or a_luar <= 0.004:
        return
    lw = fnt.getlength(w)
    im, (ox, oy) = teks_gaya(w, fnt, isi, gaya, aksen)
    cap = tinggi_kapital(fnt)[0]
    p = clamp((t - tw) / dur)
    a = clamp((t - tw) / 0.08) * a_luar
    sk, naik = 1.0, 0.0
    if animasi == "pop":
        sk = lerp(pop, 1.0, e_out(p))
    elif animasi == "blur":
        pb = clamp((t - tw) / 0.24)
        sk = lerp(1.1, 1.0, e_out(pb))
        r = (1 - e_out(pb)) * fnt.size * 0.2
        if r > 0.6:
            im = im.filter(ImageFilter.GaussianBlur(r))
        a = clamp((t - tw) / 0.2) * a_luar
    elif animasi == "naik":
        naik = (1 - e_out(p)) * fnt.size * 0.45
    cxw, cyw = x + lw / 2, baseline - cap / 2 + naik
    dx = im.width / 2 - (ox + lw / 2)
    dy = im.height / 2 - (oy - cap / 2)
    tempel_tengah(cv, im, cxw + dx * sk, cyw + dy * sk, a, sk)


def pilih_kunci(kata, tekan=(), maks_huruf=16):
    """Indeks kata kunci (berurutan) dalam satu kelompok caption: kata 'tekan', angka, atau kata isi terpanjang."""
    n = [norm_kata(w) for w in kata]
    tk = {norm_kata(x) for x in tekan}
    for i, x in enumerate(n):
        if x and x in tk:
            j = i
            while j + 1 < len(n) and n[j + 1] in tk:
                j += 1
            return list(range(i, j + 1))
    for i, w in enumerate(kata):
        if re.search(r"\d", w):
            return [i]
    isi = [i for i, x in enumerate(n) if len(x) >= 3 and x not in STOP]
    if not isi:
        return [len(kata) - 1]
    i = max(isi, key=lambda i: len(n[i]) + 0.6 * i)
    for j in (i + 1, i - 1):  # gabungkan dengan kata isi tetangga ("revenue growth")
        if j in isi and len(kata[min(i, j)]) + len(kata[max(i, j)]) + 1 <= maks_huruf:
            return sorted([i, j])
    return [i]


# ------------------------------------------------------------------------------------------ ikon
def ikon(nama, s, isi="#FFFFFF"):
    """Ikon vektor sederhana (s x s). nama: play, cek, bintang, kilat, grafik, jam, teks, kamera, hati,
    api, ide, uang, panah, orang, chat. Selain itu: huruf pertama nama."""
    k = 4
    S = s * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = warna(isi)
    w = max(2, int(S * 0.09))
    n = (nama or "").lower()
    if n == "play":
        d.polygon([(S * .32, S * .22), (S * .32, S * .78), (S * .8, S * .5)], fill=c)
    elif n == "cek":
        d.line([(S * .22, S * .52), (S * .42, S * .72), (S * .8, S * .3)], fill=c, width=int(w * 1.3), joint="curve")
    elif n == "bintang":
        pts = []
        for i in range(10):
            r = S * (.42 if i % 2 == 0 else .18)
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((S / 2 + r * math.cos(a), S / 2 + r * math.sin(a)))
        d.polygon(pts, fill=c)
    elif n == "kilat":
        d.polygon([(S * .56, S * .12), (S * .26, S * .56), (S * .48, S * .56), (S * .4, S * .88),
                   (S * .74, S * .42), (S * .52, S * .42)], fill=c)
    elif n == "grafik":
        for i, hh in enumerate([.3, .5, .72]):
            x0 = S * (.2 + i * .22)
            d.rounded_rectangle([x0, S * (.82 - hh), x0 + S * .14, S * .82], int(S * .03), fill=c)
    elif n == "jam":
        d.ellipse([S * .16, S * .16, S * .84, S * .84], outline=c, width=w)
        d.line([(S * .5, S * .5), (S * .5, S * .3)], fill=c, width=w)
        d.line([(S * .5, S * .5), (S * .65, S * .58)], fill=c, width=w)
    elif n == "kamera":
        d.rounded_rectangle([S * .14, S * .3, S * .7, S * .72], int(S * .06), fill=c)
        d.polygon([(S * .72, S * .44), (S * .88, S * .34), (S * .88, S * .68), (S * .72, S * .58)], fill=c)
    elif n == "hati":
        d.ellipse([S * .16, S * .22, S * .52, S * .56], fill=c)
        d.ellipse([S * .48, S * .22, S * .84, S * .56], fill=c)
        d.polygon([(S * .18, S * .45), (S * .82, S * .45), (S * .5, S * .82)], fill=c)
    elif n == "api":
        d.ellipse([S * .28, S * .4, S * .72, S * .84], fill=c)
        d.polygon([(S * .3, S * .6), (S * .5, S * .1), (S * .7, S * .6)], fill=c)
    elif n == "ide":
        d.ellipse([S * .26, S * .14, S * .74, S * .62], fill=c)
        d.rectangle([S * .38, S * .58, S * .62, S * .76], fill=c)
        d.rectangle([S * .4, S * .8, S * .6, S * .86], fill=c)
    elif n == "uang":
        d.ellipse([S * .16, S * .16, S * .84, S * .84], outline=c, width=w)
        f = font("plus-jakarta-sans", S * .42)
        d.text((S * .5, S * .52), "$", font=f, fill=c, anchor="mm")
    elif n == "panah":
        d.line([(S * .2, S * .5), (S * .78, S * .5)], fill=c, width=w)
        d.polygon([(S * .58, S * .3), (S * .84, S * .5), (S * .58, S * .7)], fill=c)
    elif n == "orang":
        d.ellipse([S * .35, S * .14, S * .65, S * .44], fill=c)
        d.pieslice([S * .2, S * .5, S * .8, S * 1.1], 180, 360, fill=c)
    elif n == "chat":
        d.rounded_rectangle([S * .14, S * .2, S * .86, S * .66], int(S * .12), fill=c)
        d.polygon([(S * .3, S * .62), (S * .28, S * .84), (S * .5, S * .64)], fill=c)
    elif n == "teks":
        f = font("plus-jakarta-sans", S * .46)
        d.text((S * .5, S * .52), "Aa", font=f, fill=c, anchor="mm")
    else:
        f = font("plus-jakarta-sans", S * .5)
        d.text((S * .5, S * .53), (nama or "?")[:1].upper(), font=f, fill=c, anchor="mm")
    return im.resize((s, s), Image.LANCZOS)


def muat_gambar(path):
    if not path:
        return None
    if not os.path.exists(path):
        return None
    try:
        return Image.open(path).convert("RGBA")
    except Exception:
        return None


def ikon_kotak(R, spec, s, idx=0):
    """Kotak ikon bergradien; spec bisa path gambar, nama ikon, atau huruf."""
    g = R.g["ikon"][idx % len(R.g["ikon"])]
    if isinstance(spec, dict):
        g = spec.get("warna", g)
        spec = spec.get("ikon")
    if isinstance(g, str):
        g = [g, g]
    base = gradien(s, s, g[0], g[1], r=int(s * 0.26))
    img = muat_gambar(spec) if isinstance(spec, str) and os.path.splitext(spec)[1] else None
    if img is not None:
        img.thumbnail((int(s * 0.7), int(s * 0.7)), Image.LANCZOS)
        tempel(base, img, (s - img.width) / 2, (s - img.height) / 2)
    else:
        tempel(base, ikon(spec or "bintang", int(s * 0.62)), s * 0.19, s * 0.19)
    return base


# ------------------------------------------------------------------------------------------ media
class VideoAset:
    """Pembaca video aset (B-roll, panel, kolase) berurutan, ukuran tetap (cover), berulang bila pendek."""

    def __init__(self, path, w, h, fps):
        self.path, self.w, self.h, self.fps = path, int(w), int(h), fps
        self.p, self.t, self.last = None, -1e9, None
        try:
            self.dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", path], capture_output=True, text=True).stdout)
        except ValueError:
            self.dur = 0.0

    def _buka(self, t):
        self.tutup()
        vf = (f"fps={self.fps},scale={self.w}:{self.h}:force_original_aspect_ratio=increase,"
              f"crop={self.w}:{self.h},format=rgb24")
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", self.path, "-vf", vf,
                                   "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.t = t - 1.0 / self.fps

    def get(self, t):
        if self.dur > 0.2:
            t = t % (self.dur - 0.05)
        if self.p is None or t < self.t - 1e-3 or t > self.t + 1.0:
            self._buka(t)
        while self.t + 1.0 / self.fps <= t + 1e-6 or self.last is None:
            b = self.p.stdout.read(self.w * self.h * 3)
            if len(b) < self.w * self.h * 3:
                self._buka(0.0)
                b = self.p.stdout.read(self.w * self.h * 3)
                if len(b) < self.w * self.h * 3:
                    return self.last or Image.new("RGBA", (self.w, self.h), (0, 0, 0, 255))
            self.t += 1.0 / self.fps
            self.last = Image.frombytes("RGB", (self.w, self.h), b).convert("RGBA")
        return self.last

    def tutup(self):
        if self.p:
            try:
                self.p.stdout.close()
                self.p.kill()
            except Exception:
                pass
        self.p = None


# ------------------------------------------------------------------------------------------ subjek
class Subjek:
    def __init__(self, path, W, H):
        self.W, self.H = W, H
        self.ada = bool(path and os.path.exists(path))
        if self.ada:
            d = json.load(open(path, encoding="utf-8"))
            self.s = [x for x in d["sampel"] if "atas" in x]
            self.cuts = d.get("potongan", [])
        else:
            self.s, self.cuts = [], []
        lw = 0.2 * W if H >= W else 0.11 * W
        self.default = {"atas": 0.2 * H, "x": W / 2, "lebar": lw, "dagu": 0.2 * H + 1.3 * lw,
                        "bahu": 0.2 * H + 1.7 * lw, "wajah": [W / 2 - 0.36 * lw, 0.2 * H + 0.25 * lw,
                                                             W / 2 + 0.36 * lw, 0.2 * H + 1.3 * lw]}

    def _seg(self, t):
        a, b = -1e9, 1e9
        for c in self.cuts:
            if c <= t + 1e-6:
                a = c
            else:
                b = c
                break
        return a, b

    def di(self, t):
        if not self.s:
            return dict(self.default)
        a, b = self._seg(t)
        cand = [x for x in self.s if a <= x["t"] < b] or self.s
        sebelum = [x for x in cand if x["t"] <= t]
        sesudah = [x for x in cand if x["t"] > t]
        if sebelum and sesudah:
            p, q = sebelum[-1], sesudah[0]
            f = (t - p["t"]) / max(1e-6, q["t"] - p["t"])
        else:
            p = q = (sebelum[-1] if sebelum else sesudah[0])
            f = 0.0
        r = {k: lerp(p[k], q[k], f) for k in ("atas", "x", "lebar", "dagu", "bahu")}
        if p.get("wajah") and q.get("wajah"):
            r["wajah"] = [lerp(p["wajah"][i], q["wajah"][i], f) for i in range(4)]
        else:
            lw = min(r["lebar"], 0.5 * self.W)
            r["wajah"] = [r["x"] - 0.36 * lw, r["dagu"] - 1.05 * lw, r["x"] + 0.36 * lw, r["dagu"]]
        return r


# ------------------------------------------------------------------------------------------ efek
class Efek:
    def __init__(self, R, d, idx):
        self.R, self.d, self.idx = R, d, idx
        self.jenis = d["jenis"]
        self.mulai, self.selesai = float(d["mulai"]), float(d["selesai"])
        m, k = DEF_WAKTU.get(self.jenis, (0.3, 0.2))
        self.masuk, self.keluar = float(d.get("masuk", m)), float(d.get("keluar", k))
        self.blur = d.get("blur_latar", self.jenis in BLUR_DEFAULT)
        self.caption = d.get("caption", self.jenis not in TANPA_CAPTION)
        self.lapis = d.get("lapis", "belakang" if self.jenis == "teks_belakang" else "depan")
        self.siap = False

    def aktif(self, t):
        return self.mulai <= t < self.selesai

    def fase(self, t):
        pin = clamp((t - self.mulai) / max(self.masuk, 1e-3))
        pout = clamp((t - (self.selesai - self.keluar)) / max(self.keluar, 1e-3))
        return pin, pout

    def nilai(self, t):
        pin, pout = self.fase(t)
        return e_out(pin) * (1 - e_in(pout))

    def siapkan(self, t):
        pass

    def gambar(self, cv, t):
        pass

    def area(self):
        """Kotak layar (x0, y0, x1, y1) yang dipakai elemen ini, supaya caption menghindarinya."""
        im = getattr(self, "im", None)
        if im is not None and hasattr(self, "cx"):
            return (self.cx - im.width / 2, self.cy - im.height / 2, self.cx + im.width / 2, self.cy + im.height / 2)
        return None


def bagi_baris(teks):
    if isinstance(teks, list):
        return [x if isinstance(x, dict) else {"teks": x} for x in teks]
    return [{"teks": x.strip()} for x in str(teks).split("|") if x.strip()]


class TeksKata(Efek):
    """Dasar teks besar yang muncul per kata mengikuti ucapan."""

    def kata_waktu(self, baris):
        tok = [w for b in baris for w in b["teks"].split()]
        muncul = self.d.get("muncul")
        if muncul and len(muncul) >= len(tok):
            ts = [float(x) for x in muncul[:len(tok)]]
        else:
            ts = self.R.cocokkan(tok, self.mulai, self.selesai)
        i, out = 0, []
        for b in baris:
            ws = b["teks"].split()
            out.append(ts[i:i + len(ws)])
            i += len(ws)
        return out

    def gambar_baris(self, cv, b, fnt, cx, baseline, ts, t, a_luar, warna_isi, pop=1.3):
        ws = b["teks"].split()
        spasi = fnt.getlength(" ") * 0.9
        lebar = [fnt.getlength(w) for w in ws]
        total = sum(lebar) + spasi * (len(ws) - 1)
        x = cx - total / 2
        gaya = b.get("gaya_teks", self.d.get("gaya_teks", "polos"))
        anim = self.d.get("animasi", "pop")
        for w, lw, tw in zip(ws, lebar, ts):
            gambar_kata(cv, w, fnt, x, baseline, t, tw, a_luar, b.get("warna", warna_isi), gaya, anim, pop,
                        aksen=self.R.g["aksen"])
            x += lw + spasi
        return total


class TeksBelakang(TeksKata):
    def siapkan(self, t):
        R = self.R
        self.baris = bagi_baris(self.d.get("baris") or self.d.get("teks", ""))
        for i, b in enumerate(self.baris):
            b.setdefault("posisi", "kepala" if i == 0 else "dada")
        self.ts = self.kata_waktu(self.baris)
        s = R.kepala_layar(min(self.selesai - 0.05, self.mulai + 0.25))
        self.ada_masker = R.masker_ada(self.mulai, self.selesai)
        fn = self.d.get("font", R.g["font_besar"])
        kepala = [b for b in self.baris if b["posisi"] == "kepala"]
        dada = [b for b in self.baris if b["posisi"] != "kepala"]
        tumpang = float(self.d.get("tumpang", 0.32))  # bagian huruf yang tertutup kepala
        celah = 0.1
        n = max(1, len(kepala))
        # ukuran kapital maksimum dari ruang di atas kepala
        cap_max = (s["atas"] - 0.035 * R.H) / (n + (n - 1) * celah - (tumpang if self.ada_masker else -0.06))
        cap_max = min(cap_max, float(self.d.get("ukuran", 0.16)) * R.H)
        self.cap = None
        self.tata = []
        cx0 = clamp(s["x"], 0.45 * R.W, 0.55 * R.W)
        if kepala:
            ref = font(fn, 200)
            ch200 = tinggi_kapital(ref)[0]
            lebar200 = max(ref.getlength(b["teks"]) for b in kepala)
            cap_w = 0.88 * R.W * ch200 / lebar200
            cap = min(cap_max, cap_w)
            fx0, fy0, fx1, fy1 = s["wajah"]
            kiri, kanan = fx0 - 0.04 * R.W, R.W - fx1 - 0.04 * R.W
            sempit = cap_max < 0.075 * R.H  # yang membatasi ruang di atas kepala, bukan lebar teks
            if sempit and not R.portrait and max(kiri, kanan) > 0.22 * R.W:
                # ruang atas sempit di landscape: teks besar di samping kepala, terselip di belakang badan
                sisi = "kanan" if kanan >= kiri else "kiri"
                ruang = max(kiri, kanan)
                n = len(kepala)
                cap = min(0.24 * R.H, 0.95 * ruang * ch200 / lebar200, 0.8 * R.H / (n * 1.1))
                fnt = font(fn, 200 * cap / ch200)
                cap = tinggi_kapital(fnt)[0]
                selip = -0.005 * R.W if self.ada_masker else -0.03 * R.W  # tepi teks sedikit di balik rambut/telinga
                tengah_y = (fy0 + fy1) / 2
                base = tengah_y - cap * (n * 1.1) / 2 + cap
                for b in kepala:
                    lw = fnt.getlength(b["teks"])
                    cx = (fx1 - selip + lw / 2) if sisi == "kanan" else (fx0 + selip - lw / 2)
                    self.tata.append((b, fnt, base, "belakang" if self.ada_masker else "depan", cx))
                    base += cap * 1.1
                self.cap = cap
                R.peringatan(f"teks_belakang {self.mulai:.2f}: ruang di atas kepala sempit; teks ditaruh di "
                             f"samping {sisi} kepala.")
            elif sempit or cap < 0.035 * R.H:
                R.peringatan(f"teks_belakang {self.mulai:.2f}: ruang di atas kepala sempit; "
                             "baris dipindah ke dada (di depan). Pertimbangkan teks_besar.")
                dada = kepala + dada
                kepala = []
            else:
                px = 200 * cap / ch200
                fnt = font(fn, px)
                cap = tinggi_kapital(fnt)[0]
                base = s["atas"] + (tumpang * cap if self.ada_masker else -0.06 * cap)
                for b in reversed(kepala):
                    self.tata.append((b, fnt, base, "belakang" if self.ada_masker else "depan", cx0))
                    base -= cap * (1 + celah)
                self.cap = cap
        if dada:
            ref = font(fn, 200)
            ch200 = tinggi_kapital(ref)[0]
            lebar200 = max(ref.getlength(b["teks"]) for b in dada)
            cap = min((self.cap or 0.12 * R.H) * 0.62, 0.86 * R.W * ch200 / lebar200, 0.09 * R.H)
            fnt = font(fn, 200 * cap / ch200)
            cap = tinggi_kapital(fnt)[0]
            fh = s["wajah"][3] - s["wajah"][1]
            base = min(s["dagu"] + 0.35 * fh + cap, 0.8 * R.H)
            for b in dada:
                self.tata.append((b, fnt, base, "depan", cx0))
                base += cap * 1.25
        self.siap = True

    def gambar_lapis(self, cv, t, lapis):
        if not self.siap:
            self.siapkan(t)
        a = 1 - e_in(self.fase(t)[1])
        for b, fnt, base, lp, cx in self.tata:
            if lp != lapis:
                continue
            ts = self.ts[self.baris.index(b)]
            self.gambar_baris(cv, b, fnt, cx, base, ts, t, a, self.d.get("warna", self.R.g["teks"]))


class TeksBesar(TeksKata):
    def siapkan(self, t):
        R = self.R
        self.baris = bagi_baris(self.d.get("teks", ""))
        fn = self.d.get("font", R.g["font_besar"])
        ref = font(fn, 200)
        ch200 = tinggi_kapital(ref)[0]
        cap = float(self.d.get("ukuran", 0.115)) * R.H
        maks_w = (0.9 if R.portrait else 0.7) * R.W
        if len(self.baris) == 1:  # bungkus otomatis bila terlalu lebar
            px = 200 * cap / ch200
            if font(fn, px).getlength(self.baris[0]["teks"]) > maks_w:
                fnt = font(fn, 200 * max(cap * 0.8, 0.075 * R.H) / ch200)
                self.baris = [{"teks": x} for x in bungkus(self.baris[0]["teks"], fnt, maks_w)]
        lebar200 = max(ref.getlength(b["teks"]) for b in self.baris)
        cap = min(cap, maks_w * ch200 / lebar200)
        s = R.kepala_layar(self.mulai + 0.2)
        pos = self.d.get("posisi", "dada")
        fh = s["wajah"][3] - s["wajah"][1]
        if pos == "dada" and "|" not in str(self.d.get("teks", "")):
            # blok harus muat di antara dagu dan 84% tinggi; kecilkan lalu bungkus ulang (lebih sedikit baris)
            ruang = 0.84 * R.H - (s["dagu"] + 0.25 * fh)
            teks_asli = " ".join(b["teks"] for b in self.baris)
            for _ in range(6):
                n = len(self.baris)
                if cap * (n + 0.22 * (n - 1)) <= ruang or cap <= 0.05 * R.H:
                    break
                cap = max(0.05 * R.H, cap * 0.88)
                fnt = font(fn, 200 * cap / ch200)
                self.baris = [{"teks": x} for x in bungkus(teks_asli, fnt, maks_w)]
                lebar200 = max(ref.getlength(b["teks"]) for b in self.baris)
                cap = min(cap, maks_w * ch200 / lebar200)
        self.fnt = font(fn, 200 * cap / ch200)
        self.cap = tinggi_kapital(self.fnt)[0]
        self.ts = self.kata_waktu(self.baris)
        n = len(self.baris)
        blok = self.cap * (n + 0.22 * (n - 1))
        if pos == "tengah":
            top = R.H * 0.5 - blok / 2
        elif pos == "atas":
            top = R.H * 0.12
        elif pos == "bawah":
            top = R.H * 0.72 - blok
        else:
            top = s["dagu"] + 0.25 * fh
        top = clamp(top, 0.06 * R.H, 0.82 * R.H - blok)
        self.base = [top + self.cap * (1 + 1.22 * i) for i in range(n)]
        self.cx = R.W / 2
        self.sub = self.d.get("sub")
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        a = 1 - e_in(self.fase(t)[1])
        for b, base, ts in zip(self.baris, self.base, self.ts):
            self.gambar_baris(cv, b, self.fnt, self.cx, base, ts, t, a, self.d.get("warna", self.R.g["teks"]),
                              pop=1.25)
        if self.sub:
            tsub = self.d.get("sub_t", self.ts[-1][-1] + 0.25 if self.ts and self.ts[-1] else self.mulai)
            if t >= tsub:
                im = self.R.pil(self.sub)
                p = e_back(clamp((t - tsub) / 0.25))
                tempel_tengah(cv, im, self.cx, self.base[-1] + self.cap * 0.35 + im.height / 2, a * clamp(p),
                              0.85 + 0.15 * p)

    def gambar_lapis(self, cv, t, lapis):
        if lapis == self.lapis:
            self.gambar(cv, t)


class KataTersebar(Efek):
    def siapkan(self, t):
        R = self.R
        if self.d.get("teks"):
            tok = self.d["teks"].split()
            ts = R.cocokkan(tok, self.mulai, self.selesai)
            ws = [{"w": w, "s": s} for w, s in zip(tok, ts)]
        else:
            ws = [dict(k) for k in R.kata if self.mulai - 0.05 <= k["s"] < self.selesai - 0.1]
        maks = int(self.d.get("maks_kata", 3))
        grup, cur = [], []
        for k in ws:
            cur.append(k)
            if len(cur) >= maks or re.search(r"[.,!?;:]$", k["w"]):
                grup.append(cur)
                cur = []
        if cur:
            grup.append(cur)
        self.fnt = font(self.d.get("font", R.g["font_ui"]), float(self.d.get("ukuran", 50)) * R.U)
        s = R.kepala_layar(self.mulai + 0.2)
        fx0, fy0, fx1, fy1 = s["wajah"]
        fw, fh = fx1 - fx0, fy1 - fy0
        lebar_wajah = max(fw, 0.5 * s["lebar"])
        kiri_maks = s["x"] - 0.85 * lebar_wajah
        kanan_min = s["x"] + 0.85 * lebar_wajah
        y0 = clamp(s["dagu"] + 0.1 * fh, 0.2 * R.H, 0.78 * R.H)
        sisi_cukup = kiri_maks > 0.3 * R.W and (R.W - kanan_min) > 0.3 * R.W
        rng = np.random.default_rng(int(self.mulai * 100) + 7)
        self.tata = []
        sisi_urut = ["kiri", "kanan", "tengah"] if sisi_cukup else ["tengah"]
        for gi, g in enumerate(grup):
            sisi = sisi_urut[gi % len(sisi_urut)]
            teks = [self.teks_bersih(k["w"]) for k in g]
            lebar = [self.fnt.getlength(w) for w in teks]
            sp = self.fnt.getlength(" ") * 1.15
            total = sum(lebar) + sp * (len(teks) - 1)
            if sisi == "kiri":
                x1 = kiri_maks
                x0 = max(0.05 * R.W, x1 - total)
                yb = y0 + 0.02 * R.H * (gi % 2)
            elif sisi == "kanan":
                x0 = kanan_min
                yb = y0 + 0.02 * R.H * ((gi + 1) % 2)
            else:
                x0 = clamp(s["x"] - total / 2, 0.05 * R.W, 0.95 * R.W - total)
                yb = y0 + 0.07 * R.H
                if not sisi_cukup:      # close-up: semua kelompok di tengah, jadi dua kelompok aktif diberi baris sendiri
                    yb += 0.055 * R.H * (gi % 2)
            sk = 1.0
            ruang = (kiri_maks - 0.05 * R.W) if sisi == "kiri" else (0.95 * R.W - x0)
            if total > ruang > 0:
                sk = max(0.6, ruang / total)
            pos, x = [], x0
            for w, lw, k in zip(teks, lebar, g):
                jit = float(rng.uniform(-0.012, 0.012)) * R.H
                pos.append((w, x, yb + jit, k["s"]))
                x += (lw + sp) * sk
            self.tata.append({"pos": pos, "sk": sk, "mulai": g[0]["s"]})
        for i, gp in enumerate(self.tata):  # paling banyak dua kelompok tampil bersamaan
            gp["hilang"] = self.tata[i + 2]["mulai"] if i + 2 < len(self.tata) else 1e9
        self.siap = True

    def teks_bersih(self, w):
        w = re.sub(r"[.,;:]+$", "", w)
        h = self.d.get("huruf", "asli")
        return w.lower() if h == "kecil" else w.upper() if h == "besar" else w

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        a_luar = 1 - e_in(self.fase(t)[1])
        for gp in self.tata:
            if t >= gp["hilang"] + 0.15:
                continue
            ah = 1 - clamp((t - gp["hilang"]) / 0.15)
            for w, x, y, tw in gp["pos"]:
                if t < tw:
                    continue
                p = e_out(clamp((t - tw) / 0.18))
                f = self.fnt if gp["sk"] == 1 else font(self.d.get("font", self.R.g["font_ui"]),
                                                        self.fnt.size * gp["sk"])
                gaya = self.d.get("gaya_teks", "polos")
                if gaya == "polos":
                    im, (ox, oy) = teks_im(w, f, self.d.get("warna", self.R.g["teks"]), bayang=0.55)
                else:
                    im, (ox, oy) = teks_gaya(w, f, self.d.get("warna", self.R.g["teks"]), gaya, self.R.g["aksen"])
                tempel(cv, im, x - ox, y - oy + (1 - p) * 0.02 * self.R.H, p * a_luar * ah)


class Kartu(Efek):
    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        cw = int((0.84 if R.portrait else 0.42) * R.W)
        pad = int(38 * U)
        ik = int(104 * U)
        fj = font(R.g["font_ui"], 50 * U)
        fs = font(R.g["font_ui"], 32 * U, tebal=False)
        judul, sub = d.get("judul", ""), d.get("sub", "")
        tw = cw - 2 * pad - ik - int(26 * U)
        jl = bungkus(judul, fj, tw)[:2] if judul else []
        sl = bungkus(sub, fs, tw)[:2] if sub else []
        hk = max(ik, int(len(jl) * 60 * U + len(sl) * 42 * U))
        body_h = 0
        gb = d.get("gambar")
        gbs = [gb] if isinstance(gb, str) else (gb or [])
        imgs = [muat_gambar(p) for p in gbs]
        for p, im in zip(gbs, imgs):
            if im is None:
                R.peringatan(f"kartu {self.mulai:.2f}: gambar tidak ditemukan: {p}")
        imgs = [im for im in imgs if im is not None]
        poin = d.get("poin") or []
        angka = d.get("angka")
        if len(imgs) == 1:
            body_h = int((cw - 2 * pad) * float(d.get("rasio_gambar", 0.56)))
        elif len(imgs) >= 2:
            body_h = int(cw * 0.5)
        elif poin:
            body_h = int(len(poin) * 74 * U)
        elif angka:
            body_h = int(150 * U)
        ch = pad + hk + (int(26 * U) + body_h if body_h else 0) + pad
        im, bp = kotak(cw, ch, int(36 * U), d.get("warna", R.g["kartu"]), R.g["kartu_garis"], max(1, int(2 * U)),
                       bayang=(0, int(18 * U), int(28 * U), "#00000088"))
        x0, y0 = bp + pad, bp + pad
        tempel(im, ikon_kotak(R, d.get("ikon", "bintang"), ik, self.idx), x0, y0 + (hk - ik) / 2)
        tx = x0 + ik + int(22 * U)
        ty = y0 + (hk - (len(jl) * 60 * U + len(sl) * 42 * U)) / 2
        dr = ImageDraw.Draw(im)
        for ln in jl:
            dr.text((tx, ty), ln, font=fj, fill=warna(R.g["teks"]))
            ty += 60 * U
        for ln in sl:
            dr.text((tx, ty), ln, font=fs, fill=warna(R.g["sub"]))
            ty += 42 * U
        by = y0 + hk + int(26 * U)
        bw = cw - 2 * pad
        if len(imgs) == 1:
            tempel(im, bulatkan(cover(imgs[0], bw, body_h), 22 * U), x0, by)
        elif len(imgs) >= 2:
            th = body_h
            tw_ = int(th * 0.62)
            gap = int(90 * U)
            xs = bp + (cw - (2 * tw_ + gap)) / 2
            labels = d.get("label") or []
            for k in range(2):
                th_im = bulatkan(cover(imgs[k], tw_, th), 20 * U)
                tempel(im, th_im, xs + k * (tw_ + gap), by)
                if k < len(labels):
                    pl = R.pil(labels[k], ukuran=24)
                    tempel(im, pl, xs + k * (tw_ + gap) + (tw_ - pl.width) / 2, by + th - pl.height - 10 * U)
            tempel(im, ikon("panah", int(48 * U), "#FFFFFFCC"), xs + tw_ + (gap - 48 * U) / 2, by + th / 2 - 24 * U)
        elif poin:
            fp = font(R.g["font_ui"], 37 * U)
            for k, p in enumerate(poin):
                yy = by + k * 74 * U
                tempel(im, ikon_kotak(R, {"ikon": "cek", "warna": [R.g["aksen"], R.g["aksen"]]}, int(40 * U)),
                       x0, yy + 6 * U)
                dr.text((x0 + 58 * U, yy + 6 * U), p, font=fp, fill=warna(R.g["teks"]))
        elif angka:
            fa = font(R.g["font_besar"], 130 * U)
            dr.text((bp + cw / 2, by + body_h / 2), str(angka), font=fa, fill=warna(R.g["aksen"]), anchor="mm")
        self.im = im
        pos = d.get("posisi", "atas" if R.portrait else "samping")
        s = R.kepala_layar(self.mulai)
        if pos == "tengah":
            self.cx, self.cy = R.W / 2, R.H * 0.42
        elif pos == "bawah":
            self.cx, self.cy = R.W / 2, R.H * 0.8 - ch / 2
        elif pos == "samping":
            self.cx = R.W * (0.74 if s["x"] < R.W / 2 else 0.26)
            self.cy = R.H * 0.45
        else:
            self.cx, self.cy = R.W / 2, R.H * 0.045 + ch / 2
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        pin, pout = self.fase(t)
        sk = lerp(0.86, 1.0, e_back(pin)) * lerp(1, 0.94, e_in(pout))
        a = clamp(pin * 2.5) * (1 - e_in(pout))
        tempel_tengah(cv, self.im, self.cx, self.cy + (1 - e_out(pin)) * 40 * self.R.U, a, sk)


class Logo(Efek):
    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        s_ = int(float(d.get("ukuran", 0.17)) * (R.W if R.portrait else R.H))
        im, bp = kotak(s_, s_, int(s_ * 0.24), d.get("latar", "#0E0E10"), "#FFFFFF24", max(1, int(2 * U)),
                       bayang=(0, int(10 * U), int(18 * U), "#00000099"))
        g = muat_gambar(d.get("gambar"))
        teks = d.get("teks")
        lab = d.get("label_dalam")
        area = s_ * (0.62 if not lab else 0.5)
        if g is not None:
            g.thumbnail((int(area), int(area)), Image.LANCZOS)
            tempel(im, g, bp + (s_ - g.width) / 2, bp + (s_ - g.height) / 2 - (s_ * 0.08 if lab else 0))
        elif teks:
            f = font(R.g["font_ui"], s_ * (0.42 if len(teks) <= 2 else 0.2))
            ImageDraw.Draw(im).text((bp + s_ / 2, bp + s_ / 2 - (s_ * 0.08 if lab else 0)), teks, font=f,
                                    fill=warna("#FFFFFF"), anchor="mm")
        else:
            R.peringatan(f"logo {self.mulai:.2f}: tidak ada gambar/teks")
        if lab:
            f = font(R.g["font_ui"], s_ * 0.12)
            ImageDraw.Draw(im).text((bp + s_ / 2, bp + s_ * 0.8), lab, font=f, fill=warna("#FFFFFF"), anchor="mm")
        self.im = im
        self.label = R.pil(d["label"], ukuran=34) if d.get("label") else None
        s = R.kepala_layar(self.mulai + 0.1)
        pos = d.get("posisi", "atas_kepala")
        if pos == "atas_kepala":
            cy = s["atas"] - 0.02 * R.H - s_ / 2
            cy = max(cy, 0.035 * R.H + s_ / 2)
            self.cx, self.cy = clamp(s["x"], 0.2 * R.W, 0.8 * R.W), cy
        elif pos == "tengah":
            self.cx, self.cy = R.W / 2, R.H * 0.42
        else:
            self.cx, self.cy = R.W / 2, R.H * 0.05 + s_ / 2
        self.siap = True

    def area(self):
        h2 = self.im.height / 2
        bawah = self.cy + h2 + (self.label.height * 1.1 if self.label is not None else 0)
        return (self.cx - self.im.width / 2, self.cy - h2, self.cx + self.im.width / 2, bawah)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        pin, pout = self.fase(t)
        sk = e_back(pin, 2.2) * lerp(1, 0.6, e_in(pout))
        a = clamp(pin * 3) * (1 - e_in(pout))
        tempel_tengah(cv, self.im, self.cx, self.cy, a, max(0.01, sk), putar=lerp(-10, 0, e_out(pin)))
        if self.label is not None:
            p2 = clamp((t - self.mulai - 0.15) / 0.25)
            tempel_tengah(cv, self.label, self.cx, self.cy + self.im.height * 0.5 + self.label.height * 0.4,
                          e_out(p2) * (1 - e_in(pout)), 0.9 + 0.1 * e_out(p2))


class JudulCarousel(Efek):
    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        x0 = 0.07 * R.W
        lg = int(110 * U)
        ga = muat_gambar(d.get("logo"))
        badge, bp = kotak(lg, lg, int(lg * 0.24), "#0E0E10", "#FFFFFF24", 2)
        if ga is not None:
            ga.thumbnail((int(lg * 0.66), int(lg * 0.66)), Image.LANCZOS)
            tempel(badge, ga, (badge.width - ga.width) / 2, (badge.height - ga.height) / 2)
        elif d.get("logo"):
            f = font(R.g["font_ui"], lg * 0.4)
            ImageDraw.Draw(badge).text((badge.width / 2, badge.height / 2), str(d["logo"])[:2], font=f,
                                       fill=warna("#FFFFFF"), anchor="mm")
        else:
            badge = None
        fa = font(R.g["font_ui"], 40 * U)
        fj = font(R.g["font_ui"], 74 * U)
        tx = (lg + 26 * U) if badge is not None else 0
        jl = bungkus(d.get("judul", ""), fj, R.W - 2 * x0 - tx)[:2]
        h = int(max(lg, 48 * U + len(jl) * 84 * U))
        blok = Image.new("RGBA", (int(R.W - x0), h + int(20 * U)), (0, 0, 0, 0))
        if badge is not None:
            tempel(blok, badge, 0, (h - lg) / 2)
        yy = (h - (48 * U + len(jl) * 84 * U)) / 2
        if d.get("atas"):
            im, (ox, oy) = teks_im(d["atas"], fa, "#FFFFFFD0", bayang=0.4)
            tempel(blok, im, tx - ox, yy + 40 * U - oy)
        yy += 48 * U
        for ln in jl:
            im, (ox, oy) = teks_im(ln, fj, R.g["teks"], bayang=0.45)
            tempel(blok, im, tx - ox, yy + 72 * U - oy)
            yy += 84 * U
        self.blok = blok
        self.bx = x0
        self.by = float(d.get("y", 0.33 if R.portrait else 0.2)) * R.H
        cw, ch = int((0.5 if R.portrait else 0.3) * R.W), int((0.36 if R.portrait else 0.2) * R.W)
        self.kartu = []
        for k, it in enumerate(d.get("item", [])):
            im, bp2 = kotak(cw, ch, int(30 * U), R.g["kartu"], R.g["kartu_garis"], 2,
                            bayang=(0, int(12 * U), int(20 * U), "#00000080"))
            p = int(24 * U)
            s_ = int(56 * U)
            tempel(im, ikon_kotak(R, it.get("ikon", it.get("judul", "?")), s_, k), bp2 + p, bp2 + p)
            dr = ImageDraw.Draw(im)
            dr.text((bp2 + p + s_ + 16 * U, bp2 + p + 2 * U), it.get("judul", ""),
                    font=font(R.g["font_ui"], 30 * U), fill=warna("#FFFFFF"))
            if it.get("sub"):
                dr.text((bp2 + p + s_ + 16 * U, bp2 + p + 38 * U), it["sub"],
                        font=font(R.g["font_ui"], 22 * U, False), fill=warna(R.g["sub"]))
            gi = muat_gambar(it.get("gambar"))
            gy = bp2 + p + s_ + 18 * U
            gh = ch - (gy - bp2) - p
            if gi is not None and gh > 20:
                tempel(im, bulatkan(cover(gi, cw - 2 * p, gh), 16 * U), bp2 + p, gy)
            elif gh > 20:
                gw = int(cw - 2 * p)
                col = R.g["ikon"][k % len(R.g["ikon"])]
                pl = gradien(gw, int(gh), col[0] + "55", col[1] + "22", r=int(16 * U))
                tempel(pl, ikon(it.get("ikon", "bintang"), int(gh * 0.5), "#FFFFFFAA"), (gw - gh * 0.5) / 2,
                       gh * 0.25)
                tempel(im, pl, bp2 + p, gy)
            self.kartu.append((im, bp2))
        self.cw, self.gap = cw, int(26 * U)
        self.ky = self.by + blok.height + 0.02 * R.H
        self.ch = ch
        self.siap = True

    def area(self):
        return (0, self.by, self.R.W, self.ky + (self.ch if self.kartu else 0) + 0.01 * self.R.H)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        pin, pout = self.fase(t)
        a_out = 1 - e_in(pout)
        tempel(cv, self.blok, self.bx - (1 - e_out(pin)) * 0.06 * R.W, self.by, clamp(pin * 2) * a_out)
        geser = 0.07 * R.W * (t - self.mulai)
        for k, (im, bp) in enumerate(self.kartu):
            pk = e_out(clamp((t - self.mulai - 0.1 - 0.09 * k) / 0.4))
            x = self.bx + k * (self.cw + self.gap) - geser + (1 - pk) * 0.4 * R.W - bp
            tempel(cv, im, x, self.ky - bp, pk * a_out)


class Kolase(Efek):
    def siapkan(self, t):
        R, d = self.R, self.d
        items = d.get("item") or [{"pembicara": "asli"}, {"pembicara": "hitam_putih"}, {"pembicara": "hangat"}]
        n = len(items)
        h = int(float(d.get("tinggi", 0.3 if R.portrait else 0.55)) * R.H)
        a, b = (int(x) for x in str(d.get("rasio", "9:16")).split(":"))
        w = int(h * a / b)
        if n * w * 0.92 > R.W * 0.96:
            w = int(R.W * 0.96 / (n * 0.92))
            h = int(w * b / a)
        self.w, self.h = w, h
        self.items = items
        self.vid = {}
        cy = (0.06 * R.H + h / 2) if d.get("posisi", "atas") == "atas" else R.H * 0.45
        lebar_total = n * w * 0.92
        self.pos = []
        for k in range(n):
            cx = R.W / 2 - lebar_total / 2 + w * 0.46 + k * w * 0.92
            dy = [0.015, -0.01, 0.02, 0.0][k % 4] * R.H
            rot = [-3.5, 1.5, 4.0, -2.0][k % 4] if n > 1 else 0
            self.pos.append((cx, cy + dy, rot))
        self.siap = True

    def area(self):
        return (min(p[0] for p in self.pos) - self.w * 0.6, min(p[1] for p in self.pos) - self.h * 0.6,
                max(p[0] for p in self.pos) + self.w * 0.6, max(p[1] for p in self.pos) + self.h * 0.6)

    def isi(self, it, t, k):
        R = self.R
        w, h = self.w, self.h
        if it.get("gambar"):
            g = muat_gambar(it["gambar"])
            im = cover(g, w, h) if g else Image.new("RGBA", (w, h), (40, 40, 40, 255))
        elif it.get("video"):
            v = self.vid.get(k) or VideoAset(it["video"], w, h, R.fps)
            self.vid[k] = v
            im = v.get(t - self.mulai).copy()
        else:
            s = R.subjek.di(t)
            fy = clamp(((s["atas"] + s["dagu"]) / 2) / R.H, 0, 1)
            im = cover(R.frame_src, w, h, s["x"] / R.W, min(fy + 0.12, 1)).convert("RGBA")
            im = R.grade_im(im, it.get("pembicara", "asli"), 1.0)
        if it.get("label"):
            pl = R.pil(it["label"], ukuran=26)
            tempel(im, pl, (w - pl.width) / 2, h * 0.62)
        return bulatkan(im, 18 * R.U)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        pin, pout = self.fase(t)
        for k, (it, (cx, cy, rot)) in enumerate(zip(self.items, self.pos)):
            pk = clamp((t - self.mulai - 0.12 * k) / max(0.2, self.masuk))
            if pk <= 0:
                continue
            im = self.isi(it, t, k)
            bord, bp = kotak(im.width + 12 * R.U, im.height + 12 * R.U, 24 * R.U, "#FFFFFF", None, 0,
                             bayang=(0, int(14 * R.U), int(22 * R.U), "#00000099"))
            tempel(bord, im, bp + 6 * R.U, bp + 6 * R.U)
            sk = lerp(0.7, 1, e_back(pk)) * lerp(1, 0.9, e_in(pout))
            tempel_tengah(cv, bord, cx, cy + (1 - e_out(pk)) * 0.05 * R.H, clamp(pk * 2.5) * (1 - e_in(pout)),
                          sk, rot)


class Broll(Efek):
    def siapkan(self, t):
        R, d = self.R, self.d
        self.img = muat_gambar(d.get("gambar"))
        self.vid = VideoAset(d["video"], R.W, R.H, R.fps) if d.get("video") else None
        if self.img is None and self.vid is None:
            R.peringatan(f"broll {self.mulai:.2f}: berkas gambar/video tidak ditemukan")
        self.label = R.pil(d["label"], ukuran=30) if d.get("label") else None
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        pin, pout = self.fase(t)
        a = clamp(pin * 1.5) * (1 - e_in(pout))
        if self.vid is not None:
            im = self.vid.get(t - self.mulai)
        elif self.img is not None:
            im = self.img
        else:
            return
        g = self.d.get("gerak", "zoom_in")
        p = clamp((t - self.mulai) / max(0.1, self.selesai - self.mulai))
        z = {"zoom_in": lerp(1.0, 1.08, p), "zoom_out": lerp(1.08, 1.0, p)}.get(g, 1.0)
        z *= lerp(1.12, 1.0, e_out(pin))
        bw, bh = R.W / z, R.H / z
        fx = lerp(0.45, 0.55, p) if g == "geser" else 0.5
        base = cover(im, int(R.W * 1.0), int(R.H * 1.0), fx, 0.5) if (im.size != (R.W, R.H)) else im
        if z != 1.0:
            x0, y0 = (R.W - bw) / 2, (R.H - bh) / 2
            base = base.resize((R.W, R.H), Image.BICUBIC, box=(x0, y0, x0 + bw, y0 + bh))
        if self.d.get("tekstur"):
            base = R.grade_im(base, self.d["tekstur"], float(self.d.get("intensitas", 1.0)))
        tempel(cv, base.convert("RGBA"), 0, 0, a)
        if self.label is not None:
            tempel(cv, self.label, 0.06 * R.W, 0.06 * R.H, a)


class Grade(Efek):
    def kuat(self, t):
        return self.nilai(t) * float(self.d.get("intensitas", 1.0))


class Layout(Efek):
    """split dan bingkai: memindahkan pembicara ke kotak lain + latar/panel."""

    def siapkan(self, t):
        R, d = self.R, self.d
        if self.jenis == "split":
            rasio = float(d.get("rasio", 0.5))
            di = d.get("panel_di", "atas" if R.portrait else "kanan")
            if di == "atas":
                self.panel = (0, 0, R.W, int(R.H * rasio))
                self.speaker = (0, int(R.H * rasio), R.W, R.H - int(R.H * rasio))
            elif di == "bawah":
                self.speaker = (0, 0, R.W, R.H - int(R.H * rasio))
                self.panel = (0, R.H - int(R.H * rasio), R.W, int(R.H * rasio))
            elif di == "kiri":
                self.panel = (0, 0, int(R.W * rasio), R.H)
                self.speaker = (int(R.W * rasio), 0, R.W - int(R.W * rasio), R.H)
            else:
                self.speaker = (0, 0, R.W - int(R.W * rasio), R.H)
                self.panel = (R.W - int(R.W * rasio), 0, int(R.W * rasio), R.H)
            self.di = di
            self.panel_spec = d.get("panel", {})
            self.vid = None
            self.panel_cache = None
        else:
            mx, mt, mb = 0.14 * R.W, 0.1 * R.H, 0.15 * R.H
            if not R.portrait:
                mx, mt, mb = 0.18 * R.W, 0.1 * R.H, 0.1 * R.H
            self.speaker = (int(mx), int(mt), int(R.W - 2 * mx), int(R.H - mt - mb))
            self.kertas = R.kertas()
            rng = np.random.default_rng(int(self.mulai * 10) + 3)
            self.panah = []
            x, y, w, h = self.speaker
            titik = [(x - 0.11 * R.W, y + 0.1 * h, 1), (x + w + 0.11 * R.W, y + 0.22 * h, -1),
                     (x - 0.11 * R.W, y + 0.62 * h, 1), (x + w + 0.11 * R.W, y + 0.74 * h, -1),
                     (x + 0.22 * w, y - 0.07 * R.H, 0), (x + 0.78 * w, y + h + 0.11 * R.H, 0)]
            for k, (px, py, arah) in enumerate(titik[:int(d.get("panah", 6))]):
                self.panah.append((px, py, arah, float(rng.uniform(-0.3, 0.3))))
        self.siap = True

    def progres(self, t):
        pin, pout = self.fase(t)
        return e_io(pin) * (1 - e_io(pout))

    # ---- panel split
    def gambar_panel(self, cv, t, p):
        R, U = self.R, self.R.U
        px, py, pw, ph = self.panel
        geser = (1 - p)
        if self.di == "atas":
            oy, ox = -geser * ph, 0
        elif self.di == "bawah":
            oy, ox = geser * ph, 0
        elif self.di == "kiri":
            ox, oy = -geser * pw, 0
        else:
            ox, oy = geser * pw, 0
        sp = self.panel_spec
        jenis = sp.get("jenis") or ("video" if sp.get("video") else "gambar" if sp.get("gambar") else
                                    "langkah" if sp.get("item") else "kartu_judul" if sp.get("judul") else "warna")
        if jenis == "video":
            if self.vid is None:
                self.vid = VideoAset(sp["video"], pw, ph, R.fps)
            im = self.vid.get(t - self.mulai + float(sp.get("mulai_dari", 0)))
        elif jenis == "gambar":
            if self.panel_cache is None:
                g = muat_gambar(sp["gambar"])
                self.panel_cache = cover(g, pw, ph) if g else Image.new("RGBA", (pw, ph), warna(R.g["krem"]))
            im = self.panel_cache
        elif jenis == "langkah":
            im = self.panel_langkah(t, pw, ph)
        elif jenis == "kartu_judul":
            im = self.panel_kartu_judul(t, pw, ph)
        else:
            im = Image.new("RGBA", (pw, ph), warna(sp.get("warna", R.g["krem"])))
        tempel(cv, im, px + ox, py + oy)
        # garis pemisah tipis
        if self.di in ("atas", "bawah"):
            yy = (py + ph if self.di == "atas" else py) + oy
            ImageDraw.Draw(cv).line([(0, yy), (R.W, yy)], fill=(0, 0, 0, 160), width=max(1, int(3 * U)))

    def panel_langkah(self, t, pw, ph):
        R, U, sp = self.R, self.R.U, self.panel_spec
        if self.panel_cache is None:
            self.langkah_t = R.waktu_item(sp.get("item", []), self.mulai + 0.5, self.selesai)
            self.panel_cache = True
        im = Image.new("RGBA", (pw, ph), warna(sp.get("warna", R.g["krem"])))
        dr = ImageDraw.Draw(im)
        pad = 0.08 * pw
        items = sp.get("item", [])
        n = max(1, len(items))
        # ukuran relatif terhadap panel, lalu blok konten dipusatkan vertikal
        fl = font(R.g["font_ui"], 0.03 * pw)
        lh_lab = 0.055 * pw if sp.get("label") else 0
        fj = font(R.g["font_judul"], 0.085 * pw)
        jl = bungkus(sp.get("judul", "").upper(), fj, pw - 2 * pad)[:2] if sp.get("judul") else []
        lh_j = fj.size * 1.12
        bh = 0.12 * pw
        gap = bh * 0.55
        tinggi = lambda bh_: (lh_lab + 0.03 * pw if lh_lab else 0) + len(jl) * lh_j + \
            (0.04 * pw if jl else 0) + n * bh_ + (n - 1) * bh_ * 0.55  # noqa: E731
        if tinggi(bh) > ph * 0.86:
            bh = max(0.05 * pw, bh * (ph * 0.86 - (tinggi(0) or 0)) / max(1, tinggi(bh) - tinggi(0)))
            gap = bh * 0.55
        y = max(0.06 * ph, (ph - tinggi(bh)) / 2)
        if sp.get("label"):
            tw = fl.getlength(sp["label"].upper())
            dr.rectangle([pad, y, pad + tw + 0.04 * pw, y + lh_lab], fill=warna(R.g["label_hijau"]),
                         outline=warna(R.g["tinta"]), width=max(1, int(2.5 * U)))
            dr.text((pad + 0.02 * pw, y + lh_lab / 2), sp["label"].upper(), font=fl, fill=warna(R.g["tinta"]),
                    anchor="lm")
            y += lh_lab + 0.03 * pw
        for ln in jl:
            dr.text((pad, y), ln, font=fj, fill=warna(R.g["tinta"]))
            y += lh_j
        if jl:
            y += 0.04 * pw
        fi = font(R.g["font_ui"], bh * 0.38)
        fn_ = font(R.g["font_ui"], bh * 0.32)
        aktif = -1
        for k, it in enumerate(items):
            if t >= self.langkah_t[k]:
                aktif = k
        for k, it in enumerate(items):
            tk = self.langkah_t[k]
            if t < tk:
                break
            pk = e_out(clamp((t - tk) / 0.28))
            ox = (1 - pk) * -0.08 * pw
            x0, y0 = pad + ox, y + k * (bh + gap)
            x1 = pw - pad + ox
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            sh = 7 * U
            dl.rectangle([x0 + sh, y0 + sh, x1 + sh, y0 + bh + sh], fill=warna(R.g["tinta"]))
            isi = R.g["aksen"] if (k == aktif and sp.get("sorot_terakhir", True)) else "#FFFFFF"
            dl.rectangle([x0, y0, x1, y0 + bh], fill=warna(isi), outline=warna(R.g["tinta"]),
                         width=max(2, int(3.5 * U)))
            tg = R.g["tag"][k % len(R.g["tag"])]
            tx0 = x0 + 0.25 * bh
            dl.rectangle([tx0, y0 + 0.24 * bh, tx0 + 0.78 * bh, y0 + 0.76 * bh], fill=warna(tg),
                         outline=warna(R.g["tinta"]), width=max(1, int(2.5 * U)))
            dl.text((tx0 + 0.39 * bh, y0 + 0.5 * bh), f"{k + 1:02d}", font=fn_, fill=warna(R.g["tinta"]), anchor="mm")
            teks = it.get("teks", "") if isinstance(it, dict) else str(it)
            dl.text((tx0 + 1.0 * bh, y0 + 0.5 * bh), teks.upper(), font=fi, fill=warna(R.g["tinta"]), anchor="lm")
            if k + 1 < len(items) and t >= self.langkah_t[k + 1] - 0.15:
                ax = x0 + 0.62 * bh
                dl.line([(ax, y0 + bh + 2 * U), (ax, y0 + bh + gap - 8 * U)], fill=warna(R.g["tinta"]),
                        width=max(2, int(3 * U)))
                dl.polygon([(ax - 9 * U, y0 + bh + gap - 16 * U), (ax + 9 * U, y0 + bh + gap - 16 * U),
                            (ax, y0 + bh + gap - 4 * U)], fill=warna(R.g["tinta"]))
            im.alpha_composite(set_alpha(lay, clamp(pk * 1.5)))
        return im

    def panel_kartu_judul(self, t, pw, ph):
        R, U, sp = self.R, self.R.U, self.panel_spec
        im = Image.new("RGBA", (pw, ph), warna(sp.get("warna", "#0B0B0B")))
        dr = ImageDraw.Draw(im)
        m = 0.07 * min(pw, ph * 1.2)
        x0, y0, x1, y1 = m, m, pw - m, ph - m
        dr.rectangle([x0 + 10 * U, y0 + 10 * U, x1 + 10 * U, y1 + 10 * U], outline=warna("#FFFFFF"),
                     width=max(1, int(3 * U)))
        dr.rectangle([x0, y0, x1, y1], fill=warna(sp.get("warna", "#0B0B0B")), outline=warna("#FFFFFF"),
                     width=max(2, int(5 * U)))
        pad = 0.08 * (x1 - x0)
        yy = y0 + pad
        lg = muat_gambar(sp.get("logo"))
        if lg is not None:
            b, bp = kotak(70 * U, 70 * U, 16 * U, "#1C1C1E")
            lg.thumbnail((int(48 * U), int(48 * U)), Image.LANCZOS)
            tempel(b, lg, (b.width - lg.width) / 2, (b.height - lg.height) / 2)
            tempel(im, b, x0 + pad, yy)
            yy += 90 * U
        if sp.get("label"):
            f = font(R.g["font_ui"], 26 * U)
            tw = f.getlength(sp["label"].upper())
            dr.rectangle([x0 + pad + 5 * U, yy + 5 * U, x0 + pad + tw + 38 * U, yy + 51 * U], fill=warna("#FFFFFF"))
            dr.rectangle([x0 + pad, yy, x0 + pad + tw + 33 * U, yy + 46 * U], fill=warna("#0B0B0B"),
                         outline=warna("#FFFFFF"), width=max(1, int(3 * U)))
            dr.text((x0 + pad + 17 * U, yy + 23 * U), sp["label"].upper(), font=f, fill=warna("#FFFFFF"), anchor="lm")
            yy += 70 * U
        sisa = (y1 - pad) - yy
        lebar_isi = (x1 - x0) - 2 * pad
        ukuran = float(sp["ukuran"]) * U if sp.get("ukuran") else 0.13 * pw
        while True:  # judul sebesar mungkin: maksimal 3 baris dan muat di sisa tinggi
            fj = font(R.g["font_judul"], ukuran)
            baris = bungkus(sp.get("judul", "").upper(), fj, lebar_isi)
            lh = fj.size * 1.02
            lebar_maks = max(fj.getlength(b) for b in baris) if baris else 0
            if (len(baris) <= 3 and len(baris) * lh <= sisa and lebar_maks <= lebar_isi) or ukuran < 20 * U:
                break
            ukuran *= 0.93
        yb = max(yy, y1 - pad - len(baris) * lh)
        for k, ln in enumerate(baris):
            pk = e_out(clamp((t - self.mulai - 0.25 - 0.12 * k) / 0.3))
            if pk <= 0:
                continue
            ti, (ox, oy) = teks_im(ln, fj, "#FFFFFF", bayang=0)
            tempel(im, ti, x0 + pad - ox, yb + k * lh + (1 - pk) * 20 * U - (oy - fj.getmetrics()[0]), pk)
        return im

    # ---- bingkai doodle
    def gambar_bingkai_bawah(self, cv, t, p):
        tempel(cv, self.kertas, 0, 0, clamp(p * 1.4))
        R = self.R
        x, y, w, h = self.speaker
        # strip kertas warna di kiri dan kanan
        for k, (sx, col) in enumerate([(x - 0.065 * R.W, R.g["strip"][0]), (x + w + 0.02 * R.W, R.g["strip"][1])]):
            st = Image.new("RGBA", (int(0.05 * R.W), int(h * 1.05)), warna(col))
            tempel(cv, st, sx, y - 0.02 * h + (1 - e_out(p)) * (0.3 * R.H) * (1 if k else -1), clamp(p * 1.5) * 0.92)

    def gambar_bingkai_atas(self, cv, t, p):
        R, U = self.R, self.R.U
        if p <= 0.01:
            return
        x, y, w, h = self.speaker
        dr = ImageDraw.Draw(cv)
        a = int(255 * clamp((p - 0.5) * 2))
        if a > 0:
            m = 0.012 * R.W
            tinta = warna(R.g["tinta"], a / 255)
            dr.rectangle([x - m, y - m, x + w + m, y + h + m], outline=tinta, width=max(1, int(2.5 * U)))
            hs = 13 * U
            for hx in (x - m, x + w / 2, x + w + m):
                for hy in (y - m, y + h / 2, y + h + m):
                    if hx == x + w / 2 and hy == y + h / 2:
                        continue
                    dr.rectangle([hx - hs, hy - hs, hx + hs, hy + hs], fill=warna("#FFFFFF", a / 255), outline=tinta,
                                 width=max(1, int(2.5 * U)))
        # panah doodle digambar bertahap
        for k, (px, py, arah, jit) in enumerate(self.panah):
            pk = clamp((t - self.mulai - 0.35 - 0.08 * k) / 0.3) * (1 - e_in(self.fase(t)[1]))
            if pk <= 0:
                continue
            if arah == 0:
                tx, ty = px + 0.04 * R.W * (1 if jit > 0 else -1), py + (0.06 * R.H if py < y else -0.07 * R.H)
            else:
                tx, ty = (x - 0.015 * R.W if arah == 1 else x + w + 0.015 * R.W), py + 0.03 * R.H
            pts = []
            for i in range(17):
                f = i / 16 * pk
                bx = lerp(px, tx, f) + math.sin(f * math.pi) * 0.035 * R.W * (0.5 + jit)
                by = lerp(py, ty, f) - math.sin(f * math.pi) * 0.025 * R.H
                pts.append((bx, by))
            tb = max(3, int(7 * U))
            dr.line(pts, fill=warna("#2A2622"), width=tb, joint="curve")
            if pk > 0.9:
                (ax, ay), (bx2, by2) = pts[-3], pts[-1]
                ang = math.atan2(by2 - ay, bx2 - ax)
                L = 34 * U
                for s in (-0.55, 0.55):
                    dr.line([(bx2, by2), (bx2 - L * math.cos(ang + s), by2 - L * math.sin(ang + s))],
                            fill=warna("#2A2622"), width=tb)
        st = self.d.get("stempel")
        if st:
            ps = e_back(clamp((t - self.mulai - 0.3) / 0.3))
            if ps > 0:
                f = font(R.g["font_stempel"], 92 * U)
                tw = f.getlength(st.upper())
                lb, bp = kotak(tw + 40 * U, 120 * U, 4 * U, "#F4ECDD", "#2A2622", max(1, int(3 * U)),
                               bayang=(4 * U, 6 * U, 6 * U, "#00000066"))
                ImageDraw.Draw(lb).text((bp + (tw + 40 * U) / 2, bp + 60 * U), st.upper(), font=f,
                                        fill=warna("#2A2622"), anchor="mm")
                tempel_tengah(cv, lb, x + 0.25 * w, y + 0.02 * h, clamp(ps) * (1 - e_in(self.fase(t)[1])),
                              lerp(1.4, 1, ps), -4)


def normal_item(items):
    return [dict(it) if isinstance(it, dict) else {"teks": str(it)} for it in (items or [])]


def warna_teks_di(latar, aksen):
    """Warna teks yang terbaca di atas warna latar."""
    if not terang(latar):
        return "#FFFFFF"
    return aksen if not terang(aksen) else "#111111"


class Sisipan(Efek):
    """Sisipan layar penuh tipografi: latar kertas/putih/gelap/warna/blur + objek, ikon, atau panel layar."""
    PERAN = {"kecil": 46, "besar": 104, "angka": 300, "skrip": 96}

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        self.latar = d.get("latar", R.g.get("latar_sisipan", "kertas"))
        self.wl = d.get("warna_latar", "#111111")
        self.terang = self.latar in ("kertas", "grid", "putih") or (self.latar == "warna" and terang(self.wl))
        baris = d.get("baris") or [{"teks": d.get("teks", ""), "peran": "besar"}]
        rows = []
        for i, b in enumerate(baris):
            if not isinstance(b, dict):
                b = {"teks": str(b), "peran": "kecil" if (i == 0 and len(baris) > 1) else "besar"}
            b = dict(b)
            peran = b.setdefault("peran", "besar")
            px = float(b.get("ukuran", self.PERAN.get(peran, 104))) * U
            fn, tebal = {"kecil": (R.g["font_ui"], False), "angka": (d.get("font_angka", R.g["font_besar"]), True),
                         "skrip": (R.g["font_tangan"], True)}.get(peran, (d.get("font", R.g["font_kunci"]), True))
            f = font(fn, px, tebal)
            while f.getlength(b["teks"]) > 0.86 * R.W and px > 20 * U:
                px *= 0.92
                f = font(fn, px, tebal)
            b["_f"] = f
            gelap_teks = "#1C1C1C" if self.terang else "#FFFFFFDD"
            if peran in ("kecil", "skrip"):
                b.setdefault("gaya_teks", "polos")
                b.setdefault("warna", gelap_teks)
            elif peran == "angka":
                b.setdefault("gaya_teks", d.get("gaya_angka", "timbul"))
                b.setdefault("warna", R.g["aksen"])
            else:
                b.setdefault("gaya_teks", d.get("gaya_teks") or ("pita" if self.terang else "timbul"))
                b.setdefault("warna", "#FFFFFF" if b["gaya_teks"] == "pita" else R.g["aksen"])
            rows.append(b)
        tok = [w for b in rows for w in b["teks"].split()]
        ts = [float(x) for x in d["muncul"]] if d.get("muncul") and len(d["muncul"]) >= len(tok) else \
            R.cocokkan(tok, self.mulai, self.selesai)
        i = 0
        for b in rows:
            n = len(b["teks"].split())
            b["_ts"] = ts[i:i + n] or [self.mulai]
            i += n
        self.media = None
        if d.get("gambar"):
            g = muat_gambar(d["gambar"])
            if g is None:
                R.peringatan(f"sisipan {self.mulai:.2f}: gambar tidak ditemukan: {d['gambar']}")
            else:
                g.thumbnail((int(0.72 * R.W), int(float(d.get("tinggi_gambar", 0.24)) * R.H)), Image.LANCZOS)
                self.media = ("gambar", g)
        elif d.get("panel"):
            pw = int(0.86 * R.W)
            if os.path.splitext(d["panel"])[1].lower() in (".mp4", ".mov", ".mkv", ".webm"):
                ph = int(pw * 0.62)
                self.media = ("video", VideoAset(d["panel"], pw, ph, R.fps), pw, ph)
                self.vid = self.media[1]
            else:
                g = muat_gambar(d["panel"])
                if g is None:
                    R.peringatan(f"sisipan {self.mulai:.2f}: panel tidak ditemukan: {d['panel']}")
                else:
                    ph = int(clamp(pw * g.height / g.width, 0.25 * R.H, 0.55 * R.H))
                    self.media = ("panel", bulatkan(cover(g, pw, ph), 26 * U))
        elif d.get("ikon"):
            self.media = ("ikon", ikon_kotak(R, {"ikon": d["ikon"], "warna": [R.g["aksen"], gelapkan(R.g["aksen"], 0.7)]},
                                              int(0.13 * R.W)))
        mh = 0
        if self.media:
            mh = self.media[3] if self.media[0] == "video" else self.media[1].height
        gap = 0.022 * R.H
        caps = [tinggi_kapital(b["_f"])[0] for b in rows]
        total = mh + (0.035 * R.H if mh and rows else 0) + sum(caps) + gap * max(0, len(rows) - 1)
        top = float(d.get("y", 0.47)) * R.H - total / 2
        self.my = top
        y = top + mh + (0.035 * R.H if mh and rows else 0)
        for b, c in zip(rows, caps):
            y += c
            b["_base"] = y
            y += gap
        self.rows = rows
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        pin, pout = self.fase(t)
        a = clamp(pin) * (1 - pout)
        bg = R.latar_im(self.latar, self.wl, cv)
        lay = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
        if self.media:
            pm = e_back(clamp((t - self.mulai) / 0.35))
            mj = self.media[0]
            im = self.media[1].get(t - self.mulai) if mj == "video" else self.media[1]
            if mj == "video":
                im = bulatkan(im, 26 * R.U)
            if mj in ("video", "panel"):
                sh, bp = kotak(im.width, im.height, 26 * R.U, "#000000", None, 0,
                               bayang=(0, int(18 * R.U), int(30 * R.U), "#00000070"))
                sh.alpha_composite(im, (bp, bp))
                im = sh
            ayun = math.sin((t - self.mulai) * 2.2) * 0.006 * R.H if mj == "gambar" else 0
            tempel_tengah(lay, im, R.W / 2, self.my + (self.media[3] if mj == "video" else self.media[1].height) / 2
                          + ayun, clamp(pm * 2), lerp(0.88, 1.0, pm))
        for b in self.rows:
            f = b["_f"]
            ws = b["teks"].split()
            sp = f.getlength(" ") * (1.6 if b["peran"] == "kecil" else 0.9)
            lw = [f.getlength(w) for w in ws]
            x = R.W / 2 - (sum(lw) + sp * (len(ws) - 1)) / 2
            anim = b.get("animasi", self.d.get("animasi", "naik" if b["peran"] == "kecil" else "pop"))
            for w, wl_, tw in zip(ws, lw, b["_ts"] + [b["_ts"][-1]] * len(ws)):
                gambar_kata(lay, w, f, x, b["_base"], t, tw, 1.0, b["warna"], b["gaya_teks"], anim, 1.25,
                            aksen=R.g["aksen"])
                x += wl_ + sp
        dorong = float(self.d.get("dorong", 0.04)) * clamp((t - self.mulai) / max(0.2, self.selesai - self.mulai))
        if dorong > 0.002:
            sk = 1 + dorong
            bw, bh = R.W / sk, R.H / sk
            lay = lay.resize((R.W, R.H), Image.BICUBIC, box=((R.W - bw) / 2, (R.H - bh) / 2,
                                                             (R.W + bw) / 2, (R.H + bh) / 2))
        comp = bg.copy()
        comp.alpha_composite(lay)
        tempel(cv, comp, 0, 0, a)


class LayarKata(Efek):
    """Kartu layar penuh satu kata/frasa, berganti tepat saat kata diucapkan; warna latar bergantian."""

    def siapkan(self, t):
        R, d = self.R, self.d
        if d.get("teks"):
            kartu = [c.strip() for c in str(d["teks"]).split("|") if c.strip()]
            tok = [w for c in kartu for w in c.split()]
            ts_all = R.cocokkan(tok, self.mulai, self.selesai)
            ts, i = [], 0
            for c in kartu:
                ts.append(ts_all[i])
                i += len(c.split())
        else:
            ks = [k for k in R.kata if self.mulai - 0.05 <= k["s"] < self.selesai - 0.05]
            kartu = [re.sub(r"[.,;:!?]+$", "", k["w"]) for k in ks]
            ts = [k["s"] for k in ks]
        if not kartu:
            kartu, ts = [""], [self.mulai]
        self.ts = self.item_t = ts
        lt = d.get("latar") or [R.g["aksen"], "#FFFFFF"]
        self.latar = [lt] if isinstance(lt, str) else list(lt)
        wt = d.get("warna_teks")
        self.wt = ([wt] if isinstance(wt, str) else list(wt)) if wt else \
            [warna_teks_di(c, R.g["aksen"]) for c in self.latar]
        fn = d.get("font", R.g["font_kunci"])
        huruf = d.get("huruf", "asli")
        self.kartu = []
        for c in kartu:
            c = c.upper() if huruf == "besar" else c.lower() if huruf == "kecil" else c
            lines = [c]
            if len(c) > 9 and " " in c:
                sp = [i for i, ch in enumerate(c) if ch == " "]
                k = min(sp, key=lambda i: abs(i - len(c) / 2))
                lines = [c[:k], c[k + 1:]]
            px = float(d.get("ukuran", 150)) * R.U
            f = font(fn, px)
            while max(f.getlength(x) for x in lines) > 0.84 * R.W and px > 30:
                px *= 0.92
                f = font(fn, px)
            self.kartu.append((f, lines))
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        i = 0
        for k, tk in enumerate(self.ts):
            if t >= tk - 1e-6:
                i = k
        a = 1 - e_in(self.fase(t)[1])
        bgc = self.latar[i % len(self.latar)]
        tempel(cv, R.latar_im("warna", bgc), 0, 0, a)
        if t < self.ts[i] - 1e-6:
            return
        f, lines = self.kartu[i]
        cap = tinggi_kapital(f)[0]
        lh = cap * 1.22
        top = 0.48 * R.H - (cap + lh * (len(lines) - 1)) / 2
        for j, ln in enumerate(lines):
            gambar_kata(cv, ln, f, R.W / 2 - f.getlength(ln) / 2, top + cap + j * lh, t, self.ts[i], a,
                        self.wt[i % len(self.wt)], self.d.get("gaya_teks", "polos"), self.d.get("animasi", "pop"),
                        0.82, aksen=R.g["aksen"], dur=0.12)


class DaftarPoin(Efek):
    """Daftar poin yang bertambah satu per satu saat tiap butir diucapkan (layar penuh atau di atas blur)."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        self.items = normal_item(d.get("item"))
        self.item_t = R.waktu_item(self.items, self.mulai + 0.05, self.selesai)
        self.latar = d.get("latar", "gelap")
        self.wl = d.get("warna_latar", "#111111")
        if self.latar == "blur":
            self.blur = True
        self.terang = self.latar in ("kertas", "grid", "putih") or (self.latar == "warna" and terang(self.wl))
        self.f = font(R.g["font_ui"], float(d.get("ukuran", 50)) * U, tebal=False)
        self.fj = font(d.get("font", R.g["font_kunci"]), float(d.get("ukuran_judul", 78)) * U)
        self.x0 = float(d.get("x", 0.16)) * R.W
        maks = R.W - self.x0 - 0.08 * R.W
        lh = self.f.size * 1.3
        gap = self.f.size * 0.7
        rows = [bungkus(it["teks"], self.f, maks) for it in self.items]
        jh = tinggi_kapital(self.fj)[0] * 1.9 if d.get("judul") else 0
        total = jh + sum(len(r) * lh for r in rows) + gap * max(0, len(rows) - 1)
        y = max(0.1 * R.H, float(d.get("y", 0.45)) * R.H - total / 2)
        self.jy = y + tinggi_kapital(self.fj)[0]
        y += jh
        self.pos = []
        for r in rows:
            self.pos.append((r, y))
            y += len(r) * lh + gap
        self.lh = lh
        s = int(0.02 * R.W)
        self.titik = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(self.titik).ellipse([0, 0, s - 1, s - 1], fill=warna(R.g["aksen"]))
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        pin, pout = self.fase(t)
        a = 1 - e_in(pout)
        if self.latar != "blur":
            tempel(cv, R.latar_im(self.latar, self.wl, cv), 0, 0, clamp(pin * 2) * a)
        isi = "#1C1C1C" if self.terang else "#FFFFFF"
        if self.d.get("judul"):
            gambar_kata(cv, self.d["judul"], self.fj, self.x0 - 0.035 * R.W, self.jy, t, self.mulai, a,
                        R.g["aksen"], self.d.get("gaya_judul", "timbul"), "blur", aksen=R.g["aksen"])
        asc = self.f.getmetrics()[0]
        for k, (lines, y) in enumerate(self.pos):
            tk = self.item_t[k]
            if t < tk:
                continue
            p = e_out(clamp((t - tk) / 0.3))
            tempel_tengah(cv, self.titik, self.x0 - 0.035 * R.W, y + asc * 0.62, a * p, 0.3 + 0.7 * p)
            for j, ln in enumerate(lines):
                gambar_kata(cv, ln, self.f, self.x0, y + j * self.lh + asc, t, tk + 0.04 * j, a, isi, "polos", "blur")


class Chip(Efek):
    """Deretan pil/tag yang muncul satu per satu saat diucapkan (mis. 'posts', 'reels', 'branding')."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        self.items = normal_item(d.get("item"))
        self.item_t = R.waktu_item(self.items, self.mulai, self.selesai)
        gaya = d.get("gaya", "putih")
        f = font(R.g["font_ui"], float(d.get("ukuran", 40)) * U)
        h = int(f.size * 1.9)
        self.pils = []
        for it in self.items:
            ik = it.get("ikon")
            iw = int(h * 0.48) if ik else 0
            gp = int(h * 0.22) if ik else 0
            w = int(f.getlength(it["teks"]) + iw + gp + h * 0.9)
            if gaya == "putih":
                bg, fg = "#FFFFFF", "#141414"
            elif gaya == "gelap":
                bg, fg = "#14161FE6", "#FFFFFF"
            else:
                bg, fg = R.g["aksen"], warna_teks_di(R.g["aksen"], "#111111")
            im, bp = kotak(w, h, h // 2, bg, None, 0, bayang=(0, int(6 * U), int(10 * U), "#00000066"))
            x = bp + h * 0.45
            if ik:
                tempel(im, ikon(ik, iw, fg), x, bp + (h - iw) / 2)
                x += iw + gp
            ImageDraw.Draw(im).text((x, bp + h / 2), it["teks"], font=f, fill=warna(fg), anchor="lm")
            self.pils.append((im, w, h))
        ws = [p[1] for p in self.pils] or [0]
        tata = d.get("tata") or ("baris" if len(ws) <= 3 and sum(ws) < 0.85 * R.W else
                                 "grid" if max(ws) < 0.42 * R.W else "tumpuk")
        gx, gy = 0.03 * R.W, 0.016 * R.H
        rel = []
        if tata == "baris":
            x = -(sum(ws) + gx * (len(ws) - 1)) / 2
            for w in ws:
                rel.append((x + w / 2, h / 2))
                x += w + gx
            bw, bh = sum(ws) + gx * (len(ws) - 1), h
        elif tata == "grid":
            cw = max(ws)
            for k, w in enumerate(ws):
                c, r = k % 2, k // 2
                rel.append(((c - 0.5) * (cw + gx), r * (h + gy) + h / 2))
            bw, bh = 2 * cw + gx, ((len(ws) + 1) // 2) * (h + gy) - gy
        else:
            for k, w in enumerate(ws):
                rel.append((0, k * (h + gy) + h / 2))
            bw, bh = max(ws), len(ws) * (h + gy) - gy
        s = R.kepala_layar(self.mulai + 0.1)
        fh = s["wajah"][3] - s["wajah"][1]
        self.fj = font(d.get("font", R.g["font_kunci"]), float(d.get("ukuran_judul", 54)) * U)
        jh = tinggi_kapital(self.fj)[0] * 1.6 if d.get("judul") else 0
        pos = d.get("posisi", "dada")
        top = {"atas": 0.1 * R.H, "bawah": 0.66 * R.H}.get(pos, s["dagu"] + 0.3 * fh) if not isinstance(pos, (int, float)) \
            else float(pos) * R.H
        top = clamp(top, 0.05 * R.H, 0.84 * R.H - bh - jh)
        cx = R.W / 2 if tata == "baris" else clamp(s["x"], bw / 2 + 0.05 * R.W, R.W - bw / 2 - 0.05 * R.W)
        self.jy = top + tinggi_kapital(self.fj)[0]
        self.pos = [(cx + rx, top + jh + ry) for rx, ry in rel]
        self.cx = cx
        self.box = (cx - bw / 2, top, cx + bw / 2, top + jh + bh)
        self.siap = True

    def area(self):
        return self.box

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        a = 1 - e_in(self.fase(t)[1])
        if self.d.get("judul"):
            j = self.d["judul"]
            gambar_kata(cv, j, self.fj, self.cx - self.fj.getlength(j) / 2, self.jy, t, self.mulai, a,
                        self.d.get("warna_judul", R.g["aksen"]), self.d.get("gaya_judul", "polos"), "blur")
        for k, ((im, w, h), (cx, cy)) in enumerate(zip(self.pils, self.pos)):
            tk = self.item_t[k]
            if t < tk:
                continue
            p = clamp((t - tk) / 0.28)
            tempel_tengah(cv, im, cx, cy, clamp(p * 3) * a, lerp(0.6, 1.0, e_back(p)))


class Bandingkan(Efek):
    """Pembanding sebelum/sesudah dengan garis geser vertikal (pembicara dengan grade berbeda, gambar, atau video)."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        self.kiri = d.get("kiri", {"pembicara": "buram"})
        self.kanan = d.get("kanan", {"pembicara": "asli"})
        lb = d.get("label", ["SEBELUM", "SESUDAH"])
        self.lab = [R.pil(str(lb[0]).upper(), ukuran=26, latar="#111111CC"),
                    R.pil(str(lb[1]).upper(), ukuran=26, latar=R.g["aksen"],
                          isi=warna_teks_di(R.g["aksen"], "#111111"))]
        gw = int(48 * U)
        g = Image.new("RGBA", (gw, R.H), (0, 0, 0, 0))
        ImageDraw.Draw(g).rectangle([gw / 2 - 9 * U, 0, gw / 2 + 9 * U, R.H], fill=warna(R.g["aksen"], 0.6))
        g = g.filter(ImageFilter.GaussianBlur(8 * U))
        ImageDraw.Draw(g).rectangle([gw / 2 - 3 * U, 0, gw / 2 + 3 * U, R.H], fill=warna(R.g["aksen"]))
        self.garis = g
        self.vid = {}
        self.cache = {}
        self.siap = True

    def sumber(self, spec, t, dasar, k, z):
        R = self.R
        if spec.get("gambar"):
            if k not in self.cache:
                g = muat_gambar(spec["gambar"])
                self.cache[k] = cover(g, R.W, R.H).convert("RGB") if g else dasar
            return self.cache[k]
        if spec.get("video"):
            v = self.vid.get(k) or VideoAset(spec["video"], R.W, R.H, R.fps)
            self.vid[k] = v
            return v.get(t - self.mulai).convert("RGB")
        im = dasar
        if z > 1.001:
            s = R.kepala_layar(t)
            fx, fy = (s["wajah"][0] + s["wajah"][2]) / 2, (s["wajah"][1] + s["wajah"][3]) / 2
            w, h = R.W / z, R.H / z
            x0, y0 = clamp(fx - w / 2, 0, R.W - w), clamp(fy - h * 0.42, 0, R.H - h)
            im = im.resize((R.W, R.H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))
        return R.grade_im(im, spec.get("pembicara", "asli"), 1.0)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R, d = self.R, self.d
        pin, pout = self.fase(t)
        z = lerp(1.0, float(d.get("zoom", 1.0)), e_out(pin))
        dasar = cv.convert("RGB")
        ki = self.sumber(self.kiri, t, dasar, 0, z)
        ka = self.sumber(self.kanan, t, dasar, 1, z)
        t0, t1 = self.mulai + self.masuk, self.selesai - self.keluar
        q = e_io(clamp((t - t0) / max(0.3, t1 - t0)))
        x = lerp(float(d.get("dari", 0.22)), float(d.get("ke", 0.78)), q) * R.W
        x = lerp(0, x, e_out(pin))
        out = ka.copy()
        if x >= 1:
            out.paste(ki.crop((0, 0, int(x), R.H)), (0, 0))
        out = out.convert("RGBA")
        tempel(out, self.garis, x - self.garis.width / 2, 0)
        ly = 0.87 * R.H
        tempel_tengah(out, self.lab[0], 0.24 * R.W, ly)
        tempel_tengah(out, self.lab[1], 0.76 * R.W, ly)
        tempel(cv, out, 0, 0, 1 - e_in(pout))


class KartuPenutup(Efek):
    """Kartu penutup brand: latar gradien + garis gelombang bergerak + logo/teks + ajakan."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        lt = d.get("latar") or [R.g["aksen"], gelapkan(R.g["aksen"], 0.35)]
        self.bg = gradien(R.W, R.H, lt[0], lt[1])
        self.logo = muat_gambar(d.get("logo"))
        if self.logo is not None:
            self.logo.thumbnail((int(0.55 * R.W), int(0.18 * R.H)), Image.LANCZOS)
        self.teks = d.get("teks", "")
        px = float(d.get("ukuran", 120)) * U
        fn = d.get("font", R.g["font_judul"])
        self.f = font(fn, px)
        while self.teks and self.f.getlength(self.teks) > 0.84 * R.W and px > 30:
            px *= 0.92
            self.f = font(fn, px)
        self.fs = font(R.g["font_ui"], 44 * U, tebal=False)
        self.wt = d.get("warna_teks", "#FFFFFF")
        self.cta = R.pil(d["cta"], ukuran=36, latar="#FFFFFF2E", isi="#FFFFFF") if d.get("cta") else None
        self.siap = True

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R, U = self.R, self.R.U
        pin, pout = self.fase(t)
        lay = self.bg.copy()
        gel = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        dg = ImageDraw.Draw(gel)
        fase = (t - self.mulai) * 0.6
        for k in range(11):
            y0 = R.H * (0.35 + k * 0.065)
            pts = [(x, y0 + math.sin(x / R.W * 2.4 + fase + k * 0.35) * 0.05 * R.H - x / R.W * 0.12 * R.H)
                   for x in range(0, R.W + 41, 40)]
            dg.line(pts, fill=(255, 255, 255, 38), width=max(1, int(3 * U)))
        lay.alpha_composite(gel)
        tm = self.mulai + 0.15
        if self.logo is not None:
            p = e_out(clamp((t - tm) / 0.45))
            lg = self.logo if p > 0.98 else self.logo.filter(ImageFilter.GaussianBlur((1 - p) * 14 * U))
            tempel_tengah(lay, lg, R.W / 2, 0.44 * R.H, p, lerp(1.08, 1.0, p))
            yb = 0.44 * R.H + self.logo.height / 2 + 0.05 * R.H
        else:
            cap = tinggi_kapital(self.f)[0]
            gambar_kata(lay, self.teks, self.f, R.W / 2 - self.f.getlength(self.teks) / 2, 0.44 * R.H + cap / 2, t, tm,
                        1.0, self.wt, self.d.get("gaya_teks", "polos"), "blur")
            yb = 0.44 * R.H + cap / 2 + 0.06 * R.H
        if self.d.get("sub") and t >= tm + 0.3:
            s = self.d["sub"]
            gambar_kata(lay, s, self.fs, R.W / 2 - self.fs.getlength(s) / 2, yb, t, tm + 0.3, 1.0, "#FFFFFFDD",
                        "polos", "naik")
        if self.cta is not None and t >= tm + 0.55:
            p = clamp((t - tm - 0.55) / 0.3)
            tempel_tengah(lay, self.cta, R.W / 2, yb + 0.08 * R.H, clamp(p * 3), lerp(0.7, 1, e_back(p)))
        tempel(cv, lay, 0, 0, clamp(pin * 1.2) * (1 - e_in(pout)))


class Glitch(Efek):
    """Ledakan glitch singkat (pergeseran RGB + irisan) di batas potongan; diproses di Renderer.frame."""

    def kuat(self, t):
        return math.sin(math.pi * clamp((t - self.mulai) / max(0.05, self.selesai - self.mulai))) * \
            float(self.d.get("kuat", 1.0))


EFEK = {"teks_belakang": TeksBelakang, "teks_besar": TeksBesar, "kata_tersebar": KataTersebar,
        "kartu": Kartu, "logo": Logo, "judul_carousel": JudulCarousel, "kolase": Kolase, "broll": Broll,
        "split": Layout, "bingkai": Layout, "grade": Grade, "hitam_putih": Grade,
        "sisipan": Sisipan, "layar_kata": LayarKata, "daftar_poin": DaftarPoin, "chip": Chip,
        "bandingkan": Bandingkan, "kartu_penutup": KartuPenutup, "glitch": Glitch}


# ------------------------------------------------------------------------------------------ renderer
class Renderer:
    def __init__(self, rencana, root):
        self.root = root
        self.r = rencana
        p = lambda x: x if os.path.isabs(x) else os.path.join(root, x)  # noqa: E731
        self.info = json.load(open(p(rencana.get("info", "build/info.json")), encoding="utf-8"))
        kp = p(rencana.get("kata", "build/kata.json"))
        self.kata = json.load(open(kp, encoding="utf-8"))["kata"] if os.path.exists(kp) else []
        self.W, self.H = self.info["W"], self.info["H"]
        self.fps = self.info["fps_float"]
        self.portrait = self.H >= self.W
        self.U = min(self.W, self.H) / 1080.0
        self._warn = []
        nama_tema = rencana.get("tema") or rencana.get("gaya", {}).get("tema") or "kreator"
        if nama_tema not in TEMA:
            self.peringatan(f"tema tidak dikenal: {nama_tema} (pilihan: {', '.join(TEMA)}); dipakai 'kreator'")
            nama_tema = "kreator"
        self.nama_tema = nama_tema
        tema = TEMA[nama_tema]
        self.g = dict(GAYA)
        self.g.update(tema.get("gaya", {}))
        self.g.update(rencana.get("gaya", {}))
        tc, rc = tema.get("caption", {}), rencana.get("caption", {})
        self.cap = dict(CAPTION)
        self.cap.update(tc)
        self.cap.update(rc)
        for k, v in CAP_PRESET.get(self.cap.get("gaya"), {}).items():
            if k not in tc and k not in rc:
                self.cap[k] = v
        self.tema_efek = tema.get("efek", {})
        self.subjek = Subjek(p(rencana.get("subjek", "build/subjek.json")), self.W, self.H)
        self.masker_dir = p(rencana.get("masker", "build/masker"))
        self.video = p(self.info["video"])
        self._tata, self._latar, self._pola = {}, {}, {}
        self.efek = []
        for i, d in enumerate(rencana.get("efek", [])):
            if d.get("jenis") not in EFEK:
                self.peringatan(f"jenis efek tidak dikenal: {d.get('jenis')}")
                continue
            if d.get("jenis") == "hitam_putih":
                d = dict(d, jenis="grade", gaya="hitam_putih")
            d = {**self.tema_efek.get(d["jenis"], {}), **d}
            self.efek.append(EFEK[d["jenis"]](self, d, i))
        self.kamera = self.susun_kamera(rencana.get("kamera", []))
        self.grup_caption = self.susun_caption()
        self.frame_src = None
        self._kertas = None

    # ---- pesan
    def peringatan(self, s):
        if s not in self._warn:
            self._warn.append(s)
            print("PERINGATAN:", s, file=sys.stderr)

    # ---- kata
    def cocokkan(self, tok, mulai, selesai):
        ks = [k for k in self.kata if mulai - 0.8 <= k["s"] <= selesai + 0.3]
        out, j = [], 0
        for tk in tok:
            n = norm_kata(tk)
            hit = None
            for jj in range(j, min(len(ks), j + 8)):
                kn = norm_kata(ks[jj]["w"])
                if not kn or not n:
                    continue
                if kn == n or (len(n) >= 3 and (kn.startswith(n) or n.startswith(kn))) or \
                        difflib.SequenceMatcher(None, kn, n).ratio() > 0.78:
                    hit = jj
                    break
            if hit is not None:
                out.append(ks[hit]["s"])
                j = hit + 1
            else:
                out.append(None)
        # isi yang tidak ketemu: interpolasi dari tetangga, atau berurutan dari mulai
        for i in range(len(out)):
            if out[i] is None:
                prev = next((out[k] for k in range(i - 1, -1, -1) if out[k] is not None), None)
                nxt = next(((out[k], k) for k in range(i + 1, len(out)) if out[k] is not None), None)
                if prev is not None and nxt is not None:
                    out[i] = prev + (nxt[0] - prev) / (nxt[1] - i + 1)
                elif prev is not None:
                    out[i] = prev + 0.2
                else:
                    out[i] = mulai + 0.18 * i
        for i in range(1, len(out)):
            out[i] = max(out[i], out[i - 1])
        return [max(mulai, x) for x in out]

    def cari_kata(self, teks, dari, sampai):
        """Waktu pertama kata kunci teks (kata isi pertama) diucapkan di [dari, sampai], atau None."""
        ws = [norm_kata(w) for w in str(teks).split()]
        ws = [w for w in ws if w]
        if not ws:
            return None
        n = next((w for w in ws if w not in STOP), ws[0])
        for k in self.kata:
            if k["s"] < dari - 1e-6 or k["s"] > sampai:
                continue
            kn = norm_kata(k["w"])
            if kn == n or (len(n) >= 4 and len(kn) >= 4 and (kn.startswith(n) or n.startswith(kn))) or \
                    (len(n) >= 4 and difflib.SequenceMatcher(None, kn, n).ratio() > 0.8):
                return k["s"]
        return None

    def waktu_item(self, items, mulai, selesai):
        """Waktu muncul tiap butir: 't' eksplisit, atau saat 'kata'/'teks'-nya diucapkan (berurutan)."""
        ts, kursor = [], mulai - 0.3
        for it in items:
            tt = None
            if isinstance(it, dict) and it.get("t") is not None:
                tt = float(it["t"])
            else:
                kunci = (it.get("kata") or it.get("teks")) if isinstance(it, dict) else str(it)
                tt = self.cari_kata(kunci, kursor, selesai)
            ts.append(tt)
            if tt is not None:
                kursor = tt + 0.05
        n = len(ts)
        known = [(k, v) for k, v in enumerate(ts) if v is not None]
        for k in range(n):
            if ts[k] is None:
                pk, pv = max(((i, v) for i, v in known if i < k), default=(-1, mulai))
                nk, nv = min(((i, v) for i, v in known if i > k), default=(n, max(mulai + 0.3, selesai - 1.0)))
                ts[k] = pv + (nv - pv) * (k - pk) / max(1, nk - pk)
        for k in range(1, n):
            ts[k] = max(ts[k], ts[k - 1])
        return ts

    def kalimat(self):
        out, cur = [], []
        for i, k in enumerate(self.kata):
            cur.append(k)
            nxt = self.kata[i + 1] if i + 1 < len(self.kata) else None
            if nxt is None or re.search(r"[.?!]$", k["w"]) or nxt["s"] - k["e"] > 0.6:
                out.append((cur[0]["s"], cur[-1]["e"]))
                cur = []
        return out

    # ---- kamera
    def susun_kamera(self, spec):
        if spec == "otomatis" or (isinstance(spec, dict) and spec.get("otomatis")):
            opsi = spec if isinstance(spec, dict) else {}
            siklus = opsi.get("siklus", [1.0, 1.18, 1.0, 1.32, 1.1])
            jarak = float(opsi.get("jarak_min", 2.5))
            kunci = [(e.mulai - 0.3, e.selesai + 0.2) for e in self.efek
                     if e.jenis in ("teks_belakang", "logo", "teks_besar", "kata_tersebar")]
            shots, last, i = [{"mulai": 0.0, "skala": siklus[0]}], 0.0, 1
            for s, e in self.kalimat():
                if s - last < jarak or any(a <= s <= b for a, b in kunci):
                    continue
                shots.append({"mulai": round(max(0.0, s - 0.03), 3), "skala": siklus[i % len(siklus)]})
                last, i = s, i + 1
            return shots
        shots = sorted([dict(x) for x in (spec or [])], key=lambda x: x["mulai"])
        if not shots or shots[0]["mulai"] > 0:
            shots.insert(0, {"mulai": 0.0, "skala": 1.0})
        return shots

    def skala_di(self, t):
        prev = self.kamera[0]
        cur = prev
        for s in self.kamera:
            if s["mulai"] <= t:
                prev, cur = cur, s
            else:
                break
        sk = float(cur.get("skala", 1.0))
        if cur.get("gerak") == "halus":
            d = float(cur.get("durasi", 0.6))
            p = e_io((t - cur["mulai"]) / d)
            sk = lerp(float(prev.get("skala", 1.0)), sk, p)
        dorong = float(cur.get("dorong", self.r.get("dorong", 0.0)))
        if dorong:
            nxt = next((s["mulai"] for s in self.kamera if s["mulai"] > cur["mulai"]), self.info["durasi"])
            sk *= 1 + dorong * clamp((t - cur["mulai"]) / max(0.5, nxt - cur["mulai"]))
        return sk

    def kotak_kamera(self, t):
        """Kotak sumber (x0, y0, w, h) untuk layout penuh pada waktu t."""
        s = self.skala_di(t)
        if s <= 1.0005:
            return (0.0, 0.0, float(self.W), float(self.H))
        sj = self.subjek.di(t)
        fx = (sj["wajah"][0] + sj["wajah"][2]) / 2
        fy = (sj["wajah"][1] + sj["wajah"][3]) / 2
        sx = lerp(fx, self.W / 2, 0.6)
        sy = lerp(fy, 0.36 * self.H, 0.5)
        w, h = self.W / s, self.H / s
        x0 = clamp(fx - sx / s, 0, self.W - w)
        y0 = clamp(fy - sy / s, 0, self.H - h)
        return (x0, y0, w, h)

    def kotak_cover(self, t, dw, dh, posisi_kepala=0.14, zoom=1.0):
        sj = self.subjek.di(t)
        k = max(dw / self.W, dh / self.H) * zoom
        w, h = dw / k, dh / k
        x0 = clamp(sj["x"] - w / 2, 0, self.W - w)
        y0 = clamp(sj["atas"] - posisi_kepala * h, 0, self.H - h)
        return (x0, y0, w, h)

    # ---- peta pembicara
    def peta(self, t):
        """(src_box, dst_rect, layout_efek, progres) untuk pembicara di waktu t."""
        src = self.kotak_kamera(t)
        dst = (0.0, 0.0, float(self.W), float(self.H))
        lay = next((e for e in self.efek if e.jenis in LAYOUT and e.aktif(t)), None)
        if lay is None:
            return src, dst, None, 0.0
        if not lay.siap:
            lay.siapkan(t)
        p = lay.progres(t)
        x, y, w, h = lay.speaker
        if lay.jenis == "split":
            src2 = self.kotak_cover(t, w, h, float(lay.d.get("posisi_kepala", 0.16)),
                                    float(lay.d.get("zoom", 1.0)))
        else:
            src2 = self.kotak_cover(t, w, h, 0.12, 1.0)
        src = tuple(lerp(a, b, p) for a, b in zip(src, src2))
        dst = tuple(lerp(a, b, p) for a, b in zip(dst, (x, y, w, h)))
        return src, dst, lay, p

    def ke_layar(self, t, x, y):
        src, dst, _, _ = self.peta(t)
        return (dst[0] + (x - src[0]) * dst[2] / src[2], dst[1] + (y - src[1]) * dst[3] / src[3])

    def kepala_layar(self, t):
        sj = self.subjek.di(t)
        src, dst, lay, _ = self.peta(t)
        kx, ky = dst[2] / src[2], dst[3] / src[3]
        X = lambda v: dst[0] + (v - src[0]) * kx  # noqa: E731
        Y = lambda v: dst[1] + (v - src[1]) * ky  # noqa: E731
        w = sj["wajah"]
        return {"atas": Y(sj["atas"]), "x": X(sj["x"]), "lebar": sj["lebar"] * kx, "dagu": Y(sj["dagu"]),
                "bahu": Y(sj["bahu"]), "wajah": [X(w[0]), Y(w[1]), X(w[2]), Y(w[3])], "dst": dst}

    # ---- masker
    def masker_ada(self, a, b):
        f0, f1 = int(a * self.fps), int(b * self.fps)
        cek = list(range(f0, f1, max(1, (f1 - f0) // 6))) or [f0]
        ada = sum(os.path.exists(os.path.join(self.masker_dir, f"{f:06d}.png")) for f in cek)
        if ada < len(cek):
            self.peringatan(f"masker {a:.2f}-{b:.2f} belum lengkap ({ada}/{len(cek)} sampel); jalankan "
                            "subjek.py masker. Teks dipindah ke atas kepala (tidak di belakang).")
        return ada == len(cek)

    def masker(self, fi):
        p = os.path.join(self.masker_dir, f"{fi:06d}.png")
        if os.path.exists(p):
            return Image.open(p).convert("L")
        for d in (1, -1, 2, -2):
            p = os.path.join(self.masker_dir, f"{fi + d:06d}.png")
            if os.path.exists(p):
                return Image.open(p).convert("L")
        return None

    # ---- grade
    def grade_im(self, im, gaya, k):
        if k <= 0.003 or gaya in (None, "asli"):
            return im
        rgb = im.convert("RGB")
        if gaya == "hitam_putih":
            g = ImageOps.autocontrast(ImageOps.grayscale(rgb), cutoff=0.5).convert("RGB")
        elif gaya == "hangat":
            r, gg, b = rgb.split()
            g = Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.08 + 6))), gg,
                                    b.point(lambda v: int(v * 0.88))))
        elif gaya == "dingin":
            r, gg, b = rgb.split()
            g = Image.merge("RGB", (r.point(lambda v: int(v * 0.9)), gg, b.point(lambda v: min(255, int(v * 1.1 + 6)))))
        elif gaya == "kontras":
            g = ImageOps.autocontrast(rgb, cutoff=2)
        elif gaya == "redup":
            g = rgb.point(lambda v: int(v * 0.55))
        elif gaya == "cetak":
            g = self.cetak(rgb)
        elif gaya == "buram":
            kc = rgb.resize((max(1, rgb.width // 7), max(1, rgb.height // 7)), Image.BILINEAR)
            kc = kc.resize(rgb.size, Image.BILINEAR)
            g = Image.blend(kc, ImageOps.grayscale(kc).convert("RGB"), 0.35).point(lambda v: int(38 + v * 0.78))
        elif gaya == "grain":
            g = Image.fromarray(np.clip(np.asarray(rgb, np.int16) + self.derau(rgb.size), 0, 255).astype(np.uint8))
        else:
            return im
        out = Image.blend(rgb, g, clamp(k))
        return out.convert(im.mode) if im.mode != "RGB" else out

    def derau(self, size):
        key = ("derau", size)
        if key not in self._pola:
            rng = np.random.default_rng(3)
            self._pola[key] = rng.normal(0, 11, (size[1], size[0], 1)).astype(np.int16)
        return self._pola[key]

    def cetak(self, rgb):
        """Tampilan cetak/halftone: hitam-putih kontras + raster titik miring + butir + kertas hangat."""
        w, h = rgb.size
        key = ("cetak", rgb.size)
        if key not in self._pola:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            fr = 2 * math.pi / max(4.0, 7.0 * self.U)
            u, v = (xx + yy) * 0.7071, (xx - yy) * 0.7071
            pola = 0.5 + 0.25 * (np.cos(u * fr) + np.cos(v * fr))
            rng = np.random.default_rng(9)
            self._pola[key] = (pola.astype(np.float32), rng.normal(0, 0.05, (h, w)).astype(np.float32))
        pola, nz = self._pola[key]
        g = np.asarray(ImageOps.autocontrast(rgb.convert("L"), cutoff=1), np.float32) / 255.0
        g = np.clip((g - 0.5) * 1.35 + 0.5, 0, 1)
        out = np.clip(g * 0.6 + (g > pola) * 0.4 + nz, 0, 1)
        kertas = np.array([244, 236, 222], np.float32)
        arr = out[:, :, None] * kertas[None, None, :]
        return Image.fromarray(arr.astype(np.uint8), "RGB")

    def latar_im(self, nama, wl="#111111", cv=None):
        """Latar layar penuh: kertas | grid | putih | gelap | warna | blur (dari kanvas saat ini)."""
        if nama == "blur":
            im = blur_cepat(cv.convert("RGB"), 30 * self.U)
            return Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), 0.45).convert("RGBA")
        key = (nama, str(wl))
        if key in self._latar:
            return self._latar[key]
        W, H = self.W, self.H
        rng = np.random.default_rng(5)
        if nama in ("kertas", "grid", "gelap"):
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            if nama == "gelap":
                r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - 0.45 * H) / H) ** 2)
                v = 30 - r * 40
                arr = np.stack([v * 0.95, v, v * 1.08], -1) + rng.normal(0, 1.8, (H, W, 1)).astype(np.float32)
                arr = np.clip(arr, 4, 255)
            else:
                diag = (xx / W) * 0.6 + (yy / H) * 0.4
                luma = 8 - diag * 18 + 7 * np.exp(-((xx / W - 0.25 - yy / H * 0.45) ** 2) / 0.015)
                arr = np.array([243, 241, 237], np.float32)[None, None, :] + \
                    (luma + rng.normal(0, 2.0, (H, W)).astype(np.float32))[:, :, None]
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
            if nama == "grid":
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                dg = ImageDraw.Draw(lay)
                st = int(0.05 * W)
                for x in range(0, W, st):
                    dg.line([(x, 0), (x, H)], fill=(150, 150, 150, 255), width=max(1, int(1.5 * self.U)))
                for y in range(0, H, st):
                    dg.line([(0, y), (W, y)], fill=(150, 150, 150, 255), width=max(1, int(1.5 * self.U)))
                r2 = ((xx - W / 2) / W) ** 2 + ((yy - 0.47 * H) / W) ** 2
                m = Image.fromarray((np.exp(-r2 / 0.06) * 120).astype(np.uint8), "L")
                lay.putalpha(ImageChops.multiply(lay.getchannel("A"), m))
                im.alpha_composite(lay)
        elif nama == "putih":
            im = Image.new("RGBA", (W, H), (250, 250, 252, 255))
        else:
            im = Image.new("RGBA", (W, H), warna(wl)[:3] + (255,))
        self._latar[key] = im
        return im

    def kertas(self):
        if self._kertas is None:
            W, H = self.W, self.H
            rng = np.random.default_rng(11)
            base = np.array(warna(self.g["kertas"])[:3], np.float32)
            low = rng.normal(0, 1, (H // 64 + 2, W // 64 + 2)).astype(np.float32)
            low = np.array(Image.fromarray(((low + 3) * 40).clip(0, 255).astype(np.uint8)).resize((W, H),
                                                                                                  Image.BICUBIC),
                           np.float32) / 40 - 3
            fine = rng.normal(0, 1, (H, W)).astype(np.float32)
            arr = base[None, None, :] + (low * 9 + fine * 5)[:, :, None]
            im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
            dr = ImageDraw.Draw(im)
            for _ in range(int(W * H / 9000)):
                x, y = rng.uniform(0, W), rng.uniform(0, H)
                a = rng.uniform(0, math.pi)
                L = rng.uniform(6, 26) * self.U
                c = int(rng.uniform(-30, 30))
                col = tuple(int(clamp(v + c, 0, 255)) for v in base) + (90,)
                dr.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=col, width=1)
            self._kertas = im
        return self._kertas

    # ---- caption
    def susun_caption(self):
        if not self.cap.get("aktif", True) or not self.kata:
            return []
        g = kelompokkan(self.kata, maks_kata=int(self.cap["maks_kata"]), maks_karakter=int(self.cap["maks_huruf"]),
                        jeda_pisah=0.3, min_durasi=0.3, ekor=0.12, buang_filler=bool(self.cap["buang_filler"]),
                        isi_celah=0.35)
        return g

    def teks_caption(self, w):
        w = re.sub(r"[.,;:]+$", "", w)
        h = self.cap.get("huruf", "asli")
        return w.lower() if h == "kecil" else w.upper() if h == "besar" else w

    def pil(self, teks, ukuran=None, isi=None, latar=None):
        U = self.U
        f = font(self.cap.get("font") or self.g["font_ui"], (ukuran or self.cap["ukuran"]) * U)
        key = ("pil", teks, f.size, str(isi), str(latar))
        if key in TEKS_CACHE:
            return TEKS_CACHE[key]
        tw = f.getlength(teks)
        asc, desc = f.getmetrics()
        ph = int(f.size * 1.5)
        pw = int(tw + f.size * 0.95)
        im, bp = kotak(pw, ph, ph // 2, latar or self.g["pil"], None, 0)
        ImageDraw.Draw(im).text((bp + pw / 2, bp + ph / 2 + f.size * 0.02), teks, font=f,
                                fill=warna(isi or self.cap["warna"]), anchor="mm")
        TEKS_CACHE[key] = im
        return im

    def gambar_caption(self, cv, t):
        if not self.grup_caption:
            return
        g = next((x for x in self.grup_caption if x["s"] <= t < x["e"]), None)
        if g is None:
            return
        # kata yang sudah ditampilkan teks besar / kata tersebar tidak diulang di caption
        if any(not e.caption and (e.aktif(t) or e.mulai - 0.05 <= g["s"] < e.selesai) for e in self.efek):
            return
        teks = " ".join(self.teks_caption(k["w"]) for k in g["kata"])
        if not teks.strip():
            return
        tekan = {norm_kata(x) for x in self.cap.get("tekan", [])}
        isi = self.cap.get("warna_tekan") or self.g["aksen"] if any(norm_kata(k["w"]) in tekan for k in g["kata"]) \
            else self.cap["warna"]
        gaya = self.cap.get("gaya")
        pop_grup = True
        if gaya == "bertingkat":
            im, pop_grup = self.blok_bertingkat(g, t), False
        elif gaya == "karaoke":
            im = self.blok_karaoke(g, t)
        elif gaya == "campur":
            im = self.blok_campur(g, t)
        elif gaya == "polos":
            f = font(self.cap.get("font") or self.g["font_ui"], self.cap["ukuran"] * self.U * 1.1)
            im, _ = teks_im(teks, f, isi, bayang=0.7)
        else:
            im = self.pil(teks, isi=isi)
        y = self.posisi_caption(t, im.height)
        s = self.kepala_layar(t)
        dst = s["dst"]
        cx = clamp(s["x"], dst[0] + im.width / 2 + 0.04 * self.W, dst[0] + dst[2] - im.width / 2 - 0.04 * self.W)
        if im.width > dst[2] * 0.92:
            cx = dst[0] + dst[2] / 2
        # hindari grafis yang sedang tampil (kartu, logo, carousel, kolase)
        rects = [r for r in (e.area() for e in self.efek if e.aktif(t) and e.siap) if r]
        for _ in range(2):
            for r in sorted(rects, key=lambda r: r[1]):
                if cx + im.width / 2 > r[0] and cx - im.width / 2 < r[2] and \
                        y + im.height / 2 > r[1] and y - im.height / 2 < r[3]:
                    bawah = r[3] + 0.015 * self.H + im.height / 2
                    y = bawah if bawah + im.height / 2 < 0.86 * self.H else r[1] - 0.015 * self.H - im.height / 2
        p = clamp((t - g["s"]) / 0.14)
        if pop_grup:
            tempel_tengah(cv, im, cx, y, clamp(p * 2.5), lerp(0.82, 1.0, e_back(p)))
        else:
            tempel_tengah(cv, im, cx, y)

    # caption bertingkat: kata kecil di atas/bawah, kata kunci besar berwarna di tengah (muncul per kata)
    def tata_bertingkat(self, g):
        key = ("bt", g["s"], g["teks"])
        if key in self._tata:
            return self._tata[key]
        U = self.U
        ws = [self.teks_caption(k["w"]) for k in g["kata"]]
        idx = pilih_kunci(ws, self.cap.get("tekan", []), 18)
        a, b = idx[0], idx[-1]
        base = float(self.cap["ukuran"]) * U
        fk = self.cap.get("font_kunci") or self.g["font_kunci"]
        f_kec = font(self.cap.get("font") or self.g["font_ui"], base * 0.8, tebal=False)
        teks_k = " ".join(ws[a:b + 1])
        px = base * 1.95
        f_kun = font(fk, px)
        while f_kun.getlength(teks_k) > 0.86 * self.W and px > base:
            px *= 0.92
            f_kun = font(fk, px)
        tekan = {norm_kata(x) for x in self.cap.get("tekan", [])}
        khusus = any(re.search(r"\d", ws[i]) or norm_kata(ws[i]) in tekan for i in range(a, b + 1))
        gaya_k = (self.cap.get("gaya_tekan") or self.cap.get("gaya_kunci")) if khusus else self.cap.get("gaya_kunci")
        warna_k = self.cap.get("warna_kunci") or self.g["aksen"]
        if gaya_k == "pita":
            warna_k = "#FFFFFF"
        baris = ([("kecil", list(range(0, a)))] if a > 0 else []) + [("kunci", list(range(a, b + 1)))] + \
            ([("kecil", list(range(b + 1, len(ws))))] if b + 1 < len(ws) else [])
        rows, y, lebar = [], 0.0, 0.0
        for jenis, ids in baris:
            f = f_kec if jenis == "kecil" else f_kun
            sp = f.getlength(" ") * (2.0 if jenis == "kecil" else 0.9)
            wl = [f.getlength(ws[i]) for i in ids]
            tot = sum(wl) + sp * (len(ids) - 1)
            if jenis == "kecil" and tot > 0.9 * self.W:
                sp = f.getlength(" ")
                tot = sum(wl) + sp * (len(ids) - 1)
            cap = tinggi_kapital(f)[0]
            y += cap if not rows else cap + base * 0.34
            rows.append((jenis, ids, f, sp, wl, tot, y))
            lebar = max(lebar, tot)
        pad = int(base * 0.9)
        r = {"ws": ws, "rows": rows, "pad": pad, "size": (int(lebar + 2 * pad), int(y + 2 * pad + base * 0.4)),
             "gaya_k": gaya_k or "polos", "warna_k": warna_k}
        self._tata[key] = r
        return r

    def blok_bertingkat(self, g, t):
        L = self.tata_bertingkat(g)
        im = Image.new("RGBA", L["size"], (0, 0, 0, 0))
        pad = L["pad"]
        for jenis, ids, f, sp, wl, tot, y in L["rows"]:
            x = (L["size"][0] - tot) / 2
            for i, lw in zip(ids, wl):
                tw = g["kata"][i]["s"]
                if jenis == "kecil":
                    gambar_kata(im, L["ws"][i], f, x, pad + y, t, tw, 1.0, self.cap["warna"], "polos", "naik")
                else:
                    gambar_kata(im, L["ws"][i], f, x, pad + y, t, tw, 1.0, L["warna_k"], L["gaya_k"],
                                self.cap.get("animasi_kunci", "pop"), 1.25, aksen=self.g["aksen"])
                x += lw + sp
        return im

    # caption karaoke: huruf besar bergaris tepi, kata yang sedang diucapkan berwarna sorot
    def blok_karaoke(self, g, t):
        U = self.U
        f = font(self.cap.get("font") or "montserrat", float(self.cap["ukuran"]) * U * 1.35)
        ws = [self.teks_caption(k["w"]).upper() for k in g["kata"]]
        sp = f.getlength(" ")
        lines, cur, cw = [], [], 0.0
        for i, w in enumerate(ws):
            lw = f.getlength(w)
            if cur and cw + sp + lw > 0.84 * self.W and len(lines) < 1:
                lines.append(cur)
                cur, cw = [], 0.0
            cur.append(i)
            cw += (sp if len(cur) > 1 else 0) + lw
        lines.append(cur)
        j = max([i for i, k in enumerate(g["kata"]) if k["s"] <= t + 1e-6] or [0])
        aktif = self.cap.get("warna_aktif") or self.g["sorot"]
        cap = tinggi_kapital(f)[0]
        lh = cap * 1.38
        pad = int(f.size * 0.5)
        lebar = max(sum(f.getlength(ws[i]) for i in ln) + sp * (len(ln) - 1) for ln in lines)
        im = Image.new("RGBA", (int(lebar + 2 * pad), int(cap + lh * (len(lines) - 1) + 2 * pad + f.size * 0.3)),
                       (0, 0, 0, 0))
        for li, ln in enumerate(lines):
            tot = sum(f.getlength(ws[i]) for i in ln) + sp * (len(ln) - 1)
            x = (im.width - tot) / 2
            base = pad + cap + li * lh
            for i in ln:
                tx, (ox, oy) = teks_gaya(ws[i], f, aktif if i == j else self.cap["warna"], "garis")
                tempel(im, tx, x - ox, base - oy)
                x += f.getlength(ws[i]) + sp
        return im

    # caption campur: satu baris, kata kunci lebih besar (gaya kondensed)
    def blok_campur(self, g, t):
        key = ("cp", g["s"], g["teks"])
        U = self.U
        if key not in self._tata:
            ws = [self.teks_caption(k["w"]) for k in g["kata"]]
            idx = set(pilih_kunci(ws, self.cap.get("tekan", []), 14))
            fn = self.cap.get("font_kunci") or self.g["font_kunci"]
            base = float(self.cap["ukuran"]) * U
            k = 1.0
            while True:
                fk, fb = font(self.cap.get("font") or fn, base * 0.92 * k), font(fn, base * 1.6 * k)
                sp = fk.getlength(" ")
                tot = sum((fb if i in idx else fk).getlength(w) for i, w in enumerate(ws)) + sp * (len(ws) - 1)
                if tot <= 0.88 * self.W or k < 0.5:
                    break
                k *= 0.92
            self._tata[key] = (ws, idx, fk, fb, sp, tot)
        ws, idx, fk, fb, sp, tot = self._tata[key]
        cap = tinggi_kapital(fb)[0]
        pad = int(fb.size * 0.45)
        im = Image.new("RGBA", (int(tot + 2 * pad), int(cap + 2 * pad + fb.size * 0.3)), (0, 0, 0, 0))
        x, base = pad, pad + cap
        for i, w in enumerate(ws):
            f = fb if i in idx else fk
            if i in idx:
                tx, (ox, oy) = teks_gaya(w, f, self.cap.get("warna_kunci") or "#FFFFFF",
                                         self.cap.get("gaya_kunci") or "polos", self.g["aksen"])
            else:
                tx, (ox, oy) = teks_im(w, f, self.cap["warna"], bayang=0.6)
            tempel(im, tx, x - ox, base - oy)
            x += f.getlength(w) + sp
        return im

    def posisi_caption(self, t, h):
        pos = self.cap.get("posisi", "dagu")
        if isinstance(pos, (int, float)):
            return float(pos) * self.H
        if pos == "bawah":
            return 0.72 * self.H
        s = self.kepala_layar(t)
        dst = s["dst"]
        broll = any(e.jenis == "broll" and e.aktif(t) for e in self.efek)
        if broll:
            return 0.7 * self.H
        fh = s["wajah"][3] - s["wajah"][1]
        y = s["dagu"] + 0.18 * fh + h / 2
        return clamp(y, max(dst[1] + 0.08 * dst[3], 0.25 * self.H), min(dst[1] + dst[3] - h, 0.8 * self.H))

    # ---- frame
    def frame(self, fi, arr):
        t = fi / self.fps
        W, H = self.W, self.H
        src_img = Image.fromarray(arr, "RGB")
        self.frame_src = src_img
        aktif = [e for e in self.efek if e.aktif(t)]
        for e in aktif:
            if not e.siap and e.jenis not in ("grade",):
                e.siapkan(t)
        src, dst, lay, p = self.peta(t)
        cv = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        if lay is not None and lay.jenis == "bingkai":
            lay.gambar_bingkai_bawah(cv, t, p)
        dw, dh = max(1, int(round(dst[2]))), max(1, int(round(dst[3])))
        sp = src_img.resize((dw, dh), Image.BICUBIC, box=(src[0], src[1], src[0] + src[2], src[1] + src[3]))
        for e in aktif:
            if e.jenis == "grade":
                sp = self.grade_im(sp, e.d.get("gaya", "hitam_putih"), e.kuat(t))
        blur = max([e.nilai(t) for e in aktif if e.blur] + [0.0])
        if blur > 0.003:
            sp = blur_cepat(sp, float(self.r.get("blur_px", 26)) * self.U * blur)
            redup = max([float(e.d.get("redup_latar", 0.12)) * e.nilai(t) for e in aktif if e.blur] + [0.0])
            if redup > 0:
                sp = Image.blend(sp, Image.new("RGB", sp.size, (0, 0, 0)), redup)
        cv.paste(sp, (int(round(dst[0])), int(round(dst[1]))))
        # lapis belakang (teks di belakang kepala)
        belakang = [e for e in aktif if e.lapis == "belakang" and hasattr(e, "gambar_lapis")]
        if belakang:
            bersih = cv.copy()
            for e in belakang:
                e.gambar_lapis(cv, t, "belakang")
            m = self.masker(fi)
            if m is not None:
                mm = m.resize((dw, dh), Image.BILINEAR,
                              box=(src[0] * m.width / W, src[1] * m.height / H, (src[0] + src[2]) * m.width / W,
                                   (src[1] + src[3]) * m.height / H))
                full = Image.new("L", (W, H), 0)
                full.paste(mm, (int(round(dst[0])), int(round(dst[1]))))
                cv = Image.composite(bersih, cv, full)
        if lay is not None:
            if lay.jenis == "split":
                lay.gambar_panel(cv, t, p)
            else:
                lay.gambar_bingkai_atas(cv, t, p)
        urut = LAYAR_PENUH + ["kolase", "kartu", "judul_carousel", "logo", "chip", "teks_besar", "teks_belakang",
                              "kata_tersebar"]
        for j in urut:
            for e in aktif:
                if e.jenis != j:
                    continue
                if hasattr(e, "gambar_lapis"):
                    e.gambar_lapis(cv, t, "depan")
                else:
                    e.gambar(cv, t)
        self.gambar_caption(cv, t)
        arr = np.asarray(cv.convert("RGB"))
        gl = [e.kuat(t) for e in aktif if e.jenis == "glitch"]
        if gl and max(gl) > 0.02:
            arr = self.glitch(arr, fi, max(gl))
        return arr

    def glitch(self, arr, fi, k):
        arr = arr.copy()
        H, W = arr.shape[:2]
        sh = int(0.018 * W * k)
        if sh:
            arr[:, :, 0] = np.roll(arr[:, :, 0], sh, axis=1)
            arr[:, :, 2] = np.roll(arr[:, :, 2], -sh, axis=1)
        rng = np.random.default_rng(fi * 7 + 3)
        for _ in range(int(3 + 7 * k)):
            y = int(rng.uniform(0, H))
            h = int(rng.uniform(0.005, 0.05) * H)
            dx = int(rng.uniform(-0.09, 0.09) * W * k)
            arr[y:y + h] = np.roll(arr[y:y + h], dx, axis=1)
        if k > 0.6:
            arr = np.clip(arr.astype(np.int16) + int(28 * (k - 0.6)), 0, 255).astype(np.uint8)
        return arr

    # ---- sfx otomatis
    def sfx(self):
        mode = self.r.get("sfx", "otomatis")
        out = [dict(x) for x in self.r.get("sfx_manual", [])]
        if mode == "mati":
            return out
        for e in self.efek:
            if e.d.get("sfx") is False:
                continue
            nama, db = SFX_DEFAULT.get(e.jenis, (None, 0))
            if isinstance(e.d.get("sfx"), str):
                nama = e.d["sfx"]
            if not nama:
                continue
            t = e.mulai
            if e.jenis in ("teks_besar", "teks_belakang"):
                if not e.siap:
                    try:
                        e.siapkan(e.mulai)
                    except Exception:
                        pass
                if getattr(e, "ts", None) and e.ts[0]:
                    t = e.ts[0][0]
            out.append({"t": round(max(0.0, t - 0.03), 3), "file": nama, "db": db})
        for e in self.efek:
            if e.jenis == "split" and isinstance(e.d.get("panel"), dict) and e.d["panel"].get("item"):
                ts = self.waktu_item(e.d["panel"]["item"], e.mulai + 0.5, e.selesai)
                out += [{"t": round(x, 3), "file": "klik", "db": -11} for x in ts]
            if e.jenis in SFX_ITEM and e.d.get("sfx") is not False:
                if not e.siap:
                    try:
                        e.siapkan(e.mulai)
                    except Exception:
                        continue
                nama, db = SFX_ITEM[e.jenis]
                out += [{"t": round(x, 3), "file": nama, "db": db} for x in getattr(e, "item_t", [])]
        out.sort(key=lambda x: x["t"])
        rapi = []
        for s in out:
            if rapi and s["t"] - rapi[-1]["t"] < 0.25:
                continue
            rapi.append(s)
        return rapi


# ------------------------------------------------------------------------------------------ IO
def baca_sumber(video, f0, n, W, H, fps):
    t0 = max(0.0, (f0 - 0.25) / fps)
    cmd = ["ffmpeg", "-v", "error"]
    if f0 > 0:
        cmd += ["-ss", f"{t0:.5f}"]
    cmd += ["-i", video, "-frames:v", str(n), "-vf", "scale=in_color_matrix=bt709:out_color_matrix=bt709,format=rgb24",
            "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    sz = W * H * 3
    try:
        for _ in range(n):
            b = p.stdout.read(sz)
            if len(b) < sz:
                break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally:
        p.stdout.close()
        p.wait()


def penyandi(path, W, H, fps_str, crf=18):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", fps_str,
           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
           "-preset", "medium", "-crf", str(crf), "-g", str(int(round(eval_fps(fps_str)))), "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def eval_fps(s):
    if "/" in str(s):
        a, b = str(s).split("/")
        return float(a) / float(b)
    return float(s)


def hitung_frame(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return int(r) if r.isdigit() else -1


def sidik(R, t0, t1, rencana_txt_extra):
    """Sidik isi chunk: elemen/kamera/kata yang menyentuh rentang ini + pengaturan global."""
    rel = [e.d for e in R.efek if e.mulai < t1 + 0.5 and e.selesai > t0 - 0.5]
    kam = [s for s in R.kamera if s["mulai"] < t1]
    kam = kam[-2:]
    kata = [k for k in R.kata if t0 - 1 <= k["s"] <= t1 + 1]
    glob = {k: v for k, v in R.r.items() if k not in ("efek", "kamera", "sfx_manual")}
    versi = hashlib.sha1(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:10]  # kode berubah -> render ulang
    blob = json.dumps([rel, kam, kata, glob, R.cap, rencana_txt_extra, versi], sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:16]


def render_rentang(R, f0, f1, out_path, crf=18):
    n = f1 - f0
    enc = penyandi(out_path, R.W, R.H, R.info["fps"], crf)
    i = 0
    for arr in baca_sumber(R.video, f0, n, R.W, R.H, R.fps):
        enc.stdin.write(R.frame(f0 + i, arr).tobytes())
        i += 1
    enc.stdin.close()
    enc.wait()
    for e in R.efek:
        v = getattr(e, "vid", None)
        for x in (v.values() if isinstance(v, dict) else [v]):
            if isinstance(x, VideoAset):
                x.tutup()
    return i


def cek(R):
    print(f"Video {R.W}x{R.H} @ {R.info['fps']} | {R.info['durasi']:.2f} dtk | {len(R.kata)} kata | "
          f"subjek {'ada' if R.subjek.ada else 'TIDAK ADA (posisi perkiraan)'}")
    zona = {"kartu": "atas", "logo": "atas", "kolase": "atas", "judul_carousel": "atas", "teks_besar": "tengah",
            "teks_belakang": "tengah", "kata_tersebar": "kata", "split": "layout", "bingkai": "layout",
            "broll": "layout", "grade": "grade", "sisipan": "layout", "layar_kata": "layout",
            "daftar_poin": "layout", "kartu_penutup": "layout", "bandingkan": "layout", "chip": "tengah",
            "glitch": "grade"}
    print(f"Tema: {R.nama_tema} | caption: {R.cap.get('gaya')} | aksen {R.g['aksen']}")
    ef = sorted(R.efek, key=lambda e: e.mulai)
    salah = 0
    print(f"\n{'mulai':>7} {'selesai':>7}  {'jenis':<15} isi")
    for e in ef:
        d = e.d
        isi = d.get("teks") or d.get("judul") or d.get("baris") or d.get("stempel") or d.get("gambar") or \
            d.get("video") or (d.get("panel") or {}).get("judul") or d.get("gaya") or ""
        print(f"{e.mulai:7.2f} {e.selesai:7.2f}  {e.jenis:<15} {str(isi)[:60]}")
        if e.selesai - e.mulai < e.masuk + e.keluar + 0.2 and e.jenis != "glitch":
            print(f"   ! terlalu singkat ({e.selesai - e.mulai:.2f} dtk) untuk animasi masuk+keluar")
            salah += 1
        for k in ("gambar", "video", "logo", "panel"):
            v = d.get(k)
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and os.path.splitext(x)[1] and not os.path.exists(x):
                    print(f"   ! berkas tidak ditemukan: {x}")
                    salah += 1
        if e.selesai > R.info["durasi"] + 0.01:
            print("   ! melewati akhir video")
            salah += 1
    for i, a in enumerate(ef):
        for b in ef[i + 1:]:
            if b.mulai >= a.selesai:
                break
            if zona.get(a.jenis) == zona.get(b.jenis) and zona.get(a.jenis) != "grade":
                print(f"   ! tumpang tindih di zona '{zona.get(a.jenis)}': {a.jenis} {a.mulai:.2f} dan "
                      f"{b.jenis} {b.mulai:.2f}")
                salah += 1
    kunci = [e for e in ef if e.jenis in ("teks_belakang", "logo")]
    for s in R.kamera[1:]:
        for e in kunci:
            if e.mulai < s["mulai"] < e.selesai:
                print(f"   ! kamera berubah di {s['mulai']:.2f} saat {e.jenis} {e.mulai:.2f} tampil (posisi meleset)")
                salah += 1
    for e in ef:
        if e.jenis == "teks_belakang":
            e.siapkan(e.mulai)
    print("\nKamera: " + ", ".join(f"{s['mulai']:.1f}s x{s.get('skala', 1.0)}" for s in R.kamera))
    tutup = sorted([(e.mulai, e.selesai) for e in ef if e.jenis != "grade"])
    kosong, last = [], 0.0
    for a, b in tutup:
        if a - last > 8:
            kosong.append((last, a))
        last = max(last, b)
    if R.info["durasi"] - last > 8:
        kosong.append((last, R.info["durasi"]))
    if kosong:
        print("Bagian tanpa grafis > 8 dtk (hanya caption + kamera): " +
              ", ".join(f"{a:.1f}-{b:.1f}" for a, b in kosong))
    per_menit = len([e for e in ef if e.jenis != "grade"]) / max(0.5, R.info["durasi"] / 60)
    print(f"Kepadatan: {per_menit:.1f} elemen per menit (video contoh: +-30/menit di 10 dtk awal, "
          f"+-10/menit sesudahnya)")
    print(f"SFX otomatis: {len(R.sfx())}")
    if R._warn:
        print(f"{len(R._warn)} peringatan (lihat di atas)")
    print("LULUS" if salah == 0 else f"{salah} MASALAH")
    return salah


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rencana", default="rencana.json")
    ap.add_argument("--cek", action="store_true")
    ap.add_argument("--frame", default="", help="daftar detik untuk pratinjau PNG, mis. 1.2,5,9.5")
    ap.add_argument("--only", default="", help="render uji rentang detik, mis. 0-6,20-26")
    ap.add_argument("--chunk", type=float, default=8.0, help="panjang chunk (detik)")
    ap.add_argument("--paksa", action="store_true")
    ap.add_argument("--audio", default="", help="audio final untuk digabung (mis. build/audio_final.wav)")
    ap.add_argument("--out", default="", help="MP4 akhir (dengan --audio)")
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()
    root = os.path.dirname(os.path.abspath(a.rencana))
    rencana = json.load(open(a.rencana, encoding="utf-8"))
    R = Renderer(rencana, root)
    build = os.path.join(root, "build")
    os.makedirs(build, exist_ok=True)
    json.dump({"sfx": R.sfx()}, open(os.path.join(build, "sfx_otomatis.json"), "w", encoding="utf-8"), indent=1)

    if a.cek:
        sys.exit(1 if cek(R) else 0)

    if a.frame:
        d = os.path.join(build, "pratinjau")
        os.makedirs(d, exist_ok=True)
        ims = []
        for x in a.frame.split(","):
            t = float(x)
            fi = min(R.info["frames"] - 1, int(round(t * R.fps)))
            arr = next(baca_sumber(R.video, fi, 1, R.W, R.H, R.fps))
            out = Image.fromarray(R.frame(fi, arr))
            p = os.path.join(d, f"f_{t:07.2f}.png")
            out.save(p)
            ims.append(out)
            print(p)
        th = 640
        tiles = [im.resize((int(im.width * th / im.height), th)) for im in ims]
        sheet = Image.new("RGB", (sum(x.width for x in tiles) + 8 * (len(tiles) - 1), th), (20, 20, 20))
        x = 0
        for tl in tiles:
            sheet.paste(tl, (x, 0))
            x += tl.width + 8
        sheet.save(os.path.join(d, "lembar.png"))
        print(os.path.join(d, "lembar.png"))
        return

    if a.only:
        for rg in a.only.split(","):
            t0, t1 = (float(x) for x in rg.split("-"))
            f0, f1 = int(round(t0 * R.fps)), min(R.info["frames"], int(round(t1 * R.fps)))
            out = os.path.join(build, f"uji_{t0:g}-{t1:g}.mp4")
            st = time.time()
            n = render_rentang(R, f0, f1, out, a.crf)
            print(f"{out}  ({n} frame, {n / max(0.01, time.time() - st):.1f} frame/dtk)")
        return

    cdir = os.path.join(build, "chunks")
    os.makedirs(cdir, exist_ok=True)
    F = R.info["frames"]
    step = max(1, int(round(a.chunk * R.fps)))
    daftar, st, total = [], time.time(), 0
    for k, f0 in enumerate(range(0, F, step)):
        f1 = min(F, f0 + step)
        path = os.path.join(cdir, f"c_{k:04d}.mp4")
        sd = sidik(R, f0 / R.fps, f1 / R.fps, a.crf)
        tanda = path + ".ok"
        daftar.append(path)
        if not a.paksa and os.path.exists(path) and os.path.exists(tanda) and open(tanda).read().strip() == sd:
            continue
        t_ = time.time()
        n = render_rentang(R, f0, f1, path, a.crf)
        nf = hitung_frame(path)
        if nf != f1 - f0:
            sys.exit(f"chunk {k} rusak: {nf} frame, seharusnya {f1 - f0}. Jalankan ulang perintah yang sama.")
        open(tanda, "w", encoding="utf-8").write(sd)
        total += n
        el = time.time() - st
        print(f"chunk {k + 1}/{(F + step - 1) // step}: {n} frame ({n / max(0.01, time.time() - t_):.1f} f/dtk), "
              f"berjalan {el:.0f} dtk", flush=True)
    for p in os.listdir(cdir):  # chunk sisa dari render lama yang lebih panjang
        full = os.path.join(cdir, p)
        if p.endswith(".mp4") and full not in daftar:
            os.remove(full)
    lst = os.path.join(cdir, "daftar.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        for p in daftar:
            fh.write(f"file '{os.path.abspath(p)}'\n")
    vid = os.path.join(build, "video_overlay.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("gagal menggabung chunk:\n" + r.stderr[-1500:])
    nf = hitung_frame(vid)
    print(f"{vid}: {nf} frame (seharusnya {F}){'' if nf == F else '  <-- TIDAK SAMA'}")
    if a.audio:
        out = a.out or os.path.join(root, "hasil.mp4")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", a.audio, "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                            "-movflags", "+faststart", out], capture_output=True, text=True)
        if r.returncode:
            sys.exit("gagal menggabung audio:\n" + r.stderr[-1500:])
        print("selesai:", out)


if __name__ == "__main__":
    main()
