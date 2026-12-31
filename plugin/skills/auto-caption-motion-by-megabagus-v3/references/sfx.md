# SFX: sintetis dan rekaman

Versi GitHub skill ini **tidak menyertakan file rekaman**. SFX peran (whoosh, pop, ding, dan lainnya) dibuat sintetis oleh skrip dan video tetap jadi. Periksa dulu apakah `assets/sfx/` ada:

- **Tidak ada** → pakai SFX peran saja. Id di bagian 2 tidak bisa dipakai. User punya file SFX sendiri → tulis path filenya di `"file"`.
- **Ada** → katalog 100 id (`assets/pustaka_sfx.json`) aktif, dengan audio di `assets/sfx/<id>.ogg`. Katalog mencatat nama rekaman asli dan titik potongnya, disusun dari paket "100 SFX Bundle" Artlist. Rekamannya tidak dibagikan di sini karena ketentuan Artlist melarang asetnya disebarkan sebagai file terpisah.

Katalog disusun dari nama file dan pengukuran bentuk suara, bukan dari mendengarkan. Kalau user bilang satu bunyi kurang cocok, ganti id-nya.

## 1. Dua cara SFX masuk

**SFX peran, otomatis.** Kedua mesin meminta `whoosh`, `swoosh`, `pop`, `klik`, `impact`, `ding`, `riser`, `glitch`. `pustaka_sfx.py siapkan` mengisinya dengan rekaman (kalau ada) sesuai rasa tema, dengan beberapa variasi yang digilir. `pop` tetap sintetis karena pustaka ini tidak punya bunyi pop pendek.

| Rasa | Tema | Karakter |
|---|---|---|
| tenang | `dokumenter`, `puitis`, `emas`, `kisah`; Studio `eksekutif`, `minimal`, `akademik`, `pelatihan`, `kesehatan`, `religi`, `mewah`, `alam`, `kecantikan`, `podcast` | whoosh lembut, hantaman sub dalam |
| bersih | selain itu | whoosh modern, hantaman pendek |
| meledak | `elektrik`, `neon`, `bara`; Studio `pop`, `promo`, `gaming`, `olahraga` | whoosh kuat, boom sinematik |

**SFX ucapan, dipilih Claude.** Bunyi nyata yang cocok dengan kata yang diucapkan atau gambar yang tampil. Cari id-nya:

```
python <SKILL>/scripts/pustaka_sfx.py cari "foto kamera"
python <SKILL>/scripts/pustaka_sfx.py daftar
```

Lalu tulis di rencana, `t` = awal kata pemicunya:

| Tempat | Contoh |
|---|---|
| Kreator, tambahan | `"sfx_manual": [{"t": 12.4, "file": "ketik", "db": -12}]` |
| Kreator, mengganti bunyi satu elemen | `{"jenis": "bingkai_media", ..., "sfx": "kamera"}` |
| Studio | `"sfx": [{"t": 12.4, "file": "ketik", "db": -12}]` |
| Suasana (jenis `latar`), wajib `sampai` | `{"t": 8.0, "sampai": 14.5, "file": "amb_hujan", "db": -16}` |

## 2. Memilih

| Isi ucapan | Id |
|---|---|
| Mengetik, email, coding | `ketik` |
| Klik, pilih, daftar | `klik_mouse`, `ui_tombol` |
| Foto, momen, dokumentasi | `kamera` |
| Peluang datang, tamu | `ketuk_pintu`, `pintu` |
| Tanda tangan, mencatat | `pena`, `kertas` |
| Salah, ditolak | `error`; gagal yang lucu: `trombon` |
| Benar, selesai, tercapai | `denting`, `bel` |
| AI, data, aplikasi | `ui_bleep`, `ui_data`, `whoosh_fiksi` |
| Turun, merosot | `turun` |
| Pengungkapan, "dan hasilnya…" | `pengangkat` atau `drum_roll`, berakhir tepat di kata hasilnya, lalu `impact` |
| Pindah bab besar | `whoosh_berat` |
| Memasak, minuman | `desis`, `tuang`, `kaleng` |
| Berjuang, melawan | `tinju` |
| Cerita di tempat tertentu | `amb_kota`, `amb_hujan`, `amb_pantai`, `amb_hutan`, `amb_acara`, ... |

## 3. Aturan

1. **Hanya saat diperlukan.** Video tanpa SFX ucapan itu normal. Batas: 2–4 per menit di Kreator, 1–2 di Studio, di luar SFX peran. Tema tenang lebih sedikit lagi.
2. Bunyi harus cocok dengan arti kalimatnya. Kiasan boleh kalau langsung dipahami ("peluang mengetuk"), sekali per video.
3. Jangan menimpa kata penting: `db` -10 s/d -14 untuk aksen, -14 s/d -20 untuk suasana. Bunyi > 1,5 dtk ditaruh di jeda atau lebih pelan.
4. Satu bunyi per momen. `sfx_manual` yang berjarak < 0,25 dtk dari bunyi otomatis menggantikannya.
5. Suasana hanya di adegan atau cuplikan yang menggambarkan tempat itu, 3–15 dtk, satu per waktu. `amb_acara`, `amb_stasiun`, `amb_wisata` berisi suara orang: jangan di bawah kalimat penting.
6. Bertanda sensitif (`tembakan`, `amb_perang`, `amb_polisi`, `tulang`, `marah_*`, `geraman`): hanya kalau isi videonya memang tentang itu atau user memintanya.
7. Untuk `kajian`, duka, kesehatan, dan pesan pimpinan: tanpa bunyi lucu dan tanpa boom.

## 4. Menyiapkan

Sesudah rencana final, sebelum `campur_audio.py`:

```
python <SKILL>/scripts/pustaka_sfx.py siapkan --rencana rencana.json --rencana build/sfx_otomatis.json --out build/sfx
```

- Mode Gabungan: tambah `--rencana rencana_kreator.json`. `rencana.json` ditulis pertama karena menentukan rasa; paksa dengan `--rasa`.
- Perintah ini juga membuat SFX sintetis untuk yang tidak ada di pustaka, jadi `buat_sfx.py` tidak perlu dijalankan terpisah.
- Suasana tersedia sampai ± 45 dtk per id, jauh di atas batas aturan 5.
- `SFX TIDAK SIAP` = id salah atau filenya tidak ada. Perbaiki id-nya.
- `build/sfx/sumber.json` mencatat asal setiap bunyi.

SFX rekaman hanya untuk dipakai di dalam video. Jangan membagikan file audionya secara terpisah.
