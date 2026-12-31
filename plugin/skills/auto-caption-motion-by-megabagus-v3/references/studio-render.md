# Mode Studio: format rencana, cek transisi, jebakan

Perintah persiapan, audio, dan ekspor ada di `jalur-bersama.md`; urutan kerja di `studio-alur.md`.

## 1. Kunci `rencana.json`

Contoh lengkap ada di docstring `scene.py`. Semua waktu memakai linimasa setelah potong hening, diambil dari `kata_potong.json`. Path gambar relatif terhadap folder `scene.py`.

| Kunci | Isi |
|---|---|
| `info`, `kata`, `wajah`, `peta_potong` | Path data. Isi `info` dan `kata` dengan versi `_potong` |
| `gaya` | `tema` (kunci dari `studio-tema.md`; diterapkan lebih dulu, kunci lain menimpanya). Override: `aksen`, `variasi`, `kartu_konsisten`, `latar_konsisten`, `palet` (preset `cerah`/`hangat`/`sejuk`/`tonal` atau daftar hex), `font_judul`/`font_tebal`/`font_biasa` (kunci keluarga di `fonts/` atau path TTF), `skala_judul`, `pola_kartu`, `pola_masuk`, `pola_tipo`, `pola_rata`, `pola_transisi_layout`, `pola_transisi_adegan`, `pola_latar_adegan`, `pola_latar_layout`, `melayang`, `kartu`, `kartu_gelap`, `latar_layout`, `latar_adegan`, `latar_gelap`, `sudut`, `masuk`, `keluar`, `kamera{ikuti_wajah, posisi_wajah_y, maks_zoom}` |
| `caption` | `preset`, `huruf_besar`, `ukuran`, `posisi_y`, `maks_kata`, `maks_karakter`, `buang_filler`, `sorot`, `variasi_sorot`, `warna_per_kalimat` (`studio-caption.md`) |
| `kamera` | Efek kamera dan layout (`studio-kamera-dan-animasi.md` bagian 2–3) |
| `kamera_potong` | `{"aktif": "auto", "skala": ..., "min_jarak": ...}`: punch-in otomatis di jump cut. Nilainya diisi `kunci_narasi.py` sesuai intensitas kalau kosong |
| `grafis` | Daftar grafis (bagian 4) |
| `adegan` | `mulai`, `selesai`, `transisi` (`bentuk`/`wipe`/`tirai`/`zoom`), `latar`, `warna`, `pola`, `parallax`, `durasi_transisi`, `grafis[]` (bagian 4b) |
| `bab`, `kartu_bab_otomatis`, `progres` | `[{"judul", "mulai"}]`; kartu bab dan indikator progres (bagian 4c) |
| `sfx` | `[{"t": detik, "file": "pop", "db": -4}]`; `file` = nama peran atau id katalog rekaman (`sfx.md`) |
| `logo` | `{"file", "posisi": "kanan_atas/kiri_atas/kanan_bawah/kiri_bawah", "lebar", "opasitas"}` |
| `kreator` | Hanya Mode Gabungan (`gabungan.md`) |

Kunci opsional per item grafis: `"warna"`, `"kartu"` (`terang`/`gelap`/`aksen`/`kaca`), `"masuk"` (`naik`/`sapu`/`pop`/`mask`/`geser`/`fokus`), `"tipo"` (`kata`/`mask`/`huruf`/`skala`), `"rata"` (`tengah`/`kiri`), `"area": [x0, y0, x1, y1]` (0..1), `"tutup_caption": true`, `"tumpuk": true`. Di layout: `"gaya_transisi"` (`skala`/`tirai`/`pantul`), `"warna"`, `"latar"`. Di adegan: `"pola"` (`bentuk`/`titik`/`garis`/`gradien`/`polos`).

## 2. Cek transisi (wajib sebelum render penuh)

```
python <SKILL>/scripts/cek_transisi.py --scene scene.py --info build/info_potong.json
python <SKILL>/scripts/cek_transisi.py --scene scene.py --info build/info_potong.json --hanya layout,adegan --thumb 320
```

Skrip merender frame di setiap batas transisi menjadi contact sheet bertanda waktu, dan mencetak penyesuaian jadwal otomatis dari template. Pastikan:
- di frame kata terakhir kalimat, grafis dan kartu pembicara masih utuh, baru bergerak sesudahnya;
- grafis lama sudah hilang sebelum kartu pembicara atau adegan bergerak;
- tidak ada kartu/teks di atas video penuh saat layout masuk atau keluar;
- grafis adegan hanya terlihat di dalam bentuk transisi;
- caption tidak meloncat (boleh memudar sebentar di tengah transisi);
- frame paling kanan tiap baris hanya berisi tampilan baru;
- teks di atas warna aksen terbaca.

Grafis digeser lebih dari ±0,5 dtk atau dibuang → perbaiki `rencana.json`, ulangi `rapikan`, `cek`, lalu cek transisi.

## 3. Render dan jebakan

```
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --only awal,tengah,akhir
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --ulang 42-55.5
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --width 1080 --height 1920
```

Baris kedua untuk revisi lokal, baris ketiga untuk reframe landscape → portrait (crop mengikuti wajah; ubah lebar dan tinggi bersama, bilangan genap; sertakan juga ukuran itu di `--frame`, `--ulang`, dan render penuh).

- `render()` harus deterministik: hanya bergantung pada frame sumber dan `t`. Jangan menyimpan state antar frame.
- Chunk 20 detik. Render uji `--only` ikut dipakai render penuh, jadi rencana yang berubah sesudahnya perlu `--ulang`.
- **Wajah bergetar saat zoom**: ulangi `subjek.py lacak --fps 5`, atau `kamera.ikuti_wajah: false`.
- **Grafis terlalu kecil**: areanya sempit (pita atas di portrait). Pakai layout, adegan, atau `"area"`.
- **Grafis tertinggal atau di posisi salah**: `"area"`/`"tumpuk"` manual, atau `scene.py` dari versi lama. Salin ulang template dan jalankan cek transisi.
- **Tampilan tidak sesuai pilihan konsistensi**: cek `"variasi"`, dan pastikan tidak ada `"warna"`/`"kartu"` per item yang bertentangan.
- **Gerak terasa sama terus**: `pola_masuk`/`pola_tipo` diisi satu nilai, atau `"masuk"`/`"tipo"` diisi manual di setiap grafis.
- **Kartu bab bertabrakan**: kartu otomatis menunggu layar kosong. Kalau dibuat manual, pilih `"gaya": "chip"` saat ada grafis lain.
- **Tepi hitam saat miring**: kurangi `derajat`.
- **Memori habis**: kurangi `--workers`, kecilkan gambar user yang sangat besar.
