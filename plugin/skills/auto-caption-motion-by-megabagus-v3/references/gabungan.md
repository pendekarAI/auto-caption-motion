# Mode Gabungan: hook Kreator, isi Studio

Satu render, satu linimasa, satu warna aksen. Scene Studio menyerahkan rentang waktu tertentu ke mesin Kreator; di luar rentang itu Studio yang menggambar. Cocok untuk penjelasan yang butuh pembuka kuat, atau penutup dengan CTA raksasa.

## Kapan dipakai

- Rentang Kreator yang wajar: hook 3–8 detik pertama, penutup 3–6 detik, dan di video > 2 menit re-hook 3–6 detik tiap ±60 detik. Kalau Kreator mengisi lebih dari ±sepertiga video, lebih rapi memakai Mode Kreator penuh.
- Tidak mendukung reframe: ukuran hasil harus sama dengan video kerja. Butuh reframe → Mode Studio.
- Pilih pasangan tema yang serasi:

| Tema Studio | Tema Kreator |
|---|---|
| `editorial`, `minimal`, `edukasi`, `pelatihan` | `tipografi` |
| `korporat`, `startup`, `eksekutif`, `finansial` | `agensi`, `podium` kalau hook-nya penjelasan ahli, atau `halo` kalau pertanyaan/angka |
| `tekno`, `gaming` | `elektrik`, `neon`, atau `terakota` kalau hook-nya menunjukkan aplikasi |
| `motivasi`, `olahraga` | `bara` |
| `podcast`, `berita`, `alam` | `dokumenter` |
| `religi`, `mewah` | `emas` |
| `pelatihan`, `kesehatan`, kalau pembukanya cerita dan user punya cuplikan | `kisah` |
| `kecantikan`, `retro` | `puitis` |
| `pop`, `promo`, `vlog`, lainnya | `kreator` |

Hook dan penutup boleh memakai tema Kreator berbeda: isi `"babak"` di `rencana_kreator.json` (`otomatis.md` bagian 5), satu babak per rentang, maksimal 2 tema. `mulai` babak kedua = awal rentang kedua.

Aksen Kreator otomatis mengikuti aksen tema Studio, kecuali `rencana_kreator.json` mengisi `gaya.aksen` sendiri.

## Dua file rencana

`rencana.json` (format Studio) ditambah blok `kreator`:

```json
{
  "info": "build/info_potong.json",
  "kata": "build/kata_potong.json",
  "gaya": {"tema": "korporat", "variasi": "konsisten"},
  "kreator": {"rencana": "rencana_kreator.json", "rentang": [[0, 6.9]], "skrip": "<SKILL>/scripts"},
  "kamera": [{"jenis": "layout", "mode": "split_atas", "mulai": 7.0, "selesai": 12.8}],
  "grafis": [{"jenis": "poin", "mulai": 8.0, "selesai": 12.1, "judul": "Tiga langkah", "poin": ["Kumpulkan", "Bersihkan", "Analisis"], "poin_t": [0.1, 1.1, 2.0]}]
}
```

`rencana_kreator.json` (format Kreator) hanya berisi elemen di dalam rentang:

```json
{
  "tema": "agensi",
  "info": "build/info_potong.json",
  "kata": "build/kata_potong.json",
  "kamera": [{"mulai": 0, "skala": 1.0}, {"mulai": 4.05, "skala": 1.12}],
  "efek": [
    {"jenis": "teks_belakang", "mulai": 0.2, "selesai": 1.2, "baris": ["DATA ANDA"]},
    {"jenis": "teks_besar", "mulai": 4.1, "selesai": 5.4, "teks": "BELUM RAPI"}
  ]
}
```

- `skrip` = path folder `scripts/` skill ini, ditulis lengkap.
- Waktu di kedua file memakai linimasa yang sama. `info` dan `kata` Kreator selalu disamakan dengan milik Studio saat render.
- Jangan memakai `rona`: warna video akan meloncat saat berganti ke Studio. `suasana` wajib diberi `mulai` dan `selesai` di dalam rentang.
- Semua elemen Kreator harus **selesai di dalam rentang**, dan tidak ada layout, adegan, atau grafis Studio di dalam rentang. `kunci_narasi.py cek` menolak keduanya.

## Langkah

Siapkan folder kerja seperti `studio-alur.md` bagian 3, susun rencana Kreator menurut `kreator-alur.md` dan rencana Studio menurut `studio-alur.md`, lalu:

```
python <SKILL>/scripts/kunci_narasi.py rapikan --scene scene.py --intensitas sedang
python <SKILL>/scripts/subjek.py masker --info build/info_potong.json --rencana rencana_kreator.json
python <SKILL>/scripts/render_kreator.py --rencana rencana_kreator.json --cek
python <SKILL>/scripts/kunci_narasi.py cek --scene scene.py
python <SKILL>/scripts/cek_transisi.py --scene scene.py --info build/info_potong.json
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --frame 0.9,4.6,6.8,7.0,9.5
```

1. `rapikan` menggeser rentang ke batas kalimat. Kalau rentangnya bergeser, sesuaikan elemen di `rencana_kreator.json` (skrip ini tidak mengubah file itu).
2. `render_kreator.py --cek` menilai seluruh durasi video, jadi peringatan "bagian kosong" di luar rentang boleh diabaikan. Selain itu harus LULUS. Perintah ini juga menulis `build/sfx_otomatis.json`.
3. Lihat frame tepat sebelum dan sesudah pergantian mesin. Framing kamera bisa berganti di titik itu; samakan skala terakhir Kreator dengan 1.0 kalau loncatannya mengganggu.
4. Jangan menjalankan render penuh `render_kreator.py` di sini. Render dan penggabungan memakai `render_studio.py`; audio memakai dua `--rencana` (`jalur-bersama.md` bagian 6–7).

Caption berganti gaya dari Kreator ke Studio di batas rentang. Kelompok caption yang dimulai di dalam rentang tidak ditampilkan ulang oleh Studio.
