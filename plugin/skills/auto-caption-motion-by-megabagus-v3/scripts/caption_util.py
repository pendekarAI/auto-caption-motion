#!/usr/bin/env python3
"""
Utilitas caption bersama: pengelompokan kata menjadi kelompok caption dan ekspor SRT.

Dipakai oleh:
  - templates/scene_studio.py (saat render), dan
  - scripts/transkripsi.py --ekspor-srt (file SRT untuk diunggah ke YouTube/IG).
Keduanya memakai fungsi yang sama supaya caption di video dan di SRT identik.
Salin file ini ke folder kerja bersama scene.py.

Format kata (kata.json):
  {"sumber": "...", "presisi": "kata|cue|perkiraan", "kata": [{"w": "Halo", "s": 0.52, "e": 0.81}, ...]}
"""
import re

FILLER_DEFAULT = {"eh", "em", "emm", "hmm", "ehm", "anu", "eee", "ee", "uh", "um", "uhm"}
AKHIR_KALIMAT = re.compile(r"[.?!…]$")
AKHIR_FRASA = re.compile(r"[,;:]$")


def bersih(w):
    return re.sub(r"[^\w%]", "", w.lower())


def kelompokkan(kata, maks_kata=4, maks_karakter=22, jeda_pisah=0.35, min_durasi=0.6,
                ekor=0.15, buang_filler=False, filler=None, isi_celah=0.5):
    """Kelompokkan kata menjadi caption.

    Aturan pemisahan (urut prioritas):
      - akhir kalimat (. ? ! …) selalu memutus kelompok,
      - jeda sebelum kata berikutnya > jeda_pisah memutus kelompok,
      - jumlah kata mencapai maks_kata atau karakter melebihi maks_karakter,
      - koma memutus kelompok bila kelompok sudah berisi >= 2 kata.
    Waktu tampil: dari awal kata pertama sampai akhir kata terakhir + ekor,
    tidak melewati awal kelompok berikutnya, dan minimal min_durasi bila ruang ada.
    Celah antar kelompok yang lebih pendek dari isi_celah diisi (caption sebelumnya tetap
    tampil sampai caption berikutnya muncul) supaya caption tidak berkedip.
    """
    filler = filler or FILLER_DEFAULT
    src = [k for k in kata if k.get("w", "").strip()]
    if buang_filler:
        src = [k for k in src if bersih(k["w"]) not in filler]
    grup, cur = [], []

    def tutup():
        if cur:
            grup.append({"s": cur[0]["s"], "e": cur[-1]["e"], "kata": list(cur)})
            cur.clear()

    for i, k in enumerate(src):
        if cur:
            panjang = len(" ".join(x["w"] for x in cur + [k]))
            if len(cur) >= maks_kata or panjang > maks_karakter:
                tutup()
        cur.append(k)
        nxt = src[i + 1] if i + 1 < len(src) else None
        if AKHIR_KALIMAT.search(k["w"]):
            tutup()
        elif nxt is not None and nxt["s"] - k["e"] > jeda_pisah:
            tutup()
        elif AKHIR_FRASA.search(k["w"]) and len(cur) >= 2:
            tutup()
    tutup()

    for i, g in enumerate(grup):
        batas = grup[i + 1]["s"] - 0.02 if i + 1 < len(grup) else g["e"] + 10
        akhir = min(g["e"] + ekor, batas)
        if akhir - g["s"] < min_durasi:
            akhir = min(g["s"] + min_durasi, batas)
        g["e"] = max(akhir, g["s"] + 0.05)
        if i + 1 < len(grup) and grup[i + 1]["s"] - g["e"] < isi_celah:
            g["e"] = max(g["e"], grup[i + 1]["s"])
        g["teks"] = " ".join(x["w"] for x in g["kata"])
    return grup


def _ts(t):
    t = max(0.0, t)
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ke_srt(grup):
    baris = []
    for i, g in enumerate(grup, 1):
        baris += [str(i), f"{_ts(g['s'])} --> {_ts(g['e'])}", g["teks"], ""]
    return "\n".join(baris)
