#!/usr/bin/env python3
"""
Kunci narasi: tidak ada transisi sebelum narasi selesai diucapkan, dan kepadatan animasi dijaga tenang.

  rapikan  rencana.json -> rencana.json (cadangan: rencana_sebelum_kunci.json)
           - batas kalimat dari kata_potong.json (tanda baca; kalau tidak ada, jeda asli di kata.json)
           - layout/adegan MASUK di awal kalimat, KELUAR baru dimulai setelah kata terakhir kalimatnya
           - grafis tetap tampil sampai kalimatnya selesai; animasi keluarnya dimulai setelah kata terakhir
           - grafis berikutnya di zona yang sama menunggu kalimat berikutnya (tidak memotong yang lama)
           - napas minimal antar babak bebas sesuai intensitas; grafis yang tidak muat dibuang (dicatat)
           - whip di batas kalimat, kartu bab dibuat eksplisit sampai kalimat pertama bab selesai
           - default tenang: caption satu warna & satu gaya sorot, punch-in potongan lebih jarang
  cek      muat scene.py + rencana.json, periksa jadwal FINAL (setelah dirapikan template) dan laporkan
           setiap transisi yang dimulai di tengah kalimat. Exit code 1 kalau ada pelanggaran.

Pemakaian:
  python kunci_narasi.py rapikan --scene scene.py --intensitas sedang
  python kunci_narasi.py cek --scene scene.py
"""
import argparse
import copy
import importlib.util
import json
import os
import re
import sys

AKHIR = re.compile(r"[.?!…][\"')\]]*$")
NAPAS = {"kalem": 4.0, "sedang": 2.5, "energik": 1.2}          # layar bersih minimal antar babak bebas (dtk)
POTONG = {"kalem": {"skala": 1.06, "min_jarak": 6.0}, "sedang": {"skala": 1.08, "min_jarak": 4.0},
          "energik": {"skala": 1.12, "min_jarak": 2.5}}
MIN_GRAFIS, MIN_WADAH, CELAH = 1.2, 3.0, 0.05
TOLERANSI = 0.25        # transisi boleh mulai sampai 0,25 dtk setelah kalimat baru dimulai (kata pertama)
LOG = []


def muat(p, d=None):
    return json.load(open(p, encoding="utf-8")) if p and os.path.exists(p) else d


def load_scene(path):
    spec = importlib.util.spec_from_file_location("scene", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ kalimat
def kalimat(kata, asli=None, jeda=0.45, maks=15.0):
    ks = [k for k in kata if k.get("w", "").strip()]
    if not ks:
        return []
    ada_tanda = sum(bool(AKHIR.search(k["w"])) for k in ks) >= max(1, len(ks) // 45)
    ka = [k for k in (asli or []) if k.get("w", "").strip()]
    if ka and len(ka) != len(ks):
        # potong hening bisa membuang kata di segmen derau: sejajarkan ulang lewat teksnya
        import difflib
        sm = difflib.SequenceMatcher(None, [x["w"].lower() for x in ks], [x["w"].lower() for x in ka], autojunk=False)
        peta = {}
        for blk in sm.get_matching_blocks():
            for d in range(blk.size):
                peta[blk.a + d] = ka[blk.b + d]
        ka = [peta.get(i, ks[i]) for i in range(len(ks))]
    gap_asli = len(ka) == len(ks)
    out, i0 = [], 0
    for i, k in enumerate(ks):
        nxt = ks[i + 1] if i + 1 < len(ks) else None
        if nxt is None:
            putus = True
        elif ada_tanda:
            putus = bool(AKHIR.search(k["w"]))
        else:
            g = (ka[i + 1]["s"] - ka[i]["e"]) if gap_asli else (nxt["s"] - k["e"])
            putus = g >= jeda
        if putus:
            out.append([i0, i])
            i0 = i + 1
    # kalimat sangat panjang dipecah di koma / jeda terbesar supaya batas tetap tersedia
    hasil = []
    for a, b in out:
        stack = [(a, b)]
        while stack:
            a, b = stack.pop(0)
            if ks[b]["e"] - ks[a]["s"] <= maks or b - a < 6:
                hasil.append((a, b))
                continue
            kand = [j for j in range(a + 2, b - 2) if ks[j]["w"].endswith((",", ";", ":"))] or list(range(a + 2, b - 2))
            j = max(kand, key=lambda j: (ks[j + 1]["s"] - ks[j]["e"], -abs(j - (a + b) / 2)))
            stack[:0] = [(a, j), (j + 1, b)]
    return [dict(s=ks[a]["s"], e=ks[b]["e"], teks=" ".join(x["w"] for x in ks[a:b + 1])) for a, b in hasil]


def cari(K, t):
    """Indeks kalimat yang memuat t; kalau t di celah, (sebelum, sesudah)."""
    for i, k in enumerate(K):
        if k["s"] <= t <= k["e"]:
            return i, i
        if t < k["s"]:
            return i - 1, i
    return len(K) - 1, len(K)


def awal(K, t):
    """Awal kalimat untuk sesuatu yang MASUK di t: kalimat yang memuat t (kalau t di paruh awalnya),
    selain itu kalimat berikutnya."""
    a, b = cari(K, t)
    if a == b:
        k = K[a]
        if t - k["s"] <= 0.5 * (k["e"] - k["s"]) or a + 1 >= len(K):
            return a
        return a + 1
    return min(b, len(K) - 1)


def akhir(K, t):
    """Kalimat yang harus selesai dulu sebelum sesuatu KELUAR di sekitar t."""
    a, b = cari(K, t)
    if a == b and a > 0 and t - K[a]["s"] < 0.4:
        return a - 1           # baru masuk kalimat baru: maksudnya selesai di batas sebelumnya
    return max(a, 0)


def kalimat_sesudah(K, t):
    """Indeks kalimat pertama yang dimulai pada/sesudah t."""
    for i, k in enumerate(K):
        if k["s"] >= t - 0.01:
            return i
    return len(K)


def set_mulai(g, baru):
    """Ubah mulai grafis tanpa merusak sinkron: daftar *_t (relatif ke mulai) ikut digeser."""
    d = baru - float(g["mulai"])
    for kk, v in g.items():
        if kk.endswith("_t") and isinstance(v, list):
            g[kk] = [round(max(0.0, float(x) - d), 3) for x in v]
    g["mulai"] = round(baru, 3)


def masuk_wadah(K, k0, tr):
    prev_e = K[k0 - 1]["e"] if k0 > 0 else 0.0
    # +0,15: grafis bebas sebelumnya (dipotong template di mulai+0,35*tr) baru memudar setelah kata terakhir
    return max(prev_e + 0.15, K[k0]["s"] - 0.6 * tr, 0.0) if k0 > 0 else 0.0


# ------------------------------------------------------------------ rapikan
def rapikan(R, K, intens, keluar, vs0, dur):
    R = copy.deepcopy(R)
    napas = NAPAS[intens]
    # aman dijalankan ulang: selesai yang sudah dikunci = akhir kata + ekor; kembalikan ke akhir kata dulu
    ekor_g = (keluar + CELAH) if R.get("kunci_narasi") else 0.0
    kam = R.setdefault("kamera", [])
    lays = [e for e in kam if e.get("jenis") == "layout"]
    ads = R.get("adegan", [])
    # 0. rentang mesin kreator (mode gabungan) -> batas kalimat; grafis bebas otomatis menghindarinya
    kr = R.get("kreator") or {}
    rentang = []
    for m, s in sorted(kr.get("rentang", [])):
        m2 = 0.0 if m < 0.5 else round(max(K[awal(K, m)]["s"] - 0.05, 0.0), 3)
        s2 = dur if s >= dur - 0.3 else round(min(K[akhir(K, s)]["e"] + CELAH, dur), 3)
        if s2 - m2 < 1.0:
            LOG.append(f"rentang kreator {m:.2f}-{s:.2f}: DIBUANG (kurang dari satu kalimat)")
            continue
        if (m2, s2) != (round(m, 3), round(s, 3)):
            LOG.append(f"rentang kreator {m:.2f}-{s:.2f} -> {m2:.2f}-{s2:.2f} (batas kalimat; sesuaikan elemen di "
                       f"rencana kreator)")
        rentang.append([m2, s2])
    if kr:
        kr["rentang"] = rentang
    # 1. wadah (layout + adegan) -> batas kalimat
    wadah = [("layout", e) for e in lays] + [("adegan", A) for A in ads]
    wadah.sort(key=lambda x: float(x[1]["mulai"]))
    for _, e in wadah:
        e["_asli"] = (float(e["mulai"]), float(e["selesai"]))
    batas_akhir, simpan = -1e9, []
    for jenis, e in wadah:
        tr = max(0.4, float(e.get("transisi", 0.5))) if jenis == "layout" else \
            max(0.45, float(e.get("durasi_transisi", 0.5)))
        k0 = awal(K, e["_asli"][0])
        while k0 < len(K) and masuk_wadah(K, k0, tr) < batas_akhir + 0.3:
            k0 += 1
        k1 = max(akhir(K, e["_asli"][1] - (tr + ekor_g if ekor_g else 0.0)), k0)
        while k1 + 1 < len(K) and K[k1]["e"] - K[k0]["s"] < MIN_WADAH:
            k1 += 1
        if k0 >= len(K) or K[k1]["e"] - K[k0]["s"] < MIN_WADAH * 0.8:
            LOG.append(f"{jenis} {e['_asli'][0]:.2f}: DIBUANG (tidak ada ruang kalimat utuh sesudah wadah sebelumnya)")
            e["_buang"] = True
            continue
        m = masuk_wadah(K, k0, tr)
        sel = K[k1]["e"] + tr + CELAH + keluar
        if sel > dur - 0.05:
            # kalimatnya berakhir di ujung video: tidak ada ruang untuk animasi keluar, jadi wadah bertahan sampai habis
            sel = dur + tr + CELAH + keluar
        if (round(m, 2), round(sel, 2)) != (round(e["_asli"][0], 2), round(e["_asli"][1], 2)):
            LOG.append(f"{jenis} {e['_asli'][0]:.2f}-{e['_asli'][1]:.2f} -> {m:.2f}-{sel:.2f} "
                       f"(masuk di awal kalimat, keluar setelah \"...{K[k1]['teks'][-40:]}\")")
        e["mulai"], e["selesai"], e["_tr"], e["_k1"] = round(m, 3), round(sel, 3), tr, k1
        batas_akhir = sel
        simpan.append((jenis, e))
    R["kamera"] = [e for e in kam if not (e.get("jenis") == "layout" and e.get("_buang"))]
    R["adegan"] = [A for A in ads if not A.get("_buang")]

    def wadah_dari(g):
        a0, a1 = float(g["mulai"]), float(g["selesai"])
        for jenis, e in simpan:
            m, s = e["_asli"]
            if min(a1, s) - max(a0, m) >= 0.5 * (a1 - a0) and g.get("gaya") != "penuh":
                return jenis, e
        return None, None

    # 2. grafis
    def atur(g, e=None, jenis=None, terakhir=False):
        k = akhir(K, float(g["selesai"]) - ekor_g)
        sel = K[k]["e"] + keluar + CELAH
        if jenis == "layout":
            sel = min(sel, e["selesai"] - 0.9 * e["_tr"])
            set_mulai(g, max(float(g["mulai"]), e["mulai"] + 0.8 * e["_tr"] + 0.02))
        elif jenis == "adegan":
            set_mulai(g, max(float(g["mulai"]), e["mulai"] + 0.6 * e["_tr"] + 0.02))
            sel = e["selesai"] if terakhir else min(sel, e["selesai"] - 0.5 * e["_tr"])
        g["selesai"] = round(sel, 3)

    bebas, per_wadah = [], {}
    for g in R.get("grafis", []):
        g["_a"] = (float(g["mulai"]), float(g["selesai"]))
        jenis, e = wadah_dari(g)
        if e is not None and e.get("_buang"):
            LOG.append(f"{g['jenis']} {g['_a'][0]:.2f}: DIBUANG ikut wadahnya")
            g["_buang"] = True
            continue
        (per_wadah.setdefault(id(e), (jenis, e, []))[2] if e is not None else bebas).append(g)
    for A in R.get("adegan", []):
        for g in A.get("grafis", []):
            g["_a"] = (float(g["mulai"]), float(g["selesai"]))
            per_wadah.setdefault(id(A), ("adegan", A, []))[2].append(g)

    # bab: mulai di awal kalimat, kartu bab eksplisit sampai kalimat pertamanya selesai
    bab = sorted(R.get("bab", []), key=lambda b: b["mulai"])
    for i, b in enumerate(bab):
        k = awal(K, float(b["mulai"])) if b["mulai"] > 0.5 else 0
        b["mulai"] = round(K[k]["s"], 3) if b["mulai"] > 0.5 else 0
        if i == 0 and b["mulai"] <= 0.5 or R.get("kartu_bab_otomatis") is False:
            continue
        sel = K[k]["e"] + keluar + CELAH
        bebas.append({"jenis": "kartu_bab", "mulai": b["mulai"], "selesai": round(sel, 3), "no": i + 1,
                      "judul": b["judul"], "gaya": "pita" if K[k]["e"] - K[k]["s"] <= 3.5 else "chip",
                      "_a": (b["mulai"], sel), "_prioritas": True})
    if bab:
        R["kartu_bab_otomatis"] = False

    for jenis, e, lst in per_wadah.values():
        lst.sort(key=lambda g: g["_a"][0])
        kept = []
        for n, g in enumerate(lst):
            atur(g, e, jenis, terakhir=(n == len(lst) - 1))
            if kept and g["mulai"] < kept[-1]["selesai"]:
                a = kept[-1]
                ks = kalimat_sesudah(K, a["selesai"] - keluar - CELAH)   # kalimat setelah kalimat grafis lama
                baru = max(a["selesai"], K[ks]["s"] - 0.1) if ks < len(K) else 1e9
                if g["selesai"] - baru < MIN_GRAFIS:
                    LOG.append(f"{g['jenis']} {g['_a'][0]:.2f} (dalam {jenis}): DIBUANG, bertabrakan dengan "
                               f"{a['jenis']} yang kalimatnya belum selesai")
                    g["_buang"] = True
                    continue
                LOG.append(f"{g['jenis']} {g['_a'][0]:.2f} (dalam {jenis}): mulai {g['mulai']:.2f} -> {baru:.2f} "
                           f"(menunggu kalimat {a['jenis']} selesai)")
                set_mulai(g, baru)
            kept.append(g)

    # grafis bebas: sampai akhir kalimat, tidak melintasi wadah, napas antar babak
    wadah_t = sorted([(e["mulai"], e["selesai"]) for _, e in simpan if not e.get("_buang")] +
                     [tuple(x) for x in rentang])
    bebas.sort(key=lambda g: (g["_a"][0], not g.get("_prioritas")))
    kept, ujung, ujung_besar = [], -1e9, -1e9
    for g in bebas:
        if g["jenis"] == "kartu_bab":
            g["_prioritas"] = True
        else:
            atur(g)
        lt3 = g["jenis"] in ("lower_third", "kartu_bab")
        nxt = [m for m, s in wadah_t if m > g["mulai"] - 0.01]
        prev = [s for m, s in wadah_t if m <= g["mulai"] - 0.01]
        # lower third & kartu bab elemen kecil: yang berikutnya cukup menunggu ia keluar (tanpa napas)
        batas_mulai = max([ujung, ujung_besar + napas] + [s + napas for s in prev])
        if nxt and g["selesai"] > nxt[0] + 0.35 * 0.5:
            # kalimat grafis ini menyeberang ke wadah berikutnya: selesai di kalimat sebelum wadah masuk
            k = akhir(K, nxt[0] + 0.3)
            g["selesai"] = round(min(g["selesai"], K[k]["e"] + keluar + CELAH, nxt[0] + 0.17), 3)
        if g["mulai"] < batas_mulai and not g.get("_prioritas"):
            ka_, kb_ = cari(K, batas_mulai)
            if ka_ != kb_ or batas_mulai - K[ka_]["s"] <= 0.4:
                baru = batas_mulai                    # di celah / awal kalimat: boleh langsung masuk
            else:
                ks = kalimat_sesudah(K, batas_mulai)  # tunggu kalimat berikutnya
                baru = K[ks]["s"] - 0.1 if ks < len(K) else 1e9
            if g["selesai"] - baru < MIN_GRAFIS:
                LOG.append(f"{g['jenis']} {g['_a'][0]:.2f}: DIBUANG, baru boleh masuk {batas_mulai:.2f} "
                           f"(animasi sebelumnya + napas {napas:.1f} dtk) dan kalimatnya keburu habis")
                continue
            LOG.append(f"{g['jenis']} {g['_a'][0]:.2f}: mulai -> {baru:.2f} (napas/kalimat sebelumnya belum selesai)")
            set_mulai(g, baru)
        elif g.get("_prioritas"):
            # kartu bab tidak memotong grafis/wadah yang kalimatnya belum selesai: ia yang menunggu
            tunggu = max([ujung] + [s for m, s in wadah_t if m <= g["mulai"] + 0.3])
            if tunggu > g["mulai"]:
                if g["selesai"] - tunggu < 1.5:
                    LOG.append(f"kartu_bab {g['_a'][0]:.2f}: dilewati, layar masih dipakai sampai {tunggu:.2f} "
                               f"(indikator progres tetap menandai bab)")
                    continue
                LOG.append(f"kartu_bab {g['_a'][0]:.2f}: mulai -> {tunggu:.2f} (menunggu animasi sebelumnya keluar)")
                g["mulai"] = round(tunggu, 3)
        if g["selesai"] - g["mulai"] < 0.5:
            LOG.append(f"{g['jenis']} {g['_a'][0]:.2f}: DIBUANG (sisa durasi terlalu pendek)")
            continue
        if (g["mulai"], g["selesai"]) != tuple(round(x, 3) for x in g["_a"]) and g["jenis"] != "kartu_bab":
            LOG.append(f"{g['jenis']} {g['_a'][0]:.2f}-{g['_a'][1]:.2f} -> {g['mulai']:.2f}-{g['selesai']:.2f}")
        kept.append(g)
        ujung = max(ujung, g["selesai"])
        if not lt3:
            ujung_besar = max(ujung_besar, g["selesai"])
    semua = kept + [g for _, _, lst in per_wadah.values() for g in lst
                    if not g.get("_buang") and not any(g is x for A in R.get("adegan", []) for x in A.get("grafis", []))]
    R["grafis"] = sorted(semua, key=lambda g: g["mulai"])
    for A in R.get("adegan", []):
        A["grafis"] = [g for g in A.get("grafis", []) if not g.get("_buang")]

    # 3. kamera: whip di batas kalimat; efek "bumbu" dikurangi sesuai intensitas
    kam2, shake_t = [], -1e9
    for e in R["kamera"]:
        j = e.get("jenis")
        if j == "whip":
            k = akhir(K, float(e["mulai"]))
            e["mulai"] = round(K[k]["e"] + 0.02, 3)
        if j in ("shake", "miring") and intens == "kalem":
            LOG.append(f"{j} {e['mulai']}: dihapus (intensitas kalem)")
            continue
        if j == "shake" and intens == "sedang":
            if float(e["mulai"]) - shake_t < 45:
                LOG.append(f"shake {e['mulai']}: dihapus (maks 1 per 45 dtk di intensitas sedang)")
                continue
            shake_t = float(e["mulai"])
        kam2.append(e)
    R["kamera"] = kam2
    kp = R.setdefault("kamera_potong", {})
    for kk, v in POTONG[intens].items():
        kp.setdefault(kk, v)
    # 4. default tenang (hanya kalau belum diisi user/rencana)
    cap = R.setdefault("caption", {})
    cap.setdefault("warna_per_kalimat", False)
    if intens != "energik":
        cap.setdefault("variasi_sorot", [vs0])
    gy = R.setdefault("gaya", {})
    if intens == "kalem":
        gy.setdefault("melayang", False)
    R["kunci_narasi"] = {"intensitas": intens, "napas": napas}
    # bersihkan kunci bantu
    for e in R["kamera"] + R.get("adegan", []):
        for kk in ("_asli", "_tr", "_k1", "_buang"):
            e.pop(kk, None)
    for g in R["grafis"] + [g for A in R.get("adegan", []) for g in A.get("grafis", [])]:
        for kk in ("_a", "_prioritas", "_buang"):
            g.pop(kk, None)
    return R


# ------------------------------------------------------------------ cek
def cek(sc, K, dur):
    S, G = sc.S, sc.GAYA
    kel = G.get("keluar", 0.3)
    ev = []
    for m, sel, mode, tr, *_ in S["layout"]:
        ev += [("masuk", m, f"layout {mode} masuk"), ("keluar", sel - tr, f"layout {mode} keluar")]
    for A in S.get("adegan", []):
        tr = A.get("durasi_transisi", 0.5)
        ev += [("masuk", A["mulai"], "adegan masuk"), ("keluar", A["selesai"] - tr, "adegan keluar")]
    for g in S["grafis"]:
        if g["selesai"] < dur - 0.1:
            ev.append(("keluar", g["selesai"] - kel, f"{g['jenis']} keluar"))
    for m, d, _ in S.get("whip", []):
        ev.append(("keluar", m, "whip"))
    salah = []
    # mode gabungan: pergantian mesin di batas kalimat, dan tidak ada babak studio di dalam rentang kreator
    rk = S.get("kreator_rentang", [])
    babak_s = [(m, sel, f"layout {mode}") for m, sel, mode, *_ in S["layout"]] + \
              [(A["mulai"], A["selesai"], "adegan") for A in S.get("adegan", [])] + \
              [(g["mulai"], g["selesai"], g["jenis"]) for g in S["grafis"]]
    for a, b in rk:
        ev += [("masuk", a, "mode kreator masuk")] * (a > 0.05) + [("keluar", b, "mode kreator keluar")] * (b < dur - 0.05)
        for m, sel, nm in babak_s:
            if m < b - 0.05 and sel > a + 0.05:
                salah.append(f"{m:7.2f}  {nm} ({m:.2f}-{sel:.2f}) jatuh di rentang mesin kreator {a:.2f}-{b:.2f} "
                             f"dan tidak akan terlihat utuh; pindahkan atau hapus")
    for e in S["kreator"].efek if S.get("kreator") else []:
        if not any(a - 0.05 <= e.mulai and e.selesai <= b + 0.05 for a, b in rk):
            salah.append(f"{e.mulai:7.2f}  elemen kreator {e.jenis} ({e.mulai:.2f}-{e.selesai:.2f}) keluar dari rentangnya "
                         f"dan akan terpotong")
    for tipe, t, nama in sorted(ev, key=lambda x: x[1]):
        for k in K:
            dalam = k["s"] + TOLERANSI < t < k["e"] - 0.02
            if dalam:
                salah.append(f"{t:7.2f}  {nama:28s} di tengah kalimat \"{k['teks'][:70]}\" "
                             f"({k['s']:.2f}-{k['e']:.2f})")
                break
    # kepadatan: babak per menit
    babak = sorted([m for m, *_ in S["layout"]] + [A["mulai"] for A in S.get("adegan", [])] +
                   [g["mulai"] for g in S["grafis"] if "_layout" not in g and "_adegan" not in g
                    and g["jenis"] not in ("lower_third", "kartu_bab")])
    per_menit = len(babak) / max(dur / 60, 1e-6)
    return salah, per_menit, len(babak)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["rapikan", "cek"])
    ap.add_argument("--scene", default="scene.py")
    ap.add_argument("--rencana", default="rencana.json")
    ap.add_argument("--intensitas", default="", help="kalem | sedang | energik (default: dari rencana, lalu sedang)")
    a = ap.parse_args()
    R = muat(a.rencana, {})
    info = muat(R.get("info", "build/info_potong.json")) or muat("build/info.json")
    kj = muat(R.get("kata", "build/kata_potong.json"), {"kata": []})
    asli = (muat("build/kata.json", {}) or {}).get("kata") if "potong" in R.get("kata", "kata_potong") else None
    K = kalimat(kj.get("kata", []), asli)
    if not K:
        sys.exit("Tidak ada kata di transkrip: kunci narasi butuh kata_potong.json.")
    dur = float(info["durasi"])
    sc = load_scene(a.scene)
    if a.mode == "rapikan":
        intens = (a.intensitas or R.get("kunci_narasi", {}).get("intensitas") or "sedang").lower()
        if intens not in NAPAS:
            sys.exit("intensitas harus kalem, sedang, atau energik")
        sc.terapkan_tema(R.get("gaya", {}).get("tema") or "editorial")
        keluar = float(R.get("gaya", {}).get("keluar", sc.GAYA.get("keluar", 0.3)))
        vs0 = (R.get("caption", {}).get("variasi_sorot") or sc.GAYA["caption"].get("variasi_sorot") or ["kotak"])[0]
        if not os.path.exists("rencana_sebelum_kunci.json"):
            json.dump(R, open("rencana_sebelum_kunci.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        R2 = rapikan(R, K, intens, keluar, vs0, dur)
        json.dump(R2, open(a.rencana, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(f"{len(K)} kalimat terdeteksi. Intensitas {intens}, napas {NAPAS[intens]} dtk.")
        print("Perubahan:" if LOG else "Tidak ada perubahan jadwal.")
        for x in LOG:
            print("  -", x)
        print(f"-> {a.rencana} (cadangan: rencana_sebelum_kunci.json)")
        return
    W, H = int(info["W"]), int(info["H"])
    sc.setup(W, H, info, R)
    salah, pm, nb = cek(sc, K, dur)
    batas = {"kalem": 2.0, "sedang": 4.0, "energik": 7.0}[R.get("kunci_narasi", {}).get("intensitas", "sedang")]
    maks = int(batas * dur / 60 + 1)
    print(f"{len(K)} kalimat, {nb} babak visual besar ({pm:.1f}/menit; batas {batas}/menit = maks {maks} untuk "
          f"video {dur:.0f} dtk). Lower third & kartu bab tidak dihitung.")
    ramai = nb > maks
    if ramai:
        print(f"PERINGATAN: terlalu ramai. Kurangi grafis bebas/layout di rencana.json sampai <= {maks}.")
    if salah:
        print(f"GAGAL: {len(salah)} masalah (transisi sebelum kalimat selesai, atau bentrok rentang kreator):")
        for x in salah:
            print("  -", x)
        sys.exit(1)
    print("LULUS: semua transisi keluar/pergantian dimulai setelah kalimatnya selesai diucapkan.")
    sys.exit(2 if ramai else 0)


if __name__ == "__main__":
    main()
