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
    # panggung (lihat kelas Panggung): cahaya None = warna aksen; lantai: grid | perspektif | polos
    "latar_panggung": "#0D0F13", "cahaya": None, "kuat_cahaya": 0.3, "lantai": "grid", "panel": "#191C22",
    "panel_garis": "#FFFFFF26", "garis_pembicara": "#FFFFFF33", "hijau": "#4CAF6D", "merah": "#E5484D",
    "pindai": "#35D6E8", "bilah": "#2F6BFF", "ubin": ["#2A2E36", "#17191E"], "font_label": "space-grotesk",
    "gaya_label": "pita", "gaya_judul": "polos",
}
CAPTION = {"aktif": True, "gaya": "pil", "maks_kata": 2, "maks_huruf": 16, "huruf": "asli", "ukuran": 46,
           "font": None, "posisi": "dagu", "tekan": [], "warna": "#FFFFFF", "warna_tekan": None,
           "buang_filler": False, "font_kunci": None, "warna_kunci": None, "gaya_kunci": "polos",
           "gaya_tekan": None, "animasi_kunci": "pop", "warna_aktif": None,
           "jeda": 0.3, "tahan": 0.12}   # jeda yang memutus frasa; lama caption bertahan sesudah kata terakhir
# preset caption: nilai yang dipakai kalau tema/rencana tidak mengisinya sendiri
CAP_PRESET = {
    "pil": {"maks_kata": 2, "maks_huruf": 16},
    "polos": {"maks_kata": 3, "maks_huruf": 20},
    "bertingkat": {"maks_kata": 5, "maks_huruf": 34},
    "karaoke": {"maks_kata": 4, "maks_huruf": 24, "posisi": "bawah"},
    "campur": {"maks_kata": 3, "maks_huruf": 22},
    # susun: kata kunci besar rapat + kata kecil di sekitarnya; dipakai tema dokumenter, bara, puitis, halo, emas, kisah
    "susun": {"maks_kata": 5, "maks_huruf": 30, "tata": "tumpuk", "sejajar": "selang", "rapat": 0.3, "jarak": -0.04,
              "jarak_kecil": -0.02, "skala_kunci": 2.7, "skala_kecil": 1.1, "tebal_kecil": True, "miring_kecil": 0.0,
              "gaya_kecil": "polos", "animasi_kecil": "blur", "animasi_kunci": "blur", "warna_kunci": "#FFFFFF",
              "variasi": [], "khusus": {}, "titik": False, "cahaya": 0.0, "keluar": 0.16, "maks_kunci": 14,
              "bayang": 0.5,
              # hanya tata 'tingkat': huruf per baris, kali ukuran baris lanjutan, kali ukuran kelompok satu baris
              "maks_baris": 14, "naik_baris": 1.2, "skala_tunggal": 2.3, "kunci_otomatis": True},
    "kotak": {"maks_kata": 7, "maks_huruf": 36, "huruf": "judul", "ukuran": 48},
    "redup": {"maks_kata": 5, "maks_huruf": 32, "ukuran": 46, "posisi": "bawah"},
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
    "dokumenter": {  # putih rapat bertumpuk, kuning hanya di kata puncak, masuk/keluar lembut dari buram
        "gaya": {"aksen": "#F6C945", "font_kunci": "dm-sans", "font_ui": "dm-sans", "font_besar": "dm-sans",
                 "latar_sisipan": "blur"},
        "caption": {"gaya": "susun", "khusus": {"isi": "aksen", "skala": 3.1}, "posisi": "bergantian"},
        "efek": {"teks_besar": {"animasi": "blur"}, "teks_belakang": {"animasi": "blur"},
                 "sisipan": {"latar": "blur", "gaya_teks": "polos", "animasi": "blur"},
                 "daftar_poin": {"latar": "blur", "gaya_judul": "polos"}}},
    "bara": {  # huruf kecil bertumpuk, kata kunci menyala oranye, muncul per huruf
        "gaya": {"aksen": "#FF6B1A", "font_kunci": "plus-jakarta-sans", "font_besar": "plus-jakarta-sans",
                 "latar_sisipan": "gelap"},
        "caption": {"gaya": "susun", "huruf": "kecil", "warna_kunci": "aksen", "gaya_kunci": "pijar",
                    "animasi_kunci": "huruf", "titik": True, "cahaya": 0.42,
                    "variasi": [{}, {"miring": 0.2}, {"font": "dancing-script", "jarak": 0.0, "skala": 3.4}]},
        "efek": {"teks_besar": {"gaya_teks": "pijar", "warna": "aksen", "animasi": "huruf"},
                 "teks_belakang": {"gaya_teks": "pijar", "warna": "aksen", "animasi": "huruf"},
                 "sisipan": {"latar": "gelap", "gaya_teks": "pijar", "animasi": "huruf"},
                 "layar_kata": {"latar": ["#0B0908"], "warna_teks": ["aksen", "#FFFFFF"], "gaya_teks": "pijar"},
                 "daftar_poin": {"latar": "gelap", "gaya_judul": "pijar"}}},
    "puitis": {  # sans rapat besar + tulisan sambung merah, teks metalik, media dalam bingkai bulat
        "gaya": {"aksen": "#F0303A", "font_kunci": "dancing-script", "font_ui": "dm-sans", "font_besar": "dm-sans",
                 "latar_sisipan": "gelap"},
        "caption": {"gaya": "susun", "warna_kunci": "aksen", "jarak": 0.0, "skala_kunci": 4.0, "skala_kecil": 1.45,
                    "jarak_kecil": -0.05, "rapat": 0.12, "animasi_kunci": "huruf", "posisi": "atas", "bayang": 0.75,
                    "variasi": [{}, {"font": "dm-sans", "isi": ["#FFFFFF", "#B9BEC8", "#FFFFFF"], "gaya": "kilau",
                                     "jarak": -0.05, "skala": 2.8}]},
        "efek": {"teks_besar": {"gaya_teks": "kilau", "warna": ["#FFFFFF", "#AEB4C0", "#FFFFFF"], "animasi": "blur"},
                 "sisipan": {"latar": "gelap", "gaya_teks": "polos", "animasi": "huruf", "skala": 1.5},
                 "layar_kata": {"latar": ["#0B0B0D"], "warna_teks": ["aksen", "#FFFFFF"], "ukuran": 230},
                 "daftar_poin": {"latar": "gelap", "gaya_judul": "polos", "ukuran_judul": 120}}},
    "halo": {  # kata tipis miring + kata tebal miring bergradasi, benda mengitari kepala, angka naik
        "gaya": {"aksen": "#FF5A4F", "aksen2": "#9BE8F5", "font_kunci": "montserrat", "font_besar": "montserrat",
                 "latar_sisipan": "gelap"},
        "caption": {"gaya": "susun", "warna_kunci": "aksen", "gaya_kunci": "gradasi", "skala_kunci": 2.6,
                    "skala_kecil": 1.35, "tebal_kecil": False, "miring_kecil": 0.18, "variasi": [{"miring": 0.18}],
                    "maks_kata": 4, "maks_huruf": 24},
        "efek": {"teks_besar": {"gaya_teks": "gradasi", "warna": "aksen", "animasi": "blur"},
                 "teks_belakang": {"animasi": "blur"},
                 "sisipan": {"latar": "gelap", "gaya_teks": "gradasi", "animasi": "blur"},
                 "daftar_poin": {"latar": "gelap", "gaya_judul": "gradasi"}}},
    "emas": {  # kata mengalir naik lembut, kata kunci serif miring bergradasi emas, suasana gelap hangat
        "gaya": {"aksen": "#F9C354", "font_kunci": "playfair-miring", "font_besar": "playfair-display",
                 "font_ui": "plus-jakarta-sans", "latar_sisipan": "gelap"},
        "caption": {"gaya": "susun", "tata": "alir", "warna_kunci": "aksen",
                    "gaya_kunci": "gradasi", "skala_kunci": 2.0, "skala_kecil": 1.25, "tebal_kecil": True, "jarak": -0.01, "bayang": 0.7,
                    "jarak_kecil": 0.0, "animasi_kecil": "apung", "animasi_kunci": "apung"},
        "efek": {"teks_besar": {"gaya_teks": "gradasi", "warna": "aksen", "animasi": "apung"},
                 "teks_belakang": {"gaya_teks": "gradasi", "warna": "aksen",
                                   "animasi": "blur"},
                 "angka_naik": {"gaya_teks": "gradasi", "warna": "aksen"},
                 "sisipan": {"latar": "gelap", "gaya_teks": "gradasi", "animasi": "apung"},
                 "daftar_poin": {"latar": "gelap", "gaya_judul": "gradasi"}}},
    "terakota": {  # panggung gelap + kartu pembicara, aksen terakota, judul berlabel, caption kotak dua baris
        "gaya": {"aksen": "#E07B54", "aksen2": "#5F97CF", "font_kunci": "poppins", "font_ui": "poppins", "font_besar": "poppins",
                 "latar_sisipan": "grid_gelap", "latar_panggung": "#0E1412", "kuat_cahaya": 0.23, "panel": "#171D1A",
                 "hijau": "#7FA35E", "merah": "#D9483B", "ubin": ["#262D29", "#141917"], "pindai": "aksen",
                 "bilah": "aksen"},
        "caption": {"gaya": "kotak"},
        "efek": {"teks_besar": {"gaya_teks": "polos", "animasi": "naik"},
                 "sisipan": {"latar": "grid_gelap", "gaya_teks": "polos", "animasi": "naik"},
                 "layar_kata": {"latar": ["#0E1412"], "warna_teks": ["aksen", "#FFFFFF"]},
                 "daftar_poin": {"latar": "grid_gelap", "gaya_judul": "polos"}, "chip": {"gaya": "putih"}}},
    "podium": {  # biru tua + emas bergradasi + cyan, lantai perspektif, caption redup lalu terang
        "gaya": {"aksen": "#F0C75A", "aksen2": "#22E6F5", "font_kunci": "outfit", "font_ui": "outfit", "font_besar": "outfit",
                 "latar_sisipan": "gelap", "latar_panggung": "#071A45", "cahaya": "#2460D8", "kuat_cahaya": 0.5,
                 "lantai": "perspektif", "panel": "#12357AE6", "panel_garis": "#5B8DEB66", "garis_pembicara": "aksen",
                 "hijau": "#1FBF8F", "merah": "#E23B4E", "ubin": ["#2A5BC4", "#12357A"], "pindai": "#22E6F5",
                 "bilah": "#2F7DE8", "gaya_label": "polos", "gaya_judul": "gradasi"},
        "caption": {"gaya": "redup"},
        "efek": {"panggung": {"pembicara": "lebar"},
                 "teks_besar": {"gaya_teks": "gradasi", "warna": "aksen", "animasi": "naik"},
                 "teks_belakang": {"gaya_teks": "gradasi", "warna": "aksen", "animasi": "blur"},
                 "angka_naik": {"gaya_teks": "gradasi", "warna": "aksen"},
                 "sisipan": {"latar": "warna", "warna_latar": "#071A45", "gaya_teks": "gradasi", "animasi": "naik"},
                 "layar_kata": {"latar": ["#071A45"], "warna_teks": ["aksen", "#FFFFFF"]},
                  "daftar_poin": {"latar": "warna", "warna_latar": "#071A45", "gaya_judul": "gradasi"}}},
    "kisah": {  # narasi di atas montase cuplikan; caption tumbuh baris demi baris, ditutup kata emas (ref: refleksi pengajar)
        "gaya": {"aksen": "#F2AF3E", "font_kunci": "poppins", "font_ui": "poppins", "font_besar": "poppins",
                 "font_judul": "poppins", "latar_sisipan": "blur"},
        "caption": {"gaya": "susun", "tata": "tingkat", "huruf": "kecil", "maks_kata": 7, "maks_huruf": 44,
                    "warna_kunci": "aksen", "skala_kunci": 2.9, "skala_kecil": 1.8, "tebal_kecil": False,
                    "jarak": -0.05, "jarak_kecil": -0.05, "rapat": 0.26, "bayang": 0.6, "keluar": 0.14,
                    "posisi": 0.67, "jeda": 0.8, "tahan": 0.6, "tebal_semu": 0.012},
        "efek": {"teks_besar": {"animasi": "blur", "warna": "aksen"}, "teks_belakang": {"animasi": "blur"},
                 "sisipan": {"latar": "blur", "gaya_teks": "polos", "animasi": "blur"},
                 "daftar_poin": {"latar": "blur", "gaya_judul": "polos"},
                 "suasana": {"lapisan": ["alas"]}, "kartu_penutup": {"latar": "serat"}}},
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
    "orbit": (0.3, 0.25), "angka_naik": (0.25, 0.25), "bingkai_media": (0.35, 0.22), "sketsa": (0.1, 0.25),
    "jejak": (0.2, 0.2), "putar_ulang": (0.35, 0.25), "kilat": (0.04, 0.04), "suasana": (0.6, 0.6),
    "panggung": (0.45, 0.4), "judul_atas": (0.2, 0.2), "stiker": (0.16, 0.16), "kartu_follow": (0.4, 0.3),
    "catatan": (0.25, 0.2), "montase": (0.0, 0.0),
}
TANPA_CAPTION = {"teks_belakang", "teks_besar", "kata_tersebar", "sisipan", "layar_kata", "daftar_poin",
                 "kartu_penutup", "angka_naik", "sketsa"}
BLUR_DEFAULT = {"kartu", "judul_carousel", "kolase"}
LAYOUT = {"split", "bingkai", "panggung"}
LAYAR_PENUH = ["broll", "bandingkan", "sisipan", "layar_kata", "daftar_poin", "kartu_penutup",
               "bingkai_media", "sketsa"]
LATAR_SAJA = {"grade", "suasana", "catatan"}   # bukan grafis: tidak dihitung kepadatan dan tumpang tindih
SFX_DEFAULT = {"teks_besar": ("impact", -9), "teks_belakang": ("pop", -10), "kartu": ("whoosh", -9),
               "kolase": ("whoosh", -9), "judul_carousel": ("whoosh", -9), "logo": ("pop", -7),
               "split": ("swoosh", -8), "bingkai": ("swoosh", -8), "broll": ("swoosh", -9),
               "sisipan": ("swoosh", -9), "bandingkan": ("whoosh", -9), "kartu_penutup": ("ding", -10),
               "glitch": ("glitch", -11), "orbit": ("pop", -8), "angka_naik": ("whoosh", -10),
               "bingkai_media": ("swoosh", -9), "sketsa": ("swoosh", -10), "putar_ulang": ("whoosh", -9),
               "kilat": ("whoosh", -9), "panggung": ("swoosh", -9), "judul_atas": ("pop", -9),
               "stiker": ("impact", -12), "kartu_follow": ("whoosh", -10)}
SFX_ITEM = {"layar_kata": ("klik", -12), "daftar_poin": ("klik", -11), "chip": ("pop", -12), "jejak": ("pop", -10),
            "panggung": ("pop", -13), "kartu_follow": ("klik", -8)}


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
    if isinstance(c, (list, tuple)) and c and isinstance(c[0], str):   # daftar warna gradasi: pakai yang pertama
        c = c[0]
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
    | garis (garis tepi hitam) | pijar | gradasi | gradasi_datar | kilau | lembut (lihat teks_kaya). Kembalikan (im, (ox, oy_baseline)) seperti teks_im."""
    if gaya in (None, "polos"):
        return teks_im(teks, fnt, isi, bayang=0.35)
    if gaya == "garis":
        return teks_im(teks, fnt, isi, bayang=0.5, garis=max(2, int(fnt.size * 0.07)))
    if gaya in GAYA_KAYA:
        return teks_kaya(teks, fnt, isi, gaya, aksen)[:2]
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
    elif animasi == "apung":
        naik = (1 - e_out(clamp((t - tw) / 0.3))) * fnt.size * 0.34
        a = clamp((t - tw) / 0.22) * a_luar
    elif animasi == "huruf":
        q = clamp((t - tw + 0.03) / min(0.42, 0.14 + 0.035 * len(w)))
        a = a_luar
        if q < 1:
            im = sapu_huruf(im, ox, lw, q, fnt.size)
    cxw, cyw = x + lw / 2, baseline - cap / 2 + naik
    dx = im.width / 2 - (ox + lw / 2)
    dy = im.height / 2 - (oy - cap / 2)
    tempel_tengah(cv, im, cxw + dx * sk, cyw + dy * sk, a, sk)


# ---- teks kaya: gradasi, pijar, kilau, jarak huruf rapat, miring buatan
GAYA_KAYA = {"pijar", "gradasi", "gradasi_datar", "kilau", "lembut"}


def terangkan(c, k=0.5):
    r = warna(c)
    return tuple(int(lerp(v, 255, k)) for v in r[:3]) + (r[3],)


def hampir_putih(c):
    return not (isinstance(c, (list, tuple)) and c and isinstance(c[0], str)) and min(warna(c)[:3]) > 225


def lebar_kaya(teks, fnt, jarak=0.0):
    return fnt.getlength(teks) + jarak * fnt.size * max(0, len(teks) - 1)


def isi_gradasi(w, h, isi, gaya, x0, x1, y0, y1):
    """Bidang warna RGB (h, w, 3) untuk isi huruf."""
    if isinstance(isi, (list, tuple)) and isi and isinstance(isi[0], str):
        kol = [warna(c)[:3] for c in isi]
    else:
        kol = [terangkan(isi, 0.55)[:3], warna(isi)[:3], gelapkan(isi, 0.84)[:3]]
    kol = np.array(kol, np.float32)
    xx = (np.arange(w, dtype=np.float32)[None, :] - x0) / max(1.0, x1 - x0)
    yy = (np.arange(h, dtype=np.float32)[:, None] - y0) / max(1.0, y1 - y0)
    if gaya == "gradasi_datar":
        u = np.broadcast_to(xx, (h, w))
    elif gaya == "kilau":
        u = 0.62 * xx + 0.38 * yy
    else:
        u = np.broadcast_to(yy, (h, w))
    u = np.clip(u, 0, 1) * (len(kol) - 1)
    i = np.minimum(u.astype(int), len(kol) - 2) if len(kol) > 1 else np.zeros_like(u, int)
    f = (u - i)[..., None]
    return kol[i] * (1 - f) + kol[np.minimum(i + 1, len(kol) - 1)] * f


def teks_kaya(teks, fnt, isi, gaya="polos", aksen=None, miring=0.0, jarak=0.0, bayang=0.45, garis=0.0):
    """Teks dengan isi bergradasi/bercahaya, jarak huruf (fraksi ukuran), dan kemiringan buatan.
    Kembalikan (im, (ox, oy_baseline), lebar, batas_kanan_tiap_huruf)."""
    aksen = aksen or "#FFD84D"
    if gaya in ("pijar", "gradasi", "gradasi_datar", "kilau") and hampir_putih(isi):
        isi = aksen
    key = ("kaya", teks, getattr(fnt, "path", id(fnt)), fnt.size, str(isi), gaya, str(aksen), miring, jarak, bayang, garis)
    if key in TEKS_CACHE:
        return TEKS_CACHE[key]
    s = fnt.size
    asc, desc = fnt.getmetrics()
    pad = int(s * {"pijar": 1.05, "lembut": 0.6}.get(gaya, 0.4)) + 4
    n = len(teks)
    pos, batas, x = [], [], 0.0
    for i, ch in enumerate(teks):
        pos.append(x)
        x += (fnt.getlength(teks[i:i + 2]) - fnt.getlength(teks[i + 1])) if i + 1 < n else fnt.getlength(ch)
        if i + 1 < n:
            x += jarak * s
        batas.append(x)
    maju = x
    m = Image.new("L", (int(math.ceil(maju)) + 2 * pad, asc + desc + 2 * pad), 0)
    dm = ImageDraw.Draw(m)
    gs = int(round(garis * s))          # tebal semu: garis tipis sewarna huruf, untuk font tanpa bobot Medium
    if abs(jarak) < 1e-4:
        dm.text((pad, pad), teks, font=fnt, fill=255, stroke_width=gs)
    else:                              # huruf demi huruf; lighten supaya huruf yang bersentuhan tidak saling hapus
        for ch, px in zip(teks, pos):
            lp = Image.new("L", m.size, 0)
            ImageDraw.Draw(lp).text((pad + px, pad), ch, font=fnt, fill=255, stroke_width=gs)
            m = ImageChops.lighter(m, lp)
    ox, oy = pad, pad + asc
    if miring:
        m = m.transform((int(m.width + miring * m.height), m.height), Image.AFFINE,
                        (1, miring, -miring * oy, 0, 1, 0), Image.BICUBIC)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if bayang > 0:
        sh = m.filter(ImageFilter.GaussianBlur(s * 0.07)).point(lambda v: int(v * bayang))
        lay = Image.new("RGBA", m.size, (0, 0, 0, 0))
        lay.putalpha(ImageChops.offset(sh, 0, int(s * 0.035)))
        im.alpha_composite(lay)
    cap_top = oy - tinggi_kapital(fnt)[0]
    if gaya == "pijar":
        c = warna(isi if isinstance(isi, str) or not isinstance(isi[0], str) else isi[0])
        for r, k in ((s * 0.42, 0.75), (s * 0.12, 1.0)):
            g = m.filter(ImageFilter.GaussianBlur(r)).point(lambda v, k=k: min(255, int(v * k)) if v > 3 else 0)
            lay = Image.new("RGBA", m.size, c[:3] + (0,))
            lay.putalpha(g)
            im.alpha_composite(lay)
        xx = (np.arange(m.width, dtype=np.float32) - (ox + maju * 0.52)) / max(1.0, 0.24 * maju)
        yy = (np.arange(m.height, dtype=np.float32) - (oy - (oy - cap_top) * 0.45)) / max(1.0, 0.75 * (oy - cap_top))
        inti = np.exp(-(xx[None, :] ** 2) - (yy[:, None] ** 2))[..., None] * 0.85
        rgb = np.array(c[:3], np.float32) * (1 - inti) + np.array(terangkan(c, 0.68)[:3], np.float32) * inti
    elif gaya == "lembut":
        g = m.filter(ImageFilter.GaussianBlur(s * 0.16)).point(lambda v: int(v * 0.5))
        lay = Image.new("RGBA", m.size, warna(isi)[:3] + (0,))
        lay.putalpha(g)
        im.alpha_composite(lay)
        rgb = np.broadcast_to(np.array(warna(isi)[:3], np.float32), (m.height, m.width, 3))
    elif gaya in GAYA_KAYA:
        rgb = isi_gradasi(m.width, m.height, isi, gaya, ox, ox + maju, cap_top, oy + desc * 0.25)
    else:
        rgb = np.broadcast_to(np.array(warna(isi)[:3], np.float32), (m.height, m.width, 3))
    lay = Image.fromarray(np.dstack([rgb, np.asarray(m, np.float32)]).clip(0, 255).astype(np.uint8), "RGBA")
    im.alpha_composite(lay)
    r = (im, (ox, oy), maju, batas)
    if len(TEKS_CACHE) > 4000:
        TEKS_CACHE.clear()
    TEKS_CACHE[key] = r
    return r


def sapu_huruf(im, ox, maju, q, s):
    """Munculkan huruf dari kiri ke kanan: yang baru lewat masih buram, lalu menajam."""
    lunak = 0.55 * s
    depan = q * (maju + 2.2 * lunak)
    x = np.arange(im.width, dtype=np.float32) - ox
    tajam = np.clip((depan - lunak - x) / lunak, 0, 1)
    ada = np.clip((depan - x) / lunak, 0, 1)
    bl = im.filter(ImageFilter.GaussianBlur(max(1.0, s * 0.1)))
    out = None
    for src, k in ((bl, np.clip(ada - tajam, 0, 1)), (im, tajam)):
        a = np.asarray(src.getchannel("A"), np.float32) * k[None, :]
        lp = src.copy()
        lp.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
        if out is None:
            out = lp
        else:
            out.alpha_composite(lp)
    return out


def gambar_kata_kaya(cv, w, fnt, x, baseline, t, tw, st, a_luar=1.0):
    """Gambar satu kata bergaya st = {isi, gaya, aksen, miring, jarak, animasi, bayang}; tepi kiri x, muncul di tw."""
    if t < tw - 1e-6 or a_luar <= 0.004 or not w:
        return
    im, (ox, oy), maju, _ = teks_kaya(w, fnt, st.get("isi", "#FFFFFF"), st.get("gaya", "polos"), st.get("aksen"),
                                      float(st.get("miring", 0)), float(st.get("jarak", 0)), float(st.get("bayang", 0.45)),
                                      float(st.get("garis", 0)))
    s, el, an = fnt.size, t - tw, st.get("animasi", "blur")
    a, dy, sk = 1.0, 0.0, 1.0
    if an == "huruf":
        q = clamp((el + 0.03) / min(0.42, 0.14 + 0.035 * len(w)))
        if q < 1:
            im = sapu_huruf(im, ox, maju, q, s)
    elif an == "blur":
        p = e_out(clamp(el / 0.26))
        a = clamp((el + 0.03) / 0.18)
        if (1 - p) * s * 0.24 > 0.6:
            im = im.filter(ImageFilter.GaussianBlur((1 - p) * s * 0.24))
    elif an == "apung":
        dy = (1 - e_out(clamp(el / 0.3))) * s * 0.34
        a = clamp((el + 0.03) / 0.22)
    elif an == "pop":
        sk = lerp(1.25, 1.0, e_out(clamp(el / 0.16)))
        a = clamp((el + 0.03) / 0.08)
    if sk != 1.0:
        tempel_tengah(cv, im, x - ox + im.width / 2, baseline - oy + im.height / 2, a * a_luar, sk)
    else:
        tempel(cv, im, x - ox, baseline - oy + dy, a * a_luar)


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


def pilih_penutup(kata, tekan=(), otomatis=True):
    """Kata berwarna untuk tata 'tingkat': semua kata 'tekan'; kalau tidak ada, kata isi terakhir frasa >= 3 kata
    atau frasa penutup kalimat. Boleh kosong: frasa penyambung sengaja dibiarkan putih."""
    n = [norm_kata(w) for w in kata]
    tk = {norm_kata(x) for x in tekan}
    ada = {i for i, x in enumerate(n) if x and x in tk}
    if ada or not otomatis:
        return ada
    if len(kata) >= 3 or (len(kata) == 2 and re.search(r"[.?!…]$", kata[-1])):
        i = len(kata) - 1
        if n[i] not in STOP and (len(n[i]) >= 4 or re.search(r"\d", n[i])):
            return {i}
    return set()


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
        belakang = self.jenis in ("teks_belakang", "orbit") or \
            (self.jenis == "angka_naik" and d.get("visual", "gelombang") == "gelombang")
        self.lapis = d.get("lapis", "belakang" if belakang else "depan")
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


class Montase(Efek):
    """Deretan cuplikan layar penuh di bawah narasi, potong langsung. Waktu ganti cuplikan otomatis di awal frasa
    caption atau di kata kuncinya, kecuali cuplikan diberi 't' atau 'kata'."""
    EKST = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi")

    def siapkan(self, t):
        R, d = self.R, self.d
        self.klip = []
        for k in d.get("klip", []):
            if isinstance(k, str):
                k = {"video" if k.lower().endswith(self.EKST) else "gambar": k}
            self.klip.append(dict(k))
        self.img, self.vid = {}, {}
        for i, k in enumerate(self.klip):
            f = k.get("video") or k.get("gambar")
            if not k.get("pembicara") and not (f and os.path.exists(f)):
                R.peringatan(f"montase {self.mulai:.2f}: cuplikan {i + 1} tidak ditemukan: {f}")
        self.item_t = self.bagi()
        self.siap = True

    def bagi(self):
        """Waktu mulai tiap cuplikan."""
        R, n = self.R, len(self.klip)
        if not n:
            return []
        if any(k.get("t") is not None or k.get("kata") for k in self.klip):
            ts = R.waktu_item([k if k.get("t") is not None or k.get("kata") else {"kata": "-"} for k in self.klip],
                              self.mulai, self.selesai)
            return [self.mulai] + ts[1:]
        calon = set()
        for g in R.grup_caption:
            calon.add(g["s"])
            idx = pilih_penutup([k["w"] for k in g["kata"]], R.cap.get("tekan", []))
            calon |= {g["kata"][i]["s"] for i in idx}
        jarak = float(self.d.get("jarak_min", 0.7))
        ts, lama = [self.mulai], (self.selesai - self.mulai) / n
        for i in range(1, n):
            ideal, bawah = self.mulai + i * lama, ts[-1] + min(jarak, 0.6 * lama)
            atas = self.selesai - (n - i) * min(jarak, 0.6 * lama)
            c = [x - 0.03 for x in calon if bawah <= x - 0.03 <= atas and abs(x - ideal) <= 0.6 * lama]
            ts.append(min(c, key=lambda x: abs(x - ideal)) if c else clamp(ideal, bawah, max(bawah, atas)))
        return ts

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        i = max([j for j, x in enumerate(self.item_t) if x <= t + 1e-6] or [0])
        if i >= len(self.klip) or self.klip[i].get("pembicara"):
            return
        k, t0 = self.klip[i], self.item_t[i]
        t1 = self.item_t[i + 1] if i + 1 < len(self.item_t) else self.selesai
        fx, fy = k.get("fokus", (0.5, 0.5))
        if k.get("video"):
            if not os.path.exists(k["video"]):
                return
            if i not in self.vid:
                for v in self.vid.values():      # cuplikan sebelumnya sudah lewat
                    v.tutup()
                self.vid[i] = VideoAset(k["video"], R.W, R.H, R.fps)
            im, kuat = self.vid[i].get(float(k.get("dari", 0)) + t - t0), 0.03
        else:
            if i not in self.img:
                g = muat_gambar(k.get("gambar"))
                self.img = {i: cover(g, R.W, R.H, fx, fy) if g is not None else None}
            im, kuat = self.img[i], 0.08
            if im is None:
                return
        p = clamp((t - t0) / max(0.1, t1 - t0))
        dorong = float(k.get("dorong", self.d.get("dorong", kuat)))
        z = 1 + dorong * (p if i % 2 == 0 else 1 - p)
        if z > 1.0005:
            bw, bh = R.W / z, R.H / z
            x0, y0 = (R.W - bw) * fx, (R.H - bh) * fy
            im = im.resize((R.W, R.H), Image.BICUBIC, box=(x0, y0, x0 + bw, y0 + bh))
        tempel(cv, R.rona(im.convert("RGB")).convert("RGBA"), 0, 0)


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


# rona warna: matriks RGB (saturasi + arah warna) lalu kurva per kanal
def _jenuh(k, r=1.0, g=1.0, b=1.0):
    y = (0.299, 0.587, 0.114)
    return tuple(v for i, sk in enumerate((r, g, b))
                 for v in [((1 - k) * y[j] + (k if i == j else 0.0)) * sk for j in range(3)] + [0.0])


RONA = {
    "krem": (_jenuh(0.62), (lambda x: 0.075 + 0.93 * x, lambda x: 0.06 + 0.9 * x, lambda x: 0.05 + 0.8 * x)),
    "emas": (_jenuh(0.72), (lambda x: 1.07 * x ** 1.08 + 0.015, lambda x: 0.97 * x ** 1.12, lambda x: 0.8 * x ** 1.18)),
    "malam": (_jenuh(0.7), (lambda x: 0.8 * x ** 1.35, lambda x: 0.84 * x ** 1.3, lambda x: 0.03 + 0.9 * x ** 1.2)),
}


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
            px = float(b.get("ukuran", self.PERAN.get(peran, 104) * (float(d.get("skala", 1)) if peran != "kecil" else 1))) * U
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
        self.tengah = d.get("tata") == "tengah"      # tiap butir di tengah layar, bernomor
        if self.tengah:
            maks = 0.84 * R.W
        nomor = self.tengah and d.get("nomor", True)
        rows = [bungkus(f"{k + 1}. {it['teks']}" if nomor else it["teks"], self.f, maks)
                for k, it in enumerate(self.items)]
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
            jx = R.W / 2 - self.fj.getlength(self.d["judul"]) / 2 if self.tengah else self.x0 - 0.035 * R.W
            gambar_kata(cv, self.d["judul"], self.fj, jx, self.jy, t, self.mulai, a,
                        R.g["aksen"], self.d.get("gaya_judul", "timbul"), "blur", aksen=R.g["aksen"])
        asc = self.f.getmetrics()[0]
        for k, (lines, y) in enumerate(self.pos):
            tk = self.item_t[k]
            if t < tk:
                continue
            p = e_out(clamp((t - tk) / 0.3))
            if not self.tengah:
                tempel_tengah(cv, self.titik, self.x0 - 0.035 * R.W, y + asc * 0.62, a * p, 0.3 + 0.7 * p)
            for j, ln in enumerate(lines):
                x = R.W / 2 - self.f.getlength(ln) / 2 if self.tengah else self.x0
                gambar_kata(cv, ln, self.f, x, y + j * self.lh + asc, t, tk + 0.04 * j, a, isi, "polos", "blur")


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
        self.kertas = lt in ("serat", "kertas", "putih")
        if self.kertas:                    # latar terang: tanpa gelombang, teks gelap, logo tertulis dari kiri
            self.bg = R.latar_im(lt)
        else:
            lt = [lt, gelapkan(lt, 0.35)] if isinstance(lt, str) else lt
            self.bg = gradien(R.W, R.H, lt[0], lt[1])
        self.tulis = float(d.get("tulis", min(2.2, 0.45 * (self.selesai - self.mulai)) if self.kertas else 0))
        self.logo = muat_gambar(d.get("logo"))
        if self.logo is not None:
            self.logo.thumbnail((int(0.55 * R.W), int(0.18 * R.H)), Image.LANCZOS)
            if self.tulis > 0:             # ruang untuk tepi sapuan yang buram
                self.logo = ImageOps.expand(self.logo, int(0.12 * self.logo.width), (0, 0, 0, 0))
        self.teks = d.get("teks", "")
        px = float(d.get("ukuran", 120)) * U
        fn = d.get("font", R.g["font_judul"])
        self.f = font(fn, px)
        while self.teks and self.f.getlength(self.teks) > 0.84 * R.W and px > 30:
            px *= 0.92
            self.f = font(fn, px)
        self.fs = font(R.g["font_ui"], 44 * U, tebal=False)
        self.wt = d.get("warna_teks", R.g["tinta"] if self.kertas else "#FFFFFF")
        self.ws = R.g["tinta"] if self.kertas else "#FFFFFFDD"
        self.cta = R.pil(d["cta"], ukuran=36, latar=R.g["tinta"] if self.kertas else "#FFFFFF2E", isi="#FFFFFF") \
            if d.get("cta") else None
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
        for k in range(0 if self.kertas else 11):
            y0 = R.H * (0.35 + k * 0.065)
            pts = [(x, y0 + math.sin(x / R.W * 2.4 + fase + k * 0.35) * 0.05 * R.H - x / R.W * 0.12 * R.H)
                   for x in range(0, R.W + 41, 40)]
            dg.line(pts, fill=(255, 255, 255, 38), width=max(1, int(3 * U)))
        lay.alpha_composite(gel)
        tm = self.mulai + 0.15
        if self.logo is not None and self.tulis > 0:
            q = clamp((t - tm) / self.tulis)
            lg = self.logo if q >= 1 else sapu_huruf(self.logo, 0, self.logo.width, q, 0.22 * self.logo.width)
            if q > 0:
                tempel_tengah(lay, lg, R.W / 2, 0.44 * R.H)
            yb = 0.44 * R.H + self.logo.height / 2 - 0.12 / 1.24 * self.logo.width + 0.05 * R.H
            tm += self.tulis - 0.3
        elif self.logo is not None:
            p = e_out(clamp((t - tm) / 0.45))
            lg = self.logo if p > 0.98 else self.logo.filter(ImageFilter.GaussianBlur((1 - p) * 14 * U))
            tempel_tengah(lay, lg, R.W / 2, 0.44 * R.H, p, lerp(1.08, 1.0, p))
            yb = 0.44 * R.H + self.logo.height / 2 + 0.05 * R.H
        else:
            cap = tinggi_kapital(self.f)[0]
            x0, yt = R.W / 2 - self.f.getlength(self.teks) / 2, 0.44 * R.H + cap / 2
            if self.kertas:
                tx, (ox, oy) = teks_im(self.teks, self.f, self.wt, bayang=0)
                q = clamp((t - tm) / max(0.1, self.tulis))
                tx = tx if q >= 1 else sapu_huruf(tx, ox, self.f.getlength(self.teks), q, self.f.size)
                if q > 0:
                    tempel(lay, tx, x0 - ox, yt - oy)
                tm += max(0.0, self.tulis - 0.3)
            else:
                gambar_kata(lay, self.teks, self.f, x0, yt, t, tm, 1.0, self.wt, self.d.get("gaya_teks", "polos"), "blur")
            yb = 0.44 * R.H + cap / 2 + 0.06 * R.H
        if self.d.get("sub") and t >= tm + 0.3:
            s = self.d["sub"]
            if self.kertas:
                tx, (ox, oy) = teks_im(s, self.fs, self.ws, bayang=0)
                tempel(lay, tx, R.W / 2 - self.fs.getlength(s) / 2 - ox, yb - oy, clamp((t - tm - 0.3) / 0.45))
            else:
                gambar_kata(lay, s, self.fs, R.W / 2 - self.fs.getlength(s) / 2, yb, t, tm + 0.3, 1.0, self.ws,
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


class Orbit(Efek):
    """Benda mengitari kepala (di belakang orang bila masker ada): tanda tanya, ikon, bendera, atau foto.
    bentuk 'busur' = kipas setengah lingkaran di atas kepala; 'putar' = cincin penuh yang berputar pelan."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        items = normal_item(d.get("item") or [d.get("teks", "?")])
        if len(items) == 1 and int(d.get("jumlah", 5)) > 1:
            items = [dict(items[0]) for _ in range(int(d.get("jumlah", 5)))]
        self.bentuk = d.get("bentuk", "busur")
        s = R.kepala_layar(min(self.selesai - 0.05, self.mulai + 0.3))
        self.ada_masker = self.lapis == "belakang" and R.masker_ada(self.mulai, self.selesai)
        w = s["wajah"]
        self.cx, self.cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        th = s["dagu"] - s["atas"]
        self.rx = min(max(0.95 * th, 0.24 * min(R.W, R.H)) * float(d.get("jari", 1.0)), 0.43 * R.W)
        self.ry = min(self.rx * 1.05, self.cy - 0.07 * R.H)
        if self.ry < 0.62 * th:
            R.peringatan(f"orbit {self.mulai:.2f}: ruang di atas kepala sempit; benda akan banyak tertutup kepala. "
                         "Pakai chip atau logo.")
            self.ry = max(self.ry, 0.62 * th)
        n = len(items)
        if self.bentuk == "putar":
            self.sudut = [2 * math.pi * k / n - math.pi / 2 for k in range(n)]
        else:
            a0, a1 = math.radians(192), math.radians(348)
            self.sudut = [a0 + (a1 - a0) * (k + 0.5) / n for k in range(n)]
        dasar = float(d.get("ukuran", 0.115 if self.bentuk == "busur" else 0.075)) * min(R.W, R.H)
        self.benda = []
        for k, it in enumerate(items):
            tengah = 1 - abs((k + 0.5) / n - 0.5) * 2 if self.bentuk == "busur" else 0.6
            px = dasar * (0.62 + 0.62 * tengah) if self.bentuk == "busur" else dasar
            if it.get("gambar"):
                g = muat_gambar(it["gambar"])
                if g is None:
                    R.peringatan(f"orbit {self.mulai:.2f}: gambar tidak ditemukan: {it['gambar']}")
                    g = Image.new("RGBA", (64, 64), (90, 90, 90, 255))
                k_ = 1.9 if d.get("foto", False) else 1.0
                if d.get("foto", False):
                    muat = max(1.35 * (s["atas"] - 0.02 * R.H), 0.09 * R.H)      # tinggi kartu mengikuti ruang di atas kepala
                    k_ = min(k_, muat / (px * 1.25))
                    im = bulatkan(cover(g, px * k_, px * k_ * 1.25), 14 * U)
                else:
                    g = g.copy()
                    g.thumbnail((int(px * 1.15), int(px * 1.15)), Image.LANCZOS)
                    im = g
            elif it.get("ikon"):
                im = ikon_kotak(R, it, int(px), k)
            else:
                f = font(d.get("font", R.g["font_kunci"]), px * 1.25)
                im, _, _, _ = teks_kaya(str(it.get("teks", "?")), f, it.get("warna", d.get("warna", R.g.get("aksen2") or R.g["aksen"])),
                                        d.get("gaya_teks", "gradasi"), R.g["aksen"], miring=0.0, bayang=0.5)
            self.benda.append(im)
        if any(it.get("kata") or it.get("t") is not None for it in items):
            self.item_t = R.waktu_item(items, self.mulai, self.selesai)
        else:
            self.item_t = [self.mulai + 0.045 * k for k in range(n)]
        self.siap = True

    def area(self):
        return None

    def gambar_lapis(self, cv, t, lapis):
        if not self.siap:
            self.siapkan(t)
        if lapis != ("belakang" if self.ada_masker else "depan"):
            return
        R = self.R
        pout = self.fase(t)[1]
        a = 1 - e_in(pout)
        s = R.kepala_layar(t)
        cx = lerp(self.cx, (s["wajah"][0] + s["wajah"][2]) / 2, 0.8)
        cy = self.cy
        el = t - self.mulai
        if self.bentuk == "putar" and self.d.get("cincin", True):
            p = e_out(clamp(el / 0.4))
            ring = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
            rx, ry = self.rx * 0.88 * p, self.ry * 0.88 * p
            ImageDraw.Draw(ring).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(255, 255, 255, 110),
                                         width=max(1, int(3 * R.U)))
            tempel(cv, ring, 0, 0, a)
        putar = math.radians(float(self.d.get("laju", 16))) * el if self.bentuk == "putar" else 0.05 * math.sin(el * 1.3)
        for k, (im, ang) in enumerate(zip(self.benda, self.sudut)):
            p = clamp((t - self.item_t[k]) / 0.38)
            if p <= 0:
                continue
            q = e_out(p)
            jr = lerp(1.55, 1.0, q) * lerp(1.0, 0.8, e_in(pout))
            an = ang + putar
            x, y = cx + self.rx * jr * math.cos(an), cy + self.ry * jr * math.sin(an)
            if self.bentuk == "busur":
                y += math.sin(el * 2.1 + k * 1.1) * 0.004 * R.H
            if self.bentuk == "busur":
                y = max(y, lerp(-im.height, 0.015 * R.H + im.height / 2, q))      # jangan terpotong tepi atas
            miring = (180 - math.degrees(an + math.pi / 2)) % 360 - 180      # 0 = tegak di puncak
            miring *= 1.0 if self.bentuk == "putar" else 0.45
            src = im if q > 0.96 else im.filter(ImageFilter.GaussianBlur((1 - q) * 16 * R.U))
            tempel_tengah(cv, src, x, y, clamp(p * 2.2) * a, 1.0, miring)


def angka_id(v, desimal=0, pemisah="."):
    """12500.5 -> '12.500,5' (gaya Indonesia); pemisah ',' untuk gaya Inggris."""
    s = f"{v:,.{int(desimal)}f}"
    if pemisah == ".":
        s = s.replace(",", "#").replace(".", ",").replace("#", ".")
    return s


class AngkaNaik(Efek):
    """Angka menghitung naik sampai nilai yang diucapkan. visual: gelombang (di belakang pembicara) | grafik
    (layar penuh, garis tergambar) | polos (hanya angka)."""

    def siapkan(self, t):
        R, d = self.R, self.d
        self.visual = d.get("visual", "gelombang")
        self.ke, self.dari = float(d["ke"]), float(d.get("dari", 0))
        durasi = self.selesai - self.mulai
        tiba = d.get("tiba")
        if tiba is None:
            coba = [d["kata"]] if d.get("kata") else [angka_id(self.ke, d.get("desimal", 0)).split(",")[0], self.format(self.ke)]
            hit = next((h for h in (R.cari_kata(k, self.mulai, self.selesai) for k in coba) if h is not None), None)
            tiba = hit + 0.3 if hit is not None else self.mulai + min(1.4, 0.55 * durasi)
        self.tiba = clamp(float(tiba), self.mulai + 0.5, self.selesai - self.keluar - 0.15)
        s = R.kepala_layar(min(self.selesai - 0.05, self.mulai + 0.3))
        self.ada_masker = self.lapis == "belakang" and self.visual != "grafik" and R.masker_ada(self.mulai, self.selesai)
        akhir = self.format(self.ke)
        px = float(d.get("ukuran", 200)) * R.U
        self.miring = float(d.get("miring", 0.16 if self.visual == "gelombang" else 0.0))
        fn = d.get("font", R.g["font_kunci"])
        self.f = font(fn, px)
        while self.f.getlength(akhir) > 0.8 * R.W and px > 30:
            px *= 0.93
            self.f = font(fn, px)
        cap = tinggi_kapital(self.f)[0]
        if self.visual == "grafik":
            self.base = 0.24 * R.H + cap
        elif d.get("posisi") in (None, "atas_kepala") and s["atas"] - 0.05 * R.H > 0.75 * cap:
            self.base = min(s["atas"] + (0.12 if self.ada_masker else -0.15) * cap, s["atas"] + 0.12 * cap)
            self.base = max(self.base, 0.06 * R.H + cap)
        else:
            fh = s["wajah"][3] - s["wajah"][1]
            self.base = min(s["dagu"] + 0.45 * fh + cap, 0.78 * R.H)
            self.di_dada = True
        self.cap = cap
        self.wg = d.get("warna_gelombang", R.g.get("aksen2") or R.g["aksen"])
        self.data = [float(x) for x in d.get("data", [])]
        self.siap = True

    def format(self, v):
        d = self.d
        return f"{d.get('awalan', '')}{angka_id(v, d.get('desimal', 0), d.get('pemisah', '.'))}{d.get('akhiran', '')}"

    def maju(self, t):
        return e_out(clamp((t - self.mulai - 0.1) / max(0.3, self.tiba - self.mulai - 0.1)))

    def area(self):
        if self.visual == "grafik" or not getattr(self, "di_dada", False):
            return None
        return (0.1 * self.R.W, self.base - self.cap * 1.1, 0.9 * self.R.W, self.base + self.cap * 0.25)

    def gambar_lapis(self, cv, t, lapis):
        if not self.siap:
            self.siapkan(t)
        pin, pout = self.fase(t)
        a = clamp(pin * 1.4) * (1 - e_in(pout))
        q = self.maju(t)
        depan = "belakang" if self.ada_masker else "depan"
        if self.visual == "grafik":
            if lapis == "depan":
                self.grafik(cv, t, q, a)
                self.angka(cv, t, q, a)
            return
        if self.visual == "gelombang" and lapis == depan and self.ada_masker:
            self.gelombang(cv, t, q, a)
        if lapis == ("depan" if getattr(self, "di_dada", False) else depan):
            self.angka(cv, t, q, a)

    def angka(self, cv, t, q, a):
        R = self.R
        teks = self.format(lerp(self.dari, self.ke, q) if t < self.tiba else self.ke)
        st = {"isi": self.d.get("warna", "#FFFFFF"), "gaya": self.d.get("gaya_teks", "lembut"), "aksen": R.g["aksen"],
              "miring": self.miring, "jarak": -0.03, "animasi": "blur"}
        maju = lebar_kaya(teks, self.f, st["jarak"])
        gambar_kata_kaya(cv, teks, self.f, R.W / 2 - maju / 2, self.base, t, self.mulai + 0.05, st, a)
        if self.d.get("label") and t >= self.tiba - 0.1:
            f = font(R.g["font_ui"], 44 * R.U)
            gambar_kata(cv, self.d["label"], f, R.W / 2 - f.getlength(self.d["label"]) / 2,
                        self.base + self.cap * 0.32 + f.size, t, self.tiba - 0.1, a, "#FFFFFF", "polos", "naik")

    def gelombang(self, cv, t, q, a):
        R = self.R
        W, H, k = R.W, R.H, 4
        w, h = W // k, H // k
        el = t - self.mulai
        xs = np.arange(w) / w
        naik = lerp(1.05, 0.47, q)
        ys = (naik + 0.1 * (0.5 - xs) * q + 0.022 * np.sin(xs * 7 - el * 2.4) + 0.012 * np.sin(xs * 13 + el * 1.7)) * h
        yy = np.arange(h)[:, None]
        dalam = np.clip(yy - ys[None, :], 0, None)
        c = np.array(warna(self.wg)[:3], np.float32)
        isi = (yy >= ys[None, :]) * np.clip(0.5 - dalam / (0.42 * h) * 0.5, 0.0, 1)
        garis = np.exp(-((yy - ys[None, :]) / 1.3) ** 2)
        kabut = np.exp(-np.abs(yy - ys[None, :]) / 9.0) * 0.45
        al = np.clip(isi + garis + kabut * (yy < ys[None, :]), 0, 1)
        rgb = c[None, None, :] * (1 - garis[..., None] * 0.6) + 255 * garis[..., None] * 0.6
        arr = np.dstack([rgb, al * 255]).clip(0, 255).astype(np.uint8)
        tempel(cv, Image.fromarray(arr, "RGBA").resize((W, H), Image.BICUBIC), 0, 0, a)

    def grafik(self, cv, t, q, a):
        R, U = self.R, self.R.U
        W, H = R.W, R.H
        tempel(cv, R.latar_im(self.d.get("latar", "grid_gelap")), 0, 0, a)
        x0, x1, y0, y1 = 0.16 * W, 0.86 * W, 0.7 * H, 0.45 * H
        el = t - self.mulai
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        p1, p2 = e_io(clamp(el / 0.35)), e_io(clamp((el - 0.12) / 0.4))
        tb = max(2, int(3 * U))
        dr.line([(x0, y0), (x0, lerp(y0, y1 - 0.05 * H, p1))], fill=(255, 255, 255, 190), width=tb)
        dr.line([(x0, y0), (lerp(x0, x1, p2), y0)], fill=(255, 255, 255, 190), width=tb)
        if self.data and len(self.data) >= 2:      # titik data asli dari user
            lo, hi = min(0.0, min(self.data)), max(self.data)
            pts = [(k / (len(self.data) - 1), (v - lo) / max(1e-9, hi - lo)) for k, v in enumerate(self.data)]
        else:                                     # tanpa data: kurva mulus dari awal ke akhir, tanpa titik karangan
            pts = [(k / 40, e_io(k / 40) * 0.96 + 0.02) for k in range(41)]
        batas = q * 1.0
        garis = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa > batas:
                break
            if not garis:
                garis.append((xa, ya))
            if xb <= batas:
                garis.append((xb, yb))
            else:
                f = (batas - xa) / max(1e-9, xb - xa)
                garis.append((batas, lerp(ya, yb, f)))
        pl = [(lerp(x0, x1, x), lerp(y0, y1, y)) for x, y in garis]
        if len(pl) >= 2:
            c = warna(R.g["aksen"])
            glow = Image.new("RGBA", (W // 4, H // 4), c[:3] + (0,))
            ImageDraw.Draw(glow).line([(x / 4, y / 4) for x, y in pl], fill=c[:3] + (200,), width=max(2, int(4 * U)))
            glow = glow.filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BICUBIC)
            lay.alpha_composite(glow)
            dr.line(pl, fill=c, width=max(3, int(6 * U)), joint="curve")
            r = 11 * U
            dr.ellipse([pl[-1][0] - r, pl[-1][1] - r, pl[-1][0] + r, pl[-1][1] + r], fill=(255, 255, 255, 255))
        tempel(cv, lay, 0, 0, a)


class BingkaiMedia(Efek):
    """Media (gambar/video/pembicara) dalam kartu bersudut bulat di layar hitam; caption menimpa tepi kartu."""

    def siapkan(self, t):
        R, d = self.R, self.d
        self.w = int(float(d.get("lebar", 0.66 if R.portrait else 0.5)) * R.W)
        self.h = int(float(d.get("tinggi", 0.58 if R.portrait else 0.7)) * R.H)
        self.cx, self.cy = R.W / 2, float(d.get("y", 0.5)) * R.H
        self.img = muat_gambar(d.get("gambar"))
        self.vid = VideoAset(d["video"], self.w, self.h, R.fps) if d.get("video") and os.path.exists(d["video"]) else None
        if (d.get("gambar") and self.img is None) or (d.get("video") and self.vid is None):
            R.peringatan(f"bingkai_media {self.mulai:.2f}: berkas tidak ditemukan; dipakai pembicara")
        self.siap = True

    def area(self):
        return None

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R, d = self.R, self.d
        pin, pout = self.fase(t)
        a = clamp(pin * 2) * (1 - e_in(pout))
        z = 1 + 0.07 * clamp((t - self.mulai) / max(0.3, self.selesai - self.mulai))
        if self.vid is not None:
            im = self.vid.get(t - self.mulai)
        elif self.img is not None:
            im = self.img
        else:
            x0, y0, w, h = R.kotak_cover(t, self.w, self.h, 0.2, 1.0)
            im = R.frame_src.crop((int(x0), int(y0), int(x0 + w), int(y0 + h)))
        im = cover(im, self.w * z, self.h * z)
        dx, dy = (im.width - self.w) // 2, (im.height - self.h) // 2
        im = im.crop((dx, dy, dx + self.w, dy + self.h))
        gaya = d.get("tekstur")
        if gaya:
            im = R.grade_im(im, gaya, float(d.get("intensitas", 1.0)))
        else:
            im = R.rona(im)
        im = bulatkan(im, 0.035 * max(self.w, self.h))
        tempel(cv, Image.new("RGBA", (R.W, R.H), warna(d.get("latar", "#000000"))[:3] + (255,)), 0, 0, a)
        tempel_tengah(cv, im, self.cx, self.cy, a, lerp(1.18, 1.0, e_out(pin)) * lerp(1.0, 0.94, e_in(pout)))


def kontur_siluet(m):
    """Garis tepi orang dari masker boolean (y, x). Mulai dari sisi kiri bawah, tanpa bagian yang menempel tepi layar."""
    h, w = m.shape
    kolom = np.where(m.any(0))[0]
    if len(kolom) < 4:
        return []
    berat = m.sum(0).astype(np.float64)
    cx = int(round((berat * np.arange(w)).sum() / berat.sum()))
    kand = [c for c in range(max(0, cx - 3), min(w, cx + 4)) if m[:, c].any()] or [int(kolom[len(kolom) // 2])]
    sx = min(kand, key=lambda c: int(np.argmax(m[:, c])))
    sy = int(np.argmax(m[:, sx]))
    nb = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    x, y, arah, out = sx, sy, 2, []
    for _ in range(6 * (w + h)):
        out.append((x, y))
        for k in range(8):
            i = (arah + 6 + k) % 8
            nx, ny = x + nb[i][0], y + nb[i][1]
            if 0 <= nx < w and 0 <= ny < h and m[ny, nx]:
                x, y, arah = nx, ny, i
                break
        else:
            break
        if (x, y) == (sx, sy) and len(out) > 8:
            break
    mx, my = max(1, int(0.012 * w)), max(1, int(0.03 * h))
    tepi = [px < mx or px >= w - mx or py >= h - my for px, py in out]
    if any(tepi):          # putar supaya mulai tepat setelah bagian yang menempel tepi layar terpanjang
        n, terbaik, i = len(out), (0, 0), 0
        while i < n:
            if tepi[i]:
                j = i
                while j < i + n and tepi[j % n]:
                    j += 1
                terbaik = max(terbaik, (j - i, j % n))
                i = j
            else:
                i += 1
        out = out[terbaik[1]:] + out[:terbaik[1]]
        tepi = tepi[terbaik[1]:] + tepi[:terbaik[1]]
        potong, cur = [], []            # ambil bagian utuh terpanjang supaya garis tidak meloncat
        for p, b in list(zip(out, tepi)) + [(None, True)]:
            if b:
                potong.append(cur)
                cur = []
            else:
                cur.append(p)
        out = max(potong, key=len)
    if len(out) < 12:
        return []
    p = np.array(out, np.float32)
    k = 7
    q = np.pad(p, ((k // 2, k // 2), (0, 0)), mode="edge")
    p = np.stack([np.convolve(q[:, i], np.ones(k) / k, mode="valid") for i in (0, 1)], 1)
    return [tuple(v) for v in p[::3]]


class Sketsa(Efek):
    """Garis yang tergambar sendiri untuk menjelaskan gambar: siluet orang, kotak, lingkaran, garis bantu, titik.
    latar 'hitam': garis dulu di layar hitam, lalu gambarnya terbuka di waktu 'buka'."""

    def siapkan(self, t):
        R, d = self.R, self.d
        self.bentuk = [dict(b) for b in (d.get("bentuk") or [{"jenis": "siluet"}])]
        it = [{"t": b.get("t"), "kata": b.get("kata") or b.get("label") or "\u0000"} for b in self.bentuk]
        punya = any(b.get("t") is not None or b.get("kata") or b.get("label") for b in self.bentuk)
        self.item_t = R.waktu_item(it, self.mulai, self.selesai) if punya else \
            [self.mulai + 0.1 + 0.18 * k for k in range(len(it))]
        self.latar = d.get("latar", "hitam")
        self.buka = float(d.get("buka", self.mulai + min(1.1, 0.45 * (self.selesai - self.mulai))))
        self.img = muat_gambar(d.get("gambar"))
        if any(b["jenis"] == "siluet" for b in self.bentuk) and not R.masker_ada(self.mulai, self.selesai):
            R.peringatan(f"sketsa {self.mulai:.2f}: siluet butuh masker (subjek.py masker --rencana ...)")
        self.siap = True

    def area(self):
        return None

    def titik(self, b, t, fi):
        """Daftar polyline (koordinat layar) + posisi label default."""
        R = self.R
        W, H = R.W, R.H
        j = b["jenis"]
        if j == "siluet":
            m = R.masker(fi)
            if m is None:
                return [], None
            k = max(1, m.width // 270)
            kc = np.asarray(m.resize((m.width // k, m.height // k), Image.BILINEAR)) > 128
            pts = kontur_siluet(kc)
            sx, sy = W / kc.shape[1], H / kc.shape[0]
            pl = [R.ke_layar(t, (x + 0.5) * sx, (y + 0.5) * sy) for x, y in pts]
            s = R.kepala_layar(t)
            return ([pl] if pl else []), (W / 2, max(0.09 * H, s["atas"] - 0.045 * H))
        if j == "kotak":
            x0, y0, x1, y1 = [v * (W if i % 2 == 0 else H) for i, v in enumerate(b["area"])]
            return [[(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)]], ((x0 + x1) / 2, (y0 + y1) / 2)
        if j == "lingkaran":
            cx, cy, r = b["pusat"][0] * W, b["pusat"][1] * H, float(b.get("jari", 0.12)) * min(W, H)
            pl = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(-math.pi / 2, 1.5 * math.pi, 73)]
            return [pl], (cx, cy - r - 0.03 * H)
        if j == "titik":
            cx, cy, r = b["pusat"][0] * W, b["pusat"][1] * H, float(b.get("jari", 0.014)) * min(W, H)
            pl = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]
            return [pl], (cx, cy - 0.04 * H)
        pl = [(x * W, y * H) for x, y in b["titik"]]
        if b.get("tutup"):
            pl.append(pl[0])
        return [pl], (sum(p[0] for p in pl) / len(pl), min(p[1] for p in pl) - 0.035 * H)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R, d = self.R, self.d
        W, H, U = R.W, R.H, R.U
        a = 1 - e_in(self.fase(t)[1])
        if self.img is not None:
            tempel(cv, R.rona(cover(self.img, W, H)).convert("RGBA"), 0, 0, a)
        if self.latar == "hitam":
            g = 1 - e_io(clamp((t - self.buka) / 0.45))
            tempel(cv, Image.new("RGBA", (W, H), (0, 0, 0, 255)), 0, 0, g * a)
        fi = min(R.info["frames"] - 1, int(round(t * R.fps)))
        f = font(d.get("font", R.g["font_kunci"]), float(d.get("ukuran", 62)) * U)
        for b, tb in zip(self.bentuk, self.item_t):
            if t < tb:
                continue
            garis, pos = self.titik(b, t, fi)
            lama = float(b.get("lama", 0.75 if b["jenis"] == "siluet" else 0.45))
            p = e_io(clamp((t - tb) / lama))
            c = warna(b.get("warna", d.get("warna", "#FFFFFF")))
            if garis:
                kv = Image.new("L", (W, H), 0)
                dr = ImageDraw.Draw(kv)
                for pl in garis:
                    seg = [math.dist(u, v) for u, v in zip(pl, pl[1:])]
                    sisa = p * sum(seg)
                    jalur = [pl[0]]
                    for (u, v), L in zip(zip(pl, pl[1:]), seg):
                        if sisa <= 0:
                            break
                        q = clamp(sisa / max(L, 1e-6))
                        jalur.append((lerp(u[0], v[0], q), lerp(u[1], v[1], q)))
                        sisa -= L
                    if len(jalur) >= 2:
                        dr.line(jalur, fill=255, width=max(3, int(float(b.get("tebal", 7)) * U)), joint="curve")
                kv = kv.filter(ImageFilter.GaussianBlur(0.7))
                lay = Image.new("RGBA", (W, H), c[:3] + (0,))
                lay.putalpha(kv)
                bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                bay.putalpha(blur_cepat(kv, 8 * U).point(lambda v: int(v * 0.6)))
                tempel(cv, bay, 0, 0, a)
                tempel(cv, lay, 0, 0, a)
            if b.get("label") and pos:
                x, y = pos
                if b.get("label_di"):
                    x, y = b["label_di"][0] * W, b["label_di"][1] * H
                teks = str(b["label"])
                lw = f.getlength(teks)
                x = clamp(x - lw / 2, 0.04 * W, max(0.04 * W, 0.96 * W - lw))
                gambar_kata(cv, teks, f, x, y + tinggi_kapital(f)[0] / 2, t, tb, a,
                            b.get("warna_label", d.get("warna_label", "#FFFFFF")), "polos", "blur")


class Jejak(Efek):
    """Deretan lingkaran bernomor dihubungkan garis putus-putus: teaser '3 hal' (isi '?') atau tahapan singkat."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        items = normal_item(d.get("item") or [{"isi": "?"}] * int(d.get("jumlah", 3)))
        self.items = items
        n = len(items)
        if any(it.get("teks") or it.get("kata") or it.get("t") is not None for it in items):
            self.item_t = R.waktu_item(items, self.mulai, self.selesai)
        else:
            self.item_t = [self.mulai + 0.16 * k for k in range(n)]
        self.r = min(0.082 * min(R.W, R.H), 0.3 * R.W / max(2, n))
        self.jx = min(0.29 * R.W, (0.86 * R.W - 2 * self.r) / max(1, n - 1))
        s = R.kepala_layar(self.mulai + 0.1)
        fh = s["wajah"][3] - s["wajah"][1]
        ada_label = any(it.get("teks") for it in items)
        self.tinggi = 2 * self.r + (0.1 if ada_label else 0.055) * R.H
        pos = d.get("posisi", "dada")
        top = float(pos) * R.H if isinstance(pos, (int, float)) else \
            {"atas": 0.1 * R.H, "bawah": 0.68 * R.H}.get(pos, s["dagu"] + 0.75 * fh)
        self.top = clamp(top, 0.05 * R.H, 0.86 * R.H - self.tinggi)
        self.cx0 = R.W / 2 - self.jx * (n - 1) / 2
        self.fi, self.fn = font(R.g["font_ui"], self.r * 1.05), font(R.g["font_stempel"], self.r * 0.95)
        self.fl = font(R.g["font_ui"], 34 * U)
        k = 3
        D = int(2 * self.r * k) + 4
        c = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        ImageDraw.Draw(c).ellipse([2, 2, D - 3, D - 3], fill=warna(gelapkan(R.g["aksen"], 0.36)),
                                  outline=(255, 255, 255, 255), width=int(4 * U * k))
        self.bulat = c.resize((D // k, D // k), Image.LANCZOS)
        self.siap = True

    def area(self):
        n = len(self.items)
        return (self.cx0 - self.r, self.top, self.cx0 + self.jx * (n - 1) + self.r, self.top + self.tinggi)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R, U = self.R, self.R.U
        a = 1 - e_in(self.fase(t)[1])
        cy = self.top + self.r
        dr_lay = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(dr_lay)
        for k in range(1, len(self.items)):
            p = clamp((t - (self.item_t[k] - 0.18)) / 0.2)
            x0, x1 = self.cx0 + self.jx * (k - 1) + self.r + 6 * U, self.cx0 + self.jx * k - self.r - 6 * U
            x = x0
            while x < lerp(x0, x1, p):
                dr.line([(x, cy), (min(x + 15 * U, x1), cy)], fill=(255, 255, 255, 235), width=max(2, int(5 * U)))
                x += 25 * U
        tempel(cv, dr_lay, 0, 0, a)
        for k, it in enumerate(self.items):
            p = clamp((t - self.item_t[k]) / 0.3)
            if p <= 0:
                continue
            cx = self.cx0 + self.jx * k
            blk = self.bulat.copy()
            isi = str(it.get("isi", "")) or ("" if it.get("ikon") else str(k + 1))
            if it.get("ikon"):
                s = int(self.r * 1.1)
                tempel(blk, ikon(it["ikon"], s), (blk.width - s) / 2, (blk.height - s) / 2)
            else:
                ImageDraw.Draw(blk).text((blk.width / 2, blk.height / 2), isi, font=self.fi, fill=(255, 255, 255, 255),
                                         anchor="mm")
            tempel_tengah(cv, blk, cx, cy, clamp(p * 3) * a, lerp(0.35, 1.0, e_back(p)))
            by = cy + self.r + 0.012 * R.H
            if (it.get("isi") and not isi.isdigit()) or it.get("ikon"):
                nm = str(k + 1)
                gambar_kata(cv, nm, self.fn, cx - self.fn.getlength(nm) / 2, by + tinggi_kapital(self.fn)[0], t,
                            self.item_t[k] + 0.06, a, "#FFFFFF", "polos", "naik")
                by += tinggi_kapital(self.fn)[0] + 0.012 * R.H
            if it.get("teks"):
                for j, ln in enumerate(bungkus(it["teks"], self.fl, self.jx * 0.94)[:2]):
                    gambar_kata(cv, ln, self.fl, cx - self.fl.getlength(ln) / 2, by + self.fl.size * (0.9 + 1.12 * j), t,
                                self.item_t[k] + 0.08, a, "#FFFFFF", "polos", "naik")


class PutarUlang(Efek):
    """Kartu kaca yang memutar ulang potongan video ini sendiri ('dengar itu?', 'balik ke tadi')."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        self.w = int(float(d.get("lebar", 0.62 if R.portrait else 0.34)) * R.W)
        self.h = int(self.w * float(d.get("rasio", 0.58)))
        self.t0 = float(d.get("dari", 0.0))
        self.lama = max(0.3, float(d.get("sampai", self.t0 + self.selesai - self.mulai)) - self.t0)
        if self.t0 >= self.mulai:
            R.peringatan(f"putar_ulang {self.mulai:.2f}: 'dari' harus sebelum elemen ini tampil")
        self.vid = VideoAset(R.video, R.W, R.H, R.fps)
        s = R.kepala_layar(self.mulai + 0.1)
        fh = s["wajah"][3] - s["wajah"][1]
        self.cx = R.W / 2 if R.portrait else R.W * (0.76 if s["x"] < 0.55 * R.W else 0.24)
        self.cy = min(s["dagu"] + 0.25 * fh + self.h / 2, 0.8 * R.H - self.h / 2) if R.portrait else 0.45 * R.H
        k = int(56 * U)
        ik = Image.new("RGBA", (k * 3, k * 3), (0, 0, 0, 0))
        di = ImageDraw.Draw(ik)
        di.ellipse([0, 0, 3 * k - 1, 3 * k - 1], fill=(10, 10, 10, 170))
        for ox in (0.62, 1.42):
            di.polygon([(ox * k, 1.5 * k), ((ox + 0.82) * k, 0.95 * k), ((ox + 0.82) * k, 2.05 * k)], fill=(255, 255, 255, 255))
        self.ik = ik.resize((k, k), Image.LANCZOS)
        self.ft = font(R.g["font_kunci"], 0.13 * self.w)
        self.siap = True

    def area(self):
        return (self.cx - self.w / 2, self.cy - self.h / 2, self.cx + self.w / 2, self.cy + self.h / 2)

    def gambar(self, cv, t):
        if not self.siap:
            self.siapkan(t)
        R, U = self.R, self.R.U
        pin, pout = self.fase(t)
        a = clamp(pin * 1.8) * (1 - e_in(pout))
        ts = self.t0 + (t - self.mulai) % self.lama
        fr = self.vid.get(ts)
        s = R.subjek.di(ts)
        w = R.W * float(self.d.get("bidang", 0.8 if R.portrait else 0.4))
        h = w * self.h / self.w
        fy = (s["wajah"][1] + s["wajah"][3]) / 2
        x0, y0 = clamp(s["x"] - w / 2, 0, R.W - w), clamp(fy - h * 0.45, 0, R.H - h)
        im = fr.convert("RGB").resize((self.w, self.h), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))
        im = Image.blend(R.rona(im).convert("RGB"), Image.new("RGB", im.size, (0, 0, 0)), 0.12)
        im = bulatkan(im, 26 * U)
        krt, bp = kotak(self.w, self.h, int(26 * U), "#FFFFFF22", None, 0, bayang=(0, int(14 * U), int(26 * U), "#000000AA"))
        krt.alpha_composite(im, (bp, bp))
        ImageDraw.Draw(krt).rounded_rectangle([bp, bp, bp + self.w - 1, bp + self.h - 1], int(26 * U),
                                              outline=(255, 255, 255, 120), width=max(1, int(3 * U)))
        tempel(krt, self.ik, bp + 18 * U, bp + 18 * U)
        if self.d.get("teks"):
            st = {"isi": self.d.get("warna", R.g["aksen"]), "gaya": self.d.get("gaya_teks", "pijar"), "aksen": R.g["aksen"],
                  "jarak": -0.02, "animasi": "huruf"}
            tx = str(self.d["teks"])
            gambar_kata_kaya(krt, tx, self.ft, bp + self.w / 2 - lebar_kaya(tx, self.ft, -0.02) / 2, bp + self.h * 0.86, t,
                             self.mulai + 0.15, st)
        tempel_tengah(cv, krt, self.cx, self.cy + (1 - e_out(pin)) * 0.03 * R.H, a, lerp(0.9, 1.0, e_out(pin)))


class Kilat(Efek):
    """Kilat cahaya bocor (light leak) di pergantian adegan; diproses di Renderer.frame."""

    def kuat(self, t):
        return math.sin(math.pi * clamp((t - self.mulai) / max(0.05, self.selesai - self.mulai))) * \
            float(self.d.get("kuat", 1.0))


class Suasana(Efek):
    """Lapisan suasana berkelanjutan: tirai (bayangan depan yang buram), bawah (gelap di bawah + logo), alas (gelap rata),
    cahaya (cahaya aksen di sekitar pembicara), debu (butir halus)."""

    def siapkan(self, t):
        R, d = self.R, self.d
        lp = d.get("lapisan", ["bawah"])
        self.lap = [lp] if isinstance(lp, str) else list(lp)
        W, H, k = R.W, R.H, 8
        w, h = W // k, H // k
        self.im_ = {}
        if "tirai" in self.lap:
            m = Image.new("L", (int(w * 1.3), int(h * 1.3)), 0)
            dm = ImageDraw.Draw(m)
            mw, mh = m.size
            dm.polygon([(0, 0), (mw * 0.72, 0), (mw * 0.3, mh * 0.13), (0, mh * 0.3)], fill=235)
            dm.polygon([(mw, mh), (mw * 0.5, mh), (mw * 0.84, mh * 0.88), (mw, mh * 0.7)], fill=235)
            m = m.filter(ImageFilter.GaussianBlur(0.055 * mw)).resize((int(W * 1.3), int(H * 1.3)), Image.BICUBIC)
            im = Image.new("RGBA", m.size, (6, 5, 4, 0))
            im.putalpha(m)
            self.im_["tirai"] = im
        if "bawah" in self.lap:
            t_ = np.clip((np.arange(H) / H - 0.6) / 0.36, 0, 1) ** 1.3 * 245
            al = np.repeat(t_[:, None], W, 1).astype(np.uint8)
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            im.putalpha(Image.fromarray(al, "L"))
            lg = muat_gambar(d.get("logo"))
            if d.get("logo") and lg is None:
                R.peringatan(f"suasana {self.mulai:.2f}: logo tidak ditemukan: {d['logo']}")
            if lg is not None:
                lg.thumbnail((int(0.3 * W), int(0.055 * H)), Image.LANCZOS)
                tempel(im, lg, (W - lg.width) / 2, 0.9 * H - lg.height / 2)
            self.im_["bawah"] = im
        if "alas" in self.lap:              # gelap rata di bagian bawah supaya caption terbaca di cuplikan apa pun
            t_ = np.clip((np.arange(H) / H - float(d.get("alas_dari", 0.55))) / 0.15, 0, 1)
            al = np.repeat((t_ * t_ * (3 - 2 * t_) * 102)[:, None], W, 1).astype(np.uint8)
            self.im_["alas"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self.im_["alas"].putalpha(Image.fromarray(al, "L"))
        if "cahaya" in self.lap:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            s = R.kepala_layar(self.mulai + 0.05)
            cx, cy = (s["wajah"][0] + s["wajah"][2]) / 2 / k, (s["wajah"][1] + s["wajah"][3]) / 2 / k
            rx, ry = (0.62 * w, 0.36 * h) if R.portrait else (0.42 * h, 0.5 * h)
            r = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
            al = (np.exp(-((r - 0.85) / 0.42) ** 2) * 42).astype(np.uint8)
            c = warna(d.get("warna", R.g["aksen"]))
            im = Image.new("RGBA", (w, h), c[:3] + (0,))
            im.putalpha(Image.fromarray(al, "L"))
            self.im_["cahaya"] = im.resize((W, H), Image.BICUBIC)
        if "debu" in self.lap:
            rng = np.random.default_rng(21)
            self.butir = [(rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0.6, 2.2), rng.uniform(-0.02, 0.02),
                           rng.uniform(-0.035, -0.01), rng.uniform(40, 130)) for _ in range(int(d.get("butir", 46)))]
        self.siap = True

    def gambar(self, cv, t, hanya=None):
        if not self.siap:
            self.siapkan(t)
        R = self.R
        pin, pout = self.fase(t)
        a = clamp(pin) * (1 - pout) * float(self.d.get("intensitas", 1.0))
        el = t - self.mulai
        for nm in self.lap:
            if hanya is not None and nm not in hanya:
                continue
            if nm == "debu":
                lay = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
                dr = ImageDraw.Draw(lay)
                for x, y, r, vx, vy, al in self.butir:
                    px, py = ((x + vx * el) % 1) * R.W, ((y + vy * el) % 1) * R.H
                    r_ = r * R.U * 1.6
                    dr.ellipse([px - r_, py - r_, px + r_, py + r_], fill=(255, 255, 255, int(al)))
                tempel(cv, lay, 0, 0, a)
            elif nm == "tirai":
                im = self.im_["tirai"]
                tempel(cv, im, -0.15 * R.W + 0.035 * R.W * math.sin(el * 0.5), -0.15 * R.H + 0.012 * R.H * math.sin(el * 0.37), a)
            elif nm in self.im_:
                tempel(cv, self.im_[nm], 0, 0, a * (0.88 + 0.12 * math.sin(el * 1.7) if nm == "cahaya" else 1.0))


# ------------------------------------------------------------------------------------------ panggung
def lukis(w, h, fn, k=3):
    """Gambar vektor halus: fn(draw, k) menggambar di kanvas k kali lebih besar, lalu diperkecil."""
    w, h = max(1, int(w)), max(1, int(h))
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), k)
    return im.resize((w, h), Image.LANCZOS)


def tulis(cv, teks, fnt, x, y, isi="#FFFFFF", jangkar="kiri", a=1.0, jarak=0.0):
    """Teks tanpa bayangan; y = tengah huruf kapital. jangkar: kiri | tengah | kanan. Kembalikan lebar."""
    im, (ox, oy), lw, _ = teks_kaya(teks, fnt, isi, "polos", None, 0.0, jarak, 0.0)
    x -= lw / 2 if jangkar == "tengah" else lw if jangkar == "kanan" else 0
    tempel(cv, im, x - ox, y + tinggi_kapital(fnt)[0] / 2 - oy, a)
    return lw


def muncul(t, tw, dur=0.34):
    """(alpha, skala) untuk objek yang muncul di tw dengan pantulan kecil."""
    p = clamp((t - tw) / dur)
    return clamp(p * 2.5), lerp(0.7, 1.0, e_back(p))


def pas(teks, nama, px, maks, tebal=True, kecil=16):
    f = font(nama, px, tebal)
    while f.getlength(teks) > maks and px > kecil:
        px *= 0.94
        f = font(nama, px, tebal)
    return f


def kursor(s):
    """Kursor panah putih bergaris gelap."""
    pts = [(.12, .06), (.12, .8), (.31, .63), (.44, .93), (.58, .87), (.45, .58), (.7, .56)]
    return lukis(s, s, lambda d, k: d.polygon([(x * s * k, y * s * k) for x, y in pts], fill=(255, 255, 255, 255),
                                              outline=(20, 20, 20, 255), width=max(2, int(s * k * 0.05))))


def tanda(nama, s, isi):
    """Tanda cek atau silang tebal."""
    def fn(d, k):
        S, w = s * k, max(2, int(s * k * 0.15))
        if nama == "silang":
            d.line([(S * .24, S * .24), (S * .76, S * .76)], fill=warna(isi), width=w)
            d.line([(S * .76, S * .24), (S * .24, S * .76)], fill=warna(isi), width=w)
        else:
            d.line([(S * .2, S * .53), (S * .42, S * .74), (S * .82, S * .28)], fill=warna(isi), width=w, joint="curve")
    return lukis(s, s, fn)


class Kepala:
    """Judul bertanda: label kecil + ikon + 1-3 baris besar. *kata* = warna aksen, ~kata~ = dicoret merah."""

    def __init__(self, R, d, mulai, selesai, maks_lebar, maks_tinggi, ukuran=98):
        self.R = R
        U = R.U
        self.label = str(d.get("label") or "")
        self.gaya_label = d.get("gaya_label") or R.g["gaya_label"]
        self.ikon = d.get("ikon")
        baris = d.get("judul") or []
        baris = [x.strip() for x in baris.split("|")] if isinstance(baris, str) else [str(x) for x in baris]
        rows, warnai = [], any("*" in b for b in baris)
        for i, b in enumerate(x for x in baris if x):
            on, cor, row = False, False, []
            for w in b.split():
                on, cor = on or w.startswith(("*", "~*")), cor or w.startswith(("~", "*~"))
                bersih = w.strip("*~")
                row.append((bersih.upper() if d.get("kapital", True) else bersih,
                            on or (not warnai and len(baris) > 1 and i == len(baris) - 1), cor))
                on, cor = on and not w.rstrip("~").endswith("*"), cor and not w.rstrip("*").endswith("~")
            rows.append(row)
        nama = d.get("font") or R.g["font_besar"]
        px, k = float(d.get("ukuran", ukuran)) * U, 1.0
        if len(rows) == 1 and len(rows[0]) > 1:      # satu baris panjang dibelah dua supaya hurufnya tetap besar
            r0, uk = rows[0], font(nama, px)
            pj = lambda r: uk.getlength(" ".join(x[0] for x in r))  # noqa: E731
            if pj(r0) > 1.3 * maks_lebar:
                i = min(range(1, len(r0)), key=lambda i: max(pj(r0[:i]), pj(r0[i:])))
                rows = [r0[:i], r0[i:]]
        while True:
            self.baris, y = [], 0.0
            if self.label:
                self.fl = font(R.g["font_label"] if self.gaya_label == "pita" else R.g["font_ui"],
                               (32 if self.gaya_label == "pita" else 40) * U * max(k, 0.7), self.gaya_label == "pita")
                self.hl = self.fl.size * (1.62 if self.gaya_label == "pita" else 1.0)
                y += self.hl + 0.3 * px * k
            for i, row in enumerate(rows):
                teks = " ".join(r[0] for r in row)
                ruang = maks_lebar - (1.25 * px * k if self.ikon and i == 0 else 0)
                semua = all(r[1] for r in row) and len(rows) > 1
                f = pas(teks, nama, px * k * (1.18 if semua else 1.0), ruang, True, 26 * U)
                cap = tinggi_kapital(f)[0]
                self.baris.append((row, f, y + cap))
                y += cap + 0.36 * px * k
            self.h = max(1.0, y - (0.36 * px * k if rows else 0.3 * px * k))
            if self.h <= maks_tinggi or k < 0.5:
                break
            k *= 0.94
        tok = [r[0] for row in rows for r in row]
        ts = R.cocokkan(tok, mulai, selesai) if tok else []
        self.ts, i = [], 0
        for row in rows:
            self.ts.append(ts[i:i + len(row)])
            i += len(row)
        self.mulai = mulai
        self.gaya_teks = d.get("gaya_teks") or R.g["gaya_judul"]
        self.animasi = d.get("animasi", "naik")
        self.im_ikon = ikon_kotak(R, {"ikon": self.ikon, "warna": R.g["ubin"]}, int(1.12 * px * k)) if self.ikon else None

    def gambar(self, cv, cx, y0, t, a=1.0):
        R = self.R
        if self.label:
            p = e_out(clamp((t - self.mulai) / 0.28))
            yl = y0 + self.hl / 2
            if self.gaya_label == "pita":
                teks = self.label.upper()
                lw = lebar_kaya(teks, self.fl, 0.08)
                pw, ph = lw + self.fl.size * 1.1, self.hl
                lb, bp = kotak(pw, ph, 0.12 * ph, R.g["aksen"], None, 0)
                tulis(lb, teks, self.fl, bp + pw / 2, bp + ph / 2, warna_di(R.g["aksen"]), "tengah", 1.0, 0.08)
                tempel_tengah(cv, lb, cx, yl, a * p, lerp(0.8, 1.0, p))
            else:
                gambar_kata(cv, self.label, self.fl, cx - self.fl.getlength(self.label) / 2,
                            yl + tinggi_kapital(self.fl)[0] / 2, t, self.mulai, a, "#FFFFFFE0", "polos", "naik")
        for i, ((row, f, base), ts) in enumerate(zip(self.baris, self.ts)):
            sp = f.getlength(" ")
            lw = [f.getlength(r[0]) for r in row]
            tot = sum(lw) + sp * (len(row) - 1)
            x = cx - tot / 2
            if self.im_ikon is not None and i == 0:
                s = self.im_ikon.width
                x += (s + 0.24 * f.size) / 2
                ai, si = muncul(t, self.mulai)
                tempel_tengah(cv, self.im_ikon, x - 0.24 * f.size - s / 2, y0 + base - tinggi_kapital(f)[0] / 2, a * ai, si)
            for (w, ak, cor), l_, tw in zip(row, lw, ts):
                redup = 1 - 0.45 * clamp((t - tw - 0.4) / 0.25) if cor else 1.0
                gambar_kata(cv, w, f, x, y0 + base, t, tw, a * redup, R.g["aksen"] if ak else R.g["teks"],
                            self.gaya_teks if ak else "polos", self.animasi, aksen=R.g["aksen"])
                if cor:
                    pc = e_out(clamp((t - tw - 0.35) / 0.28))
                    if pc > 0:
                        cap = tinggi_kapital(f)[0]
                        W2, H2 = l_ + 0.3 * f.size, cap
                        garis = lukis(W2, H2, lambda d, k: d.line(
                            [(0.03 * W2 * k, H2 * 0.66 * k), (lerp(0.03, 0.97, pc) * W2 * k, lerp(0.66, 0.34, pc) * H2 * k)],
                            fill=warna(R.g["merah"]), width=max(3, int(0.1 * f.size * k))), 2)
                        tempel(cv, garis, x - 0.15 * f.size, y0 + base - cap, a)
                x += l_ + sp


def warna_di(latar):
    """Hitam atau putih, mana yang lebih terbaca di atas warna latar."""
    r, g, b = [(v / 255) ** 2.2 for v in warna(latar)[:3]]
    return "#15110E" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.25 else "#FFFFFF"


class Panggung(Efek):
    """Pembicara menyusut menjadi kartu/avatar di panggung gelap; judul dan isi grafis tampil di ruang kosongnya."""
    ISI = ("chat", "terminal", "cek", "ubah", "waktu", "tangga", "jaringan", "notifikasi", "kartu", "deret", "laporan",
           "tombol", "media")

    def siapkan(self, t):
        R, d = self.R, self.d
        W, H = R.W, R.H
        self.mode = d.get("pembicara", "kartu")
        if self.mode not in ("kartu", "lebar", "avatar"):
            R.peringatan(f"panggung {self.mulai:.2f}: pembicara '{self.mode}' tidak dikenal; dipakai 'kartu'")
            self.mode = "kartu"
        self.tembus = self.mode == "kartu" and bool(d.get("tembus", True))
        if self.tembus:
            f0, f1 = int((self.mulai + self.masuk) * R.fps), int((self.selesai - self.keluar) * R.fps)
            uji = list(range(f0, max(f0 + 1, f1), max(1, (f1 - f0) // 6)))
            ada = sum(os.path.exists(os.path.join(R.masker_dir, f"{f:06d}.png")) for f in uji)
            if ada < len(uji):
                R.peringatan(f"panggung {self.mulai:.2f}: masker belum lengkap ({ada}/{len(uji)} sampel); jalankan "
                             "subjek.py masker. Kepala tidak menembus tepi kartu.")
                self.tembus = False
        if R.portrait:
            if self.mode == "kartu":
                w, h = 0.68 * W, 0.3 * H
                self.speaker = ((W - w) / 2, 0.49 * H, w, h)
                self.ruang = (0.055 * W, 0.075 * H, 0.945 * W, (0.425 if self.tembus else 0.465) * H)
            elif self.mode == "lebar":
                self.speaker = (0.04 * W, 0.42 * H, 0.92 * W, 0.29 * H)
                self.ruang = (0.055 * W, 0.075 * H, 0.945 * W, 0.395 * H)
            else:
                s = 0.15 * W
                self.speaker = ((W - s) / 2, 0.055 * H, s, s)
                self.ruang = (0.055 * W, 0.165 * H, 0.945 * W, 0.7 * H)
        elif self.mode == "avatar":
            s = 0.15 * H
            self.speaker = ((W - s) / 2, 0.045 * H, s, s)
            self.ruang = (0.18 * W, 0.23 * H, 0.82 * W, 0.84 * H)
        else:
            w, h = (0.3 if self.mode == "kartu" else 0.38) * W, 0.62 * H
            self.speaker = (0.955 * W - w, (0.22 if self.tembus else 0.16) * H, w, h)
            self.ruang = (0.045 * W, 0.09 * H, 0.915 * W - w, 0.83 * H)
        if self.mode != "avatar":        # close-up: kartu dipersempit supaya kepala utuh, bukan terpotong di dahi atau dagu
            x, y, w, h = self.speaker
            kepala = max(s["dagu"] - s["atas"] for s in (R.subjek.di(lerp(self.mulai + self.masuk, self.selesai - self.keluar, i / 6))
                                                         for i in range(7)))
            maks = (0.86 if self.tembus else 0.74) * h * W / max(1.0, kepala)
            w2 = clamp(maks, 0.62 * w, w)
            self.speaker = (x + (w - w2) / 2, y, w2, h)
        self.r = self.speaker[2] / 2 if self.mode == "avatar" else 0.045 * min(self.speaker[2:])
        self.awal = next((e for e in R.efek if e is not self and e.jenis == "panggung"
                          and abs(self.mulai - e.selesai) < 1e-6), None)
        self.akhir = next((e for e in R.efek if e is not self and e.jenis == "panggung"
                           and abs(e.mulai - self.selesai) < 1e-6), None)
        if self.awal is not None and not self.awal.siap:
            self.awal.siapkan(t)
        x0, y0, x1, y1 = self.ruang
        self.isi = dict(d.get("isi") or {})
        jenis = self.isi.get("jenis")
        self.kepala = None
        if d.get("judul") or d.get("label"):
            penuh = y1 - y0
            self.kepala = Kepala(R, d, self.mulai + 0.1, self.selesai, x1 - x0, penuh * (0.42 if jenis else 0.8))
        if jenis and jenis not in self.ISI:
            R.peringatan(f"panggung {self.mulai:.2f}: isi '{jenis}' tidak dikenal (pilihan: {', '.join(self.ISI)})")
            jenis = None
        if not jenis and not self.kepala:
            R.peringatan(f"panggung {self.mulai:.2f}: tidak ada judul maupun isi; layar akan kosong")
        self.item, self.item_t = [], []
        self.aw = int(x1 - x0)
        self.lukisan = None
        if jenis:
            kunci = {"chat": "pesan", "terminal": "baris", "waktu": "titik", "laporan": "baris"}.get(jenis, "item")
            if jenis == "ubah":
                self.item = normal_item([self.isi.get("dari", ""), self.isi.get("ke", "")])
            else:
                self.item = normal_item(self.isi.get(kunci) or self.isi.get("item"))
            if jenis not in ("deret", "tombol", "media") and not self.item:
                R.peringatan(f"panggung {self.mulai:.2f}: isi '{jenis}' tanpa '{kunci}'")
            for it in self.item + [self.isi.get("pusat")]:
                g = it.get("gambar") if isinstance(it, dict) else None
                if g and not os.path.exists(g):
                    R.peringatan(f"panggung {self.mulai:.2f}: gambar tidak ditemukan: {g}")
            self.item_t = R.waktu_item(self.item, self.mulai + 0.35, self.selesai - 0.3) if self.item else []
            self.lukisan = getattr(self, "isi_" + jenis)
            if self.item or jenis in ("deret", "tombol", "media"):
                getattr(self, "siap_" + jenis, lambda: None)()
            else:
                self.lukisan = None
        self.siap = True

    def waktu(self, kunci, dasar):
        """Waktu kejadian di dalam isi: 't_<kunci>' (detik) atau saat kata 'kata_<kunci>' diucapkan, kalau tidak ada: dasar."""
        v = self.isi.get("t_" + kunci)
        if v is None and self.isi.get("kata_" + kunci):
            v = self.R.cari_kata(self.isi["kata_" + kunci], self.mulai - 0.2, self.selesai)
        return float(v) if v is not None else dasar

    def progres(self, t):
        pin, pout = self.fase(t)
        return (1.0 if self.awal else e_io(pin)) * (1.0 if self.akhir else 1 - e_io(pout))

    def sambung(self, t):
        """0..1 perpindahan dari panggung sebelumnya (1 = sudah di tempat)."""
        return e_io(clamp((t - self.mulai) / 0.45)) if self.awal is not None else 1.0

    # ---- pembicara
    def sumber(self, t):
        R = self.R
        x, y, w, h = self.speaker
        if self.mode == "avatar":
            sj = R.subjek.di(t)
            tinggi = max(0.05 * R.H, sj["dagu"] - sj["atas"])
            s = min(1.55 * tinggi / float(self.d.get("zoom", 1.0)), R.W, R.H)
            cx, cy = (sj["wajah"][0] + sj["wajah"][2]) / 2, (sj["atas"] + sj["dagu"]) / 2
            return (clamp(cx - s / 2, 0, R.W - s), clamp(cy - s / 2, 0, R.H - s), s, s)
        sj = R.subjek.di(t)
        zoom = self.d.get("zoom")
        if zoom is None:          # kepala mengisi +-55% tinggi kartu, tanpa memperbesar berlebihan
            k0 = max(w / R.W, h / R.H)
            zoom = clamp(0.56 * h / max(1.0, (sj["dagu"] - sj["atas"]) * k0), 1.0, 1.7)
        return R.kotak_cover(t, w, h, float(self.d.get("posisi_kepala", -0.17 if self.tembus else 0.1)), float(zoom))

    def kotak(self, t, src, dst):
        """Kotak sumber dan tujuan pembicara, bergerak dari layar penuh atau dari panggung sebelumnya."""
        q, p = self.sambung(t), self.progres(t)
        s2, d2 = self.sumber(t), self.speaker
        if q < 1:
            s2 = tuple(lerp(a, b, q) for a, b in zip(self.awal.sumber(t), s2))
            d2 = tuple(lerp(a, b, q) for a, b in zip(self.awal.speaker, d2))
        return tuple(lerp(a, b, p) for a, b in zip(src, s2)), tuple(lerp(a, b, p) for a, b in zip(dst, d2))

    def latar(self):
        """Panggung gelap: cahaya radial, lalu grid halus atau lantai perspektif."""
        R = self.R
        g = {k: self.d.get(k, R.g[k]) for k in ("latar_panggung", "cahaya", "lantai")}
        key = ("panggung",) + tuple(str(v) for v in g.values())
        if key in R._latar:
            return R._latar[key]
        W, H = R.W, R.H
        dasar = np.array(warna(g["latar_panggung"])[:3], np.float32)
        cah = np.array(warna(R.warna_nama(g["cahaya"] or "aksen"))[:3], np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = ((xx - W / 2) / (0.62 * W)) ** 2 + ((yy - 0.33 * H) / (0.34 * H)) ** 2
        k = np.exp(-r * 1.1)[..., None] * float(R.g["kuat_cahaya"])
        tepi = 1 - 0.35 * np.clip(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2, 0, 0.5)[..., None] * 2
        arr = (dasar * (1 - k) + cah * k) * tepi + np.random.default_rng(4).normal(0, 1.1, (H, W, 1))
        im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
        lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        dg = ImageDraw.Draw(lay)
        lw = max(1, int(1.5 * R.U))
        if g["lantai"] == "perspektif":
            hz, n = 0.74 * H, 9
            for i in range(-n * 2, n * 2 + 1):
                dg.line([(W / 2 + i * 0.045 * W, hz), (W / 2 + i * 0.22 * W, H)], fill=(255, 255, 255, 52), width=lw)
            for i in range(9):
                y = hz + (H - hz) * (i / 8) ** 1.9
                dg.line([(0, y), (W, y)], fill=(255, 255, 255, 52), width=lw)
            m = np.clip((yy - hz) / (0.1 * H), 0, 1) * np.clip(1.25 - np.abs(xx - W / 2) / (0.55 * W), 0, 1)
        elif g["lantai"] == "grid":
            st = max(8, int(0.062 * min(W, H)))
            for x in range(W % st // 2, W, st):
                dg.line([(x, 0), (x, H)], fill=(255, 255, 255, 19), width=lw)
            for y in range(H % st // 2, H, st):
                dg.line([(0, y), (W, y)], fill=(255, 255, 255, 19), width=lw)
            m = np.exp(-r * 0.6)
        else:
            m = np.zeros((H, W), np.float32)
        lay.putalpha(ImageChops.multiply(lay.getchannel("A"), Image.fromarray((m * 255).astype(np.uint8), "L")))
        im.alpha_composite(lay)
        R._latar[key] = im
        return im

    def tempel_pembicara(self, cv, sp, src, dst, fi, t, p, grade=()):
        """Pembicara bersudut bulat + bayangan + garis; kepala boleh menembus tepi atas kartu."""
        R, U = self.R, self.R.U
        x, y, w, h = [int(round(v)) for v in dst]
        w, h = max(1, w), max(1, h)
        q = self.sambung(t)
        r = lerp(self.awal.r, self.r, q) if q < 1 else self.r
        r = min(lerp(0, r, clamp(p * 1.3)), w / 2, h / 2)
        kabur = math.sin(math.pi * p) if 0 < p < 1 else 0.0
        if kabur > 0.05:
            sp = blur_cepat(sp, 13 * U * kabur)
        if p > 0.5:
            sh, bp = kotak(w, h, r, "#00000000", None, 0, bayang=(0, int(14 * U), int(24 * U), "#00000088"))
            tempel(cv, sh, x - bp, y - bp, (p - 0.5) * 2)
        m = lukis(w, h, lambda d, k: d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], r * k, fill=(255, 255, 255, 255)), 2)
        cv.paste(sp, (x, y), m.getchannel("A"))
        garis = self.d.get("garis", R.g["garis_pembicara"])
        a = clamp((p - 0.6) * 2.5)
        if garis and a > 0:
            tb = max(2, int((5 if self.mode == "avatar" else 3) * U))
            g = lukis(w, h, lambda d, k: d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], r * k,
                                                             outline=warna(R.warna_nama(garis)), width=tb * k), 2)
            tempel(cv, g, x, y, a)
        if self.tembus and p > 0.02:
            k = w / src[2]
            naik = min(src[1], 0.09 * R.H / k)      # bagian sumber di atas tepi kartu
            mk = R.masker(fi) if naik > 2 else None
            if mk is not None:
                hh = max(1, int(round(naik * k)))
                kot = (src[0], src[1] - naik, src[0] + src[2], src[1])
                atas = R.rona(R.frame_src.resize((w, hh), Image.BICUBIC, box=kot))
                for e in grade:
                    atas = R.grade_im(atas, e.d.get("gaya", "hitam_putih"), e.kuat(t))
                sx, sy = mk.width / R.W, mk.height / R.H
                ma = mk.resize((w, hh), Image.BILINEAR, box=(kot[0] * sx, kot[1] * sy, kot[2] * sx, kot[3] * sy))
                if kabur > 0.05:
                    atas = blur_cepat(atas, 13 * U * kabur)
                cv.paste(atas, (x, y - hh), ma)

    def gelombang(self, cv, t, a):
        """Batang suara di kiri dan kanan avatar; tinggi saat ada kata yang diucapkan."""
        R, U = self.R, self.R.U
        bicara = any(k["s"] - 0.05 <= t <= k["e"] + 0.08 for k in R.kata) if R.kata else True
        x, y, w, h = self.speaker
        if a <= 0.004:
            return
        col = warna(R.g["aksen"])
        lay = Image.new("RGBA", (int(w + 300 * U), int(h)), (0, 0, 0, 0))
        dr, cy = ImageDraw.Draw(lay), h / 2
        for arah in (-1, 1):
            for i in range(9):
                amp = (0.24 + 0.76 * abs(math.sin(t * (7.1 + i * 0.9) + i * 1.7))) * (1 - i / 11)
                hh = max(3 * U, (0.5 if bicara else 0.1) * h * amp * 0.62)
                bx = lay.width / 2 + arah * (w / 2 + (22 + i * 13) * U)
                dr.rounded_rectangle([bx - 2.5 * U, cy - hh / 2, bx + 2.5 * U, cy + hh / 2], 2.5 * U, fill=col)
        tempel(cv, lay, x + w / 2 - lay.width / 2, y, a)

    # ---- judul + isi
    def gambar_isi(self, cv, t, p):
        R, U = self.R, self.R.U
        pout = self.fase(t)[1]
        if self.akhir is not None:
            pout = clamp((t - (self.selesai - 0.16)) / 0.16)
        a = clamp((t - self.mulai) / (0.22 if self.awal else max(0.05, self.masuk))) * (1 - e_in(clamp(pout * 1.5)))
        a *= clamp((p - 0.84) / 0.14)          # isi menunggu pembicara menyingkir, supaya tidak menimpa wajah
        if a <= 0.004:
            return
        x0, y0, x1, y1 = self.ruang
        cx = (x0 + x1) / 2
        if self.mode == "avatar":
            self.gelombang(cv, t, clamp((p - 0.6) * 2.5) * clamp((self.sambung(t) - 0.75) * 4))
        nama = self.d.get("nama")
        if nama and self.mode != "avatar":
            f = font(R.g["font_ui"], 28 * U)
            x, y, w, h = self.speaker
            lb, bp = kotak(f.getlength(nama) + 34 * U, 50 * U, 25 * U, "#000000A6", None, 0)
            tulis(lb, nama, f, bp + 17 * U, bp + 25 * U, "#FFFFFF")
            tempel(cv, lb, x + 18 * U - bp, y + 18 * U - bp, clamp((p - 0.7) * 3.3))
        im = self.lukisan(t) if self.lukisan is not None else None
        hk = self.kepala.h if self.kepala else 0.0
        sela = 0.024 * R.H if hk and im is not None else 0.0
        sk = 1.0
        if im is not None:
            sk = min(1.0, (y1 - y0 - hk - sela) / im.height, (x1 - x0 + 0.05 * R.W) / im.width)
        total = hk + sela + (im.height * sk if im is not None else 0)
        # panggung avatar: isi di tengah ruang; kartu/lebar: rapat ke arah pembicara tetapi tidak menempel
        y = y0 + max(0.0, (y1 - y0 - total) * (0.42 if self.mode == "avatar" or not R.portrait else 0.6))
        if self.kepala:
            self.kepala.gambar(cv, cx, y, t, a)
        if im is not None:
            dorong = 1 + 0.018 * clamp((t - self.mulai) / max(0.5, self.selesai - self.mulai))
            tempel_tengah(cv, im, cx, y + hk + sela + im.height * sk / 2, a, sk * dorong)

    def panel(self, w, h, aktif=False, r=None, isi=None):
        """Kartu gelap bertema, disimpan di cache. Kembalikan (im, pad)."""
        R, U = self.R, self.R.U
        r = 24 * U if r is None else r
        key = ("panel_pg", int(w), int(h), aktif, int(r), str(isi), R.nama_tema, R.g["aksen"])
        if key not in TEKS_CACHE:
            TEKS_CACHE[key] = kotak(w, h, r, isi or R.g["panel"], R.g["aksen"] if aktif else R.g["panel_garis"],
                                    max(2, int((4 if aktif else 2) * U)), bayang=(0, int(8 * U), int(14 * U), "#00000055"))
        return TEKS_CACHE[key]

    def lembar(self, h):
        """Lapisan kosong selebar ruang isi + tepi supaya bayangan tidak terpotong."""
        self.tp = int(44 * self.R.U)
        return Image.new("RGBA", (self.aw + 2 * self.tp, int(h) + 2 * self.tp), (0, 0, 0, 0))

    # chat: gelembung tanya-jawab dengan titik mengetik
    def siap_chat(self):
        R, U = self.R, self.R.U
        self.f = font(R.g["font_ui"], float(self.isi.get("ukuran", 42)) * U)
        self.gel, y = [], 0.0
        for it in self.item:
            saya = it.get("dari", "saya" if len(self.gel) % 2 == 0 else "lawan") == "saya"
            ln = bungkus(it["teks"], self.f, 0.74 * self.aw)
            h = len(ln) * 1.28 * self.f.size + 40 * U
            w = max(self.f.getlength(x) for x in ln) + 60 * U
            self.gel.append((saya, ln, w, h, y))
            y += h + 24 * U
        self.th = y - 24 * U

    def isi_chat(self, t):
        R, U, f = self.R, self.R.U, self.f
        L = self.lembar(self.th)
        for (saya, ln, w, h, y), tw in zip(self.gel, self.item_t):
            isi = R.g["aksen"] if saya else "#F6F4EF"
            tk = warna_di(isi)
            x = self.aw - w if saya else 0
            if not saya and tw - 0.7 <= t < tw:                # titik mengetik
                b, bp = self.panel(130 * U, 74 * U, False, 36 * U, isi)
                tempel(L, b, self.tp - bp, self.tp + y - bp, clamp((t - tw + 0.7) / 0.15))
                dr = ImageDraw.Draw(L)
                for i in range(3):
                    dy = -7 * U * max(0, math.sin((t * 9) - i * 0.9))
                    cx, cy, rr = self.tp + (38 + 27 * i) * U, self.tp + y + 37 * U + dy, 8 * U
                    dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=warna("#8A8A8A"))
                continue
            a, sk = muncul(t, tw)
            if a <= 0:
                continue
            b, bp = self.panel(w, h, False, min(34 * U, h / 2), isi)
            b = b.copy()
            for i, teks in enumerate(ln):
                tulis(b, teks, f, bp + 30 * U, bp + 20 * U + (i + 0.64) * 1.28 * f.size, tk)
            tempel_tengah(L, b, self.tp + x + w / 2, self.tp + y + h / 2, a, sk)
        return L

    # terminal: jendela berisi baris yang diketik (>) dan hasilnya (+ hijau, - merah, v lolos, x gagal)
    def isi_terminal(self, t):
        R, U = self.R, self.R.U
        lh, top = 60 * U, 66 * U
        n = len(self.item)
        h = top + n * lh + 34 * U
        L = self.lembar(h)
        b, bp = self.panel(self.aw, h, False, 22 * U)
        tempel(L, b, self.tp - bp, self.tp - bp)
        dr = ImageDraw.Draw(L)
        for i, c in enumerate(("#F0655A", "#F3BE4F", "#5FC466")):
            cx, cy, rr = self.tp + (34 + 30 * i) * U, self.tp + 33 * U, 9 * U
            dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=warna(c))
        tulis(L, str(self.isi.get("judul", "")), font(R.g["font_label"], 26 * U, False), self.tp + self.aw / 2,
              self.tp + 33 * U, "#FFFFFF99", "tengah")
        tempel(L, Image.new("RGBA", (self.aw, max(1, int(2 * U))), warna(R.g["panel_garis"])), self.tp, self.tp + top - 8 * U)
        for i, (it, tw) in enumerate(zip(self.item, self.item_t)):
            if t < tw:
                continue
            s = it["teks"].strip()
            jn, s = (s[0], s[1:].strip()) if s[:2] in ("> ", "+ ", "- ", "v ", "x ") else ("", s)
            y = self.tp + top + (i + 0.5) * lh + 6 * U
            x = self.tp + 34 * U
            f = pas(s, R.g["font_label"], 36 * U, self.aw - 130 * U, jn == ">")
            a = clamp((t - tw) / 0.14)
            if jn in "+-" and jn:
                col = R.g["hijau"] if jn == "+" else R.g["merah"]
                pn = Image.new("RGBA", (int(self.aw - 40 * U), int(lh * 0.88)), warna(col, 0.2))
                tempel(L, pn, self.tp + 20 * U, y - lh * 0.44, a)
                tulis(L, jn, f, x + 4 * U, y, col, "kiri", a)
                tulis(L, s, f, x + 44 * U, y, "#FFFFFF", "kiri", a)
            elif jn in "vx" and jn:
                tempel(L, tanda("cek" if jn == "v" else "silang", int(36 * U), R.g["hijau"] if jn == "v" else R.g["merah"]),
                       x, y - 18 * U, a)
                tulis(L, s, f, x + 50 * U, y, "#FFFFFFE6", "kiri", a)
            elif jn == ">":
                nk = int(clamp((t - tw) / max(0.3, min(1.1, 0.045 * len(s)))) * len(s) + 1e-6)
                tulis(L, ">", f, x, y, R.g["aksen"], "kiri", a)
                lw = tulis(L, s[:nk], f, x + 38 * U, y, "#FFFFFF", "kiri", a) if nk else 0
                terakhir = i == n - 1 or t < self.item_t[i + 1]
                if terakhir and (nk < len(s) or int(t * 2.4) % 2 == 0):
                    cx = x + 44 * U + lw
                    ImageDraw.Draw(L).rectangle([cx, y - 18 * U, cx + 15 * U, y + 18 * U], fill=warna(R.g["aksen"]))
            else:
                tulis(L, s, f, x, y, "#FFFFFFB8", "kiri", a)
        return L

    # cek: daftar periksa; dengan 'pindai' garis cahaya turun dan mencentang satu per satu
    def siap_cek(self):
        akhir = max(self.item_t)
        self.t_pindai = self.waktu("pindai", akhir + 0.55) if self.isi.get("pindai") else None
        n = len(self.item)
        self.dur = 0.42 * n
        if self.t_pindai is not None:
            self.t_cek = [self.t_pindai + self.dur * (i + 0.6) / n for i in range(n)]
            self.item_t = list(self.item_t)
        else:
            self.t_cek = [x + 0.28 for x in self.item_t]

    def isi_cek(self, t):
        R, U = self.R, self.R.U
        rh, gap, n = 104 * U, 18 * U, len(self.item)
        judul = self.isi.get("judul")
        top = 34 * U + (92 * U if judul else 0)
        h = top + n * rh + (n - 1) * gap + 34 * U
        L = self.lembar(h)
        b, bp = self.panel(self.aw, h)
        tempel(L, b, self.tp - bp, self.tp - bp)
        if judul:
            tulis(L, judul, pas(judul, R.g["font_besar"], 62 * U, 0.86 * self.aw), self.tp + self.aw / 2, self.tp + 74 * U,
                  R.g["teks"], "tengah")
        for i, (it, tw, tc) in enumerate(zip(self.item, self.item_t, self.t_cek)):
            p = e_out(clamp((t - tw) / 0.28))
            if p <= 0:
                continue
            y = self.tp + top + i * (rh + gap)
            x = self.tp + 30 * U + (1 - p) * 60 * U
            br = Image.new("RGBA", (int(self.aw - 60 * U), int(rh)), (0, 0, 0, 0))
            ImageDraw.Draw(br).rounded_rectangle([0, 0, br.width - 1, br.height - 1], 18 * U, fill=(0, 0, 0, 78))
            ok = it.get("benar", True)
            col = R.g["hijau"] if ok else R.g["merah"]
            s = int(54 * U)
            pc = clamp((t - tc) / 0.2)
            kx, _ = kotak(s, s, 13 * U, col if pc > 0 else "#FFFFFF14", col if pc > 0 else R.g["aksen"], max(2, int(3 * U)))
            tempel(br, kx, 28 * U, rh / 2 - s / 2)
            if pc > 0:
                tempel_tengah(br, tanda("cek" if ok else "silang", int(42 * U), "#FFFFFF"), 28 * U + s / 2, rh / 2, 1.0,
                              lerp(1.6, 1.0, e_out(pc)))
            tulis(br, it["teks"], pas(it["teks"], R.g["font_ui"], 44 * U, br.width - 150 * U), 28 * U + s + 28 * U, rh / 2,
                  "#FFFFFF")
            tempel(L, br, x, y, p)
        if self.t_pindai is not None and self.t_pindai - 0.1 <= t <= self.t_pindai + self.dur + 0.25:
            q = clamp((t - self.t_pindai) / self.dur)
            y = self.tp + top + q * (n * rh + (n - 1) * gap)
            a = clamp((t - self.t_pindai + 0.1) / 0.1) * (1 - clamp((t - self.t_pindai - self.dur) / 0.25))
            c = R.g["pindai"]
            pj = Image.new("RGBA", (self.aw, int(46 * U)), (0, 0, 0, 0))
            ar = np.zeros((pj.height, pj.width, 4), np.float32)
            ar[..., :3] = warna(c)[:3]
            ar[..., 3] = np.linspace(0, 110, pj.height)[:, None]
            tempel(L, Image.fromarray(ar.astype(np.uint8), "RGBA"), self.tp, y - pj.height, a)
            ImageDraw.Draw(L).rectangle([self.tp, y - 2 * U, self.tp + self.aw, y + 2 * U], fill=warna(c, a))
            nm = self.isi["pindai"]
            if isinstance(nm, str) and nm.strip():
                f = font(R.g["font_ui"], 30 * U)
                lb, lp = kotak(f.getlength(nm) + 28 * U, 46 * U, 12 * U, c)
                tulis(lb, nm, f, lp + 14 * U, lp + 23 * U, warna_di(c))
                tempel(L, lb, self.tp + self.aw - lb.width + 14 * U, y - 23 * U, a)
        return L

    # ubah: dua kartu "dulu -> sekarang"
    def isi_ubah(self, t):
        R, U = self.R, self.R.U
        sela = 128 * U
        w, h = (self.aw - sela) / 2, 372 * U
        L = self.lembar(h)
        t1 = self.item_t[1]
        for i, (it, tw) in enumerate(zip(self.item, self.item_t)):
            a, sk = muncul(t, tw)
            if a <= 0:
                continue
            aktif = i == 1
            b, bp = self.panel(w, h, aktif)
            b = b.copy()
            cx = bp + w / 2
            label = it.get("label", "dulu" if i == 0 else "sekarang")
            tulis(b, label, font(R.g["font_ui"], 34 * U, False), cx, bp + 50 * U, "#FFFFFFB0", "tengah")
            y = bp + 92 * U
            if it.get("gambar") or it.get("ikon"):
                g = muat_gambar(it.get("gambar"))
                if g is not None:
                    g.thumbnail((int(0.66 * w), int(140 * U)), Image.LANCZOS)
                else:
                    g = ikon(it.get("ikon") or "bintang", int(128 * U), R.g["aksen"] if aktif else "#FFFFFF")
                tempel(b, g, cx - g.width / 2, y + 70 * U - g.height / 2)
                y += 156 * U
            f = font(R.g["font_ui"], 44 * U)
            ln = bungkus(it["teks"], f, 0.88 * w)[:3]
            f = pas(max(ln, key=len), R.g["font_ui"], 44 * U, 0.88 * w)
            ys = (y + bp + h - 26 * U) / 2 - (len(ln) - 1) * 0.6 * f.size
            for j, s in enumerate(ln):
                tulis(b, s, f, cx, ys + j * 1.2 * f.size, R.g["aksen"] if aktif else "#FFFFFF", "tengah")
            redup = 1 - 0.5 * clamp((t - t1) / 0.3) if i == 0 else 1.0
            tempel_tengah(L, b, self.tp + (w / 2 if i == 0 else self.aw - w / 2), self.tp + h / 2, a * redup, sk)
        p = e_io(clamp((t - t1 + 0.22) / 0.3))
        if p > 0:
            pw = sela - 24 * U

            def fn(d, k):
                y, e = 40 * U * k, lerp(0.05, 0.94, p) * pw * k
                d.line([(0.05 * pw * k, y), (e - 14 * U * k, y)], fill=warna(R.g["aksen"]), width=int(9 * U * k))
                d.polygon([(e, y), (e - 30 * U * k, y - 24 * U * k), (e - 30 * U * k, y + 24 * U * k)], fill=warna(R.g["aksen"]))
            tempel_tengah(L, lukis(pw, 80 * U, fn), self.tp + self.aw / 2, self.tp + h / 2)
        return L

    # waktu: garis waktu dengan penanda "kita di sini"
    def isi_waktu(self, t):
        R, U = self.R, self.R.U
        n = len(self.item)
        h, yg = 380 * U, 190 * U
        L = self.lembar(h)
        dr = ImageDraw.Draw(L)
        xs = [self.tp + self.aw * (i + 0.5) / n for i in range(n)]
        dr.line([(self.tp, self.tp + yg), (self.tp + self.aw, self.tp + yg)], fill=(255, 255, 255, 60), width=int(6 * U))
        sampai = self.tp
        for x, tw in zip(xs, self.item_t):
            sampai = lerp(sampai, x, e_io(clamp((t - tw + 0.25) / 0.3)))
        dr.line([(self.tp, self.tp + yg), (sampai, self.tp + yg)], fill=warna(R.g["aksen"]), width=int(8 * U))
        for i, (it, x, tw) in enumerate(zip(self.item, xs, self.item_t)):
            a, sk = muncul(t, tw)
            sini = it.get("sini")
            rr = (22 if sini else 15) * U
            c = warna(R.g["aksen"] if a > 0 else "#7A7F88")
            if sini and a > 0:
                q = (t - tw) % 1.2 / 1.2
                r2 = rr + 34 * U * q
                cincin = lukis(r2 * 2 + 8, r2 * 2 + 8, lambda d, k: d.ellipse(
                    [4 * k, 4 * k, (r2 * 2 + 4) * k, (r2 * 2 + 4) * k], outline=warna(R.g["aksen"], 1 - q), width=int(4 * U * k)), 2)
                tempel_tengah(L, cincin, x, self.tp + yg)
            tempel_tengah(L, lukis(rr * 2, rr * 2, lambda d, k: d.ellipse([0, 0, rr * 2 * k - 1, rr * 2 * k - 1], fill=c)),
                          x, self.tp + yg)
            if a <= 0:
                continue
            wl = 0.92 * self.aw / n
            if it.get("label"):
                tulis(L, str(it["label"]), pas(str(it["label"]), R.g["font_besar"], 58 * U, wl), x, self.tp + yg - 66 * U,
                      R.g["aksen"] if sini else "#FFFFFF", "tengah", a)
            f = font(R.g["font_ui"], 34 * U, bool(sini))
            for j, s in enumerate(bungkus(it["teks"], f, wl)[:3]):
                tulis(L, s, pas(s, R.g["font_ui"], 34 * U, wl, bool(sini)), x, self.tp + yg + 66 * U + j * 42 * U, "#FFFFFFE0",
                      "tengah", a)
            if sini:
                nm = sini if isinstance(sini, str) else "KITA DI SINI"
                f = font(R.g["font_ui"], 27 * U)
                lb, bp = kotak(f.getlength(nm) + 30 * U, 48 * U, 10 * U, R.g["aksen"])
                tulis(lb, nm, f, bp + 15 * U, bp + 24 * U, warna_di(R.g["aksen"]))
                lebar = lb.width / 2
                tempel_tengah(L, lb, clamp(x, self.tp + lebar, self.tp + self.aw - lebar),
                              self.tp + yg - 132 * U + 5 * U * math.sin(t * 4), a, sk)
        return L

    # tangga: anak tangga naik satu per satu, bola melompat ke anak tangga yang aktif
    def isi_tangga(self, t):
        R, U = self.R, self.R.U
        n = len(self.item)
        h, gap = 470 * U, 14 * U
        w = (self.aw - gap * (n - 1)) / n
        L = self.lembar(h)
        dasar = self.tp + h
        tinggi = [lerp(0.27, 0.78, i / max(1, n - 1)) * h for i in range(n)]
        for i, (it, tw, hh) in enumerate(zip(self.item, self.item_t, tinggi)):
            p = e_out(clamp((t - tw + 0.1) / 0.35))
            if p <= 0:
                continue
            akhir = i == n - 1
            b, bp = self.panel(w, max(8, hh * p), False, 16 * U, R.g["aksen"] if akhir else None)
            x = self.tp + i * (w + gap)
            tempel(L, b, x - bp, dasar - hh * p - bp)
            f = font(R.g["font_ui"], 36 * U)
            ln = bungkus(it["teks"], f, 0.88 * w)[:3]
            for j, s in enumerate(ln):
                y = dasar - hh * p + 48 * U + j * 42 * U
                if y < dasar - 14 * U:
                    tulis(L, s, pas(s, R.g["font_ui"], 36 * U, 0.88 * w), x + w / 2, y,
                          warna_di(R.g["aksen"]) if akhir else "#FFFFFF", "tengah", clamp(p * 1.5 - 0.5))
        ke = [i for i, tw in enumerate(self.item_t) if t >= tw]
        if ke:
            i = ke[-1]
            q = clamp((t - self.item_t[i]) / 0.34)
            xi = self.tp + i * (w + gap) + w / 2
            xa = xi - (w + gap) if i else xi
            ya, yi = (tinggi[i - 1] if i else tinggi[0]), tinggi[i]
            y = dasar - lerp(ya, yi, e_io(q)) - 40 * U - math.sin(math.pi * q) * 60 * U * (1 if i else 0)
            s = int(66 * U)
            tempel_tengah(L, lukis(s, s, lambda d, k: d.ellipse([0, 0, s * k - 1, s * k - 1], fill=(255, 255, 255, 255))),
                          lerp(xa, xi, e_io(q)), y)
            tempel_tengah(L, ikon(self.isi.get("ikon", "orang"), int(46 * U), "#15110E"), lerp(xa, xi, e_io(q)), y)
        return L

    # jaringan: pusat + simpul bergaris putus, titik data berjalan
    def isi_jaringan(self, t):
        R, U = self.R, self.R.U
        n = len(self.item)
        h = (520 if n > 2 else 400) * U
        L = self.lembar(h)
        cx, cy = self.tp + self.aw / 2, self.tp + h / 2
        rx, ry = 0.38 * self.aw, 0.34 * h if n > 2 else 0
        sudut = {1: [0], 2: [math.pi, 0], 3: [-math.pi * .75, -math.pi * .25, math.pi / 2],
                 4: [-math.pi * .8, -math.pi * .2, math.pi * .8, math.pi * .2]}.get(
            n, [-math.pi / 2 + 2 * math.pi * i / max(1, n) for i in range(n)])
        dr = ImageDraw.Draw(L)
        pos = [(cx + rx * math.cos(a) * 1.05, cy + ry * math.sin(a) * (1.35 if n in (3, 4) else 1.0)) for a in sudut]
        for (x, y), tw in zip(pos, self.item_t):
            p = e_out(clamp((t - tw) / 0.4))
            if p <= 0:
                continue
            m = 22
            for i in range(m):
                if i / m < p and i % 2 == 0:
                    dr.line([(lerp(cx, x, i / m), lerp(cy, y, i / m)), (lerp(cx, x, (i + 1) / m), lerp(cy, y, (i + 1) / m))],
                            fill=warna(R.g["aksen"], 0.75), width=max(2, int(5 * U)))
            if p >= 1:
                q = (t - tw - 0.4) % 1.3 / 1.3
                q = 1 - q if self.isi.get("arah") == "masuk" else q
                rr = 9 * U
                px, py = lerp(cx, x, q), lerp(cy, y, q)
                dr.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 255, 255, 255))
        for i, ((x, y), it, tw) in enumerate(zip(pos, self.item, self.item_t)):
            a, sk = muncul(t, tw + 0.1)
            if a <= 0:
                continue
            s = 116 * U
            b, bp = self.panel(s, s, False, 28 * U)
            b = b.copy()
            g = muat_gambar(it.get("gambar"))
            if g is not None:
                g.thumbnail((int(0.66 * s), int(0.66 * s)), Image.LANCZOS)
            else:
                g = ikon(it.get("ikon") or it["teks"], int(0.62 * s), "#FFFFFF")
            tempel_tengah(b, g, bp + s / 2, bp + s / 2)
            tempel_tengah(L, b, x, y, a, sk)
            if it.get("teks"):
                tulis(L, it["teks"], pas(it["teks"], R.g["font_ui"], 32 * U, 0.34 * self.aw), x, y + s / 2 + 30 * U, "#FFFFFF",
                      "tengah", a)
        a, sk = muncul(t, self.mulai + 0.25)
        pst = self.isi.get("pusat") or {}
        pst = pst if isinstance(pst, dict) else {"teks": str(pst)}
        s = 178 * U
        b, bp = self.panel(s, s, True, s / 2)
        b = b.copy()
        g = muat_gambar(pst.get("gambar"))
        if g is not None:
            g.thumbnail((int(0.62 * s), int(0.62 * s)), Image.LANCZOS)
            tempel_tengah(b, g, bp + s / 2, bp + s / 2)
        elif pst.get("ikon"):
            tempel_tengah(b, ikon(pst["ikon"], int(0.58 * s), R.g["aksen"]), bp + s / 2, bp + s / 2)
        else:
            teks = pst.get("teks", "AI")
            tulis(b, teks, pas(teks, R.g["font_besar"], 72 * U, 0.76 * s), bp + s / 2, bp + s / 2, R.g["aksen"], "tengah")
        tempel_tengah(L, b, cx, cy, a, sk * (1 + 0.02 * math.sin(t * 5)))
        return L

    # notifikasi: kartu putih bertumpuk; opsional dua tombol yang diklik kursor
    def isi_notifikasi(self, t):
        R, U = self.R, self.R.U
        n, hn, gap = len(self.item), 148 * U, 20 * U
        tombol = self.isi.get("tombol") or []
        h = n * hn + (n - 1) * gap + (124 * U if tombol else 0)
        L = self.lembar(h)
        for i, (it, tw) in enumerate(zip(self.item, self.item_t)):
            p = clamp((t - tw) / 0.36)
            if p <= 0:
                continue
            w = 0.94 * self.aw
            b, bp = self.panel(w, hn, False, 32 * U, "#FAF8F4")
            b = b.copy()
            s = int(92 * U)
            spec = it.get("gambar") or it.get("ikon") or "chat"
            tempel(b, ikon_kotak(R, {"ikon": spec, "warna": [R.g["aksen"], gelapkan(R.g["aksen"], 0.8)]}, s), bp + 28 * U,
                   bp + hn / 2 - s / 2)
            x = bp + 28 * U + s + 26 * U
            maks = w - (x - bp) - 30 * U
            sub = it.get("sub")
            tulis(b, it["teks"], pas(it["teks"], R.g["font_ui"], 40 * U, maks), x, bp + hn / 2 - (24 * U if sub else 0), "#16181C")
            if sub:
                nk = int(clamp((t - tw - 0.2) / max(0.3, 0.03 * len(sub))) * len(sub) + 1e-6)
                tulis(b, sub[:nk] or " ", pas(sub, R.g["font_ui"], 33 * U, maks, False), x, bp + hn / 2 + 30 * U, "#5B6068")
            x0 = self.tp + self.aw / 2 + (1 - e_back(p, 1.1)) * 0.5 * self.aw
            tempel_tengah(L, b, x0, self.tp + i * (hn + gap) + hn / 2, clamp(p * 2.5))
        if tombol:
            tb = self.waktu("tombol", max(self.item_t) + 0.35)
            tk = self.waktu("klik", tb + 0.7)
            pilih = int(self.isi.get("pilih", len(tombol) - 1))
            wb = (0.94 * self.aw - gap * (len(tombol) - 1)) / len(tombol)
            y = self.tp + h - 48 * U
            a, sk = muncul(t, tb)
            tekan = 1 - 0.07 * math.sin(math.pi * clamp((t - tk) / 0.22))
            for i, s in enumerate(tombol):
                on = i == pilih
                b, bp = self.panel(wb, 92 * U, False, 26 * U, R.g["aksen"] if on and t >= tk else None)
                b = b.copy()
                tulis(b, s, pas(s, R.g["font_ui"], 38 * U, 0.86 * wb), bp + wb / 2, bp + 46 * U,
                      warna_di(R.g["aksen"]) if on and t >= tk else "#FFFFFF", "tengah")
                redup = 1 - 0.5 * clamp((t - tk) / 0.2) if not on else 1.0
                tempel_tengah(L, b, self.tp + 0.03 * self.aw + wb / 2 + i * (wb + gap), y, a * redup, sk * (tekan if on else 1))
            xk = self.tp + 0.03 * self.aw + wb * 0.62 + pilih * (wb + gap)
            self.klik(L, t, tk, xk, y + 14 * U)
        return L

    def klik(self, L, t, tk, x, y):
        """Kursor datang dari kanan bawah, menekan di tk, lingkaran melebar."""
        U = self.R.U
        q = e_io(clamp((t - tk + 0.5) / 0.45))
        if q <= 0:
            return
        pr = clamp((t - tk) / 0.45)
        if 0 < pr < 1:
            rr = 20 * U + 70 * U * pr
            tempel_tengah(L, lukis(rr * 2 + 4, rr * 2 + 4, lambda d, k: d.ellipse(
                [k, k, (rr * 2 + 2) * k, (rr * 2 + 2) * k], outline=(255, 255, 255, int(220 * (1 - pr))), width=int(5 * U * k)), 2), x, y)
        s = int(78 * U)
        keluar = clamp((t - tk - 0.6) / 0.3)
        tempel(L, kursor(s), x + (1 - q) * 150 * U, y + (1 - q) * 130 * U, clamp(q * 2) * (1 - keluar))

    # kartu: 2-4 kartu berjejer, satu disorot
    def isi_kartu(self, t):
        R, U = self.R, self.R.U
        n = len(self.item)
        kol = n if n <= 3 else 2
        brs, gap = math.ceil(n / kol), 22 * U
        w, h1 = (self.aw - gap * (kol - 1)) / kol, (330 if n <= 3 else 236) * U
        h = brs * h1 + (brs - 1) * gap
        L = self.lembar(h)
        sorot = self.isi.get("sorot")
        ts = self.waktu("sorot", max(self.item_t) + 0.45) if sorot is not None else 1e9
        for i, (it, tw) in enumerate(zip(self.item, self.item_t)):
            a, sk = muncul(t, tw)
            if a <= 0:
                continue
            on = i == sorot and t >= ts
            b, bp = self.panel(w, h1, on)
            b = b.copy()
            cx, y = bp + w / 2, bp + 24 * U
            s = int((118 if n <= 3 else 92) * U)
            g = muat_gambar(it.get("gambar"))
            if g is not None:
                g.thumbnail((int(0.7 * w), s), Image.LANCZOS)
            elif it.get("angka"):
                g = None
                tulis(b, str(it["angka"]), pas(str(it["angka"]), R.g["font_besar"], 92 * U, 0.86 * w), cx, y + s / 2,
                      R.g["aksen"], "tengah")
            else:
                g = ikon(it.get("ikon") or it["teks"], s, R.g["aksen"] if on or sorot is None else "#FFFFFF")
            if g is not None:
                tempel_tengah(b, g, cx, y + s / 2)
            y += s + 40 * U
            f = font(R.g["font_ui"], 38 * U)
            for s_ in bungkus(it["teks"], f, 0.9 * w)[:2]:
                tulis(b, s_, pas(s_, R.g["font_ui"], 38 * U, 0.9 * w), cx, y, "#FFFFFF", "tengah")
                y += 44 * U
            if it.get("sub"):
                tulis(b, it["sub"], pas(it["sub"], R.g["font_ui"], 29 * U, 0.9 * w, False), cx, y, "#FFFFFFA8", "tengah")
            if it.get("tanda"):
                ok = it["tanda"] == "cek"
                q = clamp((t - tw - 0.3) / 0.2)
                if q > 0:
                    s = int(54 * U)
                    bl = lukis(s, s, lambda d, k: d.ellipse([0, 0, s * k - 1, s * k - 1], fill=warna(R.g["hijau" if ok else "merah"])))
                    tempel_tengah(bl, tanda("cek" if ok else "silang", int(36 * U), "#FFFFFF"), s / 2, s / 2)
                    tempel_tengah(b, bl, bp + w - 34 * U, bp + 34 * U, 1.0, lerp(1.7, 1.0, e_out(q)))
            redup = 1 - 0.55 * clamp((t - ts) / 0.25) if sorot is not None and i != sorot else 1.0
            r_, k_ = divmod(i, kol)
            sisa = (kol - (n - r_ * kol)) * (w + gap) / 2 if r_ == brs - 1 and n % kol else 0
            tempel_tengah(L, b, self.tp + k_ * (w + gap) + w / 2 + sisa, self.tp + r_ * (h1 + gap) + h1 / 2, a * redup,
                          sk * (1 + 0.035 * e_back(clamp((t - ts) / 0.3)) if on else 1))
        return L

    # deret: N benda berjejer, lalu sebagian meredup ("dari 5 tinggal 2")
    def isi_deret(self, t):
        R, U = self.R, self.R.U
        n = int(clamp(int(self.isi.get("jumlah", 5)), 1, 10))
        aktif = self.isi.get("aktif")
        ts = self.waktu("aktif", self.mulai + 0.6 * (self.selesai - self.mulai))
        kol = n if n <= 5 else math.ceil(n / 2)
        brs = math.ceil(n / kol)
        s = min(0.94 * self.aw / kol, 210 * U)
        label = self.isi.get("label") or []
        label = [label] if isinstance(label, str) else label
        h = brs * s + (84 * U if label else 0)
        L = self.lembar(h)
        g0 = muat_gambar(self.isi.get("gambar"))
        for i in range(n):
            r_, k_ = divmod(i, kol)
            dlm = n - r_ * kol if r_ == brs - 1 else kol
            x = self.tp + self.aw / 2 + (k_ - (dlm - 1) / 2) * s
            a, sk = muncul(t, self.mulai + 0.3 + 0.09 * i)
            pergi = clamp((t - ts - 0.07 * (n - 1 - i)) / 0.3) if aktif is not None and i >= int(aktif) else 0.0
            if g0 is not None:
                g = g0.copy()
                g.thumbnail((int(0.82 * s), int(0.82 * s)), Image.LANCZOS)
            else:
                g = ikon(self.isi.get("ikon", "orang"), int(0.78 * s), R.g["aksen"])
            tempel_tengah(L, g, x, self.tp + r_ * s + s / 2 + 26 * U * e_in(pergi), a * (1 - 0.82 * pergi), sk * (1 - 0.12 * pergi))
        if label:
            teks = label[1] if len(label) > 1 and t >= ts else label[0]
            tw = ts if len(label) > 1 and t >= ts else self.mulai + 0.35
            f = pas(teks, R.g["font_ui"], 48 * U, self.aw)
            gambar_kata(L, teks, f, self.tp + self.aw / 2 - f.getlength(teks) / 2, self.tp + h - 16 * U, t, tw, 1.0,
                        R.g["aksen"] if tw == ts else "#FFFFFF", "polos", "naik")
        return L

    # laporan: lembar putih, baris label-nilai + bilah, total yang bisa dilingkari merah
    def isi_laporan(self, t):
        R, U = self.R, self.R.U
        n, rh = len(self.item), 96 * U
        total = self.isi.get("total")
        top = 96 * U
        h = top + n * rh + (118 * U if total else 20 * U)
        L = self.lembar(h)
        b, bp = self.panel(self.aw, h, False, 22 * U, "#FAF8F4")
        b = b.copy()
        tulis(b, self.isi.get("judul", "Laporan"), pas(self.isi.get("judul", "Laporan"), R.g["font_ui"], 40 * U, 0.7 * self.aw),
              bp + 36 * U, bp + 52 * U, "#16181C")
        if self.isi.get("catatan"):
            tulis(b, self.isi["catatan"], font(R.g["font_ui"], 27 * U, False), bp + self.aw - 36 * U, bp + 52 * U, "#7B8088", "kanan")
        dr = ImageDraw.Draw(b)
        dr.line([(bp + 36 * U, bp + top - 6 * U), (bp + self.aw - 36 * U, bp + top - 6 * U)], fill=warna("#DCD8D0"), width=max(1, int(2 * U)))
        angka = [float(re.sub(r"[^0-9.]", "", str(it.get("nilai", "")).replace(".", "").replace(",", ".")) or 0) for it in self.item]
        mx = max(angka + [1e-6])
        for i, (it, tw, v) in enumerate(zip(self.item, self.item_t, angka)):
            p = e_out(clamp((t - tw) / 0.5))
            if p <= 0:
                continue
            y = bp + top + i * rh + 34 * U
            nl = str(it.get("nilai", ""))
            fn = pas(nl, R.g["font_ui"], 38 * U, 0.42 * self.aw)
            tulis(b, nl, fn, bp + self.aw - 36 * U, y, "#16181C", "kanan", clamp(p * 2))
            tulis(b, it["teks"], pas(it["teks"], R.g["font_ui"], 38 * U, 0.88 * self.aw - fn.getlength(nl) - 60 * U, False),
                  bp + 36 * U, y, "#33373D", "kiri", clamp(p * 2))
            lebar = (self.aw - 72 * U) * float(it.get("porsi", v / mx if mx > 1e-3 else 0.5)) * p
            dr.rounded_rectangle([bp + 36 * U, y + 32 * U, bp + 36 * U + max(12 * U, lebar), y + 43 * U], 5 * U, fill=warna(R.g["bilah"]))
        tt = self.waktu("total", max(self.item_t) + 0.5)
        yt = bp + h - 58 * U
        if total and t >= tt:
            a = clamp((t - tt) / 0.2)
            ft = pas(str(total), R.g["font_besar"], 58 * U, 0.56 * self.aw)
            tulis(b, "TOTAL", font(R.g["font_ui"], 40 * U), bp + 36 * U, yt, "#16181C", "kiri", a)
            tulis(b, str(total), ft, bp + self.aw - 44 * U, yt, "#16181C", "kanan", a)
        tempel(L, b, self.tp - bp, self.tp - bp, clamp((t - self.mulai - 0.1) / 0.2))
        salah = self.isi.get("salah")
        if total and salah:
            tl = self.waktu("salah", tt + 0.7)
            p = clamp((t - tl) / 0.4)
            if p > 0:
                w2, h2 = ft.getlength(str(total)) + 84 * U, 128 * U

                def ln(d, k):
                    pts = [((w2 / 2 + (w2 / 2 - 10 * U) * math.cos(a_) * (1 + 0.03 * math.sin(3 * a_))) * k,
                            (h2 / 2 + (h2 / 2 - 10 * U) * math.sin(a_)) * k)
                           for a_ in [-2.2 + 6.8 * p * j / 60 for j in range(61)]]
                    d.line(pts, fill=warna(R.g["merah"]), width=int(9 * U * k), joint="curve")
                tempel_tengah(L, lukis(w2, h2, ln), self.tp + self.aw - 44 * U - ft.getlength(str(total)) / 2, self.tp + h - 58 * U)
            if isinstance(salah, str):
                a, sk = muncul(t, tl + 0.35, 0.22)
                tempel_tengah(L, stempel(R, salah, R.g["merah"], 50 * U), self.tp + 0.4 * self.aw, self.tp + h * 0.5, a,
                              lerp(1.6, 1.0, clamp((t - tl - 0.35) / 0.18)), 7)
        return L

    # tombol: tombol bulat besar yang ditekan kursor
    def isi_tombol(self, t):
        R, U = self.R, self.R.U
        s = float(self.isi.get("ukuran", 380)) * U
        L = self.lembar(s + 30 * U)
        tk = self.waktu("klik", self.mulai + 0.55 * (self.selesai - self.mulai))
        a, sk = muncul(t, self.mulai + 0.2)
        turun = 14 * U * math.sin(math.pi * clamp((t - tk) / 0.25))
        c = R.g["aksen"]

        def fn(d, k):
            d.ellipse([0, 22 * U * k, s * k - 1, (s + 22 * U) * k - 1], fill=gelapkan(c, 0.55))
            d.ellipse([0, turun * k, s * k - 1, (s + turun) * k - 1], fill=warna(c))
            d.ellipse([12 * U * k, (12 * U + turun) * k, (s - 12 * U) * k, (s - 12 * U + turun) * k], outline=terangkan(c, 0.6),
                      width=int(4 * U * k))
        b = lukis(s, s + 24 * U, fn, 2)
        teks = str(self.isi.get("teks", "MULAI"))
        f = font(R.g["font_besar"], 76 * U)
        ln = bungkus(teks, f, 0.74 * s)[:3]
        f = pas(max(ln, key=len), R.g["font_besar"], 76 * U, 0.76 * s)
        for j, x in enumerate(ln):
            tulis(b, x, f, s / 2, s / 2 + turun + (j - (len(ln) - 1) / 2) * 1.12 * f.size, warna_di(c), "tengah")
        tempel_tengah(L, b, self.tp + self.aw / 2, self.tp + s / 2 + 12 * U, a, sk)
        self.klik(L, t, tk, self.tp + self.aw / 2 + 0.24 * s, self.tp + 0.7 * s)
        return L

    # media: gambar/video dalam kartu bergaris + label kecil
    def siap_media(self):
        R = self.R
        x0, y0, x1, y1 = self.ruang
        hk = self.kepala.h + 0.024 * R.H if self.kepala else 0
        self.mw = int(self.aw)
        self.mh = int(min(self.mw * float(self.isi.get("rasio", 0.6)), max(0.12 * R.H, y1 - y0 - hk - 0.045 * R.H)))
        p = self.isi.get("video")
        self.vid = VideoAset(p, self.mw, self.mh, R.fps) if p and os.path.exists(p) else None
        self.img = muat_gambar(self.isi.get("gambar"))
        if self.vid is None and self.img is None:
            R.peringatan(f"panggung {self.mulai:.2f}: isi media tidak ditemukan: {p or self.isi.get('gambar')}")

    def isi_media(self, t):
        R, U = self.R, self.R.U
        L = self.lembar(self.mh)
        im = self.vid.get(t - self.mulai) if self.vid is not None else self.img
        a, sk = muncul(t, self.mulai + 0.15)
        b, bp = self.panel(self.mw, self.mh, True, 26 * U)
        tempel_tengah(L, b, self.tp + self.mw / 2, self.tp + self.mh / 2, a, sk)
        if im is not None:
            g = 5 * U
            z = 1 + 0.06 * clamp((t - self.mulai) / max(0.5, self.selesai - self.mulai))
            w, h = int(self.mw - 2 * g), int(self.mh - 2 * g)
            im = cover(im, w * z, h * z)
            dx, dy = (im.width - w) // 2, (im.height - h) // 2
            tempel_tengah(L, bulatkan(im.crop((dx, dy, dx + w, dy + h)), 22 * U), self.tp + self.mw / 2, self.tp + self.mh / 2, a, sk)
        if self.isi.get("keterangan"):
            f = font(R.g["font_ui"], 27 * U)
            s = self.isi["keterangan"]
            lb, lp = kotak(f.getlength(s) + 30 * U, 46 * U, 10 * U, "#000000B8")
            tulis(lb, s, f, lp + 15 * U, lp + 23 * U, "#FFFFFF")
            tempel(L, lb, self.tp + self.mw - lb.width - 18 * U, self.tp + self.mh - lb.height - 18 * U, a)
        return L


def stempel(R, teks, col, px, latar=None):
    """Cap karet: teks kapital bergaris kotak."""
    teks = teks.upper()
    key = ("stempel", teks, str(col), int(px), str(latar), R.g["font_besar"])
    if key not in TEKS_CACHE:
        f = font(R.g["font_besar"], px)
        w, h = lebar_kaya(teks, f, 0.02) + 0.9 * px, 1.72 * px
        b, bp = kotak(w, h, 0.16 * px, latar or "#0B0D10D9", col, max(3, int(0.1 * px)))
        tulis(b, teks, f, bp + w / 2, bp + h / 2, col, "tengah", 1.0, 0.02)
        TEKS_CACHE[key] = b
    return TEKS_CACHE[key]


class JudulAtas(Efek):
    """Label + ikon + judul dua warna di atas kepala saat pembicara tampil penuh; bagian atas video digelapkan."""

    def siapkan(self, t):
        R, d = self.R, self.d
        tk = min(self.mulai + self.masuk + 0.1, self.selesai)
        atas = min(R.kepala_layar(x)["atas"] for x in (tk, (tk + self.selesai) / 2, self.selesai - 0.05))
        y0 = float(d.get("y", 0.05 if R.portrait else 0.045)) * R.H
        ruang = atas - y0 - 0.02 * R.H
        self.bawah = ruang < 0.105 * R.H
        if self.bawah:
            R.peringatan(f"judul_atas {self.mulai:.2f}: ruang di atas kepala hanya {max(0, ruang) / R.H:.0%}; judul dipindah ke bawah")
            ruang = 0.16 * R.H
        self.k = Kepala(R, d, self.mulai, self.selesai, (0.9 if R.portrait else 0.62) * R.W, min(ruang, 0.24 * R.H), 104)
        self.y = 0.9 * R.H - self.k.h if self.bawah else y0 + max(0.0, min(ruang, 0.24 * R.H) - self.k.h) * 0.45
        gh = int(min(R.H * 0.42, self.y + self.k.h + 0.12 * R.H)) if not self.bawah else int(0.42 * R.H)
        g = np.linspace(1, 0, gh, dtype=np.float32) ** 1.15 * 255 * float(d.get("gelap", 0.72))
        if self.bawah:
            g = g[::-1]
        m = np.zeros((gh, R.W, 4), np.uint8)
        m[..., 3] = g[:, None]
        self.gelap = Image.fromarray(m, "RGBA")
        self.siap = True

    def area(self):
        return (0, self.y, self.R.W, self.y + self.k.h) if self.siap and self.bawah else None

    def gambar(self, cv, t):
        pin, pout = self.fase(t)
        a = e_out(pin) * (1 - e_in(pout))
        tempel(cv, self.gelap, 0, self.R.H - self.gelap.height if self.bawah else 0, a)
        self.k.gambar(cv, self.R.W / 2, self.y, t, 1 - e_in(pout))


class Stiker(Efek):
    """Stiker miring: pita warna atau cap karet, mendarat dengan hentakan."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        col = {"merah": R.g["merah"], "hijau": R.g["hijau"], "putih": "#FFFFFF"}.get(d.get("warna"), d.get("warna") or R.g["aksen"])
        px = float(d.get("ukuran", 66)) * U
        baris = [x.strip() for x in str(d.get("teks", "")).split("|") if x.strip()] or ["BARU"]
        if d.get("gaya", "pita") == "cap":
            ims = [stempel(R, " ".join(baris), col, px)]
        else:
            ims = []
            for i, s in enumerate(baris):
                f = pas(s.upper(), R.g["font_besar"], px, 0.82 * R.W)
                c = col if i % 2 == 0 else "#FFFFFF"
                w, h = f.getlength(s.upper()) + 0.8 * f.size, 1.5 * f.size
                b, bp = kotak(w, h, 0.13 * f.size, c, None, 0, bayang=(0, int(7 * U), int(9 * U), "#00000070"))
                tulis(b, s.upper(), f, bp + w / 2, bp + h / 2, warna_di(c), "tengah")
                ims.append(b)
        pad = 0 if len(ims) == 1 else int(18 * U * 2 + 7 * U)
        w, h = max(i.width for i in ims), sum(i.height for i in ims) - (len(ims) - 1) * int(pad * 1.25)
        self.im = Image.new("RGBA", (w, max(1, h)), (0, 0, 0, 0))
        y = 0
        for i, b in enumerate(ims):
            tempel(self.im, b, (w - b.width) / 2, y)
            y += b.height - int(pad * 1.25)
        self.putar = float(d.get("putar", -5))
        rot = self.im.rotate(self.putar, expand=True)
        if d.get("x") is None and d.get("y") is None:       # bawaan: di atas kepala, atau di dada kalau tidak muat
            s = R.kepala_layar(min(self.mulai + 0.2, self.selesai))
            self.cx = R.W / 2
            muat = s["atas"] - 0.05 * R.H > rot.height
            self.cy = s["atas"] - rot.height / 2 - 0.012 * R.H if muat else min(0.86 * R.H, s["bahu"] + 0.2 * R.H)
        else:
            self.cx, self.cy = float(d.get("x", 0.5)) * R.W, float(d.get("y", 0.2)) * R.H
        self.cx = clamp(self.cx, rot.width / 2 + 0.01 * R.W, R.W - rot.width / 2 - 0.01 * R.W) if rot.width < R.W else R.W / 2
        self.siap = True

    def gambar(self, cv, t):
        pin, pout = self.fase(t)
        p = clamp((t - self.mulai) / 0.16)
        goyang = math.sin((t - self.mulai) * 38) * 2.2 * (1 - clamp((t - self.mulai - 0.14) / 0.3)) if p >= 1 else 0
        tempel_tengah(cv, self.im, self.cx, self.cy, clamp(pin * 3) * (1 - e_in(pout)), lerp(1.75, 1.0, e_in(p)), self.putar + goyang)


class KartuFollow(Efek):
    """Kartu profil turun dari atas; tombol ditekan kursor lalu berubah menjadi 'Mengikuti'."""

    def siapkan(self, t):
        R, d, U = self.R, self.d, self.R.U
        self.w = min(0.86 * R.W, 930 * U)
        self.topik = [str(x) for x in d.get("topik", [])]
        self.h = (184 + (74 if self.topik else 0)) * U
        self.cy = float(d.get("y", 0.055)) * R.H + self.h / 2
        s = R.kepala_layar(min(self.mulai + self.masuk, self.selesai))
        self.bawah = d.get("y") is None and self.cy + self.h / 2 > s["wajah"][1]
        if self.bawah:                       # kepala terlalu dekat tepi atas: kartu naik dari bawah, di dada
            self.cy = min(max(s["dagu"] + 0.1 * R.H, 0.62 * R.H) + self.h / 2, 0.9 * R.H - self.h / 2)
            if R.W > R.H:                    # landscape: serendah mungkin supaya caption muat di antara dagu dan kartu
                self.cy = 0.94 * R.H - self.h / 2
        s = int(120 * U)
        g = muat_gambar(d.get("avatar"))
        if g is None:
            sj = R.subjek.di(self.mulai)
            r = max(0.03 * R.H, 0.78 * (sj["dagu"] - sj["atas"]))
            cx, cy = (sj["wajah"][0] + sj["wajah"][2]) / 2, (sj["atas"] + sj["dagu"]) / 2
            self.sumber = (max(0, cx - r), max(0, cy - r), min(R.W, cx + r), min(R.H, cy + r))
        else:
            self.sumber = None
            g = bulatkan(cover(g, s, s), s / 2)
        self.av, self.s = g, s
        kata = d.get("kata_klik")
        tk = R.cari_kata(kata, self.mulai, self.selesai) if kata else None
        self.tk = float(d["klik"]) if d.get("klik") is not None else tk if tk is not None else self.mulai + 0.5 * (self.selesai - self.mulai)
        self.tk = clamp(self.tk, self.mulai + 0.6, max(self.mulai + 0.6, self.selesai - 0.4))
        self.item_t = [self.tk]
        self.siap = True

    def area(self):
        R = self.R
        return ((R.W - self.w) / 2, self.cy - self.h / 2, (R.W + self.w) / 2, self.cy + self.h / 2) if self.siap else None

    def gambar(self, cv, t):
        R, d, U = self.R, self.d, self.R.U
        if self.av is None:
            im = R.frame_src.crop(tuple(int(v) for v in self.sumber)).convert("RGBA")
            self.av = bulatkan(cover(im, self.s, self.s), self.s / 2)
        pin, pout = self.fase(t)
        b, bp = kotak(self.w, self.h, 38 * U, "#FBF9F5", None, 0, bayang=(0, int(12 * U), int(20 * U), "#00000066"))
        tempel(b, self.av, bp + 32 * U, bp + 32 * U)
        ikut = t >= self.tk
        teks = d.get("sudah", "Mengikuti") if ikut else d.get("tombol", "Ikuti")
        ft = font(R.g["font_ui"], 36 * U)
        wb, hb = max(ft.getlength(d.get("sudah", "Mengikuti")), ft.getlength(d.get("tombol", "Ikuti"))) + 60 * U, 82 * U
        c = "#E4E1DA" if ikut else R.g["aksen"]
        bt, tp = kotak(wb, hb, hb / 2, c)
        tulis(bt, teks, ft, tp + wb / 2, tp + hb / 2, warna_di(c), "tengah")
        xb, yb = bp + self.w - 32 * U - wb / 2, bp + 92 * U
        tempel_tengah(b, bt, xb, yb, 1.0, 1 - 0.08 * math.sin(math.pi * clamp((t - self.tk) / 0.22)))
        x = bp + 32 * U + self.s + 26 * U
        maks = self.w - 32 * U - wb - (x - bp) - 24 * U
        nama, sub = str(d.get("nama", "")), str(d.get("sub", ""))
        tulis(b, nama, pas(nama, R.g["font_ui"], 44 * U, maks), x, bp + (72 if sub else 92) * U, "#16181C")
        if sub:
            tulis(b, sub, pas(sub, R.g["font_ui"], 32 * U, maks, False), x, bp + 120 * U, "#6B7078")
        fx, f = bp + 32 * U, font(R.g["font_ui"], 28 * U)
        for i, s in enumerate(self.topik):
            w = f.getlength(s) + 36 * U
            if fx + w > bp + self.w - 32 * U:
                break
            a = clamp((t - self.mulai - 0.35 - 0.1 * i) / 0.2)
            lb, lp = kotak(w, 52 * U, 26 * U, "#ECE8E0")
            tulis(lb, s, f, lp + 18 * U, lp + 26 * U, "#3A3E45")
            tempel(b, lb, fx - lp, bp + self.h - 76 * U - lp, a)
            fx += w + 14 * U
        jauh = (R.H - self.cy + self.h) if self.bawah else -(self.cy + self.h)
        y = self.cy + (1 - e_back(pin, 1.1) + e_in(pout)) * jauh
        tempel_tengah(cv, b, R.W / 2, y)
        if self.tk - 0.5 <= t <= self.tk + 0.9:
            Panggung.klik(self, cv, t, self.tk, R.W / 2 - b.width / 2 + xb + 0.1 * wb, y - b.height / 2 + yb + 8 * U)


class Catatan(Efek):
    """Keterangan kecil (sumber, syarat, sanggahan) di bagian bawah."""

    def siapkan(self, t):
        R, U = self.R, self.R.U
        f = font(R.g["font_ui"], float(self.d.get("ukuran", 30)) * U, False)
        ln = bungkus(str(self.d.get("teks", "")), f, 0.8 * R.W)[:3]
        lh = 1.36 * f.size
        w = max([f.getlength(x) for x in ln] + [1]) + 44 * U
        self.im, bp = kotak(w, len(ln) * lh + 22 * U, 14 * U, "#00000080")
        for i, s in enumerate(ln):
            tulis(self.im, s, f, bp + w / 2, bp + 11 * U + (i + 0.5) * lh, "#FFFFFFD8", "tengah")
        self.cx, self.cy = R.W / 2, float(self.d.get("y", 0.885)) * R.H
        self.siap = True

    def gambar(self, cv, t):
        tempel_tengah(cv, self.im, self.cx, self.cy, self.nilai(t))


EFEK = {"teks_belakang": TeksBelakang, "teks_besar": TeksBesar, "kata_tersebar": KataTersebar,
        "kartu": Kartu, "logo": Logo, "judul_carousel": JudulCarousel, "kolase": Kolase, "broll": Broll,
        "montase": Montase,
        "split": Layout, "bingkai": Layout, "grade": Grade, "hitam_putih": Grade,
        "sisipan": Sisipan, "layar_kata": LayarKata, "daftar_poin": DaftarPoin, "chip": Chip,
        "bandingkan": Bandingkan, "kartu_penutup": KartuPenutup, "glitch": Glitch,
        "orbit": Orbit, "angka_naik": AngkaNaik, "bingkai_media": BingkaiMedia, "sketsa": Sketsa, "jejak": Jejak,
        "putar_ulang": PutarUlang, "kilat": Kilat, "suasana": Suasana,
        "panggung": Panggung, "judul_atas": JudulAtas, "stiker": Stiker, "kartu_follow": KartuFollow,
        "catatan": Catatan}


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
        for k in ("pindai", "bilah", "garis_pembicara", "cahaya"):     # nama warna tema -> warna brand user
            self.g[k] = self.warna_nama(self.g[k])
        tc, rc = tema.get("caption", {}), rencana.get("caption", {})
        ct = rencana.get("caption_tema")
        if ct and ct not in TEMA:
            self.peringatan(f"caption_tema tidak dikenal: {ct}; dipakai caption tema {nama_tema}")
        elif ct and ct != nama_tema:         # gaya caption dari tema lain, lengkap dengan fontnya
            tc, gc = dict(TEMA[ct].get("caption", {})), {**GAYA, **TEMA[ct].get("gaya", {})}
            if not tc.get("font_kunci"):
                tc["font_kunci"] = gc["font_kunci"]
            if not tc.get("font") and tc.get("gaya", "pil") not in ("karaoke", "campur"):
                tc["font"] = gc["font_ui"]
        self.cap = dict(CAPTION)
        self.cap.update(tc)
        self.cap.update(rc)
        for k, v in CAP_PRESET.get(self.cap.get("gaya"), {}).items():
            if k not in tc and k not in rc:
                self.cap[k] = v
        self.tema_efek = rencana.get("_tema_efek") or tema.get("efek", {})
        self.rentang = rencana.get("_rentang")    # hanya diisi RendererBabak: (mulai, selesai) babak ini
        self.babak = []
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
            if d["jenis"] == "suasana":      # tanpa waktu = sepanjang video
                d = {"mulai": 0.0, "selesai": self.info["durasi"], **d}
            d = {k: self.warna_nama(v) if k in ("warna", "warna_teks") else v for k, v in d.items()}
            self.efek.append(EFEK[d["jenis"]](self, d, i))
        pg = sorted([e for e in self.efek if e.jenis == "panggung"], key=lambda e: e.mulai)
        for a, b in zip(pg, pg[1:]):         # panggung berurutan disambung: pembicara tidak kembali ke layar penuh
            if -0.1 <= b.mulai - a.selesai <= 0.3:
                a.selesai = b.mulai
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
                     if e.jenis in ("teks_belakang", "logo", "teks_besar", "kata_tersebar", "orbit", "angka_naik", "judul_atas")]
            shots, last, i = [{"mulai": 0.0, "skala": siklus[0]}], 0.0, 1
            for s, e in self.kalimat():
                di_batas = any(abs(s - b) < 0.12 for b in getattr(self, "batas_babak", ()))
                if (s - last < jarak and not (di_batas and s - last > 0.8)) or any(a <= s <= b for a, b in kunci):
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
        if lay.jenis == "panggung":
            src, dst = lay.kotak(t, src, dst)
            return src, dst, lay, p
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
        elif gaya in RONA:
            m, lut = RONA[gaya]
            g = rgb.convert("RGB", m).point([int(clamp(f(i / 255.0)) * 255 + 0.5) for f in lut for i in range(256)])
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

    def rona(self, im):
        """Rona seluruh video dari kunci tingkat atas "rona": "krem" atau {"gaya": "krem", "kuat": 0.7}."""
        rn = self.r.get("rona")
        if not rn:
            return im
        rn = {"gaya": rn} if isinstance(rn, str) else rn
        return self.grade_im(im, rn.get("gaya"), float(rn.get("kuat", 1.0)))

    def lensa(self, im):
        """Kunci tingkat atas "lensa" (0-1): tepi atas/bawah sedikit buram dengan pergeseran warna, tengah tetap tajam."""
        k = float(self.r.get("lensa") or 0)
        if k <= 0.01:
            return im
        W, H = im.size
        if "lensa" not in self._pola:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            a, b = (yy / H - 0.5) * 2, (xx / W - 0.5) * 2
            r = np.sqrt(a * a + 0.12 * b * b) if self.portrait else np.sqrt(b * b + 0.12 * a * a)
            m = np.clip((r - 0.62) / 0.42, 0, 1)
            self._pola["lensa"] = Image.fromarray((m * m * (3 - 2 * m) * 255).astype(np.uint8), "L")
        rgb = im.convert("RGB")

        def besar(c, z):
            w, h = W / z, H / z
            return c.resize((W, H), Image.BILINEAR, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
        r, gg, b = blur_cepat(rgb, 7 * self.U * k).split()
        tepi = Image.merge("RGB", (besar(r, 1 + 0.012 * k), besar(gg, 1 + 0.006 * k), b))
        return Image.composite(tepi, rgb, self._pola["lensa"]).convert(im.mode)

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
        """Latar layar penuh: kertas | serat | grid | putih | gelap | grid_gelap | warna | blur (dari kanvas saat ini)."""
        if nama == "blur":
            im = blur_cepat(cv.convert("RGB"), 30 * self.U)
            return Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), 0.45).convert("RGBA")
        key = (nama, str(wl))
        if key in self._latar:
            return self._latar[key]
        W, H = self.W, self.H
        rng = np.random.default_rng(5)
        if nama in ("kertas", "grid", "gelap", "grid_gelap"):
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            if nama in ("gelap", "grid_gelap"):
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
            if nama in ("grid", "grid_gelap"):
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
        elif nama == "serat":                # kertas gambar abu terang: butir halus, serat samar, tepi sedikit gelap
            def butir(k, kuat):
                a = rng.normal(0, 1, (H // k + 2, W // k + 2)).astype(np.float32)
                a = Image.fromarray(a, "F").resize((W, H), Image.BICUBIC)
                return np.asarray(a, np.float32) * kuat
            k = max(1, int(round(3 * self.U)))
            bukit = butir(k, 1.0) + butir(3 * k, 0.8)
            relief = bukit - np.roll(bukit, (k, k), (0, 1))          # cahaya dari kiri atas, seperti kertas bertekstur
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            tepi = ((xx / W - 0.5) ** 2 + (yy / H - 0.45) ** 2) * 14
            arr = np.array([228, 228, 227], np.float32) + (relief * 2.6 + rng.normal(0, 1.2, (H, W)) - tepi)[:, :, None]
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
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
        ks = self.kata
        if self.rentang:                      # satu babak: caption hanya dari kata di dalam rentangnya
            ks = [k for k in ks if self.rentang[0] <= k["s"] + 0.05 < self.rentang[1]]
            if not ks:
                return []
        g = kelompokkan(ks, maks_kata=int(self.cap["maks_kata"]), maks_karakter=int(self.cap["maks_huruf"]),
                        jeda_pisah=float(self.cap["jeda"]), min_durasi=0.3, ekor=float(self.cap["tahan"]), buang_filler=bool(self.cap["buang_filler"]),
                        isi_celah=0.35)
        kal = 0
        for x in g:                       # nomor kalimat, untuk posisi 'bergantian'
            x["kal"] = kal
            kal += bool(re.search(r"[.?!…]$", x["kata"][-1]["w"]))
        if self.rentang:
            for x in g:
                x["e"] = min(x["e"], self.rentang[1])
        return g

    def teks_caption(self, w):
        w = re.sub(r"[.,;:]+$", "", w)
        h = self.cap.get("huruf", "asli")
        if h == "judul":
            return w[:1].upper() + w[1:]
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
        pg = next((e for e in self.efek if e.jenis == "panggung" and e.aktif(t) and e.siap and e.progres(t) > 0.5), None)
        if pg is not None and gaya in ("susun", "bertingkat"):   # blok besar tidak muat di panggung
            gaya = "kotak"
        if gaya == "susun":
            return self.gambar_susun(cv, t, g)
        pop_grup = True
        if gaya == "bertingkat":
            im, pop_grup = self.blok_bertingkat(g, t), False
        elif gaya == "karaoke":
            im = self.blok_karaoke(g, t)
        elif gaya == "campur":
            im = self.blok_campur(g, t)
        elif gaya == "kotak":
            im = self.blok_kotak(g, t)
        elif gaya == "redup":
            im, pop_grup = self.blok_redup(g, t), False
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
        if pg is not None:
            cx = self.W / 2
            if not self.portrait:
                y = 0.915 * self.H
            elif pg.mode == "kartu":          # menimpa tepi bawah kartu pembicara
                y = pg.speaker[1] + pg.speaker[3] - im.height / 2 + 0.008 * self.H
            else:
                y = 0.755 * self.H
        else:
            y = self.hindari(t, cx, y, im.width, im.height)
        p = clamp((t - g["s"]) / 0.14)
        if pop_grup:
            tempel_tengah(cv, im, cx, y, clamp(p * 2.5), lerp(0.82, 1.0, e_back(p)))
        else:
            tempel_tengah(cv, im, cx, y)

    def hindari(self, t, cx, y, w, h):
        """Geser tengah caption (y) supaya tidak menimpa grafis yang sedang tampil (kartu, logo, carousel, kolase)."""
        rects = [r for r in (e.area() for e in self.efek if e.aktif(t) and e.siap) if r]
        for _ in range(2):
            for r in sorted(rects, key=lambda r: r[1]):
                if cx + w / 2 > r[0] and cx - w / 2 < r[2] and y + h / 2 > r[1] and y - h / 2 < r[3]:
                    bawah = r[3] + 0.015 * self.H + h / 2
                    y = bawah if bawah + h / 2 < 0.86 * self.H else r[1] - 0.015 * self.H - h / 2
        return y

    # caption susun: kata kunci besar rapat + kata kecil; tata 'tumpuk' (baris) atau 'alir' (satu kalimat mengalir)
    def warna_nama(self, v):
        """'aksen'/'aksen2'/'sorot'/'teks' -> warna tema, supaya warna brand user ikut terpakai."""
        if isinstance(v, (list, tuple)):
            return [self.warna_nama(x) for x in v]
        return self.g.get(v) or self.g["aksen"] if v in ("aksen", "aksen2", "sorot", "teks") else v

    def tata_susun(self, g):
        key = ("ss", g["s"], g["teks"])
        if key in self._tata:
            return self._tata[key]
        c, W = self.cap, self.W
        gi = self.grup_caption.index(g)
        ws = [self.teks_caption(k["w"]) for k in g["kata"]]
        tekan = {norm_kata(x) for x in c.get("tekan", [])}
        idx = pilih_kunci(ws, c.get("tekan", []), int(c["maks_kunci"]))
        a, b = idx[0], idx[-1]
        base = float(c["ukuran"]) * self.U
        st = {"font": c.get("font_kunci") or self.g["font_kunci"], "isi": c.get("warna_kunci") or "aksen",
              "gaya": c.get("gaya_kunci") or "polos", "miring": 0.0, "jarak": c["jarak"], "skala": c["skala_kunci"],
              "animasi": c["animasi_kunci"]}
        if c["variasi"]:
            st.update(c["variasi"][gi % len(c["variasi"])])
        if any(re.search(r"\d", ws[i]) or norm_kata(ws[i]) in tekan for i in idx):
            st.update(c["khusus"])
            if c.get("warna_tekan"):
                st["isi"] = c["warna_tekan"]
        kc = {"isi": c["warna"], "gaya": c["gaya_kecil"], "miring": c["miring_kecil"], "jarak": c["jarak_kecil"],
              "animasi": c["animasi_kecil"], "garis": float(c.get("tebal_semu") or 0)}
        for x in (st, kc):
            x["isi"], x["aksen"] = self.warna_nama(x["isi"]), self.g["aksen"]
            x.setdefault("bayang", float(c["bayang"]))
        maks = (0.86 if self.portrait else 0.52) * W
        if c["tata"] == "tingkat":
            r = self.tata_tingkat(g, ws, st, kc, base, maks)
            self._tata[key] = r
            return r

        def ukur(ids, f, s):
            lw = [lebar_kaya(ws[i], f, s["jarak"]) for i in ids]
            sp = max(f.getlength(" "), 0.28 * f.size if s is st else 0.0)
            return lw, sp, sum(lw) + sp * (len(ids) - 1)

        def pas(ids, nama, px, tebal, s):
            f = font(nama, px, tebal)
            while ukur(ids, f, s)[2] > maks and px > 0.5 * base:
                px *= 0.94
                f = font(nama, px, tebal)
            return f

        fn_kec, tb = c.get("font") or self.g["font_ui"], bool(c["tebal_kecil"])
        items, y = [], 0.0            # (indeks kata, font, x, baseline, gaya, lebar)
        kunci = list(range(a, b + 1))
        if c["tata"] == "alir":
            f_kec, f_kun = font(fn_kec, base * c["skala_kecil"], tb), pas(kunci, st["font"], base * st["skala"], True, st)
            sp = max(f_kec.getlength(" "), 0.32 * f_kec.size)
            baris, cur, cw = [], [], 0.0
            for i, w in enumerate(ws):
                f, s = (f_kun, st) if a <= i <= b else (f_kec, kc)
                lw = lebar_kaya(w, f, s["jarak"])
                if cur and cw + sp + lw > maks:
                    baris.append((cur, cw))
                    cur, cw = [], 0.0
                cw += (sp if cur else 0) + lw
                cur.append((i, f, s, lw))
            baris.append((cur, cw))
            lebar = max(x[1] for x in baris)
            for cur, cw in baris:
                cap = max(tinggi_kapital(f)[0] for _, f, _, _ in cur)
                y += cap + (0.55 * base if y else 0)
                x = (lebar - cw) / 2
                for i, f, s, lw in cur:
                    items.append((i, f, x, y, s, lw))
                    x += lw + sp
        else:
            rows = [(ids, s, pas(ids, nm, px, tebal, s)) for ids, s, nm, px, tebal in (
                (list(range(0, a)), kc, fn_kec, base * c["skala_kecil"], tb),
                (kunci, st, st["font"], base * st["skala"], True),
                (list(range(b + 1, len(ws))), kc, fn_kec, base * c["skala_kecil"], tb)) if ids]
            uk = [ukur(ids, f, s) for ids, s, f in rows]
            lebar = max(u[2] for u in uk)
            lk = next(u[2] for u, r in zip(uk, rows) if r[1] is st)
            kx = (lebar - lk) / 2
            for (ids, s, f), (lw, sp, tot) in zip(rows, uk):
                y += tinggi_kapital(f)[0] + (float(c["rapat"]) * base if y else 0)
                x = (lebar - tot) / 2
                if c["sejajar"] == "selang" and s is kc:
                    x = max(0.0, min(kx + 0.02 * W, lebar - tot)) if ids[0] < a else \
                        min(lebar - tot, max(0.0, kx + lk - tot - 0.02 * W))
                for i, w in zip(ids, lw):
                    items.append((i, f, x, y, s, w))
                    x += w + sp
        titik = None
        if c["titik"] and re.search(r"\.$", g["kata"][-1]["w"]):
            i, f, x, yb, s, w = items[-1]
            titik = (f, x + w + 0.02 * f.size, yb, dict(kc, isi="#FFFFFF" if s is st else self.g["aksen"], animasi="pop"))
        # ekor huruf (g, j, p, y) baris terakhir ikut dihitung supaya tidak menabrak elemen di bawahnya
        ekor = max([f.getmetrics()[1] * 0.7 for _, f, _, yb, _, _ in items if yb >= y - 1] + [0])
        f_maks = max(f.size for _, f, _, _, _, _ in items)
        r = {"ws": ws, "items": items, "titik": titik, "w": lebar, "h": y + ekor, "pad": int(1.15 * f_maks),
             "akhir": max(k["s"] for k in g["kata"]) + 0.6, "kunci": (a, b), "tk": g["kata"][a]["s"]}
        self._tata[key] = r
        return r

    def tata_tingkat(self, g, ws, st, kc, base, maks):
        """Frasa rata tengah yang tumbuh ke bawah: baris pertama kecil, baris lanjutan sedikit lebih besar, kata kunci
        besar berwarna di baris sendiri. Posisi dihitung dari frasa utuh, jadi baris yang sudah tampil tidak bergeser."""
        c = self.cap
        idx = pilih_penutup([k["w"] for k in g["kata"]], c.get("tekan", []), bool(c["kunci_otomatis"]))
        baris, n = [], int(c["maks_baris"])
        if not self.portrait:                   # lanskap pendek: baris lebih lebar dan huruf lebih kecil supaya wajah bebas
            n, base = 2 * n, 0.72 * base
        for i, w in enumerate(ws):
            k = i in idx
            if baris and baris[-1][1] == k and len(" ".join(ws[j] for j in baris[-1][0] + [i])) <= n:
                baris[-1][0].append(i)
            else:
                baris.append([[i], k])
        items, rows, y, urut = [], [], 0.0, 0
        for ids, k in baris:
            s = st if k else kc
            sk = st["skala"] if k else c["skala_tunggal"] if len(baris) == 1 else \
                c["skala_kecil"] * (c["naik_baris"] if urut else 1)
            urut = 0 if k else urut + 1         # sesudah kata kunci, baris putih kembali kecil
            nama, tebal = (st["font"], True) if k else (c.get("font") or self.g["font_ui"], bool(c["tebal_kecil"]))
            px = base * sk
            while True:
                f = font(nama, px, tebal)
                sp = max(f.getlength(" ") + s["jarak"] * f.size, 0.2 * f.size)
                lw = [lebar_kaya(ws[i], f, s["jarak"]) for i in ids]
                tot = sum(lw) + sp * (len(ids) - 1)
                if tot <= maks or px <= 0.6 * base:
                    break
                px *= 0.94
            tinta = -f.getbbox(" ".join(ws[i] for i in ids), anchor="ls")[1]     # tinggi huruf yang benar-benar terpakai
            y += tinta + ((0.6 if k else 1.0) * float(c["rapat"]) * base if rows else 0)
            rows.append((ids, f, s, lw, sp, tot, y))
        lebar = max(x[5] for x in rows)
        for ids, f, s, lw, sp, tot, yb in rows:
            x = (lebar - tot) / 2
            for i, w in zip(ids, lw):
                items.append((i, f, x, yb, s, w))
                x += w + sp
        ka = min(idx) if idx else 0
        f_maks = max(f.size for _, f, _, _, _, _ in items)
        return {"ws": ws, "items": items, "titik": None, "w": lebar, "h": y + rows[-1][1].getmetrics()[1] * 0.7,
                "pad": int(1.15 * f_maks), "akhir": max(k["s"] for k in g["kata"]) + 0.6,
                "kunci": (ka, max(idx) if idx else -1), "tk": g["kata"][ka]["s"]}

    def blok_susun(self, g, t):
        L = self.tata_susun(g)
        diam = t >= L["akhir"]
        if diam and "im" in L:
            return L["im"]
        P = L["pad"]
        im = Image.new("RGBA", (int(L["w"] + 2 * P), int(L["h"] + 2 * P)), (0, 0, 0, 0))
        a, b = L["kunci"]
        for i, f, x, y, s, _ in sorted(L["items"], key=lambda v: not a <= v[0] <= b):   # kata kecil di atas kata kunci
            gambar_kata_kaya(im, L["ws"][i], f, P + x, P + y, t, g["kata"][i]["s"], s)
        if L["titik"]:
            f, x, y, s = L["titik"]
            gambar_kata_kaya(im, ".", f, P + x, P + y, t, g["kata"][-1]["s"] + 0.12, s)
        if diam:
            L["im"] = im
        return im

    def gambar_susun(self, cv, t, g):
        c, L = self.cap, self.tata_susun(g)
        w, h, P = L["w"], L["h"], L["pad"]
        s = self.kepala_layar(t)
        dst = s["dst"]
        pos = c.get("posisi", "dagu")
        media = any(e.jenis in ("bingkai_media", "broll", "montase") and e.aktif(t) for e in self.efek)
        y = None
        if not media and (pos == "atas" or (pos == "bergantian" and g["kal"] % 2 == 1)):
            y = s["atas"] - 0.03 * self.H - h / 2
            if y - h / 2 < dst[1] + 0.07 * self.H:      # tidak muat di atas kepala: kembali ke bawah dagu
                y = None
        if y is None:
            y = self.posisi_caption(t, h)
            if not media and pos != "bawah" and not isinstance(pos, (int, float)):
                y = min(y + 0.07 * (s["wajah"][3] - s["wajah"][1]), 0.84 * self.H - h / 2)   # teks besar butuh jarak dari dagu
            if c["tata"] == "tingkat" and not media and isinstance(pos, (int, float)):   # close-up: turun ke bawah dagu
                y = clamp(s["dagu"] + 0.12 * (s["wajah"][3] - s["wajah"][1]) + h / 2, y, max(y, 0.86 * self.H - h / 2))
        cx = dst[0] + dst[2] / 2
        if not self.portrait and w < 0.9 * dst[2]:
            cx = clamp(s["x"], dst[0] + w / 2 + 0.04 * self.W, dst[0] + dst[2] - w / 2 - 0.04 * self.W)
        y = self.hindari(t, cx, y, w, h)
        kl = float(c["keluar"])
        out = clamp((t - max(g["e"] - kl, g["kata"][-1]["s"] + 0.2)) / kl) if kl > 0 else 0.0
        im = self.blok_susun(g, t)
        if float(c["cahaya"]) > 0:
            self.cahaya_teks(cv, cx, y, w, h, float(c["cahaya"]) * clamp((t - L["tk"]) / 0.3) * (1 - out))
        if out > 0.02:
            im = blur_cepat(im, out * 14 * self.U)
        tempel(cv, im, cx - w / 2 - P, y - h / 2 - P, 1 - e_in(out))

    def cahaya_teks(self, cv, cx, cy, w, h, a):
        """Cahaya aksen lembut di belakang caption, seolah teksnya menerangi pembicara."""
        key = ("cahaya", int(w) // 40, int(h) // 40)
        if key not in self._pola:
            gw, gh = max(8, int(w * 1.9) // 8), max(8, int(h * 2.6 + 0.12 * self.H) // 8)
            yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
            r2 = ((xx - gw / 2) / (gw / 2)) ** 2 + ((yy - gh / 2) / (gh / 2)) ** 2
            al = np.clip(1 - r2, 0, 1) ** 2 * 255
            im = Image.new("RGBA", (gw, gh), warna(self.g["aksen"])[:3] + (0,))
            im.putalpha(Image.fromarray(al.astype(np.uint8), "L"))
            self._pola[key] = im.resize((gw * 8, gh * 8), Image.BICUBIC)
        tempel_tengah(cv, self._pola[key], cx, cy, a)

    # caption kotak: frasa utuh dua baris di atas kotak rapat, kata kunci berwarna aksen
    def blok_kotak(self, g, t):
        key = ("kt", g["s"], g["teks"])
        if key in self._tata:
            return self._tata[key]
        U, c = self.U, self.cap
        f = font(c.get("font") or self.g["font_ui"], float(c["ukuran"]) * U)
        ws = [self.teks_caption(k["w"]) for k in g["kata"]]
        tekan = {norm_kata(x) for x in c.get("tekan", [])}
        idx = {i for i, w in enumerate(ws) if norm_kata(w) in tekan}
        if not idx and c.get("kunci_otomatis", True) and len(ws) > 2:
            idx = set(pilih_kunci(ws, [], 18))
        khusus = {norm_kata(k): v for k, v in (c.get("warna_kata") or {}).items()}
        sp = f.getlength(" ")
        lw = [f.getlength(w) for w in ws]
        maks = (0.8 if self.portrait else 0.56) * self.W
        pisah = [[list(range(len(ws)))]] + [[list(range(i)), list(range(i, len(ws)))] for i in range(1, len(ws))]
        ukur = lambda b: sum(lw[i] for i in b) + sp * (len(b) - 1)  # noqa: E731
        satu = ukur(range(len(ws))) <= 0.42 * self.W or len(ws) < 3
        baris = pisah[0] if satu else min(pisah[1:], key=lambda bs: max(ukur(b) for b in bs))
        while max(ukur(b) for b in baris) > maks and f.size > 20 * U:
            f = font(c.get("font") or self.g["font_ui"], f.size * 0.94)
            sp, lw = f.getlength(" "), [f.getlength(w) for w in ws]
        lh, px = int(1.36 * f.size), int(0.42 * f.size)
        W2, H2 = int(max(ukur(b) for b in baris) + 2 * px), lh * len(baris) + int(0.24 * f.size)
        im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        latar = warna(c.get("latar") or "#0C0D0CEB")
        for j, b in enumerate(baris):
            x = (W2 - ukur(b)) / 2
            y = int(0.12 * f.size) + j * lh
            dr.rectangle([x - px, y if j else 0, x + ukur(b) + px, H2 if j == len(baris) - 1 else y + lh], fill=latar)
        for j, b in enumerate(baris):
            x = (W2 - ukur(b)) / 2
            for i in b:
                col = khusus.get(norm_kata(ws[i])) or ((c.get("warna_tekan") or self.g["aksen"]) if i in idx else c["warna"])
                tulis(im, ws[i], f, x, int(0.12 * f.size) + (j + 0.5) * lh, self.warna_nama(col))
                x += lw[i] + sp
        self._tata[key] = im
        return im

    # caption redup: satu baris kecil; semua kata tampil redup, yang sudah diucapkan menjadi terang
    def blok_redup(self, g, t):
        U, c = self.U, self.cap
        key = ("rd", g["s"], g["teks"])
        if key not in self._tata:
            f = font(c.get("font") or self.g["font_ui"], float(c["ukuran"]) * U)
            ws = [self.teks_caption(k["w"]) for k in g["kata"]]
            tot = lambda f: f.getlength(" ".join(ws))  # noqa: E731
            while tot(f) > 0.88 * self.W and f.size > 18 * U:
                f = font(c.get("font") or self.g["font_ui"], f.size * 0.94)
            self._tata[key] = (ws, set(pilih_kunci(ws, c.get("tekan", []), 18)), f, tot(f))
        ws, idx, f, tot = self._tata[key]
        cap = tinggi_kapital(f)[0]
        pad = int(0.6 * f.size)
        im = Image.new("RGBA", (int(tot + 2 * pad), int(cap + 2 * pad)), (0, 0, 0, 0))
        x, a0 = float(pad), clamp((t - g["s"]) / 0.12)
        for i, (w, k) in enumerate(zip(ws, g["kata"])):
            q = clamp((t - k["s"]) / 0.12)
            col = self.warna_nama(c.get("warna_kunci") or "aksen") if i in idx else c["warna"]
            tx, (ox, oy) = teks_im(w, f, c["warna"], bayang=0.55)
            tempel(im, tx, x - ox, pad + cap - oy, a0 * (0.42 if q < 1 else 0) * (1 - q))
            tx, (ox, oy) = teks_im(w, f, col, bayang=0.55)
            tempel(im, tx, x - ox, pad + cap - oy, q)
            x += f.getlength(w + " ")
        return im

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
        kartu = next((e for e in self.efek if e.jenis == "bingkai_media" and e.aktif(t) and e.siap), None)
        if kartu is not None:             # caption menimpa tepi bawah kartu media
            return min(kartu.cy + kartu.h / 2, 0.86 * self.H - h / 2)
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
        elif lay is not None and lay.jenis == "panggung":
            cv.paste(lay.latar(), (0, 0))
        dw, dh = max(1, int(round(dst[2]))), max(1, int(round(dst[3])))
        sp = src_img.resize((dw, dh), Image.BICUBIC, box=(src[0], src[1], src[0] + src[2], src[1] + src[3]))
        sp = self.rona(sp)
        for e in aktif:
            if e.jenis == "grade":
                sp = self.grade_im(sp, e.d.get("gaya", "hitam_putih"), e.kuat(t))
        blur = max([e.nilai(t) for e in aktif if e.blur] + [0.0])
        if blur > 0.003:
            sp = blur_cepat(sp, float(self.r.get("blur_px", 26)) * self.U * blur)
            redup = max([float(e.d.get("redup_latar", 0.12)) * e.nilai(t) for e in aktif if e.blur] + [0.0])
            if redup > 0:
                sp = Image.blend(sp, Image.new("RGB", sp.size, (0, 0, 0)), redup)
        if lay is not None and lay.jenis == "panggung":
            lay.tempel_pembicara(cv, sp, src, dst, fi, t, p, [e for e in aktif if e.jenis == "grade"])
        else:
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
            elif lay.jenis == "panggung":
                lay.gambar_isi(cv, t, p)
            else:
                lay.gambar_bingkai_atas(cv, t, p)
        for e in aktif:                     # montase menggantikan gambar pembicara; suasana dan grafis di atasnya
            if e.jenis == "montase":
                e.gambar(cv, t)
        cv = self.lensa(cv)
        urut = ["suasana"] + LAYAR_PENUH + ["orbit", "angka_naik", "putar_ulang", "kolase", "kartu", "judul_carousel",
                                            "logo", "jejak", "chip", "teks_besar", "teks_belakang", "kata_tersebar",
                                            "judul_atas", "stiker", "kartu_follow", "catatan"]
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
        for e in aktif:
            if e.jenis == "kilat":
                arr = self.kilat(arr, e, t)
        return arr

    def kilat(self, arr, e, t):
        """Kebocoran cahaya: pita warna hangat menyapu layar, dicampur 'screen' supaya gambar tetap terlihat."""
        k = e.kuat(t)
        if k < 0.01:
            return arr
        H, W = arr.shape[:2]
        w, h = max(2, W // 12), max(2, H // 12)
        p = clamp((t - e.mulai) / max(0.05, e.selesai - e.mulai))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = xx / w + 0.35 * (yy / h - 0.5)
        c = np.array(warna(e.d.get("warna", "#FF7A1F"))[:3], np.float32)
        pita = np.exp(-((u - lerp(-0.35, 1.35, p)) / 0.42) ** 2)[..., None]
        inti = np.exp(-((u - lerp(-0.35, 1.35, p)) / 0.2) ** 2)[..., None]
        cah = np.clip((pita * c + inti * (np.array([255, 236, 190], np.float32) - c * 0.4)) * 0.82 * k, 0, 255)
        cah = np.asarray(Image.fromarray(cah.astype(np.uint8), "RGB").resize((W, H), Image.BICUBIC), np.uint16)
        return (255 - (255 - arr.astype(np.uint16)) * (255 - cah) // 255).astype(np.uint8)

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
        out = [dict(x, _pilih=True) for x in self.r.get("sfx_manual", [])]
        if mode == "mati":
            return [{k: v for k, v in x.items() if k != "_pilih"} for x in out]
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
            if e.jenis == "angka_naik":       # denting saat angka sampai
                if not e.siap:
                    e.siapkan(e.mulai)
                out.append({"t": round(e.tiba, 3), "file": "ding", "db": -13})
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
        latar, rapi = [s for s in out if s.get("sampai")], []
        for s in out:
            if s.get("sampai"):
                continue
            if rapi and s["t"] - rapi[-1]["t"] < 0.25 and not (s.get("_pilih") and rapi[-1].get("_pilih")):
                if s.get("_pilih"):           # pilihan di sfx_manual menggantikan bunyi otomatis di dekatnya
                    rapi[-1] = s
                continue
            rapi.append(s)
        return [{k: v for k, v in s.items() if k != "_pilih"} for s in sorted(rapi + latar, key=lambda s: s["t"])]


# ------------------------------------------------------------------------------------------ babak lintas tema
RASA_JAUH = ({"emas", "kisah"}, {"elektrik", "neon", "bara"})   # tenang vs meledak: jangan dalam satu video


def efek_beraksen(nama, aksen):
    """Bawaan elemen satu tema dengan warna aksennya diganti aksen video, supaya semua babak satu warna."""
    lama = str({**GAYA, **TEMA[nama].get("gaya", {})}["aksen"]).upper()

    def tukar(v):
        if isinstance(v, (list, tuple)):
            return [tukar(x) for x in v]
        return aksen if isinstance(v, str) and v.upper() == lama else v
    out = {j: {k: tukar(v) for k, v in d.items()} for j, d in TEMA[nama].get("efek", {}).items()}
    if lama == str(aksen).upper():
        return out
    if nama == "neon":
        out["kartu_penutup"]["latar"] = [aksen, "#%02X%02X%02X" % gelapkan(aksen, 0.35)[:3]]
    if nama == "elektrik":                    # kartu satu kata: jaga kontras untuk aksen terang
        tk = "#111111" if terang(aksen) else "#FFFFFF"
        out["layar_kata"].update(latar=[aksen, "#FFFFFF"], warna_teks=[tk, "#111111" if terang(aksen) else aksen],
                                 gaya_teks="polos")
    return out


class RendererBabak(Renderer):
    """Satu video, beberapa tema Kreator: tiap babak digambar Renderer-nya sendiri, di linimasa yang sama.
    Aksen, rona, lensa, kamera, dan kata tekan dipakai bersama; tata letak, font, elemen, dan caption per tema."""

    def __init__(self, rencana, root):
        bb = sorted((dict(b) for b in rencana["babak"]), key=lambda b: float(b.get("mulai", 0)))
        for b in bb:
            if b.get("tema") not in TEMA:
                raise SystemExit(f"babak {b.get('mulai', 0)}: tema '{b.get('tema')}' bukan tema Kreator. "
                                 f"Pilihan: {', '.join(TEMA)}")
        bb[0]["mulai"] = 0.0
        dasar = {k: v for k, v in rencana.items() if k not in ("babak", "efek", "caption_tema")}
        p = os.path.join(root, rencana.get("info", "build/info.json"))
        durasi = json.load(open(p, encoding="utf-8"))["durasi"]
        for a, b in zip(bb, bb[1:] + [None]):
            a["mulai"], a["selesai"] = float(a["mulai"]), float(b["mulai"]) if b else float(durasi)
        lama = {}
        for b in bb:
            lama[b["tema"]] = lama.get(b["tema"], 0) + b["selesai"] - b["mulai"]
        utama = rencana.get("tema") if rencana.get("tema") in TEMA else max(lama, key=lama.get)
        super().__init__({**dasar, "tema": utama, "efek": []}, root)
        self.r, self.babak = rencana, bb
        self.batas_babak = [b["mulai"] for b in bb[1:]]
        aksen = self.g["aksen"]
        isi, self.efek_luar = [[] for _ in bb], []
        for d in rencana.get("efek", []):
            d = dict(d)
            if d.get("jenis") == "suasana":   # tirai/alas/cahaya: satu gaya dari tema utama
                d = {**TEMA[utama].get("efek", {}).get("suasana", {}), "mulai": 0.0, "selesai": durasi, **d}
            m, s = float(d["mulai"]), float(d["selesai"])
            if d.get("jenis") in LATAR_SAJA | {"hitam_putih"}:   # boleh melintasi babak
                for k, b in enumerate(bb):
                    if m < b["selesai"] and s > b["mulai"]:
                        isi[k].append(d)
                continue
            k = max(i for i, b in enumerate(bb) if i == 0 or b["mulai"] <= m + 0.16)
            a, z = bb[k]["mulai"], bb[k]["selesai"]
            if s > z + 0.01:
                if s - z <= 0.35:
                    s = z
                else:
                    self.efek_luar.append((d["jenis"], m, s, z))
            isi[k].append(dict(d, mulai=max(m, a), selesai=s))
        self.anak, self.efek, ada = [], [], set()
        for b, ef in zip(bb, isi):
            g = {**rencana.get("gaya", {}), "aksen": aksen, **b.get("gaya", {})}
            if "sorot" not in g and terang(g["aksen"]):
                g["sorot"] = g["aksen"]
            c = Renderer({**dasar, "tema": b["tema"], "gaya": g, "efek": ef, "kamera": [],
                          "caption": {**rencana.get("caption", {}), **b.get("caption", {})},
                          "caption_tema": b.get("caption_tema") or rencana.get("caption_tema"),
                          "_rentang": (b["mulai"], b["selesai"]), "_tema_efek": efek_beraksen(b["tema"], g["aksen"])}, root)
            for w in c._warn:
                if w not in self._warn:
                    self._warn.append(w)
            c._warn = self._warn
            self.anak.append(c)
            for e in c.efek:
                kunci = json.dumps(e.d, sort_keys=True, ensure_ascii=False) if e.jenis in LATAR_SAJA else None
                if kunci is None or kunci not in ada:
                    self.efek.append(e)
                    ada.add(kunci)
        self.efek.sort(key=lambda e: e.mulai)
        self.kamera = self.susun_kamera(rencana.get("kamera", []))
        self.grup_caption = [g for c in self.anak for g in c.grup_caption]
        for c in self.anak:
            c.kamera = self.kamera

    def frame(self, fi, arr):
        t = fi / self.fps
        k = max(i for i, b in enumerate(self.babak) if i == 0 or b["mulai"] <= t + 1e-6)
        return self.anak[k].frame(fi, arr)

    def cek_babak(self):
        salah, kal = 0, self.kalimat()
        print("Babak:")
        for b, c in zip(self.babak, self.anak):
            print(f"  {b['mulai']:7.2f}-{b['selesai']:7.2f}  {b['tema']:<11} caption {c.cap.get('gaya')}"
                  + (f" (dari {c.r['caption_tema']})" if c.r.get("caption_tema") else ""))
            if b["selesai"] - b["mulai"] < 2.5:
                print("   ! babak < 2,5 dtk: gaya berganti terlalu cepat; gabungkan dengan tetangganya")
                salah += 1
        for x in self.batas_babak:
            k = next(((s, e) for s, e in kal if s + 0.06 < x < e - 0.02), None)
            if k:
                lebih = next((s for s, _ in kal if s >= k[1] - 0.05), None)
                print(f"   ! babak berganti di {x:.2f}, di tengah kalimat {k[0]:.2f}-{k[1]:.2f}; pindahkan ke {k[0]:.2f}"
                      + (f" atau {lebih:.2f}" if lebih else ""))
                salah += 1
        for j, m, s, z in self.efek_luar:
            print(f"   ! {j} {m:.2f}-{s:.2f} melewati akhir babaknya ({z:.2f}) dan akan terpotong")
            salah += 1
        tm = {b["tema"] for b in self.babak}
        if len(tm) > 4:
            print(f"   ! {len(tm)} tema dalam satu video; maksimal 4 supaya tetap terasa satu identitas")
            salah += 1
        if tm & RASA_JAUH[0] and tm & RASA_JAUH[1]:
            print(f"   ! rasa bertabrakan: {', '.join(sorted(tm & RASA_JAUH[0]))} (tenang) dengan "
                  f"{', '.join(sorted(tm & RASA_JAUH[1]))} (meledak)")
            salah += 1
        return salah


def buat(rencana, root):
    """Renderer yang sesuai isi rencana: satu tema, atau beberapa babak bertema."""
    return RendererBabak(rencana, root) if rencana.get("babak") else Renderer(rencana, root)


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
            "broll": "layout", "montase": "layout", "grade": "grade", "sisipan": "layout", "layar_kata": "layout",
            "daftar_poin": "layout", "kartu_penutup": "layout", "bandingkan": "layout", "chip": "tengah",
            "glitch": "grade", "kilat": "grade", "suasana": "grade", "orbit": "atas", "angka_naik": "atas",
            "bingkai_media": "layout", "sketsa": "layout", "jejak": "tengah", "putar_ulang": "tengah",
            "panggung": "layout", "judul_atas": "atas", "kartu_follow": "atas", "stiker": "stiker", "catatan": "catatan"}
    print(f"Tema: {R.nama_tema} | caption: {R.cap.get('gaya')} | aksen {R.g['aksen']}")
    ef = sorted(R.efek, key=lambda e: e.mulai)
    salah = R.cek_babak() if R.babak else 0
    print(f"\n{'mulai':>7} {'selesai':>7}  {'jenis':<15} isi")
    for e in ef:
        d = e.d
        isi = d.get("teks") or d.get("judul") or d.get("baris") or d.get("stempel") or d.get("gambar") or \
            d.get("video") or (d["panel"].get("judul") if isinstance(d.get("panel"), dict) else d.get("panel")) or d.get("ke") or d.get("nama") or \
            (d["isi"].get("jenis") if isinstance(d.get("isi"), dict) else "") or \
            (f"{len(d['klip'])} cuplikan" if d.get("klip") else "") or d.get("lapisan") or d.get("visual") or d.get("gaya") or ""
        print(f"{e.mulai:7.2f} {e.selesai:7.2f}  {e.jenis:<15} {str(isi)[:60]}")
        if e.selesai - e.mulai < e.masuk + e.keluar + 0.2 and \
                e.jenis not in ("glitch", "kilat"):
            print(f"   ! terlalu singkat ({e.selesai - e.mulai:.2f} dtk) untuk animasi masuk+keluar")
            salah += 1
        for k in ("gambar", "video", "logo", "panel"):
            v = d.get(k)
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and os.path.splitext(x)[1] and not os.path.exists(x):
                    print(f"   ! berkas tidak ditemukan: {x}")
                    salah += 1
        if e.jenis == "montase":
            e.siapkan(e.mulai)
            print("   ganti cuplikan di: " + ", ".join(f"{x:.2f}" for x in e.item_t))
            hilang = [k.get("video") or k.get("gambar") or "(kosong)" for k in e.klip if not k.get("pembicara")
                      and not os.path.exists(k.get("video") or k.get("gambar") or "")]
            batas = e.item_t + [e.selesai]
            singkat = [b - a for a, b in zip(batas, batas[1:]) if b - a < 0.5]
            for x in hilang:
                print(f"   ! berkas tidak ditemukan: {x}")
            if singkat or not e.klip:
                print(f"   ! {len(singkat)} cuplikan tampil < 0,5 dtk; kurangi jumlahnya" if singkat else "   ! klip kosong")
            salah += len(hilang) + bool(singkat or not e.klip)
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
    kunci = [e for e in ef if e.jenis in ("teks_belakang", "logo", "orbit", "angka_naik", "judul_atas")]
    for s in R.kamera[1:]:
        for e in kunci:
            if e.mulai < s["mulai"] < e.selesai:
                print(f"   ! kamera berubah di {s['mulai']:.2f} saat {e.jenis} {e.mulai:.2f} tampil (posisi meleset)")
                salah += 1
    for e in ef:
        if e.jenis in ("teks_belakang", "orbit", "angka_naik", "sketsa", "bingkai_media", "putar_ulang", "suasana",
                       "panggung", "judul_atas", "stiker", "kartu_follow"):
            e.siapkan(e.mulai)              # memunculkan peringatan masker, ruang, dan berkas
    print("\nKamera: " + ", ".join(f"{s['mulai']:.1f}s x{s.get('skala', 1.0)}" for s in R.kamera))
    tutup = sorted([(e.mulai, e.selesai) for e in ef if e.jenis not in LATAR_SAJA])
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
    per_menit = len([e for e in ef if e.jenis not in LATAR_SAJA]) / max(0.5, R.info["durasi"] / 60)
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
    R = buat(rencana, root)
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
