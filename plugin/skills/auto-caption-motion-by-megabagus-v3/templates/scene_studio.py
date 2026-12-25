#!/usr/bin/env python3
"""
Template overlay untuk video bicara: KAMERA VIRTUAL + LAYOUT + MOTION GRAPHICS + CAPTION.

Salin ke folder kerja sebagai scene.py, bersama scripts/caption_util.py, lalu render dengan
scripts/render_studio.py. Semua yang tampil diatur oleh data, bukan diketik per frame:

  build/info_potong.json  dari potong_hening.py (atau build/info.json kalau tidak dipotong)
  build/kata_potong.json  timing per kata di linimasa yang sudah dipotong (atau build/kata.json)
  build/wajah.json    dari subjek.py lacak atau deteksi_wajah.py (opsional; tanpa ini zoom berpusat di tengah)
  rencana.json        rencana kamera, layout, grafis, SFX, gaya, dan caption (lihat contoh di bawah)

Urutan susun tiap frame:
  1. kamera virtual pada frame sumber (zoom/punch-in mengikuti wajah, geser, miring, shake, whip blur)
  2. layout (opsional): pembicara menjadi kartu, latar polos/blur, ruang untuk grafis
  2b. adegan penuh (opsional): pembicara diganti animasi layar penuh dengan transisi bentuk/wipe/zoom
  3. grafis pendukung (16 jenis: lower third, kata kunci, angka, poin, istilah, perbandingan, gambar,
     pertanyaan, ikon, diagram, timeline, grafik, peta konsep, tiga panel, zoom detail, kartu bab)
     + indikator progres bab
  4. caption (dinamis [default] | sorot_kata | pop | subtitle | editorial), menghindari wajah dan zona aman
  5. logo/watermark (opsional)

Variasi visual (GAYA["variasi"] = "bervariasi", default; DITANYAKAN ke user di awal), per BABAK (satu layout, satu adegan, atau satu grafis
bebas): aksen dari palet, kulit kartu (terang/gelap/aksen/kaca), gerak masuk (naik/sapu/pop/mask/geser/fokus),
tipografi kinetik (kata/mask/huruf/skala, rata tengah/kiri), transisi layout (skala/tirai/pantul), transisi
adegan (bentuk/wipe/tirai/zoom), latar adegan (bentuk/titik/garis/gradien), gerak melayang; caption berganti
warna & gaya sorot (kotak/garis/warna) per kalimat. "konsisten" = tampilan (warna, kartu, caption, latar)
tetap dari awal sampai akhir, gerak tetap bervariasi; "klasik" = tampilan dan gerak tetap. Override per item: "warna", "kartu", "masuk", "tipo", "rata" (grafis),
"latar", "gaya_transisi" (layout), "latar", "transisi", "pola" (adegan).

Jadwal bersih (otomatis di setup): setiap grafis diikat ke satu wadah (bebas / layout / adegan), dirapikan
ke batas wadahnya, dan diserahterimakan dengan grafis lain di zona yang sama. Grafis adegan digambar sebelum
mask transisi. Lihat laporan_jadwal() atau jalankan scripts/cek_transisi.py.

Contoh rencana.json (waktu dalam detik di linimasa video kerja setelah potong hening):
{
  "info": "build/info_potong.json", "kata": "build/kata_potong.json",
  "gaya": {"aksen": "#FFC629"},
  "caption": {"preset": "dinamis", "sorot": ["AI", "data"], "huruf_besar": false},
  "kamera_potong": {"aktif": "auto", "skala": 1.12, "min_jarak": 1.5},
  "kamera": [
    {"jenis": "punch_in", "mulai": 4.20, "skala": 1.15},
    {"jenis": "reset", "mulai": 8.00},
    {"jenis": "zoom", "mulai": 12.0, "durasi": 0.6, "skala": 1.25},
    {"jenis": "push_in", "mulai": 20.0, "selesai": 32.0, "skala": 1.08},
    {"jenis": "shake", "mulai": 15.3, "durasi": 0.45, "kuat": 1.0},
    {"jenis": "whip", "mulai": 33.8, "durasi": 0.3, "arah": 1},
    {"jenis": "miring", "mulai": 40.0, "durasi": 0.5, "derajat": 2},
    {"jenis": "layout", "mulai": 44.0, "selesai": 52.0, "mode": "split_atas"}
  ],
  "grafis": [
    {"jenis": "lower_third", "mulai": 1.0, "selesai": 5.0, "nama": "Mega Bagus", "peran": "AI & Data Consultant"},
    {"jenis": "kata_kunci", "mulai": 4.2, "selesai": 7.5, "teks": "Data itu bahan baku", "sorot": ["bahan", "baku"]},
    {"jenis": "angka", "mulai": 15.3, "selesai": 19.0, "nilai": 73, "akhiran": "%", "label": "data tidak terpakai"},
    {"jenis": "poin", "mulai": 44.5, "selesai": 52.0, "judul": "3 langkah", "poin": ["Kumpulkan", "Bersihkan", "Analisis"],
     "poin_t": [0.6, 2.4, 4.1]},
    {"jenis": "istilah", "mulai": 60, "selesai": 65, "istilah": "Machine Learning", "arti": "Mesin belajar pola dari contoh data."},
    {"jenis": "perbandingan", "mulai": 70, "selesai": 77, "kiri": {"judul": "Manual", "poin": ["Lambat"]},
     "kanan": {"judul": "Otomatis", "poin": ["Cepat"]}},
    {"jenis": "gambar", "mulai": 80, "selesai": 85, "file": "gambar1.jpg", "gaya": "kartu"},
    {"jenis": "pertanyaan", "mulai": 90, "selesai": 93, "teks": "Lalu, mulai dari mana?", "tutup_caption": true},
    {"jenis": "ikon", "mulai": 110, "selesai": 113, "ikon": ["data", "ai", "grafik"], "label": ["Data", "Model", "Insight"]},
    {"jenis": "diagram", "mulai": 120, "selesai": 126, "node": [{"teks": "Kumpulkan", "ikon": "data"},
     {"teks": "Bersihkan", "ikon": "gear"}, {"teks": "Analisis", "ikon": "grafik"}], "node_t": [0.2, 1.4, 2.6]},
    {"jenis": "timeline", "mulai": 130, "selesai": 136, "judul": "Rencana 3 bulan",
     "langkah": [{"judul": "Bulan 1", "teks": "Audit data"}, {"judul": "Bulan 2", "teks": "Dashboard"}]},
    {"jenis": "tiga_panel", "mulai": 140, "selesai": 145, "panel": [{"ikon": "target", "judul": "Tujuan", "teks": "..."},
     {"ikon": "data", "judul": "Data", "teks": "..."}, {"ikon": "centang", "judul": "Hasil", "teks": "..."}]},
    {"jenis": "zoom_detail", "mulai": 150, "selesai": 154, "file": "gambar2.png", "titik": [0.7, 0.4], "skala": 2.5,
     "label": "Angka ini yang penting"}
  ],
  "adegan": [
    {"mulai": 100, "selesai": 107, "transisi": "bentuk", "grafis": [
      {"jenis": "grafik", "mulai": 100.4, "selesai": 104, "tipe": "batang", "label": ["2023", "2024", "2025"],
       "nilai": [12, 23, 31], "satuan": "%", "sorot": 2},
      {"jenis": "peta_konsep", "mulai": 104.1, "selesai": 107, "pusat": "Data", "ikon": "data",
       "cabang": [{"teks": "Keputusan", "ikon": "target"}, {"teks": "Efisiensi", "ikon": "jam"}]}]}
  ],
  "bab": [{"judul": "Kenapa data penting", "mulai": 0}, {"judul": "Tiga langkah", "mulai": 44}],
  "sfx": [{"t": 4.20, "file": "pop"}, {"t": 33.8, "file": "whoosh"}],
  "logo": {"file": "logo.png", "posisi": "kanan_atas", "lebar": 0.12, "opasitas": 0.9}
}
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    import cv2
except ImportError:
    cv2 = None          # OpenCV opsional: fungsi di blok "operasi piksel" punya jalur Pillow yang setara

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from caption_util import kelompokkan  # noqa: E402

# ------------------------------------------------------------------ GAYA (sistem visual terpusat)
GAYA = {
    "aksen": "#FFC629",
    "teks_terang": "#FFFFFF",
    "teks_gelap": "#111111",
    "teks_lemah": "#5E5E5E",
    "kartu": "#FFFFFF",
    "kartu_alpha": 0.95,
    "latar_layout": "auto",          # "auto" (berputar: tint/gelap/blur), "tint", "gelap", "blur", atau hex
    "latar_adegan": "auto",          # "auto" (tint/gelap bergantian), "tint", "gelap", atau hex
    "sudut": 0.025,                  # radius sudut kartu, relatif sisi pendek layar
    "font_tebal": "", "font_biasa": "",   # path TTF/OTF; kosong = cari otomatis
    "masuk": 0.45, "keluar": 0.30,
    "caption": {
        "preset": "dinamis",         # dinamis (default) | sorot_kata | pop | subtitle | editorial
        "sorot_per_kata": "auto",    # auto = aktif bila timing per kata/cue; true/false untuk memaksa
        "ukuran": 0,                 # px; 0 = otomatis
        "huruf_besar": False,
        "maks_kata": 0, "maks_karakter": 0,   # 0 = otomatis menurut orientasi
        "posisi_y": 0,               # 0 = otomatis (menghindari wajah)
        "buang_filler": False,
        "sorot": [],                 # kata yang selalu diberi warna aksen (editorial) / ditekankan
    },
    "kamera": {"ikuti_wajah": True, "posisi_wajah_y": 0.40, "maks_zoom": 0},   # 0 = otomatis
    # ---- variasi visual: warna dan gaya berganti per BABAK (satu grafis/layout/adegan = satu babak),
    # bukan per frame, supaya video terasa hidup tapi tetap satu sistem.
    # DITANYAKAN KE USER DI AWAL ("konsisten" atau "bervariasi"), lihat SKILL.md Tahap 2.
    #   "bervariasi"  (alias "auto") palet berputar: tiap babak dapat aksen berikutnya, kulit kartu bergantian,
    #                 latar layout & adegan ikut tint aksen babaknya, caption ganti warna+gaya per kalimat
    #   "konsisten"   (alias "satu_warna") tampilan tetap: satu warna "aksen", satu kulit kartu
    #                 ("kartu_konsisten"), satu gaya caption, satu jenis latar; gerak tetap bervariasi
    #   "klasik"      tampilan dan gerak sama sekali tidak berubah
    "variasi": "bervariasi",
    "kartu_konsisten": "terang",      # kulit kartu untuk mode konsisten: terang | gelap | aksen | kaca
    # palet: daftar hex, atau nama preset di PALET ("cerah" default, "hangat", "sejuk", "tonal" = turunan
    # warna brand). Preset cerah/hangat/sejuk cukup terang sehingga teks gelap di atasnya selalu terbaca.
    "palet": "cerah",
    # bahasa gerak per babak. Panjang pola sengaja berbeda (5/4/6/4/3) supaya kombinasinya tidak berulang
    # serempak: babak ke-n tidak selalu "kuning + kartu putih + naik".
    "pola_kartu": ["terang", "gelap", "aksen", "kaca"],                  # kulit kartu
    "pola_masuk": ["naik", "sapu", "pop", "mask", "geser", "fokus"],      # animasi masuk/keluar kartu
    "pola_tipo": ["kata", "mask", "huruf", "skala"],                     # tipografi kinetik
    "pola_rata": ["tengah", "kiri", "tengah"],                           # perataan tipografi kinetik
    "pola_transisi_layout": ["skala", "tirai", "pantul"],
    "pola_transisi_adegan": ["bentuk", "wipe", "tirai", "zoom"],
    "pola_latar_adegan": ["bentuk", "titik", "garis", "gradien"],
    "melayang": True,                 # gerak sekunder: kartu melayang halus setelah masuk
    "kartu_gelap": "#16181D", "teks_kartu_gelap": "#FFFFFF", "lemah_kartu_gelap": "#A9ADB8",
    # latar layout kalau "latar_layout" = "auto": berputar per layout
    "pola_latar_layout": ["tint", "gelap", "blur"],
    "latar_gelap": "#121419",
}
PALET = {
    "cerah": ["#FFC629", "#3DDC97", "#4CC9F0", "#FF8A65", "#B69CFF"],
    "hangat": ["#FFC629", "#FF9F43", "#FF7A7A", "#FFB4A2", "#F9E07F"],
    "sejuk": ["#4CC9F0", "#3DDC97", "#9BF6FF", "#B69CFF", "#A0C4FF"],
}
GAYA["caption"].update({
    # variasi caption dinamis (mode "bervariasi"): berganti per KALIMAT. Mode konsisten/klasik memakai
    # elemen pertama variasi_sorot saja
    "variasi_sorot": ["kotak", "garis", "kotak", "warna"],   # kotak | garis | warna
    "warna_per_kalimat": True,
})


# ------------------------------------------------------------------ TEMA DESAIN
# Dipilih user di awal (SKILL.md Tahap 2): "gaya": {"tema": "<kunci>"}. Tema mengisi GAYA lebih dulu, lalu
# isi "gaya"/"caption" lain di rencana.json menimpanya. Tema menentukan tipografi (judul/tebal/biasa),
# palet (warna pertama = aksen utama), kulit kartu & sudut, latar, energi gerak, dan gaya caption.
# Pilihan konsisten/bervariasi tetap berlaku di atas tema: konsisten = aksen tema saja,
# bervariasi = palet tema berputar per babak. Katalog lengkap + saran pemakaian: references/studio-tema.md
_G_KALEM = dict(pola_masuk=["naik", "mask", "fokus", "sapu"], pola_tipo=["mask", "kata"],
                pola_transisi_layout=["skala", "tirai"], masuk=0.55, keluar=0.35)
_G_SEDANG = dict(pola_masuk=["naik", "sapu", "pop", "mask", "geser", "fokus"], pola_tipo=["kata", "mask", "huruf", "skala"],
                 pola_transisi_layout=["skala", "tirai", "pantul"], masuk=0.45, keluar=0.30)
_G_ENERGIK = dict(pola_masuk=["pop", "sapu", "geser", "pop", "mask"], pola_tipo=["skala", "kata", "huruf"],
                  pola_transisi_layout=["pantul", "tirai", "skala"], masuk=0.35, keluar=0.25)
_G_ELEGAN = dict(pola_masuk=["fokus", "mask", "naik"], pola_tipo=["mask", "huruf"],
                 pola_transisi_layout=["skala", "tirai"], pola_transisi_adegan=["zoom", "wipe", "bentuk"],
                 masuk=0.6, keluar=0.4)


def _t(nama, cocok, font, aksen, palet, gerak, **kw):
    d = dict(nama=nama, cocok=cocok, font_judul=font[0], font_tebal=font[1], font_biasa=font[2], aksen=aksen,
             palet=[aksen] + [p for p in palet if p != aksen])
    d.update(gerak)
    d.update(kw)
    return d


TEMA = {
    # ---- profesional
    "editorial": _t("Editorial Modern", "explainer, edukasi umum, konten LinkedIn, default serba bisa",
                    ("plus-jakarta-sans", "plus-jakarta-sans", "plus-jakarta-sans"), "#FFC629",
                    ["#3DDC97", "#4CC9F0", "#FF8A65", "#B69CFF"], _G_SEDANG),
    "korporat": _t("Corporate Clean", "company profile, laporan kinerja, BUMN, perbankan, komunikasi internal",
                   ("ibm-plex-sans", "ibm-plex-sans", "ibm-plex-sans"), "#2F6BFF",
                   ["#14B8A6", "#38BDF8", "#6366F1", "#F59E0B"], _G_KALEM, sudut=0.012,
                   latar_konsisten="#EEF2F7", pola_latar_layout=["#EEF2F7", "blur", "gelap"], latar_gelap="#0F1B33",
                   pola_latar_adegan=["garis", "gradien"], caption={"variasi_sorot": ["kotak", "garis"]}),
    "eksekutif": _t("Executive Dark", "pesan pimpinan/CEO, investor update, private banking, rapat direksi",
                    ("playfair-display", "dm-sans", "dm-sans"), "#D4AF37",
                    ["#E9D8A6", "#CBD5E1", "#2A9D8F", "#B08968"], _G_ELEGAN, sudut=0.014, kartu_konsisten="gelap",
                    pola_kartu=["gelap", "kaca", "terang"], latar_konsisten="gelap", latar_gelap="#0E1626",
                    kartu_gelap="#111A2C", pola_latar_layout=["gelap", "blur"], latar_adegan="gelap",
                    pola_latar_adegan=["gradien", "garis"], caption={"variasi_sorot": ["garis", "kotak"]}),
    "minimal": _t("Minimal Mono", "thought leadership, opini, personal branding profesional, konten LinkedIn serius",
                  ("dm-sans", "dm-sans", "dm-sans"), "#E63946", ["#FFFFFF", "#9CA3AF", "#F4A261"],
                  dict(_G_KALEM, pola_masuk=["mask", "fokus", "naik"]), sudut=0.006, latar_konsisten="#F5F5F4",
                  pola_latar_layout=["#F5F5F4", "blur", "gelap"], pola_kartu=["terang", "gelap"],
                  pola_latar_adegan=["garis", "polos"], caption={"variasi_sorot": ["garis", "kotak"]}),
    "pelatihan": _t("Training Pro", "rekaman pelatihan, webinar, LMS, onboarding karyawan, kelas online korporat",
                    ("plus-jakarta-sans", "plus-jakarta-sans", "plus-jakarta-sans"), "#3B82F6",
                    ["#14B8A6", "#F59E0B", "#8B5CF6", "#EF4444"], _G_KALEM, sudut=0.02,
                    latar_konsisten="tint", pola_latar_adegan=["titik", "bentuk"],
                    caption={"variasi_sorot": ["kotak"]}),
    "akademik": _t("Akademik", "kuliah, seminar ilmiah, webinar riset, presentasi dosen, sidang",
                   ("merriweather", "ibm-plex-sans", "ibm-plex-sans"), "#F2C94C",
                   ["#6FCF97", "#56CCF2", "#BB6BD9", "#F2994A"], _G_KALEM, sudut=0.01, latar_konsisten="#F3F1EA",
                   pola_latar_layout=["#F3F1EA", "blur"], pola_latar_adegan=["titik", "garis"]),
    "finansial": _t("Finance & Data", "investasi, keuangan pribadi, analisis data, laporan bisnis, dashboard",
                    ("dm-sans", "dm-sans", "dm-sans"), "#22C55E", ["#3B82F6", "#EAB308", "#14B8A6", "#A78BFA"],
                    _G_SEDANG, sudut=0.014, pola_kartu=["terang", "gelap", "kaca"], latar_gelap="#0B1320",
                    pola_latar_adegan=["garis", "titik"]),
    "berita": _t("News Update", "berita, update industri, rangkuman mingguan, explainer isu terkini",
                 ("barlow-condensed", "barlow-condensed", "ibm-plex-sans"), "#E63946",
                 ["#FFD60A", "#FFFFFF", "#4CC9F0"], dict(_G_SEDANG, pola_masuk=["sapu", "geser", "mask", "sapu"],
                                                         pola_transisi_layout=["tirai", "skala"]),
                 sudut=0.004, latar_gelap="#101828", pola_kartu=["terang", "gelap"], skala_judul=1.12,
                 latar_konsisten="gelap",
                 pola_latar_layout=["gelap", "blur", "#F1F3F7"], caption={"huruf_besar": True,
                                                                       "variasi_sorot": ["kotak"]}),
    # ---- teknologi & bisnis digital
    "tekno": _t("Tech Neon", "AI, teknologi, coding, cybersecurity, data science, review software",
                ("space-grotesk", "space-grotesk", "space-grotesk"), "#00E5FF",
                ["#FF2BD6", "#B6FF3B", "#8B5CF6", "#FFB800"], _G_SEDANG, sudut=0.016, kartu_konsisten="kaca",
                pola_kartu=["kaca", "gelap", "aksen"], latar_konsisten="gelap", latar_gelap="#0B0F19",
                kartu_gelap="#121826", pola_latar_layout=["gelap", "blur"], latar_adegan="gelap",
                pola_latar_adegan=["titik", "garis", "gradien"], caption={"variasi_sorot": ["garis", "kotak", "warna"]}),
    "startup": _t("Startup Fresh", "SaaS, peluncuran produk, pitch, demo aplikasi, konten founder",
                  ("sora", "sora", "outfit"), "#8B5CF6", ["#EC4899", "#22D3EE", "#A3E635", "#FB923C"],
                  _G_SEDANG, sudut=0.035, pola_kartu=["terang", "aksen", "gelap"],
                  pola_latar_adegan=["gradien", "bentuk", "titik"]),
    "gaming": _t("Gaming", "gaming, esports, review gadget, konten Gen Z",
                 ("orbitron", "rubik", "rubik"), "#9D4EDD", ["#39FF14", "#FF006E", "#FFBE0B", "#00E5FF"],
                 _G_ENERGIK, sudut=0.01, kartu_konsisten="kaca", pola_kartu=["kaca", "aksen", "gelap"],
                 latar_konsisten="gelap", latar_gelap="#0D0221", kartu_gelap="#1A0B33", latar_adegan="gelap",
                 pola_latar_layout=["gelap", "blur"], pola_latar_adegan=["garis", "titik"],
                 caption={"huruf_besar": True, "variasi_sorot": ["warna", "kotak"]}),
    # ---- media sosial & kreator
    "pop": _t("Pop Energik", "Reels/TikTok/Shorts, tips cepat, konten viral, promo singkat",
              ("anton", "poppins", "poppins"), "#FFE600", ["#FF3D7F", "#2D9CFF", "#00D68F", "#FF7A00"],
              _G_ENERGIK, sudut=0.03, pola_kartu=["aksen", "terang", "gelap"],
              pola_latar_adegan=["bentuk", "garis", "gradien"],
              skala_judul=1.08, caption={"font": "judul", "huruf_besar": True, "skala": 1.05,
                                         "variasi_sorot": ["kotak", "warna"]}),
    "promo": _t("Bold Promo", "pengumuman, promo/diskon, event, launching, ajakan daftar",
                ("archivo-black", "montserrat", "montserrat"), "#FFD60A", ["#FF4D6D", "#4361EE", "#2EC4B6"],
                dict(_G_ENERGIK, pola_masuk=["sapu", "pop", "sapu", "geser"]), sudut=0.0,
                pola_kartu=["aksen", "gelap"], latar_gelap="#111111", pola_latar_layout=["gelap", "tint"],
                latar_konsisten="gelap", kartu_konsisten="aksen",
                pola_latar_adegan=["garis", "bentuk"], caption={"huruf_besar": True, "variasi_sorot": ["kotak"]}),
    "motivasi": _t("Motivasi", "quotes, motivasi, self-development, closing statement, kata-kata penutup",
                   ("bebas-neue", "montserrat", "montserrat"), "#FFB703", ["#FB8500", "#FFFFFF", "#8ECAE6"],
                   dict(_G_SEDANG, pola_tipo=["skala", "mask"]), sudut=0.02, kartu_konsisten="gelap",
                   pola_kartu=["gelap", "kaca"], latar_konsisten="gelap", latar_gelap="#121212",
                   pola_latar_layout=["gelap", "blur"], latar_adegan="gelap", pola_latar_adegan=["gradien"],
                   skala_judul=1.3, caption={"font": "judul", "huruf_besar": True, "skala": 1.25,
                                             "variasi_sorot": ["warna", "kotak"]}),
    "podcast": _t("Podcast Studio", "klip podcast, wawancara, talkshow, diskusi panel, ngobrol santai",
                  ("outfit", "outfit", "outfit"), "#FF7A45", ["#FFB547", "#F2E3C6", "#3BB9A6", "#C77DFF"],
                  _G_KALEM, sudut=0.03, kartu_konsisten="kaca", pola_kartu=["kaca", "gelap", "terang"],
                  latar_konsisten="blur", latar_gelap="#1A1614", kartu_gelap="#241E1B",
                  pola_latar_layout=["blur", "gelap"], latar_adegan="gelap", pola_latar_adegan=["gradien", "bentuk"],
                  caption={"variasi_sorot": ["warna", "kotak"]}),
    "vlog": _t("Vlog Hangat", "vlog harian, travel, behind the scenes, lifestyle, cerita personal",
               ("caveat", "nunito", "nunito"), "#FF8A65", ["#FFC629", "#7BDFF2", "#B2F7EF", "#F7AEF8"],
               _G_SEDANG, sudut=0.04, kartu="#FFFDF8", latar_konsisten="tint", skala_judul=1.2,
               pola_latar_adegan=["bentuk", "gradien"], caption={"variasi_sorot": ["kotak", "warna"]}),
    "kecantikan": _t("Beauty & Fashion", "kecantikan, skincare, fashion, lifestyle, review produk perawatan",
                     ("dm-serif-display", "dm-sans", "dm-sans"), "#F4A6B7", ["#C08497", "#F7D9C4", "#E5989B", "#B5838D"],
                     _G_ELEGAN, sudut=0.03, kartu="#FFFBFA", latar_konsisten="tint",
                     pola_latar_adegan=["gradien", "bentuk"], caption={"variasi_sorot": ["garis", "kotak"]}),
    # ---- edukasi & keluarga
    "edukasi": _t("Edukasi Ceria", "tutorial, materi kelas, kursus online, penjelasan konsep, bimbel",
                  ("lexend", "lexend", "lexend"), "#FFC629", ["#4CC9F0", "#3DDC97", "#FF8A65", "#B69CFF"],
                  _G_SEDANG, sudut=0.03, latar_konsisten="tint", pola_latar_adegan=["titik", "bentuk", "garis"]),
    "anak": _t("Kids Fun", "konten anak, edukasi PAUD/SD, dongeng, lagu dan permainan",
               ("fredoka", "fredoka", "fredoka"), "#FFCA3A", ["#FF595E", "#8AC926", "#1982C4", "#6A4C93"],
               _G_ENERGIK, sudut=0.06, pola_kartu=["terang", "aksen"], latar_konsisten="tint",
               pola_latar_adegan=["bentuk", "titik"], caption={"variasi_sorot": ["kotak", "warna"]}),
    "kesehatan": _t("Wellness", "kesehatan, wellness, parenting, psikologi populer, gaya hidup sehat",
                    ("nunito", "nunito", "nunito"), "#2EC4B6", ["#9BE7C4", "#FFB4A2", "#C3B1E1", "#FFD6A5"],
                    _G_KALEM, sudut=0.04, latar_konsisten="tint", pola_latar_adegan=["gradien", "bentuk"]),
    "religi": _t("Religi Elegan", "kajian, konten Ramadan, nasihat, renungan, dakwah singkat",
                 ("cormorant-garamond", "nunito", "nunito"), "#D4AF37", ["#9AD1B5", "#F1E4C3", "#8ECAE6"],
                 _G_ELEGAN, sudut=0.03, kartu_konsisten="gelap", pola_kartu=["gelap", "kaca", "terang"],
                 latar_konsisten="gelap", latar_gelap="#0B3D2E", kartu_gelap="#0F4A38", latar_adegan="gelap",
                 pola_latar_layout=["gelap", "blur"], pola_latar_adegan=["gradien", "titik"]),
    # ---- gaya hidup & industri
    "mewah": _t("Luxury", "properti, produk premium, perhiasan, hotel, wedding, otomotif kelas atas",
                ("playfair-display", "josefin-sans", "josefin-sans"), "#C9A96E", ["#F5EFE0", "#A8A29E", "#D6C6A8"],
                _G_ELEGAN, sudut=0.008, kartu_konsisten="gelap", pola_kartu=["gelap", "kaca"],
                latar_konsisten="gelap", latar_gelap="#0A0A0A", kartu_gelap="#141414", latar_adegan="gelap",
                pola_latar_layout=["gelap", "blur"], pola_latar_adegan=["gradien", "garis"],
                caption={"variasi_sorot": ["garis"]}),
    "kuliner": _t("Kuliner", "restoran, resep, review makanan, UMKM kuliner, menu baru",
                  ("fredoka", "poppins", "poppins"), "#FF9F1C", ["#FF4D4D", "#FFD23F", "#3BB273", "#F78C6B"],
                  _G_ENERGIK, sudut=0.04, kartu="#FFFCF5", pola_kartu=["terang", "aksen"], latar_konsisten="tint",
                  pola_latar_adegan=["bentuk", "titik"]),
    "retro": _t("Retro 70an", "storytelling, nostalgia, kuliner tradisional, brand vintage, sejarah",
                ("righteous", "josefin-sans", "josefin-sans"), "#E76F51", ["#F4A261", "#2A9D8F", "#E9C46A", "#BC6C25"],
                _G_SEDANG, sudut=0.05, kartu="#FFF8EC", latar_konsisten="#F4E9D8",
                pola_latar_layout=["#F4E9D8", "blur"], pola_latar_adegan=["garis", "bentuk"]),
    "alam": _t("Nature & Eco", "lingkungan, CSR, pertanian, wisata alam, keberlanjutan",
               ("lora", "dm-sans", "dm-sans"), "#52B788", ["#E9C46A", "#8ECAE6", "#95D5B2", "#F4A261"],
               _G_KALEM, sudut=0.03, kartu="#FCFCF7", latar_konsisten="tint", pola_latar_adegan=["bentuk", "gradien"]),
    "olahraga": _t("Sport & Fitness", "fitness, olahraga, coaching, tips latihan, highlight pertandingan",
                   ("oswald", "rubik", "rubik"), "#FF6B00", ["#FFD60A", "#00B4D8", "#E63946", "#80ED99"],
                   _G_ENERGIK, sudut=0.008, pola_kartu=["gelap", "aksen", "terang"], latar_gelap="#111418",
                   latar_konsisten="gelap", kartu_konsisten="gelap",
                   skala_judul=1.1,
                   pola_latar_layout=["gelap", "blur"], pola_latar_adegan=["garis", "titik"],
                   caption={"huruf_besar": True, "variasi_sorot": ["kotak", "warna"]}),
}
GAYA.setdefault("tema", "editorial")


def terapkan_tema(nama):
    """Isi GAYA dari TEMA[nama]. Dipanggil di setup() sebelum override "gaya" dari rencana.json."""
    T = TEMA.get(nama)
    if not T:
        return False
    for k, v in T.items():
        if k in ("nama", "cocok"):
            continue
        if k == "caption":
            GAYA["caption"].update(v)
        else:
            GAYA[k] = list(v) if isinstance(v, list) else v
    return True


def _gabung(dst, src):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _gabung(dst[k], v)
        else:
            dst[k] = v


# ------------------------------------------------------------------ operasi piksel (OpenCV kalau ada, selain itu Pillow)
def px_resize(arr, uk, halus=False):
    """Ubah ukuran HxWx3 ke uk=(w, h). halus=True: bilinear (membesarkan), selain itu rata-rata area."""
    if cv2 is not None:
        return cv2.resize(arr, uk, interpolation=cv2.INTER_LINEAR if halus else cv2.INTER_AREA)
    kecil = uk[0] <= arr.shape[1] and uk[1] <= arr.shape[0]
    cara = Image.BOX if kecil and not halus else Image.BILINEAR
    return np.asarray(Image.fromarray(np.ascontiguousarray(arr)).resize(uk, cara))


def px_affine(src, M, W, H, kubik):
    """Transformasi affine maju M (2x3, koordinat pusat piksel) ke kanvas W x H."""
    if cv2 is not None:
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC if kubik else cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REFLECT)
    if src.shape[:2] == (H, W) and np.allclose(M, [[1, 0, 0], [0, 1, 0]], atol=1e-3):
        return src.copy()
    im = Image.fromarray(np.ascontiguousarray(src))
    cara = Image.BICUBIC if kubik else Image.BILINEAR
    M = np.asarray(M, float)
    if abs(M[0, 1]) < 1e-9 and abs(M[1, 0]) < 1e-9:      # tanpa rotasi: resize dengan kotak sumber (cepat)
        sx, sy = M[0, 0], M[1, 1]
        x0, y0 = (-0.5 - M[0, 2]) / sx + 0.5, (-0.5 - M[1, 2]) / sy + 0.5
        w, h = min(W / sx, im.width), min(H / sy, im.height)
        x0, y0 = min(max(0.0, x0), im.width - w), min(max(0.0, y0), im.height - h)
        return np.asarray(im.resize((W, H), cara, box=(x0, y0, x0 + w, y0 + h)))
    inv = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
    a, b, c = inv[0]
    d, e, f = inv[1]
    # Pillow memakai koordinat tepi piksel, matriks di atas koordinat pusat piksel
    return np.asarray(im.transform((W, H), Image.AFFINE,
                                   (a, b, c + 0.5 - 0.5 * (a + b), d, e, f + 0.5 - 0.5 * (d + e)), resample=cara))


def px_blur_datar(arr, k):
    """Motion blur mendatar: rata-rata k piksel (k ganjil), tepi diperpanjang. Jumlah kanal bebas."""
    if k < 3:
        return arr
    if cv2 is not None:
        return cv2.blur(arr, (k, 1))
    r = k // 2
    x = np.pad(arr, ((0, 0), (r + 1, r), (0, 0)), mode="edge").astype(np.uint32)
    np.cumsum(x, axis=1, out=x)
    return ((x[:, k:] - x[:, :-k] + k // 2) // k).astype(np.uint8)


def px_gauss(arr, r):
    """Gaussian dengan ukuran kernel r (ganjil), sigma seperti bawaan OpenCV."""
    if cv2 is not None:
        return cv2.GaussianBlur(arr, (r, r), 0)
    sigma = 0.3 * ((r - 1) * 0.5 - 1) + 0.8
    return np.asarray(Image.fromarray(np.ascontiguousarray(arr)).filter(ImageFilter.GaussianBlur(sigma)))


# ------------------------------------------------------------------ easing dan warna
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def ease_in_out(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_sine(x):
    return 0.5 - 0.5 * math.cos(math.pi * clamp(x))


def overshoot(x, s=1.6):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


EASE = {"lin": lambda x: clamp(x), "out": ease_out, "in": ease_in, "in_out": ease_in_out, "sine": ease_sine}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(h, a=1.0):
    return rgb(h) + (int(255 * clamp(a)),)


def campur(h1, h2, a):
    """Campur dua warna hex: a=0 -> h1, a=1 -> h2."""
    c1, c2 = rgb(h1), rgb(h2)
    return "#%02X%02X%02X" % tuple(int(round(c1[i] + (c2[i] - c1[i]) * a)) for i in range(3))


def luminans(h):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def teks_di(h):
    """Warna teks paling kontras di atas warna h."""
    return GAYA["teks_gelap"] if luminans(h) > 0.30 else GAYA["teks_terang"]


# ------------------------------------------------------------------ konteks warna per babak
# Semua fungsi grafis membaca warna lewat helper ini, bukan langsung dari GAYA, supaya
# setiap babak bisa punya aksen dan tema kartu sendiri.
def _ctx_dari(aksen, tema="terang", gaya=None):
    """Konteks warna satu babak. "babak" = warna aksen babak (untuk caption, latar, sapuan);
    "aksen" = warna elemen aksen DI DALAM kartu (di kartu aksen menjadi gelap supaya tetap kontras)."""
    gaya = gaya or {}
    if tema == "gelap":
        c = dict(aksen=aksen, teks_aksen=teks_di(aksen), kartu=GAYA["kartu_gelap"], kartu_alpha=0.96,
                 teks_kartu=GAYA["teks_kartu_gelap"], lemah_kartu=GAYA["lemah_kartu_gelap"], abu="#3A3E48")
    elif tema == "gelap_tepi":   # kartu gelap di atas latar gelap: sedikit lebih terang + garis tepi
        c = dict(aksen=aksen, teks_aksen=teks_di(aksen), kartu=campur(GAYA["latar_gelap"], "#FFFFFF", 0.07),
                 kartu_alpha=0.97, teks_kartu=GAYA["teks_kartu_gelap"], lemah_kartu=GAYA["lemah_kartu_gelap"],
                 abu="#3A3E48", tepi=rgba(campur(aksen, "#FFFFFF", 0.3), 0.45))
    elif tema == "kaca":       # kartu gelap tembus pandang dengan garis tepi tipis, untuk di atas video
        c = dict(aksen=aksen, teks_aksen=teks_di(aksen), kartu="#0E1014", kartu_alpha=0.62,
                 teks_kartu="#FFFFFF", lemah_kartu="#C9CDD6", abu="#4A4F5A", tepi=(255, 255, 255, 70))
    elif tema == "aksen":      # kartu berwarna aksen penuh, elemen aksen di dalamnya gelap
        tk = teks_di(aksen)
        dalam = GAYA["teks_gelap"] if tk == GAYA["teks_gelap"] else GAYA["teks_terang"]
        c = dict(aksen=dalam, teks_aksen=teks_di(dalam), kartu=aksen, kartu_alpha=1.0, teks_kartu=tk,
                 lemah_kartu=campur(tk, aksen, 0.38), abu=campur(aksen, "#000000", 0.22))
    else:
        tema = "terang"
        c = dict(aksen=aksen, teks_aksen=teks_di(aksen), kartu=GAYA["kartu"], kartu_alpha=GAYA["kartu_alpha"],
                 teks_kartu=GAYA["teks_gelap"], lemah_kartu=GAYA["teks_lemah"], abu="#C9C6BD")
    c.update(tema=tema, babak=aksen, masuk=gaya.get("masuk", "naik"), tipo=gaya.get("tipo", "kata"),
             rata=gaya.get("rata", "tengah"), fase=gaya.get("fase", 0.0))
    return c


def _ctx():
    return S.get("ctx") or _ctx_dari(GAYA["aksen"])


def AK():  return _ctx()["aksen"]          # aksen babak ini
def TA():  return _ctx()["teks_aksen"]     # teks di atas aksen
def KC():  return _ctx()["kartu"]          # warna kartu
def KA():  return _ctx()["kartu_alpha"]
def TK():  return _ctx()["teks_kartu"]     # teks utama di atas kartu
def TL():  return _ctx()["lemah_kartu"]    # teks sekunder di atas kartu
def ABU(): return _ctx()["abu"]            # elemen netral (batang non-sorot)


def CA():  return S.get("cap_aksen") or GAYA["aksen"]     # aksen caption (berganti per kalimat)
def TCA(): return teks_di(CA())


def masuk_keluar(lt, dur, masuk=None, keluar=None):
    """Faktor tampil 0..1: naik di awal, turun di akhir."""
    m = masuk or GAYA["masuk"]
    k = keluar or GAYA["keluar"]
    return ease_out(lt / m) * (1 - ease_in_out((lt - (dur - k)) / k))


# ------------------------------------------------------------------ font
_FP = {}
_FC = {}


def _path_font(nama, berat):
    """nama = path TTF/OTF, atau kunci keluarga di assets/fonts (mis. "plus-jakarta-sans")."""
    if not nama:
        return None
    if os.path.exists(nama):
        return nama
    folder = [GAYA.get("folder_font", ""), os.path.join(BASE, "fonts"), os.path.join(BASE, "assets", "fonts"),
              os.path.join(os.path.dirname(BASE), "assets", "fonts")]
    for d in folder:
        p = os.path.join(d, f"{nama}-{berat}.ttf") if d else ""
        if p and os.path.exists(p):
            return p
    return None


def _cari_font(tebal):
    import subprocess
    if tebal == "judul":
        p = _path_font(GAYA.get("font_judul"), "tebal")
        return p or _cari_font(True)
    pilih = GAYA["font_tebal"] if tebal else GAYA["font_biasa"]
    p = _path_font(pilih, "tebal" if tebal else "biasa")
    if p:
        return p
    for nama in (["Inter:bold", "Montserrat:bold", "Poppins:bold", "DejaVu Sans:bold"] if tebal else
                 ["Inter", "Montserrat", "Poppins", "DejaVu Sans"]):
        try:
            p = subprocess.run(["fc-match", "-f", "%{file}", nama], capture_output=True, text=True).stdout
            if p and os.path.exists(p):
                return p
        except Exception:
            pass
    return None


def font(px, tebal=True):
    k = (int(px), tebal)
    if k not in _FC:
        p = _FP.get(tebal)
        _FC[k] = ImageFont.truetype(p, max(6, int(px))) if p else ImageFont.load_default()
    return _FC[k]


def font_muat(teks, maks_w, px, tebal=True, min_px=10):
    """Font terbesar (<= px) yang membuat teks satu baris muat di maks_w."""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    px = int(px)
    while px > min_px and d.textlength(teks, font=font(px, tebal)) > maks_w:
        px = int(px * 0.92)
    return font(px, tebal)


def bungkus(teks, f, maks_w):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    baris, cur = [], ""
    for w in teks.split():
        uji = (cur + " " + w).strip()
        if d.textlength(uji, font=f) <= maks_w or not cur:
            cur = uji
        else:
            baris.append(cur)
            cur = w
    if cur:
        baris.append(cur)
    return baris


# ------------------------------------------------------------------ data global (dimuat di setup)
S = {}


def _muat_kreator(R, W, H, info):
    """Mode gabungan: rentang waktu tertentu digambar mesin KREATOR (scripts/render_kreator.py), sisanya scene ini.
    rencana.json -> "kreator": {"rencana": "rencana_kreator.json", "rentang": [[0, 6.2]], "skrip": "<SKILL>/scripts"}
    """
    S["kreator"], S["kreator_rentang"] = None, []
    kr = R.get("kreator")
    if not kr or not kr.get("rentang"):
        return
    if (W, H) != (info["W"], info["H"]):
        raise SystemExit("Mode gabungan tidak mendukung reframe: ukuran output harus sama dengan video kerja.")
    skrip = os.path.abspath(os.path.join(BASE, kr.get("skrip", "")))
    if not os.path.exists(os.path.join(skrip, "render_kreator.py")):
        raise SystemExit(f"render_kreator.py tidak ditemukan di '{skrip}'. Isi rencana.json -> kreator.skrip dengan "
                         "path folder scripts/ skill ini.")
    if skrip not in sys.path:
        sys.path.append(skrip)
    import render_kreator
    Rk = _muat(kr.get("rencana", "rencana_kreator.json"))
    if Rk is None:
        raise SystemExit(f"Rencana kreator tidak ditemukan: {kr.get('rencana', 'rencana_kreator.json')}")
    # satu video satu identitas: linimasa sama, aksen mengikuti tema studio kecuali diisi sendiri
    Rk["info"], Rk["kata"] = R.get("info", "build/info.json"), R.get("kata", "build/kata.json")
    Rk.setdefault("gaya", {}).setdefault("aksen", GAYA["aksen"])
    S["kreator"] = render_kreator.Renderer(Rk, BASE)
    S["kreator_rentang"] = sorted((float(a), float(b)) for a, b in kr["rentang"])


def _muat(path, default=None):
    p = path if os.path.isabs(path) else os.path.join(BASE, path)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    return default


def setup(W, H, info=None, rencana=None):
    R = rencana if rencana is not None else (_muat("rencana.json", {}) or {})
    # tema desain lebih dulu, lalu override "gaya" dari rencana menimpanya
    tema = R.get("gaya", {}).get("tema") or GAYA.get("tema", "editorial")
    if not terapkan_tema(tema):
        print(f"[scene] tema '{tema}' tidak dikenal, pakai editorial. Pilihan: {', '.join(TEMA)}", file=sys.stderr)
        terapkan_tema("editorial")
    _gabung(GAYA, R.get("gaya", {}))
    _gabung(GAYA["caption"], R.get("caption", {}))
    info = info or _muat(R.get("info", "build/info.json"))
    kata = _muat(R.get("kata", "build/kata.json"), {"kata": []})
    wajah = _muat(R.get("wajah", "build/wajah.json"))
    _FP[True], _FP[False], _FP["judul"] = _cari_font(True), _cari_font(False), _cari_font("judul")

    potret = H > W
    S.update(W=W, H=H, potret=potret, info=info, R=R, Ws=info["W"], Hs=info["H"])
    cap = GAYA["caption"]
    mk = cap["maks_kata"] or (4 if potret else 7)
    mc = cap["maks_karakter"] or (22 if potret else 42)
    S["grup"] = kelompokkan(kata.get("kata", []), mk, mc, buang_filler=cap["buang_filler"])
    # sorot per kata hanya kalau timing cukup akurat (ASR per kata atau SRT per cue);
    # dengan timing perkiraan dari transkrip polos, sorot yang meleset justru mengganggu
    presisi = kata.get("presisi", "kata")
    S["sorot_per_kata"] = cap.get("sorot_per_kata", "auto")
    if S["sorot_per_kata"] == "auto":
        S["sorot_per_kata"] = presisi in ("kata", "cue")
    S["sorot"] = {s.lower() for s in cap.get("sorot", [])}

    # wajah
    if wajah and wajah.get("data"):
        arr = np.array(wajah["data"], dtype=float)
        S["wajah"] = arr
    else:
        S["wajah"] = None

    # kamera: keyframe zoom, geser, miring + efek tambahan
    zk, oxk, oyk, rk, shake, whip, layout = [], [], [], [], [], [], []
    for e in R.get("kamera", []):
        j, m = e["jenis"], float(e["mulai"])
        if j == "punch_in":
            zk.append((m, 0.0, e.get("skala", 1.15), "lin"))
            if "selesai" in e:
                zk.append((float(e["selesai"]), 0.0, e.get("kembali", 1.0), "lin"))
        elif j in ("zoom", "zoom_halus", "zoom_out"):
            d = e.get("durasi", (e["selesai"] - m) if "selesai" in e else 0.6)
            zk.append((m, d, e.get("skala", 1.0 if j == "zoom_out" else 1.2), e.get("ease", "in_out")))
        elif j == "push_in":
            zk.append((m, float(e["selesai"]) - m, e.get("skala", 1.08), "sine"))
        elif j == "reset":
            d = e.get("durasi", 0.0)
            zk.append((m, d, 1.0, "in_out"))
            oxk.append((m, d, 0.0, "in_out"))
            oyk.append((m, d, 0.0, "in_out"))
            rk.append((m, d, 0.0, "in_out"))
        elif j == "geser":
            d = e.get("durasi", 0.5)
            oxk.append((m, d, e.get("x", 0.0), e.get("ease", "in_out")))
            oyk.append((m, d, e.get("y", 0.0), e.get("ease", "in_out")))
        elif j == "miring":
            rk.append((m, e.get("durasi", 0.5), e.get("derajat", 2.0), e.get("ease", "in_out")))
        elif j == "shake":
            shake.append((m, e.get("durasi", 0.45), e.get("kuat", 1.0), len(shake)))
        elif j == "whip":
            whip.append((m, e.get("durasi", 0.3), 1 if e.get("arah", 1) >= 0 else -1))
        elif j == "layout":
            sel_ = float(e["selesai"])
            # transisi minimal 0,4 dtk (lebih cepat terlihat seperti loncatan), maksimal 1/3 durasi layout
            tr_ = clamp(float(e.get("transisi", 0.5)), 0.4, max(0.4, (sel_ - m) / 3))
            layout.append((m, sel_, e.get("mode", "split_atas" if potret else "kartu_kanan"), tr_,
                           {"warna": e.get("warna"), "latar": e.get("latar")}))
    # punch-in bergantian di titik potong hening (jump cut). Default aktif kalau video kerja
    # adalah hasil potong_hening.py. Potongan yang terlalu rapat (< min_jarak dari pergantian
    # zoom sebelumnya) tidak mengganti zoom, supaya kamera tidak "berkedip" setiap detik.
    kp = {"aktif": "auto", "skala": 1.12, "min_jarak": 1.5}
    kp.update(R.get("kamera_potong", {}))
    aktif = kp["aktif"] if kp["aktif"] != "auto" else bool(info.get("potong_hening"))
    S["titik_potong"] = []
    if aktif:
        peta = _muat(R.get("peta_potong", "build/peta_potong.json"), {})
        titik = [float(x) for x in peta.get("titik_potong", [])]
        S["titik_potong"] = titik
        manual = [z[0] for z in zk]
        terakhir, besar = -1e9, False
        for tc in titik:
            if tc - terakhir < kp["min_jarak"]:
                continue
            if any(abs(tc - m_) < 0.6 for m_ in manual):   # hormati efek kamera manual di dekatnya
                continue
            besar = not besar
            zk.append((tc, 0.0, kp["skala"] if besar else 1.0, "lin"))
            terakhir = tc
    for lst in (zk, oxk, oyk, rk):
        lst.sort(key=lambda x: x[0])
    S.update(zk=zk, oxk=oxk, oyk=oyk, rk=rk, shake=shake, whip=whip, layout=layout)
    S["maks_zoom"] = GAYA["kamera"]["maks_zoom"] or (1.5 if min(S["Ws"], S["Hs"]) >= 2000 else 1.25)

    # grafis dan aset
    grafis = list(R.get("grafis", []))
    # adegan penuh: grafis di dalamnya ditandai supaya memakai area adegan
    S["adegan"] = sorted(R.get("adegan", []), key=lambda a_: a_["mulai"])
    for i, A in enumerate(S["adegan"]):
        for g in A.get("grafis", []):
            grafis.append({**g, "_adegan": i})
    # bab: indikator progres + kartu bab otomatis
    dur_total = info["durasi"]
    bab = sorted(R.get("bab", []), key=lambda b: b["mulai"])
    for i, b in enumerate(bab):
        b.setdefault("no", i + 1)
        b.setdefault("selesai", bab[i + 1]["mulai"] if i + 1 < len(bab) else dur_total)
    S["bab"] = bab
    if bab and R.get("kartu_bab_otomatis", True):
        for b in bab:
            if b["mulai"] > 0.5 or b["no"] > 1:   # bab pertama biasanya sudah dibuka hook/lower third
                a0, a1 = b["mulai"], b["mulai"] + 2.0
                bentrok = any(g["mulai"] < a1 and g["selesai"] > a0 for g in grafis
                              if g["jenis"] != "kartu_bab") or \
                    any(l_[0] < a1 and l_[1] > a0 for l_ in layout) or \
                    any(A["mulai"] < a1 and A["selesai"] > a0 for A in S["adegan"])
                grafis.append({"jenis": "kartu_bab", "mulai": a0, "selesai": a1, "no": b["no"],
                               "judul": b["judul"], "gaya": "chip" if bentrok else "pita"})
    for A in S["adegan"]:
        A["durasi_transisi"] = clamp(float(A.get("durasi_transisi", 0.5)), 0.45,
                                     max(0.45, (A["selesai"] - A["mulai"]) / 3))
    S["grafis"] = sorted(grafis, key=lambda g: g["mulai"])
    S["catatan_jadwal"] = []
    _ikat_grafis()
    _atur_variasi()
    S["gambar"] = {}
    for g in S["grafis"]:
        if g["jenis"] in ("gambar", "zoom_detail"):
            p = g["file"] if os.path.isabs(g["file"]) else os.path.join(BASE, g["file"])
            S["gambar"][g["file"]] = Image.open(p).convert("RGB")
    lg = R.get("logo")
    S["logo"] = None
    if lg:
        p = lg["file"] if os.path.isabs(lg["file"]) else os.path.join(BASE, lg["file"])
        im = Image.open(p).convert("RGBA")
        lw = int(W * lg.get("lebar", 0.12))
        im = im.resize((lw, max(1, int(im.height * lw / im.width))), Image.LANCZOS)
        if lg.get("opasitas", 1.0) < 1:
            a = im.getchannel("A").point(lambda v: int(v * lg["opasitas"]))
            im.putalpha(a)
        S["logo"] = (im, lg.get("posisi", "kanan_atas"))
    S["cap_y"] = {}
    _muat_kreator(R, W, H, info)


# ------------------------------------------------------------------ jadwal bersih: ikat grafis ke wadahnya
# Penyebab utama "grafis tertinggal": grafis yang waktunya melewati batas layout/adegan digambar
# di posisi yang salah selama transisi (misalnya kartu perbandingan sempat muncul di atas video
# penuh saat layout baru mulai/selesai), atau dua grafis di zona yang sama saling menimpa.
# Aturan di bawah ini memastikan setiap grafis hidup di dalam SATU wadah:
#   bebas   : layar pembicara biasa
#   layout i: masuk setelah kartu pembicara selesai mengecil, keluar sebelum kartu membesar lagi
#   adegan i: digambar di atas latar adegan SEBELUM mask transisi, jadi ikut terbuka/tertutup bentuk
# lalu grafis di wadah & zona yang sama diserahterimakan (yang lama keluar dulu, baru yang baru masuk).
_TANPA_ZONA = ("lower_third", "kartu_bab")


def _catat(msg):
    S["catatan_jadwal"].append(msg)


def _ikat_grafis():
    lays, ads = S["layout"], S["adegan"]
    keep = []
    for g in S["grafis"]:
        g["mulai"], g["selesai"] = float(g["mulai"]), float(g["selesai"])
        asli = (g["mulai"], g["selesai"])
        g["_asli"] = asli              # tutup_caption tetap memakai waktu asli (mengikuti ucapan)
        nama = f'{g["jenis"]} {asli[0]:.2f}-{asli[1]:.2f}'
        if g["jenis"] == "kartu_bab":
            # kartu bab yang jatuh di awal adegan penuh digambar DI DALAM adegan (ikut mask transisi);
            # yang jatuh di dalam layout ditunda sampai layout selesai (maks 6 dtk), kalau tidak dilewati
            # (indikator progres tetap menandai babnya)
            for i, A in enumerate(ads):
                if A["mulai"] - 0.3 <= g["mulai"] < A["selesai"] - 1.5:
                    g.update(_adegan=i, gaya="chip", mulai=max(g["mulai"], A["mulai"] + A["durasi_transisi"] * 0.6))
                    g["selesai"] = min(g["mulai"] + 2.0, A["selesai"] - A["durasi_transisi"])
                    break
            else:
                for m, sel, mode, tr, _ in lays:
                    if m - 0.3 <= g["mulai"] < sel:
                        if sel + 0.1 - g["mulai"] <= 6.0:
                            g["mulai"], g["selesai"] = sel + 0.1, sel + 2.1
                            g["gaya"] = "chip"
                        else:
                            g["_buang"] = True
                        break
            if g.get("_buang"):
                _catat(f"{nama}: dilewati (bab dimulai di tengah layout panjang)")
                continue
            if (g["mulai"], g["selesai"]) != asli:
                _catat(f"{nama}: dirapikan ke {g['mulai']:.2f}-{g['selesai']:.2f} (batas wadah)")
            keep.append(g)
            continue
        dur = g["selesai"] - g["mulai"]
        if "_adegan" not in g and "_layout" not in g:
            # grafis yang sebagian besar berada di dalam adegan/layout diikat ke wadah itu
            for i, A in enumerate(ads):
                ov = min(g["selesai"], A["selesai"]) - max(g["mulai"], A["mulai"])
                if ov >= 0.5 * dur and g.get("gaya") != "penuh":
                    g["_adegan"] = i
                    break
            else:
                for i, (m, sel, mode, tr, _) in enumerate(lays):
                    ov = min(g["selesai"], sel) - max(g["mulai"], m)
                    if ov >= 0.5 * dur:
                        g["_layout"] = i
                        break
        if "_adegan" in g:
            A = ads[g["_adegan"]]
            tr = A["durasi_transisi"]
            g["mulai"] = max(g["mulai"], A["mulai"] + tr * 0.6)
            g["selesai"] = min(g["selesai"], A["selesai"] - tr * 0.5)
        elif "_layout" in g:
            m, sel, mode, tr, _ = lays[g["_layout"]]
            g["mulai"] = max(g["mulai"], m + tr * 0.8)
            g["selesai"] = min(g["selesai"], sel - tr * 0.9)
        else:
            # grafis bebas tidak boleh melintasi transisi wadah: keluar saat wadah mulai masuk,
            # atau baru masuk setelah wadah selesai keluar
            wadah = [(m, sel, tr) for m, sel, _, tr, _ in lays] + \
                    [(A["mulai"], A["selesai"], A["durasi_transisi"]) for A in ads]
            for m, sel, tr in wadah:
                if g["mulai"] < m < g["selesai"]:
                    g["selesai"] = m + tr * 0.35
                elif m <= g["mulai"] < sel:
                    g["mulai"] = sel - tr * 0.35
        if (g["mulai"], g["selesai"]) != asli:
            _catat(f"{nama}: dirapikan ke {g['mulai']:.2f}-{g['selesai']:.2f} (batas wadah)")
        if g["selesai"] - g["mulai"] < 0.5:
            _catat(f"{nama}: DIBUANG, sisa durasi < 0,5 dtk setelah dirapikan. Geser waktunya di rencana.")
            continue
        keep.append(g)
    # serah terima di zona yang sama
    zona = {}
    for g in keep:
        if "area" in g or g.get("tumpuk") or (g["jenis"] == "kartu_bab" and "_adegan" in g):
            continue
        key = ("adegan", g["_adegan"]) if "_adegan" in g else ("layout", g["_layout"]) if "_layout" in g \
            else ("bebas", "penuh" if g.get("gaya") == "penuh" else "")
        zona.setdefault(key, []).append(g)
    buang = set()
    for lst in zona.values():
        # lower third & kartu bab berbagi zona dengan grafis lain (portrait: sama-sama di atas wajah)
        lst.sort(key=lambda g: (g["mulai"], g["jenis"] == "kartu_bab"))
        aktif = None
        for b in lst:
            a = aktif
            if a is not None and b["mulai"] < a["selesai"]:
                if b["jenis"] == "kartu_bab" and a["jenis"] != "kartu_bab":
                    # kartu bab tidak boleh memotong grafis yang sedang menjelaskan isi ucapan
                    buang.add(id(b))
                    _catat(f'kartu_bab {b["mulai"]:.2f}: dilewati (zona dipakai {a["jenis"]}); progres tetap tampil')
                    continue
                minimal = 1.5 if a["jenis"] == "lower_third" else 0.8 if a["jenis"] == "kartu_bab" else 0.5
                baru = max(a["mulai"] + minimal, b["mulai"])
                _catat(f'{a["jenis"]} {a["mulai"]:.2f}: selesai {a["selesai"]:.2f} -> {baru:.2f} '
                       f'(serah terima ke {b["jenis"]} {b["mulai"]:.2f})')
                a["selesai"] = baru
                if b["mulai"] < baru:
                    _catat(f'{b["jenis"]} {b["mulai"]:.2f}: mulai digeser ke {baru:.2f} (menunggu {a["jenis"]} keluar)')
                    b["mulai"] = baru
            aktif = b
    S["grafis"] = sorted([g for g in keep if g["selesai"] - g["mulai"] >= 0.5 and id(g) not in buang],
                         key=lambda g: g["mulai"])


def _atur_variasi():
    """Tetapkan aksen, tema kartu, dan latar per babak. Babak = layout, adegan, atau grafis bebas."""
    # Mode (dipilih user di awal, lihat SKILL.md Tahap 2):
    #   "bervariasi" (alias "auto")      tampilan dan gerak berganti per babak
    #   "konsisten"  (alias "satu_warna") TAMPILAN tetap dari awal sampai akhir: satu warna aksen, satu kulit
    #                kartu, satu gaya caption, satu jenis latar, komposisi rata tengah. Hanya GERAK (animasi
    #                masuk, tipografi kinetik, transisi) yang tetap bervariasi supaya tidak kaku
    #   "klasik"     tampilan dan gerak sama sekali tidak berubah (perilaku template lama)
    mode_v = {"auto": "bervariasi", "satu_warna": "konsisten"}.get(GAYA.get("variasi", "auto"),
                                                                  GAYA.get("variasi", "auto"))
    if mode_v not in ("bervariasi", "konsisten", "klasik"):
        mode_v = "bervariasi"
    S["mode_variasi"] = mode_v
    tampilan_var = mode_v == "bervariasi"            # warna, kulit kartu, latar, gaya caption, komposisi
    auto = mode_v in ("bervariasi", "konsisten")     # gerak: animasi masuk, tipografi, transisi
    kartu_tetap = GAYA.get("kartu_konsisten", "terang")
    pal = GAYA.get("palet") or "cerah"
    if pal == "tonal":         # satu keluarga warna dari warna brand: terang, asli, lebih tua, pastel
        a0 = GAYA["aksen"]
        palet = [a0, campur(a0, "#FFFFFF", 0.35), campur(a0, "#000000", 0.18), campur(a0, "#FFFFFF", 0.6)]
    elif isinstance(pal, str):
        palet = list(PALET.get(pal, PALET["cerah"]))
        palet[0] = GAYA["aksen"]          # warna brand user selalu jadi warna pertama
    else:
        palet = list(pal)
    if not tampilan_var:
        palet = [GAYA["aksen"]]
    pk = GAYA.get("pola_kartu") or ["terang"]
    pm = GAYA.get("pola_masuk") or ["naik"]
    pt = GAYA.get("pola_tipo") or ["kata"]
    pr = GAYA.get("pola_rata") or ["tengah"]
    S["palet"] = palet

    def gaya_n(n, g=None):
        g = g or {}
        if not auto:
            return dict(masuk=g.get("masuk", "naik"), tipo=g.get("tipo", "kata"), rata=g.get("rata", "tengah"),
                        fase=0.0)
        return dict(masuk=g.get("masuk") or pm[n % len(pm)], tipo=g.get("tipo") or pt[n % len(pt)],
                    rata=g.get("rata") or (pr[n % len(pr)] if tampilan_var else "tengah"),
                    fase=(n * 2.399) % (2 * math.pi))
    babak = [("layout", i, l[0]) for i, l in enumerate(S["layout"])] + \
            [("adegan", i, A["mulai"]) for i, A in enumerate(S["adegan"])] + \
            [("grafis", id(g), g["mulai"]) for g in S["grafis"]
             if "_adegan" not in g and "_layout" not in g and g["jenis"] not in _TANPA_ZONA]
    babak.sort(key=lambda b: b[2])
    urut = {(b[0], b[1]): n for n, b in enumerate(babak)}

    def pilih(n, warna=None, tema=None):
        return (warna or palet[n % len(palet)]), (tema or (pk[n % len(pk)] if tampilan_var else kartu_tetap))

    def cocok(tema, latar):
        """Kulit kartu yang terbaca di atas latar wadahnya ("video" = layar pembicara / blur)."""
        if latar in ("video", "blur"):
            return tema
        l_ = luminans(latar)
        if l_ > 0.35 and tema == "kaca":
            return "terang"            # kaca gelap transparan butuh latar video, bukan latar polos terang
        if l_ < 0.2 and tema in ("gelap", "kaca"):
            return "gelap_tepi"        # kartu gelap polos tenggelam di latar gelap: beri tepi & sedikit terang
        return tema

    pola_latar = GAYA.get("pola_latar_layout") or ["tint"]
    ptl = GAYA.get("pola_transisi_layout") or ["skala"]
    pta = GAYA.get("pola_transisi_adegan") or ["bentuk"]
    pla = GAYA.get("pola_latar_adegan") or ["bentuk"]
    S["layout_info"] = []
    nl = 0                     # hitungan layout berlatar (blur_latar tidak memakai pola latar)
    for i, (m, sel, mode, tr, opsi) in enumerate(S["layout"]):
        n = urut[("layout", i)]
        aksen, tema = pilih(n, opsi.get("warna"))
        latar = opsi.get("latar") or GAYA["latar_layout"]
        if latar == "auto":
            latar = pola_latar[nl % len(pola_latar)] if tampilan_var else GAYA.get("latar_konsisten", "tint")
        if mode != "blur_latar":
            nl += 1
        if latar == "tint":
            latar = campur(aksen, "#FFFFFF", 0.86)
        elif latar == "gelap":
            latar = GAYA["latar_gelap"]
        if mode == "blur_latar":
            latar = "blur"
        S["layout_info"].append(dict(latar=latar, n=n, ctx=_ctx_dari(aksen, cocok(tema, latar), gaya_n(n)),
                                     transisi=opsi.get("gaya_transisi") or (ptl[(nl - 1) % len(ptl)] if auto else "skala")))
    for i, A in enumerate(S["adegan"]):
        n = urut[("adegan", i)]
        aksen, tema = pilih(n, A.get("warna"))
        lt_ = A.get("latar") or GAYA["latar_adegan"]
        if lt_ == "auto":
            lk_ = GAYA.get("latar_konsisten", "tint")
            lt_ = ["tint", "gelap"][i % 2] if tampilan_var else ("gelap" if lk_ == "blur" else lk_)
        if lt_ == "tint":
            lt_ = campur(aksen, "#FFFFFF", 0.88)
        elif lt_ == "gelap":
            lt_ = GAYA["latar_gelap"]
        A["_latar"] = lt_
        A["_n"] = n
        A["_ctx"] = _ctx_dari(aksen, cocok(tema, lt_), gaya_n(n))
        tr_ = A.get("transisi", "auto")
        A["_transisi"] = (pta[i % len(pta)] if auto else "bentuk") if tr_ == "auto" else tr_
        A["_pola"] = "polos" if A.get("parallax") is False else \
            (A.get("pola") or (pla[i % len(pla)] if tampilan_var else pla[0]))
    hitung = {}
    for g in S["grafis"]:
        # grafis dalam satu wadah berbagi warna & kulit kartu (satu layar = satu aksen), tetapi gerak
        # masuk dan gaya tipografinya tetap berganti per grafis
        if "_adegan" in g:
            key = ("adegan", g["_adegan"])
        elif "_layout" in g:
            key = ("layout", g["_layout"])
        else:
            key = None
        j = hitung.get(key, 0)
        hitung[key] = j + 1
        if g["jenis"] == "kartu_bab" and "_adegan" in g:
            c = S["adegan"][g["_adegan"]]["_ctx"]
            g["_ctx"] = _ctx_dari(c["babak"], "terang", gaya_n(0))
        elif g["jenis"] == "kartu_bab":
            g["_ctx"] = _ctx_dari(palet[(int(g.get("no", 1)) - 1) % len(palet)])
        elif g["jenis"] == "lower_third":
            g["_ctx"] = _ctx_dari(g.get("warna") or palet[0], cocok(g.get("kartu", "terang"), "video"))
        elif key and key[0] == "adegan":
            A = S["adegan"][key[1]]
            c = A["_ctx"]
            g["_ctx"] = _ctx_dari(g.get("warna") or c["babak"], cocok(g.get("kartu") or c["tema"], A["_latar"]),
                                  gaya_n(A["_n"] + j, g))
        elif key:
            L_ = S["layout_info"][key[1]]
            c = L_["ctx"]
            g["_ctx"] = _ctx_dari(g.get("warna") or c["babak"], cocok(g.get("kartu") or c["tema"], L_["latar"]),
                                  gaya_n(L_["n"] + j, g))
        else:
            n = urut[("grafis", id(g))]
            aksen, tema = pilih(n, g.get("warna"), g.get("kartu"))
            g["_ctx"] = _ctx_dari(aksen, cocok(tema, "video"), gaya_n(n, g))
    # caption: warna dan gaya sorot berganti per kalimat
    cap = GAYA["caption"]
    vs = cap.get("variasi_sorot") or ["kotak"]
    kal = 0
    for gr in S["grup"]:
        gr["_aksen"] = palet[kal % len(palet)] if (tampilan_var and cap.get("warna_per_kalimat", True)) \
            else GAYA["aksen"]
        gr["_gaya"] = vs[kal % len(vs)] if tampilan_var else vs[0]
        akhir = gr["kata"][-1]["w"].rstrip("\"')") if gr["kata"] else ""
        if akhir.endswith((".", "?", "!")):
            kal += 1


def laporan_jadwal():
    """Daftar penyesuaian otomatis yang dibuat _ikat_grafis (dibaca oleh cek_transisi.py)."""
    return list(S.get("catatan_jadwal", []))


def wadah_p(t):
    """Progres (0..1) wadah yang sedang aktif: (layout_i, p_layout, adegan_i, p_adegan)."""
    li, pl = None, 0.0
    for i, (m, sel, mode, tr, _) in enumerate(S["layout"]):
        if m <= t < sel:
            li, pl = i, ease_in_out((t - m) / tr) * (1 - ease_in_out((t - (sel - tr)) / tr))
            break
    ai, _, pa = adegan_aktif(t)
    return li, pl, ai, pa


# ------------------------------------------------------------------ kamera virtual
def track(t, kf, awal):
    v = awal
    for t0, d, tgt, e in kf:
        if t < t0:
            break
        if d <= 0 or t >= t0 + d:
            v = tgt
        else:
            v = v + (tgt - v) * EASE.get(e, ease_in_out)((t - t0) / d)
    return v


def wajah_di(t):
    a = S["wajah"]
    if a is None:
        return 0.5, (0.36 if S["Hs"] > S["Ws"] else 0.40), 0.3, 0.2
    return tuple(float(np.interp(t, a[:, 0], a[:, c])) for c in range(1, 5))


def kamera(t):
    z = track(t, S["zk"], 1.0)
    ox = track(t, S["oxk"], 0.0)
    oy = track(t, S["oyk"], 0.0)
    rot = track(t, S["rk"], 0.0)
    blur = 0.0
    for t0, d, kuat, i in S["shake"]:
        if t0 <= t < t0 + d:
            p = (t - t0) / d
            amp = 0.012 * kuat * (1 - p) ** 2
            ox += amp * (0.6 * math.sin(2 * math.pi * 13 * t + i * 1.7) + 0.4 * math.sin(2 * math.pi * 23 * t + i))
            oy += amp * (0.6 * math.sin(2 * math.pi * 11 * t + i * 2.3) + 0.4 * math.sin(2 * math.pi * 19 * t + i))
            rot += 0.8 * kuat * (1 - p) ** 2 * math.sin(2 * math.pi * 9 * t + i)
    arah = 1
    for t0, d, ar in S["whip"]:
        if t0 <= t < t0 + d:
            p = (t - t0) / d
            bell = math.sin(math.pi * p)
            z += 0.10 * bell
            ox += ar * 0.03 * math.sin(2 * math.pi * p)
            blur = max(blur, bell ** 1.5)
            arah = ar
    z = clamp(z, 1.0, S["maks_zoom"])
    return z, ox, oy, rot, blur, arah


def terapkan_kamera(src, t, W, H):
    """Kembalikan (frame kamera HxWx3, fungsi peta titik sumber->output, skala total)."""
    Hs, Ws = src.shape[:2]
    b = max(W / Ws, H / Hs)
    if b < 0.95:  # sumber jauh lebih besar dari output: perkecil dulu dengan INTER_AREA (anti-aliasing)
        src = px_resize(src, (int(round(Ws * b)), int(round(Hs * b))))
        Hs, Ws = src.shape[:2]
        b = max(W / Ws, H / Hs)
    z, ox, oy, rot, blur, arah = kamera(t)
    th = math.radians(rot)
    cover = 1 + abs(math.sin(th)) * max(W, H) / min(W, H) if rot else 1.0
    Sk = b * z * cover
    fx, fy, fw, fh = wajah_di(t)
    fx, fy = fx * Ws, fy * Hs
    cx, cy = Ws / 2, Hs / 2
    if GAYA["kamera"]["ikuti_wajah"]:
        uy = GAYA["kamera"]["posisi_wajah_y"]
        cx, cy = fx, fy - (uy - 0.5) * H / Sk
    cx += ox * W / Sk
    cy += oy * H / Sk
    hw, hh = W / (2 * Sk), H / (2 * Sk)
    cx = Ws / 2 if hw >= Ws / 2 else clamp(cx, hw, Ws - hw)
    cy = Hs / 2 if hh >= Hs / 2 else clamp(cy, hh, Hs - hh)
    c, s = math.cos(th) * Sk, math.sin(th) * Sk
    M = np.array([[c, -s, W / 2 - (c * cx - s * cy)], [s, c, H / 2 - (s * cx + c * cy)]], dtype=np.float32)
    out = px_affine(src, M, W, H, Sk > 1.01)
    if blur > 0.05:
        out = px_blur_datar(out, int(0.08 * W * blur) | 1)

    def peta(px, py):
        return M[0, 0] * px + M[0, 1] * py + M[0, 2], M[1, 0] * px + M[1, 1] * py + M[1, 2]

    wx, wy = peta(fx, fy)
    S["wajah_out"] = (wx, wy, fw * Ws * Sk, fh * Hs * Sk)
    return out


# ------------------------------------------------------------------ layout
def _layout_def(mode, W, H):
    """Rect kartu pembicara, area grafis, dan anchor caption (x, y, lebar maks) dalam piksel."""
    P = lambda x0, y0, x1, y1: (int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))
    if mode == "split_atas":
        return dict(kartu=P(0.06, 0.07, 0.94, 0.47), area=P(0.06, 0.56, 0.94, 0.80),
                    caption=(0.5 * W, 0.515 * H, 0.86 * W))
    if mode == "kartu_kanan":
        return dict(kartu=P(0.52, 0.10, 0.96, 0.90), area=P(0.04, 0.12, 0.48, 0.74),
                    caption=(0.26 * W, 0.86 * H, 0.44 * W))
    if mode == "kartu_kiri":
        return dict(kartu=P(0.04, 0.10, 0.48, 0.90), area=P(0.52, 0.12, 0.96, 0.74),
                    caption=(0.74 * W, 0.86 * H, 0.44 * W))
    if mode == "blur_latar":
        return dict(kartu=None, area=P(0.08, 0.22, 0.92, 0.70) if H > W else P(0.12, 0.15, 0.88, 0.72),
                    caption=(0.5 * W, (0.78 if H > W else 0.86) * H, 0.80 * W))
    raise ValueError(f"mode layout tidak dikenal: {mode}")


def layout_aktif(t):
    for i, (m, sel, mode, tr, _) in enumerate(S["layout"]):
        if m <= t < sel:
            p = ease_in_out((t - m) / tr) * (1 - ease_in_out((t - (sel - tr)) / tr))
            return mode, p, i
    return None, 0.0, None


def _blur_cepat(arr, kuat=0.04):
    H, W = arr.shape[:2]
    kecil = px_resize(arr, (max(8, W // 8), max(8, H // 8)))
    r = max(3, int(min(W, H) * kuat / 8) | 1)
    kecil = px_gauss(kecil, r)
    return px_resize(kecil, (W, H), halus=True)


def terapkan_layout(frame, t, W, H):
    mode, p, li = layout_aktif(t)
    if not mode or p <= 0.001:
        return Image.fromarray(frame), None
    L = dict(_layout_def(mode, W, H))
    L["i"] = li
    L["latar"] = "blur" if mode == "blur_latar" else S["layout_info"][li]["latar"]
    if mode == "blur_latar":
        bg = _blur_cepat(frame)
        bg = (bg.astype(np.float32) * 0.45).astype(np.uint8)
        out = (frame.astype(np.float32) * (1 - p) + bg.astype(np.float32) * p).astype(np.uint8)
        return Image.fromarray(out), (mode, p, L)
    # latar
    if L["latar"] == "blur":
        bg = (_blur_cepat(frame).astype(np.float32) * 0.55).astype(np.uint8)
    else:
        bg = np.empty_like(frame)
        bg[:] = rgb(L["latar"])
    # variasi transisi layout (berputar per layout, lihat GAYA["pola_transisi_layout"]):
    #   skala  kartu pembicara mengecil mulus ke slotnya (klasik)
    #   pantul kartu sedikit melewati ukuran akhirnya lalu memantul kembali (energik)
    #   tirai  latar baru naik dari bawah seperti tirai dengan garis aksen di tepinya, kartu mengecil bersamaan
    gaya_tr = S["layout_info"][li].get("transisi", "skala")
    m_, sel_, _, tr_, _ = S["layout"][li]
    u_ = clamp((t - m_) / tr_)
    v_ = clamp((t - (sel_ - tr_)) / tr_)
    pg = p
    if gaya_tr == "pantul":
        pg = (overshoot(u_, 1.3) if u_ < 1 else 1.0) * (1 - ease_in_out(v_))
    if gaya_tr == "tirai" and p < 0.999:
        q = ease_in_out(u_) if v_ <= 0 else 1 - ease_in_out(v_)
        garis_y = int(H * (1 - q))
        bg = bg.copy()
        bg[:garis_y] = frame[:garis_y]
        img = Image.fromarray(bg)
        if 0 < garis_y < H:
            tb = max(3, int(H * 0.006))
            ImageDraw.Draw(img).rectangle([0, garis_y - tb, W, garis_y], fill=rgb(S["layout_info"][li]["ctx"]["babak"]))
    else:
        img = Image.fromarray(bg)
    p = pg
    # rect tujuan diinterpolasi dari layar penuh ke kartu
    kx0, ky0, kx1, ky1 = L["kartu"]
    dx0, dy0 = kx0 * p, ky0 * p
    dx1, dy1 = W + (kx1 - W) * p, H + (ky1 - H) * p
    dw, dh = max(2, int(dx1 - dx0)), max(2, int(dy1 - dy0))
    asp = dw / dh
    # crop sumber dengan rasio sama, berpusat ke wajah saat p naik
    ch_t = min(H, W / asp)
    ch = H + (ch_t - H) * p
    cw = ch * asp
    if cw > W:
        cw, ch = W, W / asp
    wx, wy, _, _ = S.get("wajah_out", (W / 2, H / 2, 0, 0))
    ccx = W / 2 + (wx - W / 2) * p
    ccy = H / 2 + (wy - H / 2) * p
    ccx = clamp(ccx, cw / 2, W - cw / 2)
    ccy = clamp(ccy, ch / 2, H - ch / 2)
    crop = frame[int(ccy - ch / 2):int(ccy - ch / 2) + int(ch), int(ccx - cw / 2):int(ccx - cw / 2) + int(cw)]
    kartu = Image.fromarray(px_resize(crop, (dw, dh)))
    r = int(GAYA["sudut"] * min(W, H) * p)
    mask = Image.new("L", (dw, dh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, dw - 1, dh - 1], radius=r, fill=255)
    if p > 0.05:  # bayangan lembut
        sh = Image.new("L", (W, H), 0)
        off = int(0.012 * min(W, H))
        ImageDraw.Draw(sh).rounded_rectangle([dx0, dy0 + off, dx1, dy1 + off], radius=r, fill=int(90 * p))
        sh = sh.filter(ImageFilter.GaussianBlur(0.02 * min(W, H)))
        img.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), sh)
    img.paste(kartu, (int(dx0), int(dy0)), mask)
    p = clamp(p) if gaya_tr != "pantul" else layout_aktif(t)[1]
    return img, (mode, p, L)


# ------------------------------------------------------------------ area grafis
def latar_terang(lay):
    """True kalau grafis/caption berada di atas latar polos terang (layout polos atau adegan terang)."""
    if not lay or lay[1] <= 0.5:
        return False
    if lay[0] == "adegan":
        return S.get("_adegan_terang", True)
    latar = lay[2].get("latar", "blur")
    return lay[0] != "blur_latar" and latar != "blur" and luminans(latar) > 0.35


def area_grafis(t, lay, W, H, g):
    if "area" in g:
        x0, y0, x1, y1 = g["area"]
        return int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)
    if "_adegan" in g:
        return _adegan_def(W, H)["area"]
    if "_layout" in g:
        # selalu area layout-nya sendiri, berapa pun progres transisinya (tidak pernah pindah ke area bebas)
        return _layout_def(S["layout"][g["_layout"]][2], W, H)["area"]
    if lay and lay[1] > 0.5:
        return lay[2]["area"]
    # area bebas dihitung SEKALI per grafis dari posisi wajah saat grafis mulai, dengan asumsi zoom
    # punch-in terbesar. Kalau dihitung per frame, grafis ikut meloncat setiap kali kamera punch-in.
    if "_area" not in g:
        fx, fy, fw, fh = wajah_di(g["mulai"])
        b = max(W / S["Ws"], H / S["Hs"])
        z = min(S["maks_zoom"], 1.15)
        tinggi_wajah = fh * S["Hs"] * b * z
        wy = GAYA["kamera"]["posisi_wajah_y"] * H if GAYA["kamera"]["ikuti_wajah"] else fy * H
        if S["potret"]:
            # kalau indikator progres bab aktif, area mulai di bawahnya supaya tidak tertimpa garis progres
            y_atas = 0.145 if _progres_aktif() else 0.08
            atas = (int(0.06 * W), int(y_atas * H), int(0.94 * W), int(max((y_atas + 0.12) * H,
                                                                            wy - tinggi_wajah * 0.75)))
            g["_area"] = atas if atas[3] - atas[1] >= 0.12 * H else \
                (int(0.06 * W), int(y_atas * H), int(0.94 * W), int((y_atas + 0.18) * H))
        elif fx < 0.5:
            g["_area"] = (int(0.54 * W), int(0.12 * H), int(0.95 * W), int(0.70 * H))
        else:
            g["_area"] = (int(0.05 * W), int(0.12 * H), int(0.46 * W), int(0.70 * H))
    return g["_area"]


def kartu_rgba(w, h, alpha=None):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    r = int(GAYA["sudut"] * min(S["W"], S["H"]))
    c = _ctx()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=rgba(KC(), KA() if alpha is None else alpha))
    if c.get("tepi"):          # kulit kaca: garis tepi tipis + kilap halus di bagian atas
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, outline=c["tepi"], width=max(2, int(S["H"] * 0.0012)))
        d.rounded_rectangle([int(r * 0.6), 2, w - int(r * 0.6), max(4, int(h * 0.04))], radius=int(r * 0.3),
                            fill=(255, 255, 255, 26))
    return im


def _warna_sapu():
    c = _ctx()
    return GAYA["teks_gelap"] if c["tema"] == "aksen" else c["babak"]


def tempel(lapis, im, x, y, k, skala_awal=0.92, geser=(0, 0.04), gaya=None):
    """Tempel sprite RGBA dengan animasi masuk/keluar. k: 0 (tak tampak) .. 1 (penuh), naik saat masuk dan
    turun saat keluar. Gaya diambil dari babak (ctx["masuk"]) kecuali diberi eksplisit:
      naik  skala + fade + geser naik (klasik)       sapu  blok aksen menyapu lalu membuka kartu (signature)
      pop   membesar dari 50% dengan pantulan          mask  isi naik dari balik tepi bawahnya sendiri
      geser masuk dari samping dengan motion blur      fokus dari blur ke tajam sambil sedikit mengecil
      tetap perilaku klasik dengan skala_awal/geser dari pemanggil (untuk lencana kecil, VS, pusat peta)"""
    if k <= 0.003:
        return
    gaya = gaya or _ctx().get("masuk", "naik")
    w, h = im.size
    H, W = S["H"], S["W"]
    if gaya == "sapu" and w * h > 0.25 * W * H:
        gaya = "mask"          # blok sapuan seluas kartu besar terasa seperti kilatan; pakai reveal mask
    if k >= 0.999 or gaya in ("naik", "tetap"):
        if gaya == "naik" and k < 0.999:
            skala_awal, geser = 0.92, (0, 0.04)
        s = skala_awal + (1 - skala_awal) * overshoot(k) if k < 1 else 1.0
        im2 = im
        s = max(0.05, s)
        if abs(s - 1) > 0.002:
            im2 = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)
        im2 = _alfa(im2, k) if k < 1 else im2
        px = int(x + (w - im2.size[0]) / 2 + geser[0] * H * (1 - k))
        py = int(y + (h - im2.size[1]) / 2 + geser[1] * H * (1 - k))
        lapis.alpha_composite(im2, (max(-im2.size[0] + 1, px), max(-im2.size[1] + 1, py)))
        return
    if gaya == "sapu":
        warna = rgba(_warna_sapu())
        r = int(GAYA["sudut"] * min(W, H) * 0.6)
        if k < 0.5:
            e = ease_in_out(k / 0.5)
            bw = int(w * e)
            if bw > 2:
                blok = Image.new("RGBA", (bw, h), (0, 0, 0, 0))
                ImageDraw.Draw(blok).rounded_rectangle([0, 0, bw - 1, h - 1], radius=r, fill=warna)
                lapis.alpha_composite(blok, (int(x), int(y)))
        else:
            e = ease_in_out((k - 0.5) / 0.5)
            lapis.alpha_composite(im, (int(x), int(y)))
            x0 = int(w * e)
            if w - x0 > 2:
                blok = Image.new("RGBA", (w - x0, h), (0, 0, 0, 0))
                ImageDraw.Draw(blok).rounded_rectangle([0, 0, w - x0 - 1, h - 1], radius=r, fill=warna)
                lapis.alpha_composite(blok, (int(x) + x0, int(y)))
        return
    if gaya == "pop":
        s = clamp(0.5 + 0.5 * overshoot(k, 2.4), 0.05, 1.12)
        im2 = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)
        im2 = _alfa(im2, clamp(k * 2.5))
        lapis.alpha_composite(im2, (int(x + (w - im2.width) / 2), int(y + (h - im2.height) / 2)))
        return
    if gaya == "mask":
        e = ease_out(k)
        dy = int((1 - e) * h * 0.92)
        kotak = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        kotak.alpha_composite(im.crop((0, 0, w, h - dy)) if h - dy > 0 else im.crop((0, 0, w, 1)), (0, dy))
        lapis.alpha_composite(_alfa(kotak, clamp(k * 3)), (int(x), int(y)))
        return
    if gaya == "geser":
        e = ease_out(k)
        arah = 1 if math.sin(_ctx().get("fase", 0.0)) >= 0 else -1
        dx = (1 - e) * 0.10 * W * arah
        im2 = im
        blur = int((1 - e) * 0.05 * W)
        if blur >= 3:
            arr = px_blur_datar(np.array(im), blur | 1)
            im2 = Image.fromarray(arr, "RGBA")
        lapis.alpha_composite(_alfa(im2, clamp(k * 1.6)), (int(x - dx), int(y)))
        return
    if gaya == "fokus":
        s = 1.0 + 0.05 * (1 - ease_out(k))
        im2 = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR) if s > 1.002 else im
        rad = (1 - ease_out(k)) * 0.012 * H
        if rad > 0.6:
            im2 = im2.filter(ImageFilter.GaussianBlur(rad))
        lapis.alpha_composite(_alfa(im2, clamp(k * 1.4)), (int(x + (w - im2.width) / 2), int(y + (h - im2.height) / 2)))
        return
    tempel(lapis, im, x, y, k, skala_awal, geser, gaya="tetap")


# ------------------------------------------------------------------ grafis per jenis
def g_lower_third(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    k = masuk_keluar(lt, dur, 0.6, 0.35)
    u = H * (0.030 if S["potret"] else 0.042)
    fn, fp = font(u * 1.25), font(u * 0.85, False)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(max(d0.textlength(g["nama"], font=fn), d0.textlength(g.get("peran", ""), font=fp)) + u * 2.2)
    h = int(u * 3.6)
    x = int(0.06 * W)
    y = int(0.15 * H) if S["potret"] else int(0.68 * H)
    im = kartu_rgba(w, h)
    dd = ImageDraw.Draw(im)
    dd.rectangle([0, 0, int(u * 0.35), h], fill=rgba(AK()))
    dd.text((u * 1.0, h * 0.40), g["nama"], font=fn, fill=rgba(TK()), anchor="lm")
    dd.text((u * 1.0, h * 0.74), g.get("peran", ""), font=fp, fill=rgba(TL()), anchor="lm")
    # reveal dengan mask dari kiri
    lebar = int(w * ease_out(lt / 0.55) * (1 - ease_in_out((lt - (dur - 0.35)) / 0.35)))
    if lebar <= 2:
        return
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rectangle([0, 0, lebar, h], fill=255)
    a = Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(m)))
    im.putalpha(a)
    lapis.alpha_composite(im, (x, y))


def _kata_kinetik(teks, sorot, maks_w, ukuran, lt, gelap, kata_t=None, gaya=None, rata=None):
    """Tipografi kinetik. Gaya (default dari babak, ctx["tipo"]):
      kata   tiap kata naik dengan overshoot saat diucapkan (klasik)
      mask   tiap BARIS naik dari balik garis bawahnya sendiri (reveal mask editorial)
      huruf  huruf muncul berurutan dengan sedikit naik, kotak sorot tumbuh mengikuti huruf
      skala  kata "dibanting" dari 160% ke ukuran normal; kotak sorot menyapu setelah kata mendarat
    rata: "tengah" atau "kiri" (kiri = komposisi asimetris dengan garis aksen vertikal yang tumbuh)."""
    c = _ctx()
    gaya = gaya or c.get("tipo", "kata")
    rata = rata or c.get("rata", "tengah")
    B, TB = c["babak"], teks_di(c["babak"])
    f = font(ukuran, "judul")
    maks_w = maks_w - (ukuran * 0.7 if rata == "kiri" else 0)
    baris = bungkus(teks, f, maks_w)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    lh = ukuran * 1.18
    ox = int(ukuran * 0.55) if rata == "kiri" else 0          # ruang garis aksen
    w = int(max(d0.textlength(b, font=f) for b in baris) + ukuran * 0.6) + ox
    h = int(lh * len(baris) + ukuran * 0.4)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    words = teks.split()
    kt = kata_t or [i * 0.12 for i in range(len(words))]
    warna = GAYA["teks_gelap"] if gelap else GAYA["teks_terang"]
    stroke = 0 if gelap else max(2, int(ukuran * 0.06))
    sf = rgba("#000000", 0.85)
    if rata == "kiri":   # signature: garis aksen vertikal tumbuh dari atas
        gb = ease_out(lt / 0.45)
        if gb > 0:
            dd.rounded_rectangle([0, ukuran * 0.15, int(ukuran * 0.16), ukuran * 0.15 + (h - ukuran * 0.3) * gb],
                                 radius=int(ukuran * 0.08), fill=rgba(B))
    idx = 0
    for bi, b in enumerate(baris):
        bw = d0.textlength(b, font=f)
        x_awal = ox + ukuran * 0.3 if rata == "kiri" else (w - bw) / 2
        y = ukuran * 0.2 + bi * lh + lh / 2
        kata_b = b.split()
        t_baris = kt[min(idx, len(kt) - 1)]
        if gaya == "mask":
            e = ease_out((lt - t_baris) / 0.42)
            if e > 0:
                line = Image.new("RGBA", (w, int(lh) + 2), (0, 0, 0, 0))
                dl = ImageDraw.Draw(line)
                x = x_awal
                yl = lh / 2
                for wd in kata_b:
                    ww = d0.textlength(wd, font=f)
                    if wd.lower().strip(".,!?") in sorot:
                        ks = ease_out((lt - t_baris - 0.25) / 0.3)
                        if ks > 0:
                            dl.rounded_rectangle([x - ukuran * 0.08, yl - lh * 0.46, x + ww * ks + ukuran * 0.08,
                                                  yl + lh * 0.42], radius=int(ukuran * 0.12), fill=rgba(B))
                        dl.text((x, yl), wd, font=f, fill=rgba(TB if ks > 0.5 else warna), anchor="lm",
                                stroke_width=0 if ks > 0.5 else stroke, stroke_fill=sf)
                    else:
                        dl.text((x, yl), wd, font=f, fill=rgba(warna), anchor="lm", stroke_width=stroke,
                                stroke_fill=sf)
                    x += d0.textlength(wd + " ", font=f)
                dy = int((1 - e) * lh)
                vis = line.crop((0, 0, w, max(1, line.height - dy)))
                im.alpha_composite(vis, (0, int(y - lh / 2) + dy))
            idx += len(kata_b)
            continue
        x = x_awal
        for wd in kata_b:
            t0 = kt[min(idx, len(kt) - 1)]
            ww = d0.textlength(wd, font=f)
            disorot = wd.lower().strip(".,!?") in sorot
            if gaya == "huruf":
                n = max(1, len(wd))
                maju = clamp((lt - t0) / max(0.18, 0.035 * n + 0.12))
                if maju > 0:
                    if disorot:
                        dd.rounded_rectangle([x - ukuran * 0.08, y - lh * 0.46, x + ww * maju + ukuran * 0.08,
                                              y + lh * 0.42], radius=int(ukuran * 0.12), fill=rgba(B))
                    cx_ = x
                    for ci, ch in enumerate(wd):
                        kc = clamp((lt - t0 - ci * 0.035) / 0.14)
                        if kc > 0:
                            dd.text((cx_, y + (1 - kc) * ukuran * 0.22), ch, font=f,
                                    fill=rgba(TB if disorot else warna, kc), anchor="lm",
                                    stroke_width=0 if disorot else stroke, stroke_fill=rgba("#000000", 0.85 * kc))
                        cx_ += d0.textlength(ch, font=f)
            elif gaya == "skala":
                k = clamp((lt - t0) / 0.26)
                if k > 0:
                    sk = 1.0 + 0.6 * (1 - ease_out(k))
                    if disorot:
                        ks = ease_out((lt - t0 - 0.2) / 0.25)
                        if ks > 0:
                            dd.rounded_rectangle([x - ukuran * 0.08, y - lh * 0.46, x + ww * ks + ukuran * 0.08,
                                                  y + lh * 0.42], radius=int(ukuran * 0.12), fill=rgba(B))
                        wc, st_ = (TB, 0) if ks > 0.5 else (warna, stroke)
                    else:
                        wc, st_ = warna, stroke
                    sp = sprite_kata(wd, ukuran, wc, st_, jenis="judul")
                    if sk > 1.003:
                        sp = sp.resize((int(sp.width * sk), int(sp.height * sk)), Image.BILINEAR)
                    sp = _alfa(sp, ease_out(k))
                    pad = int(ukuran * 0.22)
                    im.alpha_composite(sp, (int(x - pad - (sp.width - (ww + 2 * pad)) / 2), int(y - sp.height / 2)))
            else:   # kata
                k = clamp(overshoot((lt - t0) / 0.35), 0, 1.2)
                if k > 0:
                    if disorot:
                        dd.rounded_rectangle([x - ukuran * 0.08, y - lh * 0.46, x + ww * clamp(k) + ukuran * 0.08,
                                              y + lh * 0.42], radius=int(ukuran * 0.12), fill=rgba(B))
                        dd.text((x, y + (1 - clamp(k)) * ukuran * 0.3), wd, font=f, fill=rgba(TB, k), anchor="lm")
                    else:
                        dd.text((x, y + (1 - clamp(k)) * ukuran * 0.3), wd, font=f, fill=rgba(warna, k),
                                anchor="lm", stroke_width=stroke, stroke_fill=rgba("#000000", 0.85 * k))
            x += d0.textlength(wd + " ", font=f)
            idx += 1
    return im


def _tempel_kinetik(lapis, im, ar, k):
    x0, y0, x1, y1 = ar
    if k < 1:
        im = _alfa(im, k)
    x = x0 if _ctx().get("rata") == "kiri" else (x0 + x1 - im.width) / 2
    lapis.alpha_composite(im, (int(x), int(max(y0, (y0 + y1 - im.height) / 2))))


def g_kata_kunci(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    x0, y0, x1, y1 = ar
    ukuran = min((y1 - y0) * 0.30, H * (0.065 if S["potret"] else 0.08)) * GAYA.get("skala_judul", 1.0)
    sor = {s.lower() for s in g.get("sorot", [])}
    im = _kata_kinetik(g["teks"], sor, (x1 - x0), ukuran, lt, gelap, g.get("kata_t"))
    _tempel_kinetik(lapis, im, ar, 1 - ease_in_out((lt - (dur - GAYA["keluar"])) / GAYA["keluar"]))


def g_angka(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    k = masuk_keluar(lt, dur)
    x0, y0, x1, y1 = ar
    ah = y1 - y0
    nilai = float(g["nilai"])
    p = ease_out((lt - 0.15) / 1.4)
    des = int(g.get("desimal", 0))
    sv = f"{nilai * p:,.{des}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    s = f"{g.get('awalan', '')}{sv}{g.get('akhiran', '')}"
    fa = font(ah * 0.42, "judul")
    fl = font(ah * 0.12, False)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    full = f"{g.get('awalan', '')}{nilai:,.{des}f}{g.get('akhiran', '')}"
    wa = d0.textlength(full, font=fa)
    lab = bungkus(g.get("label", ""), fl, max(ah * 1.4, wa))
    w = int(max(wa, max([d0.textlength(b, font=fl) for b in lab] or [0])) + ah * 0.3)
    h = int(ah * 0.55 + len(lab) * ah * 0.15 + ah * 0.18)
    im = kartu_rgba(w, h)
    dd = ImageDraw.Draw(im)
    dd.rectangle([ah * 0.15, ah * 0.08, ah * 0.15 + ah * 0.5 * ease_out((lt - 0.2) / 0.6), ah * 0.105],
                 fill=rgba(AK()))
    dd.text((w / 2, ah * 0.36), s, font=fa, fill=rgba(TK()), anchor="mm")
    for i, b in enumerate(lab):
        dd.text((w / 2, ah * 0.66 + i * ah * 0.15), b, font=fl, fill=rgba(TL()), anchor="mm")
    tempel(lapis, im, (x0 + x1 - w) / 2, max(y0, (y0 + y1 - h) / 2), k)


def g_poin(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    k = masuk_keluar(lt, dur)
    x0, y0, x1, y1 = ar
    poin = g.get("poin", [])
    n = max(1, len(poin))
    ah, aw = y1 - y0, x1 - x0
    u = min(ah / (n * 1.6 + 1.8), H * 0.045)
    fj, fp = font(u * 1.15), font(u, False)
    pt = g.get("poin_t") or [0.5 + i * max(0.4, (dur - 1.2) / n) for i in range(n)]
    h = int(u * (2.0 + n * 1.6))
    im = kartu_rgba(int(aw), h)
    dd = ImageDraw.Draw(im)
    fj = font_muat(g.get("judul", ""), aw - u * 1.8, u * 1.15, "judul")
    fp = min((font_muat(s, aw - u * 3.6, u, False) for s in poin), key=lambda f_: f_.size, default=fp)
    dd.text((u * 0.9, u * 1.05), g.get("judul", ""), font=fj, fill=rgba(TK()), anchor="lm")
    for i, s in enumerate(poin):
        kp = ease_out((lt - pt[i]) / 0.4)
        if kp <= 0:
            continue
        y = u * (2.4 + i * 1.6)
        r = u * 0.55
        cx = u * 0.9 + r
        dd.ellipse([cx - r * kp, y - r * kp, cx + r * kp, y + r * kp], fill=rgba(AK()))
        dd.text((cx, y), str(i + 1), font=font(u * 0.75), fill=rgba(TA(), kp), anchor="mm")
        dd.text((cx + r * 1.8 + (1 - kp) * u, y), s, font=fp, fill=rgba(TK(), kp), anchor="lm")
    tempel(lapis, im, x0, max(y0, (y0 + y1 - h) / 2), k)


def g_istilah(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    k = masuk_keluar(lt, dur)
    x0, y0, x1, y1 = ar
    aw = x1 - x0
    u = min((y1 - y0) / 5.5, H * 0.045)
    fi, fa = font_muat(g["istilah"], aw - u * 2.2, u * 1.4, "judul"), font(u * 0.95, False)
    arti = bungkus(g.get("arti", ""), fa, aw - u * 2.4)
    h = int(u * (2.6 + len(arti) * 1.3))
    im = kartu_rgba(int(aw), h)
    dd = ImageDraw.Draw(im)
    dd.rectangle([0, 0, int(u * 0.3), h], fill=rgba(AK()))
    dd.text((u * 1.1, u * 1.3), g["istilah"], font=fi, fill=rgba(TK()), anchor="lm")
    for i, b in enumerate(arti):
        ka = ease_out((lt - 0.35 - i * 0.12) / 0.4)
        dd.text((u * 1.1, u * (2.7 + i * 1.3)), b, font=fa, fill=rgba(TL(), ka), anchor="lm")
    tempel(lapis, im, x0, max(y0, (y0 + y1 - h) / 2), k)


def g_perbandingan(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    x0, y0, x1, y1 = ar
    aw, ah = x1 - x0, y1 - y0
    gap = aw * 0.06
    cw = int((aw - gap) / 2)
    u = min(ah / 6, H * (0.045 if S["potret"] else 0.055))
    for j, sisi in enumerate(("kiri", "kanan")):
        dsis = g.get(sisi, {})
        kk = masuk_keluar(lt - j * 0.2, dur - j * 0.2)
        items = dsis.get("poin", [])
        h = int(u * (2.4 + len(items) * 1.4))
        im = kartu_rgba(cw, h)
        dd = ImageDraw.Draw(im)
        dd.rectangle([0, 0, cw, int(u * 0.25)], fill=rgba(AK() if j else TL()))
        dd.text((cw / 2, u * 1.25), dsis.get("judul", ""), font=font_muat(dsis.get("judul", ""), cw - u, u * 1.15, "judul"),
                fill=rgba(TK()),
                anchor="mm")
        # lebar teks menyisakan ruang untuk lingkaran VS di tengah
        fpo = min((font_muat(s, cw - u * 2.6, u * 0.9, False) for s in items), key=lambda f_: f_.size,
                  default=font(u * 0.9, False))
        for i, s in enumerate(items):
            dd.text((cw / 2, u * (2.6 + i * 1.4)), s, font=fpo, fill=rgba(TL()), anchor="mm")
        tempel(lapis, im, x0 + j * (cw + gap), max(y0, (y0 + y1 - h) / 2), kk, geser=(0.03 * (1 if j else -1), 0))
    kv = masuk_keluar(lt - 0.35, dur - 0.35)
    if kv > 0:
        r = int(u * 1.1)
        v = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
        dv = ImageDraw.Draw(v)
        dv.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=rgba(TK()))
        dv.text((r, r), "VS", font=font(u * 0.9), fill=rgba(AK()), anchor="mm")
        tempel(lapis, v, (x0 + x1) / 2 - r, (y0 + y1) / 2 - r, kv, skala_awal=0.3, geser=(0, 0), gaya="tetap")


def g_gambar(lapis, t, g, ar, W, H, gelap):
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    src = S["gambar"][g["file"]]
    if g.get("gaya") == "penuh":
        x0, y0, x1, y1 = 0, 0, W, H
        k = masuk_keluar(lt, dur, 0.35, 0.35)
    else:
        x0, y0, x1, y1 = ar
        k = masuk_keluar(lt, dur)
    aw, ah = int(x1 - x0), int(y1 - y0)
    # cover + Ken Burns pelan (zoom 1.00 -> 1.06 sepanjang tampil)
    z = 1.0 + 0.06 * clamp(lt / max(dur, 0.1))
    sc = max(aw / src.width, ah / src.height) * z
    rw, rh = int(src.width * sc), int(src.height * sc)
    im = src.resize((rw, rh), Image.BILINEAR).crop(((rw - aw) // 2, (rh - ah) // 2,
                                                    (rw - aw) // 2 + aw, (rh - ah) // 2 + ah)).convert("RGBA")
    if g.get("gaya") == "penuh":
        im.putalpha(int(255 * clamp(k)))
        lapis.alpha_composite(im, (0, 0))
        return
    r = int(GAYA["sudut"] * min(W, H))
    m = Image.new("L", (aw, ah), 0)
    # reveal dengan mask yang tumbuh dari tengah
    rv = ease_out(lt / 0.6)
    ImageDraw.Draw(m).rounded_rectangle([aw / 2 * (1 - rv), 0, aw - aw / 2 * (1 - rv), ah - 1], radius=r, fill=255)
    im.putalpha(m)
    tempel(lapis, im, x0, y0, k, skala_awal=0.97)


def g_pertanyaan(lapis, t, g, ar, W, H, gelap):
    lt = t - g["mulai"]
    x0, y0, x1, y1 = ar
    ukuran = min((y1 - y0) * 0.22, H * (0.07 if S["potret"] else 0.09)) * GAYA.get("skala_judul", 1.0)
    im = _kata_kinetik(g["teks"], {s.lower() for s in g.get("sorot", [])}, x1 - x0, ukuran, lt, gelap,
                       g.get("kata_t"))
    dur = g["selesai"] - g["mulai"]
    _tempel_kinetik(lapis, im, ar, 1 - ease_in_out((lt - (dur - GAYA["keluar"])) / GAYA["keluar"]))


# ------------------------------------------------------------------ ikon vektor (digambar lewat kode)
_IKON = {}
DAFTAR_IKON = ["data", "ai", "grafik", "target", "gear", "orang", "tim", "dokumen", "ide", "uang", "jam",
               "centang", "silang", "kunci", "chat", "awan", "cari", "panah", "bintang", "laptop", "peringatan"]


def ikon(nama, s, warna):
    """Ikon garis sederhana s x s piksel (RGBA). Digambar 4x lalu diperkecil supaya halus."""
    key = (nama, int(s), warna)
    if key in _IKON:
        return _IKON[key]
    N = int(s) * 4
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = rgba(warna)
    lw = max(4, int(N * 0.075))
    m = N * 0.14
    L, R_, T, B = m, N - m, m, N - m
    cx, cy = N / 2, N / 2

    def garis(pts):
        d.line(pts, fill=c, width=lw, joint="curve")
        for p in (pts[0], pts[-1]):
            d.ellipse([p[0] - lw / 2, p[1] - lw / 2, p[0] + lw / 2, p[1] + lw / 2], fill=c)

    if nama == "data":
        for i in range(3):
            y = T + i * (B - T) * 0.33
            d.ellipse([L, y, R_, y + (B - T) * 0.26], outline=c, width=lw)
        d.line([(L, T + (B - T) * 0.13), (L, B - (B - T) * 0.2)], fill=c, width=lw)
        d.line([(R_, T + (B - T) * 0.13), (R_, B - (B - T) * 0.2)], fill=c, width=lw)
    elif nama == "ai":
        q = (R_ - L) * 0.2
        d.rounded_rectangle([L + q, T + q, R_ - q, B - q], radius=int(q * 0.6), outline=c, width=lw)
        d.text((cx, cy), "AI", font=font(N * 0.24), fill=c, anchor="mm")
        for k in range(3):
            o = L + q + (R_ - L - 2 * q) * (k + 0.5) / 3
            for a_, b_ in (((o, T), (o, T + q)), ((o, B - q), (o, B)), ((L, o), (L + q, o)), ((R_ - q, o), (R_, o))):
                d.line([a_, b_], fill=c, width=lw)
    elif nama == "grafik":
        d.line([(L, T), (L, B), (R_, B)], fill=c, width=lw, joint="curve")
        for k, h in enumerate((0.35, 0.6, 0.85)):
            x = L + (R_ - L) * (0.2 + k * 0.27)
            d.rectangle([x, B - (B - T) * h, x + (R_ - L) * 0.16, B - lw], fill=c)
    elif nama == "target":
        for k in (1.0, 0.66, 0.32):
            r = (R_ - L) / 2 * k
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=lw)
        d.ellipse([cx - lw, cy - lw, cx + lw, cy + lw], fill=c)
    elif nama == "gear":
        r1, r2 = (R_ - L) * 0.5, (R_ - L) * 0.36
        pts = []
        for k in range(48):
            a_ = 2 * math.pi * k / 48
            r = r1 if (k // 3) % 2 == 0 else r2
            pts.append((cx + r * math.cos(a_), cy + r * math.sin(a_)))
        d.polygon(pts, outline=c, width=lw)
        r = (R_ - L) * 0.14
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=lw)
    elif nama in ("orang", "tim"):
        def org(x, sk):
            r = (R_ - L) * 0.16 * sk
            d.ellipse([x - r, T + (B - T) * 0.08, x + r, T + (B - T) * 0.08 + 2 * r], outline=c, width=lw)
            w_ = (R_ - L) * 0.34 * sk
            d.arc([x - w_, T + (B - T) * 0.52, x + w_, B + (B - T) * 0.45], 180, 360, fill=c, width=lw)
        if nama == "orang":
            org(cx, 1.0)
        else:
            org(L + (R_ - L) * 0.25, 0.75)
            org(R_ - (R_ - L) * 0.25, 0.75)
            org(cx, 0.95)
    elif nama == "dokumen":
        f_ = (R_ - L) * 0.25
        garis([(L + f_ * 0.5, T), (R_ - f_, T), (R_ - f_ * 0.2, T + f_), (R_ - f_ * 0.2, B), (L + f_ * 0.5, B),
               (L + f_ * 0.5, T)])
        for k in range(3):
            y = T + (B - T) * (0.42 + k * 0.17)
            d.line([(L + f_ * 1.2, y), (R_ - f_ * 0.9, y)], fill=c, width=lw)
    elif nama == "ide":
        r = (R_ - L) * 0.32
        d.arc([cx - r, T, cx + r, T + 2 * r], 140, 400, fill=c, width=lw)
        d.line([(cx - r * 0.55, T + r * 1.75), (cx - r * 0.45, B - (B - T) * 0.2)], fill=c, width=lw)
        d.line([(cx + r * 0.55, T + r * 1.75), (cx + r * 0.45, B - (B - T) * 0.2)], fill=c, width=lw)
        for k in range(2):
            y = B - (B - T) * (0.17 - k * 0.12)
            d.line([(cx - r * 0.45, y), (cx + r * 0.45, y)], fill=c, width=lw)
    elif nama == "uang":
        r = (R_ - L) / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=lw)
        d.text((cx, cy), "Rp", font=font(N * 0.27), fill=c, anchor="mm")
    elif nama == "jam":
        r = (R_ - L) / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=lw)
        garis([(cx, cy - r * 0.6), (cx, cy), (cx + r * 0.45, cy + r * 0.25)])
    elif nama in ("centang", "silang"):
        r = (R_ - L) / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=lw)
        if nama == "centang":
            garis([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)])
        else:
            garis([(cx - r * 0.38, cy - r * 0.38), (cx + r * 0.38, cy + r * 0.38)])
            garis([(cx + r * 0.38, cy - r * 0.38), (cx - r * 0.38, cy + r * 0.38)])
    elif nama == "kunci":
        d.rounded_rectangle([L + (R_ - L) * 0.1, cy, R_ - (R_ - L) * 0.1, B], radius=lw * 2, outline=c, width=lw)
        r = (R_ - L) * 0.26
        d.arc([cx - r, T, cx + r, T + 2 * r], 180, 360, fill=c, width=lw)
        d.line([(cx - r, T + r), (cx - r, cy)], fill=c, width=lw)
        d.line([(cx + r, T + r), (cx + r, cy)], fill=c, width=lw)
        d.ellipse([cx - lw, cy + (B - cy) * 0.4, cx + lw, cy + (B - cy) * 0.4 + 2 * lw], fill=c)
    elif nama == "chat":
        d.rounded_rectangle([L, T + (B - T) * 0.05, R_, B - (B - T) * 0.25], radius=int(N * 0.12), outline=c, width=lw)
        garis([(L + (R_ - L) * 0.25, B - (B - T) * 0.25), (L + (R_ - L) * 0.18, B), (L + (R_ - L) * 0.45,
                                                                                    B - (B - T) * 0.25)])
        for k in range(3):
            x = L + (R_ - L) * (0.3 + k * 0.2)
            d.ellipse([x - lw * 0.8, cy - (B - T) * 0.12 - lw * 0.8, x + lw * 0.8, cy - (B - T) * 0.12 + lw * 0.8],
                      fill=c)
    elif nama == "awan":
        y = cy + (B - T) * 0.12
        d.arc([L, y - (B - T) * 0.3, L + (R_ - L) * 0.45, y + (B - T) * 0.15], 90, 270, fill=c, width=lw)
        d.arc([L + (R_ - L) * 0.15, T + (B - T) * 0.12, R_ - (R_ - L) * 0.2, y + (B - T) * 0.1], 180, 330,
              fill=c, width=lw)
        d.arc([R_ - (R_ - L) * 0.5, y - (B - T) * 0.32, R_, y + (B - T) * 0.15], 270, 90, fill=c, width=lw)
        d.line([(L + (R_ - L) * 0.22, y + (B - T) * 0.15), (R_ - (R_ - L) * 0.25, y + (B - T) * 0.15)], fill=c,
               width=lw)
    elif nama == "cari":
        r = (R_ - L) * 0.32
        d.ellipse([L, T, L + 2 * r, T + 2 * r], outline=c, width=lw)
        garis([(L + 2 * r * 0.85, T + 2 * r * 0.85), (R_, B)])
    elif nama == "panah":
        garis([(L, cy), (R_, cy)])
        garis([(R_ - (R_ - L) * 0.35, cy - (B - T) * 0.32), (R_, cy), (R_ - (R_ - L) * 0.35, cy + (B - T) * 0.32)])
    elif nama == "bintang":
        pts = []
        for k in range(10):
            a_ = -math.pi / 2 + math.pi * k / 5
            r = (R_ - L) / 2 * (1 if k % 2 == 0 else 0.45)
            pts.append((cx + r * math.cos(a_), cy + r * math.sin(a_) + (B - T) * 0.04))
        d.polygon(pts, outline=c, width=lw)
    elif nama == "laptop":
        d.rounded_rectangle([L + (R_ - L) * 0.1, T + (B - T) * 0.1, R_ - (R_ - L) * 0.1, B - (B - T) * 0.25],
                            radius=lw, outline=c, width=lw)
        d.line([(L - (R_ - L) * 0.02, B - (B - T) * 0.12), (R_ + (R_ - L) * 0.02, B - (B - T) * 0.12)], fill=c,
               width=lw)
    elif nama == "peringatan":
        garis([(cx, T), (R_, B), (L, B), (cx, T)])
        d.line([(cx, T + (B - T) * 0.35), (cx, T + (B - T) * 0.68)], fill=c, width=lw)
        d.ellipse([cx - lw * 0.8, B - (B - T) * 0.2, cx + lw * 0.8, B - (B - T) * 0.2 + lw * 1.6], fill=c)
    else:
        d.text((cx, cy), nama[:2].upper(), font=font(N * 0.4), fill=c, anchor="mm")
    im = im.resize((int(s), int(s)), Image.LANCZOS)
    _IKON[key] = im
    return im


def lencana_ikon(nama, s, k=1.0):
    """Ikon gelap di dalam lingkaran aksen, dengan animasi pop (k 0..1)."""
    if k <= 0.01:
        return None
    sk = clamp(overshoot(k), 0, 1.15)
    n = max(4, int(s * sk))
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([0, 0, n - 1, n - 1], fill=rgba(AK()))
    ic = ikon(nama, int(n * 0.62), TA())
    im.alpha_composite(ic, ((n - ic.width) // 2, (n - ic.height) // 2))
    return im


def _panah(dd, p0, p1, w, warna, kepala=True):
    dd.line([p0, p1], fill=warna, width=int(w))
    if kepala:
        a_ = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        h = w * 3.2
        dd.polygon([p1, (p1[0] - h * math.cos(a_ - 0.45), p1[1] - h * math.sin(a_ - 0.45)),
                    (p1[0] - h * math.cos(a_ + 0.45), p1[1] - h * math.sin(a_ + 0.45))], fill=warna)


def _waktu(g, kunci, n, lt0=0.4, jarak=None):
    dur = g["selesai"] - g["mulai"]
    jarak = jarak or max(0.35, (dur - 1.2) / max(1, n))
    return g.get(kunci) or [lt0 + i * jarak for i in range(n)]


def _warna_teks(gelap):
    return GAYA["teks_gelap"] if gelap else GAYA["teks_terang"]


# ------------------------------------------------------------------ grafis baru
def g_ikon(lapis, t, g, ar, W, H, gelap):
    """Satu atau beberapa ikon dengan label, muncul berurutan."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    nama = g["ikon"] if isinstance(g["ikon"], list) else [g["ikon"]]
    label = g.get("label", [""] * len(nama))
    label = label if isinstance(label, list) else [label]
    n = len(nama)
    x0, y0, x1, y1 = ar
    aw, ah = x1 - x0, y1 - y0
    s = min(ah * 0.55, aw / n * 0.6, H * 0.14)
    tt = _waktu(g, "ikon_t", n, 0.0, 0.25)
    ko = 1 - ease_in_out((lt - (dur - GAYA["keluar"])) / GAYA["keluar"])
    fl = font(max(12, s * 0.32))
    for i, nm in enumerate(nama):
        k = clamp((lt - tt[i]) / 0.45) * ko
        b = lencana_ikon(nm, s, k)
        if b is None:
            continue
        cx = x0 + aw * (i + 0.5) / n
        cy = y0 + ah * 0.42
        lapis.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
        if i < len(label) and label[i]:
            kk = ease_out((lt - tt[i] - 0.15) / 0.3) * ko
            if kk > 0:
                f_ = font_muat(label[i], aw / n * 0.95, fl.size)
                sp = sprite_kata(label[i], f_.size, _warna_teks(gelap), 0 if gelap else max(2, int(f_.size * 0.08)))
                if kk < 1:
                    sp = sp.copy()
                    sp.putalpha(sp.getchannel("A").point(lambda v: int(v * kk)))
                lapis.alpha_composite(sp, (int(cx - sp.width / 2), int(cy + s * 0.62)))


def _ukuran_seragam(teks_list, ikon_list, u, maks_w):
    """Ukuran font yang sama untuk semua node: yang terkecil hasil penyesuaian tiap node."""
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    px = int(u)
    for teks, ik in zip(teks_list, ikon_list):
        iw = u * 1.5 if ik else 0
        sejajar = d0.textlength(teks, font=font(u)) + iw + u * 1.3 <= maks_w or not ik
        ruang = (maks_w - iw - u * 1.3) if sejajar else (maks_w - u * 0.8)
        px = min(px, font_muat(teks, ruang, u).size)
    return px


def _node_kartu(teks, ikon_nama, u, maks_w, px=None):
    """Kartu node: ikon di kiri teks kalau muat; kalau sempit, ikon di atas dan teks di bawah."""
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    f = font(u)
    tw = d0.textlength(teks, font=f)
    iw = u * 1.5 if ikon_nama else 0
    if tw + iw + u * 1.3 <= maks_w or not ikon_nama:
        f = font(px) if px else font_muat(teks, maks_w - iw - u * 1.3, u)
        tw = d0.textlength(teks, font=f)
        w = int(min(maks_w, tw + iw + u * 1.3))
        h = int(u * 2.3)
        im = kartu_rgba(w, h)
        dd = ImageDraw.Draw(im)
        dd.rectangle([0, h - int(u * 0.18), w, h], fill=rgba(AK()))
        x = u * 0.65
        if ikon_nama:
            ic = ikon(ikon_nama, int(u * 1.15), TK())
            im.alpha_composite(ic, (int(x), int((h - ic.height) / 2 - u * 0.06)))
            x += u * 1.5
        dd.text((x, h / 2 - u * 0.06), teks, font=f, fill=rgba(TK()), anchor="lm")
        return im
    # susunan bertumpuk untuk kartu sempit
    f = font(px) if px else font_muat(teks, maks_w - u * 0.8, u)
    tw = d0.textlength(teks, font=f)
    w = int(min(maks_w, max(tw + u * 0.9, u * 2.6)))
    h = int(u * 3.7)
    im = kartu_rgba(w, h)
    dd = ImageDraw.Draw(im)
    dd.rectangle([0, h - int(u * 0.18), w, h], fill=rgba(AK()))
    ic = ikon(ikon_nama, int(u * 1.35), TK())
    im.alpha_composite(ic, (int((w - ic.width) / 2), int(u * 0.45)))
    dd.text((w / 2, u * 2.75), teks, font=f, fill=rgba(TK()), anchor="mm")
    return im


def g_diagram(lapis, t, g, ar, W, H, gelap):
    """Diagram alur: node muncul bertahap, panah tergambar dari node sebelumnya."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    node = [n if isinstance(n, dict) else {"teks": n} for n in g["node"]]
    n = len(node)
    x0, y0, x1, y1 = ar
    aw, ah = x1 - x0, y1 - y0
    tt = _waktu(g, "node_t", n)
    ko = 1 - ease_in_out((lt - (dur - GAYA["keluar"])) / GAYA["keluar"])
    mendatar = g.get("arah", "auto") == "mendatar" or (g.get("arah", "auto") == "auto" and aw / ah > 1.6 and n <= 4)
    if mendatar:
        u = min(ah * 0.15, aw / n * 0.17, H * 0.042)
        slot = aw / n
        pos = [(x0 + slot * (i + 0.5), y0 + ah / 2) for i in range(n)]
        maks_w = slot * 0.82
    else:
        u = min(ah / n * 0.30, H * (0.038 if S["potret"] else 0.042))
        slot = ah / n
        pos = [(x0 + aw / 2, y0 + slot * (i + 0.5)) for i in range(n)]
        maks_w = aw * 0.8
    px = _ukuran_seragam([nd["teks"] for nd in node], [nd.get("ikon") for nd in node], u, maks_w)
    kartu = [_node_kartu(nd["teks"], nd.get("ikon"), u, maks_w, px) for nd in node]
    lebar_garis = max(3, u * 0.14)
    dd = ImageDraw.Draw(lapis)
    warna_garis = rgba(_warna_teks(gelap), 0.85 * ko)
    for i in range(1, n):
        p = ease_in_out((lt - (tt[i] - 0.35)) / 0.35)
        if p <= 0:
            continue
        a_, b_ = pos[i - 1], pos[i]
        if mendatar:
            sa = (a_[0] + kartu[i - 1].width / 2 + u * 0.3, a_[1])
            sb = (b_[0] - kartu[i].width / 2 - u * 0.4, b_[1])
        else:
            sa = (a_[0], a_[1] + kartu[i - 1].height / 2 + u * 0.2)
            sb = (b_[0], b_[1] - kartu[i].height / 2 - u * 0.35)
        ujung = (sa[0] + (sb[0] - sa[0]) * p, sa[1] + (sb[1] - sa[1]) * p)
        _panah(dd, sa, ujung, lebar_garis, warna_garis, kepala=p > 0.6)
    for i in range(n):
        k = clamp((lt - tt[i]) / 0.4) * ko
        im = kartu[i]
        tempel(lapis, im, pos[i][0] - im.width / 2, pos[i][1] - im.height / 2, k, geser=(0, 0.02))


def g_timeline(lapis, t, g, ar, W, H, gelap):
    """Timeline/langkah: garis tergambar progresif, titik bernomor dan label muncul saat diucapkan."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    lk = [x if isinstance(x, dict) else {"judul": x} for x in g["langkah"]]
    n = len(lk)
    x0, y0, x1, y1 = ar
    aw, ah = x1 - x0, y1 - y0
    tt = _waktu(g, "langkah_t", n)
    ko = 1 - ease_in_out((lt - (dur - GAYA["keluar"])) / GAYA["keluar"])
    mendatar = aw / ah > 1.6
    warna = _warna_teks(gelap)
    st = 0 if gelap else 3
    judul = g.get("judul")
    if judul:
        kj = ease_out(lt / 0.4) * ko
        fj = font_muat(judul, aw, min(ah * 0.12, H * 0.045), "judul")
        sp = sprite_kata(judul, fj.size, warna, 0 if gelap else max(2, int(fj.size * 0.08)), jenis="judul")
        if kj < 1:
            sp = sp.copy()
            sp.putalpha(sp.getchannel("A").point(lambda v: int(v * kj)))
        lapis.alpha_composite(sp, (int(x0 + (aw - sp.width) / 2) if mendatar else int(x0), int(y0)))
        y0 += fj.size * 1.6
        ah = y1 - y0
    dd = ImageDraw.Draw(lapis)
    if mendatar:
        u = min(ah * 0.13, aw / n * 0.17, H * 0.04)
        ly = y0 + ah * 0.32
        pts = [(x0 + aw * (i + 0.5) / n, ly) for i in range(n)]
    else:
        u = min(ah / n * 0.26, H * 0.035)
        lx = x0 + u * 1.2
        pts = [(lx, y0 + ah * (i + 0.5) / n) for i in range(n)]
    lw = max(3, u * 0.12)
    # garis dasar tipis + garis progres aksen
    a_, b_ = pts[0], pts[-1]
    dd.line([a_, b_], fill=rgba(warna, 0.25 * ko), width=int(lw))
    akhir = max([i for i in range(n) if lt >= tt[i] - 0.3] or [0])
    p = ease_in_out((lt - (tt[akhir] - 0.3)) / 0.3)
    if akhir > 0:
        prev = pts[akhir - 1]
        ujung = (prev[0] + (pts[akhir][0] - prev[0]) * p, prev[1] + (pts[akhir][1] - prev[1]) * p)
        dd.line([a_, ujung], fill=rgba(AK(), ko), width=int(lw * 1.6))
    fj = font(u * 0.95)
    fk = font(u * 0.75, False)
    for i, L_ in enumerate(lk):
        k = clamp((lt - tt[i]) / 0.4) * ko
        if k <= 0.01:
            continue
        r = u * 0.75 * clamp(overshoot(k), 0, 1.15)
        cx, cy = pts[i]
        dd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgba(AK(), ko))
        dd.text((cx, cy), str(i + 1), font=font(u * 0.8), fill=rgba(TA(), k), anchor="mm")
        teks = L_.get("judul", "")
        sub = L_.get("teks", "")
        if mendatar:
            maks = aw / n * 0.92
            f1 = font_muat(teks, maks, fj.size)
            sp = sprite_kata(teks, f1.size, warna, st)
            lapis.alpha_composite(sp if k >= 1 else _alfa(sp, k), (int(cx - sp.width / 2), int(cy + u * 1.1)))
            if sub:
                for j, b in enumerate(bungkus(sub, fk, maks)[:2]):
                    sp2 = sprite_kata(b, fk.size, warna, st)
                    lapis.alpha_composite(_alfa(sp2, 0.85 * k), (int(cx - sp2.width / 2),
                                                                  int(cy + u * 2.3 + j * fk.size * 1.25)))
        else:
            maks = aw - u * 3
            f1 = font_muat(teks, maks, fj.size)
            sp = sprite_kata(teks, f1.size, warna, st)
            dy = (u * 0.45) if sub else 0
            lapis.alpha_composite(sp if k >= 1 else _alfa(sp, k), (int(cx + u * 1.3 + (1 - k) * u),
                                                                   int(cy - sp.height / 2 - dy)))
            if sub:
                sp2 = sprite_kata(bungkus(sub, fk, maks)[0], fk.size, warna, st)
                lapis.alpha_composite(_alfa(sp2, 0.85 * k), (int(cx + u * 1.3), int(cy - sp2.height / 2 + u * 0.75)))


def _alfa(sp, k):
    if k >= 0.999:
        return sp
    sp = sp.copy()
    sp.putalpha(sp.getchannel("A").point(lambda v: int(v * clamp(k))))
    return sp


def g_grafik(lapis, t, g, ar, W, H, gelap):
    """Grafik batang atau garis yang tumbuh; satu nilai bisa disorot."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    k = masuk_keluar(lt, dur)
    x0, y0, x1, y1 = ar
    aw, ah = int(x1 - x0), int(y1 - y0)
    lab, nil = g["label"], [float(v) for v in g["nilai"]]
    n = len(nil)
    sat = g.get("satuan", "")
    sorot = g.get("sorot", None)
    u = min(ah * 0.07, H * (0.032 if S["potret"] else 0.038))
    im = kartu_rgba(aw, ah)
    dd = ImageDraw.Draw(im)
    pad = u * 1.1
    top = pad
    if g.get("judul"):
        fj = font_muat(g["judul"], aw - pad * 2, u * 1.25, "judul")
        dd.text((pad, pad + fj.size * 0.5), g["judul"], font=fj, fill=rgba(TK()), anchor="lm")
        top += fj.size * 1.6
    base = ah - pad - u * 1.6
    gx0, gx1 = pad, aw - pad
    tinggi = base - top - u * 1.4
    mx = max(max(nil), 1e-9)
    dd.line([(gx0, base), (gx1, base)], fill=rgba(TL(), 0.6), width=max(2, int(u * 0.08)))
    fl = font(u * 0.8, False)
    fv = font(u * 0.9)
    slot = (gx1 - gx0) / n
    tt = _waktu(g, "nilai_t", n, 0.35, 0.18)
    des = int(g.get("desimal", 0))
    fmt = lambda v: f"{v:,.{des}f}".replace(",", "X").replace(".", ",").replace("X", ".") + sat
    if g.get("tipe", "batang") == "batang":
        bw = slot * 0.58
        for i in range(n):
            p = ease_out((lt - tt[i]) / 0.8)
            cx = gx0 + slot * (i + 0.5)
            h = tinggi * nil[i] / mx * p
            warna = AK() if (sorot is None or sorot == i) else ABU()
            if h > 1:
                dd.rounded_rectangle([cx - bw / 2, base - h, cx + bw / 2, base], radius=int(min(bw * 0.12, h / 2)),
                                     fill=rgba(warna))
            if p > 0.05:
                dd.text((cx, base - h - u * 0.6), fmt(nil[i] * p), font=fv, fill=rgba(TK(), p),
                        anchor="mm")
            f_ = font_muat(str(lab[i]), slot * 0.95, fl.size, False)
            dd.text((cx, base + u * 0.85), str(lab[i]), font=f_, fill=rgba(TL()), anchor="mm")
    else:
        pts = [(gx0 + slot * (i + 0.5), base - tinggi * nil[i] / mx) for i in range(n)]
        p = ease_in_out((lt - tt[0]) / max(0.8, (dur - 1.5) * 0.6))
        jum = p * (n - 1)
        lw = max(3, int(u * 0.2))
        for i in range(n - 1):
            if jum <= i:
                break
            q = clamp(jum - i)
            a_, b_ = pts[i], pts[i + 1]
            dd.line([a_, (a_[0] + (b_[0] - a_[0]) * q, a_[1] + (b_[1] - a_[1]) * q)], fill=rgba(AK()),
                    width=lw)
        for i in range(n):
            kp = clamp((jum - i + 0.3) / 0.3) if n > 1 else p
            if kp <= 0:
                continue
            r = u * 0.32 * (1.4 if sorot == i else 1.0) * clamp(overshoot(kp), 0, 1.2)
            x, y = pts[i]
            dd.ellipse([x - r, y - r, x + r, y + r], fill=rgba(TK() if sorot == i else AK()))
            dd.text((x, y - u * 0.8), fmt(nil[i]), font=fv, fill=rgba(TK(), kp), anchor="mm")
            f_ = font_muat(str(lab[i]), slot * 0.95, fl.size, False)
            dd.text((x, base + u * 0.85), str(lab[i]), font=f_, fill=rgba(TL()), anchor="mm")
    tempel(lapis, im, x0, y0, k)


def g_peta_konsep(lapis, t, g, ar, W, H, gelap):
    """Konsep pusat dengan cabang di sekelilingnya; garis tumbuh ke luar lalu cabang muncul."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    cab = [c if isinstance(c, dict) else {"teks": c} for c in g["cabang"]]
    n = len(cab)
    x0, y0, x1, y1 = ar
    aw, ah = x1 - x0, y1 - y0
    cx, cy = x0 + aw / 2, y0 + ah / 2
    ko = 1 - ease_in_out((lt - (dur - GAYA["keluar"])) / GAYA["keluar"])
    u = min(ah * 0.075, aw * 0.05, H * (0.034 if S["potret"] else 0.04))
    rx, ry = aw * 0.36, ah * 0.36
    tt = _waktu(g, "cabang_t", n, 0.7)
    dd = ImageDraw.Draw(lapis)
    px = _ukuran_seragam([c["teks"] for c in cab], [c.get("ikon") for c in cab], u, aw * 0.42)
    kartu = [_node_kartu(c["teks"], c.get("ikon"), u, aw * 0.42, px) for c in cab]
    pos = []
    for i in range(n):
        a_ = -math.pi / 2 + 2 * math.pi * i / n + (math.pi / n if n % 2 == 0 else 0)
        pos.append((cx + rx * math.cos(a_), cy + ry * math.sin(a_)))
    for i in range(n):
        p = ease_out((lt - (tt[i] - 0.3)) / 0.3)
        if p <= 0:
            continue
        ex, ey = cx + (pos[i][0] - cx) * p, cy + (pos[i][1] - cy) * p
        dd.line([(cx, cy), (ex, ey)], fill=rgba(_warna_teks(gelap), 0.55 * ko), width=max(3, int(u * 0.12)))
    for i in range(n):
        k = clamp((lt - tt[i]) / 0.4) * ko
        im = kartu[i]
        tempel(lapis, im, pos[i][0] - im.width / 2, pos[i][1] - im.height / 2, k, skala_awal=0.7, geser=(0, 0), gaya="tetap")
    kp = clamp(lt / 0.5) * ko
    if kp > 0.01:
        fp = font_muat(g["pusat"], aw * 0.3, u * 1.25)
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        r = max(d0.textlength(g["pusat"], font=fp) / 2 + u * 0.8, u * 2.2)
        im = Image.new("RGBA", (int(2 * r), int(2 * r)), (0, 0, 0, 0))
        di = ImageDraw.Draw(im)
        di.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=rgba(AK()))
        if g.get("ikon"):
            ic = ikon(g["ikon"], int(r * 0.7), TA())
            im.alpha_composite(ic, (int(r - ic.width / 2), int(r * 0.35)))
            di.text((r, r * 1.35), g["pusat"], font=fp, fill=rgba(TA()), anchor="mm")
        else:
            di.text((r, r), g["pusat"], font=fp, fill=rgba(TA()), anchor="mm")
        tempel(lapis, im, cx - r, cy - r, kp, skala_awal=0.4, geser=(0, 0), gaya="tetap")


def g_tiga_panel(lapis, t, g, ar, W, H, gelap):
    """Tiga (atau 2-4) panel berdampingan: ikon + judul + teks singkat, muncul berurutan."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    pan = g["panel"]
    n = len(pan)
    x0, y0, x1, y1 = ar
    aw, ah = x1 - x0, y1 - y0
    tt = _waktu(g, "panel_t", n, 0.3, 0.3)
    berjajar = aw / ah > 1.3 or (aw / n) > ah * 0.55
    gap = (aw if berjajar else ah) * 0.035
    if berjajar:
        pw, ph = (aw - gap * (n - 1)) / n, ah
        u = min(pw * 0.12, ph * 0.11, H * 0.034)
        # tinggi panel mengikuti isi (ikon + judul + maks 3 baris teks), lalu dipusatkan vertikal
        ada_ikon = any(isinstance(P, dict) and P.get("ikon") for P in pan)
        ph = min(ah, u * (1.6 + (3.2 if ada_ikon else 0) + 1.6 + 1.3 * 3 + 0.6))
        y0 = y0 + (ah - ph) / 2
    else:
        pw, ph = aw, (ah - gap * (n - 1)) / n
        u = min(pw * 0.09, ph * 0.2, H * 0.034)
    for i, P in enumerate(pan):
        P = P if isinstance(P, dict) else {"judul": P}
        k = masuk_keluar(lt - tt[i], dur - tt[i])
        if k <= 0:
            continue
        im = kartu_rgba(int(pw), int(ph))
        dd = ImageDraw.Draw(im)
        dd.rectangle([0, 0, int(pw), int(u * 0.25)], fill=rgba(AK()))
        if berjajar:
            y = u * 1.2
            if P.get("ikon"):
                b = lencana_ikon(P["ikon"], u * 2.6)
                im.alpha_composite(b, (int(pw / 2 - b.width / 2), int(y)))
                y += u * 3.2
            fj = font_muat(P.get("judul", ""), pw - u * 1.2, u * 1.15, "judul")
            dd.text((pw / 2, y + fj.size * 0.5), P.get("judul", ""), font=fj, fill=rgba(TK()),
                    anchor="mm")
            y += fj.size * 1.5
            fk = font(u * 0.85, False)
            for b_ in bungkus(P.get("teks", ""), fk, pw - u * 1.4)[:3]:
                dd.text((pw / 2, y + fk.size * 0.5), b_, font=fk, fill=rgba(TL()), anchor="mm")
                y += fk.size * 1.3
            tempel(lapis, im, x0 + i * (pw + gap), y0, k, geser=(0, 0.04))
        else:
            x = u * 0.9
            if P.get("ikon"):
                b = lencana_ikon(P["ikon"], min(ph * 0.62, u * 2.6))
                im.alpha_composite(b, (int(x), int(ph / 2 - b.height / 2)))
                x += b.width + u * 0.7
            fj = font_muat(P.get("judul", ""), pw - x - u, u * 1.15, "judul")
            sub = P.get("teks", "")
            dd.text((x, ph / 2 - (u * 0.55 if sub else 0)), P.get("judul", ""), font=fj,
                    fill=rgba(TK()), anchor="lm")
            if sub:
                fk = font_muat(sub, pw - x - u, u * 0.85, False)
                dd.text((x, ph / 2 + u * 0.75), sub, font=fk, fill=rgba(TL()), anchor="lm")
            tempel(lapis, im, x0, y0 + i * (ph + gap), k, geser=(0.03, 0))


def g_zoom_detail(lapis, t, g, ar, W, H, gelap):
    """Gambar user dalam kartu, lalu lensa pembesar muncul menyorot satu detail."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    k = masuk_keluar(lt, dur)
    src = S["gambar"][g["file"]]
    x0, y0, x1, y1 = ar
    aw, ah = int(x1 - x0), int(y1 - y0)
    sc = max(aw / src.width, ah / src.height)
    rw, rh = int(src.width * sc), int(src.height * sc)
    ox, oy = (rw - aw) // 2, (rh - ah) // 2
    base = src.resize((rw, rh), Image.BILINEAR).crop((ox, oy, ox + aw, oy + ah)).convert("RGBA")
    r_sudut = int(GAYA["sudut"] * min(W, H))
    m = Image.new("L", (aw, ah), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, aw - 1, ah - 1], radius=r_sudut, fill=255)
    base.putalpha(m)
    px, py = g.get("titik", [0.5, 0.5])
    tx, ty = px * rw - ox, py * rh - oy                   # titik detail di koordinat kartu
    zl = ease_out((lt - g.get("lensa_t", 0.7)) / 0.5)
    if zl > 0:
        R_ = min(aw, ah) * g.get("ukuran_lensa", 0.24) * clamp(overshoot(zl), 0, 1.1)
        skala = g.get("skala", 2.5)
        big = src.resize((int(rw * skala), int(rh * skala)), Image.BILINEAR)
        bx, by = (px * rw) * skala, (py * rh) * skala
        crop = big.crop((int(bx - R_), int(by - R_), int(bx + R_), int(by + R_))).convert("RGBA")
        # lensa ditempatkan sedikit menjauh dari titik supaya titik asli tetap terlihat
        lx = clamp(tx + (R_ * 1.3 if tx < aw / 2 else -R_ * 1.3), R_ + 4, aw - R_ - 4)
        ly = clamp(ty - R_ * 0.9, R_ + 4, ah - R_ - 4)
        mk = Image.new("L", crop.size, 0)
        ImageDraw.Draw(mk).ellipse([0, 0, crop.width - 1, crop.height - 1], fill=255)
        crop.putalpha(mk)
        dd = ImageDraw.Draw(base)
        lw = max(3, int(R_ * 0.06))
        dd.line([(tx, ty), (lx, ly)], fill=rgba(AK()), width=lw)
        dd.ellipse([tx - lw * 1.5, ty - lw * 1.5, tx + lw * 1.5, ty + lw * 1.5], fill=rgba(AK()))
        base.alpha_composite(crop, (int(lx - R_), int(ly - R_)))
        dd.ellipse([lx - R_, ly - R_, lx + R_, ly + R_], outline=rgba(AK()), width=lw)
    tempel(lapis, base, x0, y0, k, skala_awal=0.96)
    if g.get("label") and zl > 0:
        f_ = font_muat(g["label"], aw * 0.9, H * 0.03)
        sp = sprite_kata(g["label"], f_.size, TA(), 0, kotak=AK())
        lapis.alpha_composite(_alfa(sp, zl * k), (int(x0 + aw / 2 - sp.width / 2), int(y1 - sp.height * 1.2)))


def g_kartu_bab(lapis, t, g, ar, W, H, gelap):
    """Kartu bab. gaya "pita": blok aksen selebar layar menyapu masuk-keluar (dipakai saat layar sedang
    kosong dari grafis lain). gaya "chip": label ringkas di bawah indikator progres (dipakai otomatis
    kalau ada grafis lain yang tampil bersamaan, supaya tidak bertabrakan)."""
    lt, dur = t - g["mulai"], g["selesai"] - g["mulai"]
    lab = f"BAGIAN {g.get('no', '')}".strip()
    judul = g.get("judul", "")
    if g.get("gaya", "pita") == "chip":
        k = masuk_keluar(lt, dur, 0.4, 0.35)
        hb = H * (0.036 if S["potret"] else 0.05)
        f1, f2 = font(hb * 0.36), font_muat(judul, W * 0.6, hb * 0.5)
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        w1 = d0.textlength(lab, font=f1)
        w = int(w1 + d0.textlength(judul, font=f2) + hb * 1.3)
        im = Image.new("RGBA", (w, int(hb)), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle([0, 0, w - 1, int(hb) - 1], radius=int(hb / 2), fill=rgba(AK()))
        dd.text((hb * 0.5, hb / 2), lab, font=f1, fill=rgba(TA(), 0.75), anchor="lm")
        dd.text((hb * 0.8 + w1, hb / 2), judul, font=f2, fill=rgba(TA()), anchor="lm")
        x = (W - w) / 2
        y = (0.140 if S["potret"] else 0.068) * H
        if "_adegan" in g:      # di adegan penuh: di atas area grafis adegan
            y = (0.085 if S["potret"] else 0.035) * H
        tempel(lapis, im, x, y, k, skala_awal=0.85, geser=(0, -0.01), gaya="tetap")
        return
    p_in = ease_in_out(lt / 0.45)
    p_out = ease_in_out((lt - (dur - 0.4)) / 0.4)
    yc = (0.24 if S["potret"] else 0.17) * H
    hb = (0.085 if S["potret"] else 0.13) * H
    xa, xb = W * p_out, W * p_in
    if xb - xa < 2:
        return
    dd = ImageDraw.Draw(lapis)
    dd.rectangle([xa, yc - hb / 2, xb, yc + hb / 2], fill=rgba(AK()))
    kt = ease_out((lt - 0.25) / 0.35) * (1 - p_out)
    if kt <= 0:
        return
    fn = font(hb * 0.24)
    fj = font_muat(judul, W * 0.82, hb * 0.42, "judul")
    m = W * 0.08
    sp1 = sprite_kata(lab, fn.size, TA(), 0)
    sp2 = sprite_kata(judul, fj.size, TA(), 0, jenis="judul")
    off = (1 - kt) * W * 0.03
    lapis.alpha_composite(_alfa(sp1, kt * 0.8), (int(m + off), int(yc - hb * 0.42)))
    lapis.alpha_composite(_alfa(sp2, kt), (int(m + off), int(yc - hb * 0.12)))


def _progres_aktif():
    return len(S.get("bab", [])) >= 2 and S["R"].get("progres", {}).get("aktif", True)


def overlay_progres(lapis, t, W, H):
    """Indikator progres bab: bar bersegmen tipis, segmen bab aktif terisi sesuai posisi."""
    bab = S.get("bab", [])
    if len(bab) < 2 or not S["R"].get("progres", {}).get("aktif", True):
        return
    if t < bab[0]["mulai"]:
        return
    dur = S["info"]["durasi"]
    x0, x1 = (0.20 * W, 0.80 * W) if S["potret"] else (0.35 * W, 0.65 * W)
    y = (0.125 if S["potret"] else 0.045) * H
    h = max(3, int(H * 0.0045))
    gap = W * 0.008
    total = sum(b["selesai"] - b["mulai"] for b in bab)
    x = x0
    dd = ImageDraw.Draw(lapis)
    palet = S.get("palet") or [GAYA["aksen"]]
    for bi, b in enumerate(bab):
        warna_b = palet[bi % len(palet)]      # tiap bab punya warna sendiri
        w = (x1 - x0 - gap * (len(bab) - 1)) * (b["selesai"] - b["mulai"]) / max(total, 1e-6)
        dd.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=(255, 255, 255, 90))
        isi = clamp((t - b["mulai"]) / max(0.1, b["selesai"] - b["mulai"]))
        if isi > 0:
            dd.rounded_rectangle([x, y, x + max(h, w * isi), y + h], radius=h // 2, fill=rgba(warna_b, 0.95))
        x += w + gap


# ------------------------------------------------------------------ adegan penuh
def _adegan_def(W, H):
    P = lambda x0, y0, x1, y1: (int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))
    if H > W:
        return dict(kartu=None, area=P(0.07, 0.15, 0.93, 0.64), caption=(0.5 * W, 0.73 * H, 0.84 * W))
    return dict(kartu=None, area=P(0.07, 0.10, 0.93, 0.74), caption=(0.5 * W, 0.87 * H, 0.80 * W))


def adegan_aktif(t):
    for i, A in enumerate(S.get("adegan", [])):
        if A["mulai"] <= t < A["selesai"]:
            tr = A.get("durasi_transisi", 0.5)
            p = ease_in_out((t - A["mulai"]) / tr) * (1 - ease_in_out((t - (A["selesai"] - tr)) / tr))
            return i, A, p
    return None, None, 0.0


_TEKSTUR = {}


def _tekstur(kunci, buat):
    if kunci not in _TEKSTUR:
        if len(_TEKSTUR) > 24:
            _TEKSTUR.clear()
        _TEKSTUR[kunci] = buat()
    return _TEKSTUR[kunci]


def _latar_adegan(A, i, t, W, H):
    """Latar adegan. Pola (berputar per adegan, GAYA["pola_latar_adegan"]):
      bentuk  bentuk lembut berlapis bergerak beda kecepatan (parallax)
      titik   grid titik halus yang bergeser diagonal pelan
      garis   garis diagonal tipis yang mengalir
      gradien dua cahaya lembut warna aksen yang melayang
      polos   warna saja"""
    warna = A["_latar"]
    im = Image.new("RGB", (W, H), rgb(warna))
    pola = A.get("_pola", "bentuk")
    base = rgb(A["_ctx"]["babak"])
    terang = sum(rgb(warna)) / 3 > 128
    netral = (0, 0, 0) if terang else (255, 255, 255)
    dt = t - A["mulai"]
    m = min(W, H)
    if pola == "titik":
        gap = int(m * 0.055)

        def buat():
            tex = Image.new("RGBA", (W + gap * 2, H + gap * 2), (0, 0, 0, 0))
            d = ImageDraw.Draw(tex)
            r = max(2, int(m * 0.0045))
            for yy in range(0, H + gap * 2, gap):
                for xx in range(0, W + gap * 2, gap):
                    c = base + (70,) if ((xx // gap) + (yy // gap)) % 5 == 0 else netral + (26,)
                    d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=c)
            return tex
        tex = _tekstur(("titik", i, W, H), buat)
        o = int(dt * m * 0.03) % gap
        im.paste(tex.crop((o, o, o + W, o + H)), (0, 0), tex.crop((o, o, o + W, o + H)))
        return im
    if pola == "garis":
        per = int(m * 0.09)

        def buat():
            tex = Image.new("RGBA", (W + per * 2, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(tex)
            lw = max(2, int(m * 0.006))
            for k, xx in enumerate(range(-H, W + per * 2, per)):
                c = base + (60,) if k % 4 == 0 else netral + (18,)
                d.line([(xx, H), (xx + H, 0)], fill=c, width=lw * (2 if k % 4 == 0 else 1))
            return tex
        tex = _tekstur(("garis", i, W, H), buat)
        o = int(dt * m * 0.05) % per
        pot = tex.crop((o, 0, o + W, H))
        im.paste(pot, (0, 0), pot)
        return im
    if pola == "gradien":
        R_ = int(m * 0.75)

        def buat():
            yy, xx = np.mgrid[-R_:R_, -R_:R_]
            a = np.clip(1 - np.sqrt(xx ** 2 + yy ** 2) / R_, 0, 1) ** 2
            arr = np.zeros((2 * R_, 2 * R_, 4), np.uint8)
            arr[..., :3] = base
            arr[..., 3] = (a * (120 if terang else 90)).astype(np.uint8)
            return Image.fromarray(arr, "RGBA")
        blob = _tekstur(("gradien", i, W, H), buat)
        for j, (ax, ay, fx, fy) in enumerate(((0.2, 0.25, 0.23, 0.17), (0.85, 0.8, 0.19, 0.29))):
            cx = int((ax + 0.08 * math.sin(dt * fx * 2 + j)) * W)
            cy = int((ay + 0.06 * math.cos(dt * fy * 2 + j)) * H)
            im.paste(blob, (cx - R_, cy - R_), blob)
        return im
    if pola != "polos":
        lap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(lap)
        rr = np.random.default_rng(1000 + i)
        for lapisan, (n, kec, alfa) in enumerate(((5, 0.012, 34), (4, 0.025, 44), (3, 0.045, 60))):
            for j in range(n):
                x = rr.uniform(0, 1)
                y = rr.uniform(0, 1)
                s = rr.uniform(0.06, 0.16) * m * (1 + lapisan * 0.35)
                dx = ((x + kec * dt * (1 if j % 2 else -1)) % 1.2 - 0.1) * W
                dy = y * H + math.sin(dt * (0.6 + lapisan * 0.3) + j) * H * 0.012 * (lapisan + 1)
                warna_b = base if (j + lapisan) % 2 == 0 else netral
                a_ = int(alfa * 0.7) if warna_b == base else int(alfa * 0.22)
                if (j + lapisan) % 3 == 0:
                    dd.ellipse([dx - s, dy - s, dx + s, dy + s], fill=warna_b + (a_,))
                else:
                    dd.rounded_rectangle([dx - s, dy - s * 0.6, dx + s, dy + s * 0.6], radius=int(s * 0.3),
                                         fill=warna_b + (a_,))
        im.paste(lap, (0, 0), lap)
    return im


def terapkan_adegan(img, t, W, H, lukis=None):
    """lukis(sc, i, A): gambar grafis adegan langsung di atas latar adegan SEBELUM mask transisi,
    supaya grafis ikut terbuka/tertutup bersama bentuk transisi (tidak muncul duluan atau tertinggal)."""
    i, A, p = adegan_aktif(t)
    if A is None or p <= 0.001:
        return img, None
    sc = _latar_adegan(A, i, t, W, H)
    if lukis:
        sc = lukis(sc, i, A)
    mode = A.get("_transisi") or A.get("transisi", "bentuk")
    if p >= 0.999:
        return sc, A
    mask = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mask)
    if mode == "bentuk":
        wx, wy, _, _ = S.get("wajah_out", (W / 2, H / 2, 0, 0))
        R_ = p * math.hypot(max(wx, W - wx), max(wy, H - wy)) * 1.02
        dm.ellipse([wx - R_, wy - R_, wx + R_, wy + R_], fill=255)
        out = Image.composite(sc, img, mask)
        ring = ImageDraw.Draw(out)
        lw = int(min(W, H) * 0.02 * (1 - abs(2 * p - 1)) + 2)
        ring.ellipse([wx - R_, wy - R_, wx + R_, wy + R_], outline=rgb(A["_ctx"]["babak"]), width=lw)
        return out, A
    if mode == "wipe":
        x = p * (W + H * 0.4)
        poly = [(0, 0), (x, 0), (x - H * 0.4, H), (0, H)]
        dm.polygon(poly, fill=255)
        out = Image.composite(sc, img, mask)
        band = int(W * 0.03 * (1 - abs(2 * p - 1)) + 1)
        ImageDraw.Draw(out).polygon([(x, 0), (x + band, 0), (x + band - H * 0.4, H), (x - H * 0.4, H)],
                                    fill=rgb(A["_ctx"]["babak"]))
        return out, A
    if mode == "tirai":
        # lima pita mendatar menyapu bergantian dari kiri, tepi tiap pita diberi garis aksen
        n = 5
        out = img.copy()
        warna_a = rgb(A["_ctx"]["babak"])
        for b in range(n):
            q = ease_in_out(clamp(p * 1.4 - b * 0.1))
            xe = int(W * q)
            if xe <= 0:
                continue
            y0_, y1_ = int(b * H / n), int((b + 1) * H / n)
            out.paste(sc.crop((0, y0_, xe, y1_)), (0, y0_))
            if xe < W:
                band = max(3, int(W * 0.012 * (1 - abs(2 * q - 1)) + 2))
                ImageDraw.Draw(out).rectangle([xe, y0_, min(W, xe + band), y1_], fill=warna_a)
        return out, A
    # "zoom": adegan membesar dari tengah sambil memudar masuk
    s = 0.85 + 0.15 * p
    kecil = sc.resize((int(W * s), int(H * s)), Image.BILINEAR)
    lay = img.copy()
    lay.paste(kecil, ((W - kecil.width) // 2, (H - kecil.height) // 2))
    return Image.blend(img, lay, p), A


GRAFIS = {"lower_third": g_lower_third, "kata_kunci": g_kata_kunci, "angka": g_angka, "poin": g_poin,
          "istilah": g_istilah, "perbandingan": g_perbandingan, "gambar": g_gambar, "pertanyaan": g_pertanyaan,
          "ikon": g_ikon, "diagram": g_diagram, "timeline": g_timeline, "grafik": g_grafik,
          "peta_konsep": g_peta_konsep, "tiga_panel": g_tiga_panel, "zoom_detail": g_zoom_detail,
          "kartu_bab": g_kartu_bab}


# ------------------------------------------------------------------ caption
_SPRITE = {}


def CF():
    """Jenis font caption: "tebal" (default) atau "judul" (font display tema, mis. Anton/Bebas)."""
    return "judul" if GAYA["caption"].get("font") == "judul" else True


def sprite_kata(w, ukuran, warna, stroke, kotak=None, jenis=True):
    key = (w, int(ukuran), warna, stroke, kotak) + (() if jenis is True else (jenis,))
    if key in _SPRITE:
        return _SPRITE[key]
    f = font(ukuran, jenis)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = d0.textlength(w, font=f)
    pad = int(ukuran * 0.22)
    im = Image.new("RGBA", (int(tw + pad * 2), int(ukuran * 1.5)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    cy = im.height / 2
    if kotak:
        dd.rounded_rectangle([pad * 0.35, cy - ukuran * 0.62, im.width - pad * 0.35, cy + ukuran * 0.58],
                             radius=int(ukuran * 0.18), fill=rgba(kotak))
    elif stroke:
        dd.text((pad, cy + ukuran * 0.07), w, font=f, fill=(0, 0, 0, 110), anchor="lm")   # bayangan
    dd.text((pad, cy), w, font=f, fill=rgba(warna), anchor="lm",
            stroke_width=stroke, stroke_fill=(0, 0, 0, 235) if stroke else None)
    if len(_SPRITE) > 4000:
        _SPRITE.clear()
    _SPRITE[key] = im
    return im


def grup_aktif(t):
    # sesudah rentang mesin kreator, sisa caption lama tidak ditampilkan ulang dengan gaya berbeda
    batas = max([b for _, b in S.get("kreator_rentang", []) if b <= t], default=-1.0)
    for i, g in enumerate(S["grup"]):
        if g["s"] < batas - 0.05:
            continue
        if g["s"] - 0.04 <= t < g["e"]:
            return i, g
    return None, None


def caption_disembunyikan(t):
    for g in S["grafis"]:
        if g.get("tutup_caption"):
            a0, a1 = g.get("_asli", (g["mulai"], g["selesai"]))
            if min(a0, g["mulai"]) <= t < max(a1, g["selesai"]):
                return True
    return False


def posisi_caption(gi, g, lay, W, H, blok_h):
    """y pusat blok caption; dihitung sekali per kelompok supaya tidak meloncat di tengah kalimat."""
    key = (gi, lay[0] if lay and lay[1] > 0.5 else None)
    if key in S["cap_y"]:
        return S["cap_y"][key]
    cap = GAYA["caption"]
    if lay and lay[1] > 0.5:
        x, y, mw = lay[2]["caption"]
        S["cap_y"][key] = (x, y, mw)
        return S["cap_y"][key]
    pot = S["potret"]
    y = cap["posisi_y"] * H if cap["posisi_y"] else (0.68 if pot else 0.86) * H
    lo, hi = (0.15 * H, 0.78 * H) if pot else (0.10 * H, 0.92 * H)
    wx, wy, fw, fh = S.get("wajah_out", (W / 2, -1e9, 0, 0))
    top, bot = wy - fh * 0.62, wy + fh * 0.70        # dahi s.d. dagu (perkiraan)
    if not cap["posisi_y"] and y - blok_h / 2 < bot and y + blok_h / 2 > top:
        bawah = bot + H * 0.025 + blok_h / 2
        y = bawah if bawah + blok_h / 2 <= hi else max(lo + blok_h / 2, top - H * 0.025 - blok_h / 2)
    y = clamp(y, lo + blok_h / 2, hi - blok_h / 2)
    S["cap_y"][key] = (W / 2, y, (0.80 if pot else 0.76) * W)
    return S["cap_y"][key]


# ---------------- caption dinamis (default)
_TATA = {}


def _sprite_redup(sp, key, alpha):
    k2 = key + ("redup", alpha)
    if k2 not in _SPRITE:
        im = sp.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        _SPRITE[k2] = im
    return _SPRITE[k2]


def _bagi_baris(lebar, spasi, mw):
    """Baris seimbang: satu baris kalau muat; kalau tidak, dua baris dengan lebar paling seimbang."""
    n = len(lebar)
    tot = sum(lebar) + spasi * (n - 1)
    if tot <= mw or n == 1:
        return [list(range(n))]
    best, bk = None, None
    for k in range(1, n):
        w1 = sum(lebar[:k]) + spasi * (k - 1)
        w2 = sum(lebar[k:]) + spasi * (n - k - 1)
        if w1 <= mw and w2 <= mw:
            skor = abs(w1 - w2) + (0 if w1 >= w2 else spasi)   # sedikit utamakan baris atas lebih panjang
            if best is None or skor < best:
                best, bk = skor, k
    if bk is not None:
        return [list(range(bk)), list(range(bk, n))]
    baris, cur, cw = [], [], 0          # tetap tidak muat: bungkus biasa
    for i, wl in enumerate(lebar):
        if cur and cw + spasi + wl > mw:
            baris.append(cur)
            cur, cw = [], 0
        cur.append(i)
        cw += (spasi if len(cur) > 1 else 0) + wl
    baris.append(cur)
    return baris


def tata_dinamis(gi, g, lay, W, H, uk):
    lk = lay[0] if lay and lay[1] > 0.5 else None
    key = (gi, lk, int(uk))
    if key in _TATA:
        return _TATA[key]
    cap = GAYA["caption"]
    teks = [(w["w"].upper() if cap["huruf_besar"] else w["w"]) for w in g["kata"]]
    f = font(uk, CF())
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    spasi = d0.textlength(" ", font=f) * 1.05
    lebar = [d0.textlength(x, font=f) for x in teks]
    mw = lay[2]["caption"][2] if lk else (0.80 if S["potret"] else 0.76) * W
    baris = _bagi_baris(lebar, spasi, mw)
    lh = uk * 1.26
    padx, pady = uk * 0.35, uk * 0.30
    lb = [sum(lebar[i] for i in b) + spasi * (len(b) - 1) for b in baris]
    bw, bh = int(max(lb) + padx * 2), int(lh * len(baris) + pady * 2)
    cx, cy, _ = posisi_caption(gi, g, lay, W, H, bh)
    pos = {}
    for bi, b in enumerate(baris):
        x = (bw - lb[bi]) / 2
        y = pady + lh * (bi + 0.5)
        for i in b:
            pos[i] = (x, y, lebar[i], bi)
            x += lebar[i] + spasi
    _TATA[key] = dict(teks=teks, pos=pos, bw=bw, bh=bh, cx=cx, cy=cy)
    if len(_TATA) > 3000:
        _TATA.clear()
    return _TATA[key]


def gambar_caption_dinamis(lapis, t, lay, W, H, gi, g, uk, latar_terang):
    T = tata_dinamis(gi, g, lay, W, H, uk)
    words = g["kata"]
    sorot = S["sorot_per_kata"]
    # gaya sorot berganti per kalimat (lihat GAYA["caption"]["variasi_sorot"]):
    #   kotak = kotak aksen meluncur | garis = garis bawah meluncur | warna = kata aktif berwarna aksen + pop
    gaya_s = S.get("cap_gaya", "kotak")
    if latar_terang and gaya_s == "warna":
        gaya_s = "kotak"        # teks warna cerah di atas latar terang kurang kontras
    ai = -1
    for i, w in enumerate(words):
        if w["s"] - 0.03 <= t:
            ai = i
    kanvas = Image.new("RGBA", (T["bw"], T["bh"]), (0, 0, 0, 0))
    dd = ImageDraw.Draw(kanvas)
    # kotak sorot yang meluncur dari kata sebelumnya ke kata aktif
    if sorot and ai >= 0:
        x1, y1, w1, b1 = T["pos"][ai]
        p = ease_out((t - (words[ai]["s"] - 0.03)) / 0.13)
        if ai > 0 and T["pos"][ai - 1][3] == b1:
            x0, _, w0, _ = T["pos"][ai - 1]
            bx, bw_ = x0 + (x1 - x0) * p, w0 + (w1 - w0) * p
            sk = 1.0
        else:
            bx, bw_ = x1, w1
            sk = 0.75 + 0.25 * overshoot(p)
        px_, py_ = uk * 0.14 * sk, uk * 0.60 * sk
        cxb = bx + bw_ / 2
        if gaya_s == "kotak":
            dd.rounded_rectangle([cxb - bw_ * sk / 2 - px_, y1 - py_, cxb + bw_ * sk / 2 + px_, y1 + py_ * 0.95],
                                 radius=int(uk * 0.2), fill=rgba(CA()))
        elif gaya_s == "garis":
            # garis tebal di bawah kata aktif, meluncur seperti kotak
            tg = uk * 0.13
            y_ = y1 + uk * 0.50
            if not latar_terang:   # bayangan tipis supaya garis terbaca di atas video terang
                dd.rounded_rectangle([cxb - bw_ * sk / 2 - px_ * 0.4, y_ + tg * 0.35, cxb + bw_ * sk / 2 + px_ * 0.4,
                                      y_ + tg * 1.35], radius=int(tg / 2), fill=(0, 0, 0, 110))
            dd.rounded_rectangle([cxb - bw_ * sk / 2 - px_ * 0.4, y_, cxb + bw_ * sk / 2 + px_ * 0.4, y_ + tg],
                                 radius=int(tg / 2), fill=rgba(CA()))
    stroke = 0 if latar_terang else max(2, int(uk * 0.085))
    pad = int(uk * 0.22)
    for i, w in enumerate(words):
        x, y, lw, _ = T["pos"][i]
        bersih_ = w["w"].lower().strip(".,!?;:\"'")
        tekan = bersih_ in S["sorot"] or any(ch.isdigit() for ch in bersih_)
        aktif = sorot and i == ai
        if aktif and gaya_s == "kotak":
            warna, st = TCA(), 0
        elif aktif:
            warna, st = (GAYA["teks_gelap"] if latar_terang else CA()), stroke
        elif tekan:
            warna, st = CA() if not latar_terang else GAYA["teks_gelap"], stroke
        else:
            warna, st = (GAYA["teks_gelap"] if latar_terang else GAYA["teks_terang"]), stroke
        key = (T["teks"][i], int(uk), warna, st, None) + (() if CF() is True else ("judul",))
        sp = sprite_kata(T["teks"][i], uk, warna, st, jenis=CF())
        if sorot and i > ai:
            sp = _sprite_redup(sp, key, 0.55)        # kata berikutnya sedikit redup: mata tahu urutan baca
        skala = 1.0
        if aktif:
            amp = 0.12 if gaya_s == "warna" else 0.06
            skala = 1.0 + amp * math.sin(math.pi * clamp((t - words[i]["s"] + 0.03) / 0.24))
        if abs(skala - 1) > 0.003:
            sp = sp.resize((int(sp.width * skala), int(sp.height * skala)), Image.BILINEAR)
        ox = int(x - pad - (sp.width - (lw + pad * 2)) / 2)
        oy = int(y - sp.height / 2)
        kanvas.alpha_composite(sp, (max(0, ox), max(0, oy)))
    # animasi kelompok: masuk dengan sedikit membesar, keluar memudar hanya bila ada celah sesudahnya
    k_in = ease_out((t - (g["s"] - 0.04)) / 0.14)
    nxt = S["grup"][gi + 1]["s"] if gi + 1 < len(S["grup"]) else 1e9
    k_out = 1.0
    if nxt > g["e"] + 0.01:
        k_out = 1 - ease_in_out((t - (g["e"] - 0.10)) / 0.10)
    a_ = clamp(k_in) * clamp(k_out)
    sk = 0.92 + 0.08 * overshoot(k_in, 1.2)
    if abs(sk - 1) > 0.003:
        kanvas = kanvas.resize((max(1, int(kanvas.width * sk)), max(1, int(kanvas.height * sk))), Image.BILINEAR)
    if a_ < 0.999:
        kanvas.putalpha(kanvas.getchannel("A").point(lambda v: int(v * a_)))
    lapis.alpha_composite(kanvas, (max(0, int(T["cx"] - kanvas.width / 2)),
                                   max(0, int(T["cy"] - kanvas.height / 2))))


def gambar_caption(lapis, t, lay, W, H):
    if caption_disembunyikan(t):
        return
    gi, g = grup_aktif(t)
    if g is None:
        return
    cap = GAYA["caption"]
    preset = cap["preset"]
    if preset == "dinamis":
        uk = (cap["ukuran"] or (0.070 * W if S["potret"] else 0.050 * H)) * cap.get("skala", 1.0)
        if lay and lay[1] > 0.5 and lay[0] in ("kartu_kanan", "kartu_kiri"):
            uk *= 0.85
        terang = latar_terang(lay)
        return gambar_caption_dinamis(lapis, t, lay, W, H, gi, g, uk, terang)
    uk = (cap["ukuran"] or (0.072 * W if S["potret"] else 0.052 * H)) * cap.get("skala", 1.0)
    if lay and lay[1] > 0.5 and lay[0] in ("kartu_kanan", "kartu_kiri"):
        uk *= 0.85
    words = g["kata"]
    teks = [(w["w"].upper() if cap["huruf_besar"] else w["w"]) for w in words]
    f = font(uk, CF())
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    spasi = d0.textlength(" ", font=f)
    lebar = [d0.textlength(x, font=f) for x in teks]
    # pecah baris (maksimal 2 baris) sesuai lebar maks
    _, _, mw0 = posisi_caption(gi, g, lay, W, H, uk * 2.6)
    baris, cur, cw = [], [], 0
    for i, wl in enumerate(lebar):
        if cur and cw + spasi + wl > mw0:
            baris.append(cur)
            cur, cw = [], 0
        cur.append(i)
        cw += (spasi if len(cur) > 1 else 0) + wl
    if cur:
        baris.append(cur)
    lh = uk * 1.22
    blok_h = lh * len(baris)
    cx, cy, mw = posisi_caption(gi, g, lay, W, H, blok_h)
    latar_terang_ = latar_terang(lay) and preset != "subtitle"
    lt = t - g["s"]
    k_grup = ease_out(lt / 0.12) * (1 - ease_in_out((t - (g["e"] - 0.08)) / 0.08))
    if preset == "subtitle":
        bw = max(sum(lebar[i] for i in b) + spasi * (len(b) - 1) for b in baris)
        pad = uk * 0.35
        box = Image.new("RGBA", (int(bw + pad * 2), int(blok_h + pad * 1.2)), (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle([0, 0, box.width - 1, box.height - 1], radius=int(uk * 0.25),
                                              fill=(0, 0, 0, int(150 * k_grup)))
        lapis.alpha_composite(box, (int(cx - box.width / 2), int(cy - box.height / 2)))
    antre = []
    for bi, b in enumerate(baris):
        bw = sum(lebar[i] for i in b) + spasi * (len(b) - 1)
        x = cx - bw / 2
        y = cy - blok_h / 2 + lh * (bi + 0.5)
        for i in b:
            w = words[i]
            nama = teks[i]
            aktif = w["s"] - 0.03 <= t < (words[i + 1]["s"] - 0.03 if i + 1 < len(words) else g["e"])
            bersih_ = w["w"].lower().strip(".,!?;:")
            tekan = bersih_ in S["sorot"] or any(ch.isdigit() for ch in bersih_)
            stroke = max(2, int(uk * 0.09))
            kotak, warna, skala, alpha = None, GAYA["teks_terang"], 1.0, k_grup
            if latar_terang_:  # caption di atas latar layout polos yang terang: teks gelap tanpa stroke
                warna, stroke = GAYA["teks_gelap"], 0
            if preset == "sorot_kata":
                if aktif:
                    kotak, warna, stroke = CA(), TCA(), 0
                    skala = 1.0 + 0.05 * math.sin(math.pi * clamp((t - w["s"] + 0.03) / 0.22))
            elif preset == "pop":
                kp = (t - w["s"] + 0.03) / 0.18
                if kp <= 0:
                    x += lebar[i] + spasi
                    continue
                skala = 0.6 + 0.4 * overshoot(kp)
                alpha = clamp(kp * 2) * k_grup
                if tekan:
                    warna = CA()
            elif preset == "editorial":
                kp = (t - w["s"] + 0.03) / 0.15
                if kp <= 0:
                    x += lebar[i] + spasi
                    continue
                alpha = clamp(kp) * k_grup
                stroke = 0 if latar_terang_ else max(1, int(uk * 0.05))
                if tekan or aktif and len(words) == 1:
                    warna = CA()
            elif preset == "subtitle":
                stroke = 0
            sp = sprite_kata(nama, uk, warna, stroke, kotak, jenis=CF())
            if abs(skala - 1) > 0.003:
                sp = sp.resize((int(sp.width * skala), int(sp.height * skala)), Image.BILINEAR)
            if alpha < 0.999:
                sp = sp.copy()
                sp.putalpha(sp.getchannel("A").point(lambda v: int(v * clamp(alpha))))
            pad = int(uk * 0.22)
            dy = (1 - clamp(alpha)) * uk * 0.25 if preset == "editorial" else 0
            px = int(x - pad - (sp.width - (lebar[i] + pad * 2)) / 2)
            py = int(y - sp.height / 2 + dy)
            antre.append((0 if kotak else 1, sp, max(0, px), max(0, py)))
            x += lebar[i] + spasi
    # kata aktif berkotak digambar lebih dulu, supaya kotaknya berada di belakang kata tetangga
    for _, sp, px, py in sorted(antre, key=lambda a_: a_[0]):
        lapis.alpha_composite(sp, (px, py))


# ------------------------------------------------------------------ render
def _gambar_grafis(lapis, g, t, lay, W, H, gelap, vis=1.0):
    """Gambar satu grafis dengan konteks warnanya; vis < 1 = dipudarkan mengikuti transisi wadah."""
    if vis <= 0.003:
        return
    S["ctx"] = g.get("_ctx")
    ar = area_grafis(t, lay, W, H, g)
    if GAYA.get("melayang", True) and g["jenis"] not in ("lower_third", "kartu_bab") and "area" not in g:
        # gerak sekunder: seluruh grafis melayang halus sebagai satu kesatuan (area digeser, bukan per sprite,
        # supaya panah/garis tetap menempel ke kartunya). Amplitudo kecil, periode ±4 dtk, fase per babak.
        f_ = (g.get("_ctx") or {}).get("fase", 0.0)
        mk = clamp((t - g["mulai"]) / 0.8)
        dx = int(round(math.cos(t * 1.37 + f_) * 0.0016 * W * mk))
        dy = int(round(math.sin(t * 1.51 + f_) * 0.0024 * H * mk))
        ar = (ar[0] + dx, ar[1] + dy, ar[2] + dx, ar[3] + dy)
    if vis >= 0.997:
        GRAFIS[g["jenis"]](lapis, t, g, ar, W, H, gelap)
    else:
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        GRAFIS[g["jenis"]](tmp, t, g, ar, W, H, gelap)
        _tempel_pudar(lapis, tmp, vis)
    S["ctx"] = None


def _tempel_pudar(lapis, tmp, vis):
    bb = tmp.getbbox()
    if not bb:
        return
    pot = tmp.crop(bb)
    a = np.array(pot.getchannel("A"), dtype=np.float32) * clamp(vis)
    pot.putalpha(Image.fromarray(a.astype(np.uint8)))
    lapis.alpha_composite(pot, bb[:2])


def render(frame, t, W, H):
    if not S:
        setup(W, H)
    if any(a <= t < b for a, b in S.get("kreator_rentang", [])):
        kr = S["kreator"]
        return Image.fromarray(kr.frame(int(round(t * kr.fps)), frame))
    cam = terapkan_kamera(frame, t, W, H)
    img, lay = terapkan_layout(cam, t, W, H)
    li, pl, ai_, pa = wadah_p(t)

    def lukis_adegan(sc, i, A):
        terang = luminans(A["_latar"]) > 0.35
        lay_a = ("adegan", 1.0, _adegan_def(W, H))
        S["_adegan_terang"] = terang
        lap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for g in S["grafis"]:
            if g.get("_adegan") == i and g["mulai"] <= t < g["selesai"]:
                _gambar_grafis(lap, g, t, lay_a, W, H, terang)
        bb = lap.getbbox()
        if bb:
            pot = lap.crop(bb)
            sc.paste(pot, bb[:2], pot)
        return sc

    img, A = terapkan_adegan(img, t, W, H, lukis_adegan)
    if A is not None and pa > 0.5:
        S["_adegan_terang"] = luminans(A["_latar"]) > 0.35
        lay = ("adegan", pa, _adegan_def(W, H))
    lapis = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gelap = latar_terang(lay)
    for g in S["grafis"]:
        if not (g["mulai"] <= t < g["selesai"]) or "_adegan" in g:
            continue
        if "_layout" in g:
            # grafis layout hanya tampil penuh setelah kartu pembicara selesai mengecil
            vis = clamp((pl - 0.6) / 0.4) if g["_layout"] == li else 0.0
        else:
            # grafis bebas memudar habis begitu layout/adegan mulai menutup layar
            vis = 1 - clamp(max(pl, pa) / 0.5)
        _gambar_grafis(lapis, g, t, lay, W, H, gelap, vis)
    # indikator progres ikut menghilang saat layout/adegan menutup layar (tidak menimpa kartu pembicara)
    vp = 1 - clamp(max(pl, pa) / 0.5)
    if vp >= 0.997:
        overlay_progres(lapis, t, W, H)
    elif vp > 0.003:
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        overlay_progres(tmp, t, W, H)
        _tempel_pudar(lapis, tmp, vp)
    # caption: warna mengikuti wadah aktif (satu layar = satu aksen), di luar wadah berganti per kalimat;
    # saat wadah bertransisi caption memudar sebentar supaya perpindahan posisinya tidak terlihat meloncat
    _, gcap = grup_aktif(t)
    S["cap_gaya"] = gcap.get("_gaya", "kotak") if gcap else "kotak"
    if A is not None and pa > 0.5:
        S["cap_aksen"] = A["_ctx"]["babak"]
    elif li is not None and pl > 0.5:
        S["cap_aksen"] = S["layout_info"][li]["ctx"]["babak"]
    else:
        S["cap_aksen"] = gcap.get("_aksen") if gcap else None
    pt = [x for x in (pl, pa) if 0.0 < x < 1.0]
    cvis = min([clamp(abs(2 * x - 1) * 1.4) for x in pt] or [1.0])
    if cvis >= 0.997:
        gambar_caption(lapis, t, lay, W, H)
    elif cvis > 0.003:
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gambar_caption(tmp, t, lay, W, H)
        _tempel_pudar(lapis, tmp, cvis)
    if S["logo"]:
        im, pos = S["logo"]
        m = int(0.04 * min(W, H))
        x = W - im.width - m if "kanan" in pos else m
        y = m if "atas" in pos else H - im.height - m
        lapis.alpha_composite(im, (x, y))
    bb = lapis.getbbox()
    if bb:  # tempel hanya bagian lapisan yang berisi grafis (lebih cepat dari komposit layar penuh)
        potong = lapis.crop(bb)
        img.paste(potong, bb[:2], potong)
    return img
