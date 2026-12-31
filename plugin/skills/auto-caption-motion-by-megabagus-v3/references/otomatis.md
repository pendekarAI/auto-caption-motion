# Tema Otomatis (default): Claude memilih dan memadukan tema

Berlaku setiap kali user **tidak menyebut tema**. Jangan menanyakan tema. Baca isi videonya, pilih dari ke-39 tema, padukan 2–4 tema yang relevan, sebutkan pilihannya dalam satu-dua kalimat, lalu lanjut bekerja. User menyebut satu tema → pakai tema itu saja sepanjang video. User memberi video referensi → tema yang paling mirip menjadi tema utama.

"Gabungan semua tema" berarti semua tema menjadi calon, bukan semua ditampilkan. Video yang memakai belasan gaya terlihat seperti contoh template. Hasil profesional datang dari sedikit tema yang tepat, dengan satu benang merah.

## 1. Kapan memilih

Sesudah transkrip dikoreksi, hening dipotong, dan pembicara dilacak (Tahap 3–5), karena pilihannya bergantung pada:

| Yang dibaca | Dari | Pengaruhnya |
|---|---|---|
| Topik dan tujuan | `transkrip.txt` | tema utama |
| Fungsi tiap bagian (hook, cerita, penjelasan, data, ajakan) | kalimat di `kata_potong.json` | tema per babak |
| Nada bicara: tenang, akrab, tegas | pilihan kata, panjang kalimat | rasa: tenang, bersih, atau meledak |
| Gelap/terang ruangan, warna baju | satu frame video | `bara`, `neon`, `puitis` butuh gambar gelap; aksen tidak sama dengan warna baju |
| Ruang di atas kepala, besar wajah | ringkasan `subjek.py lacak` | `halo` dan `teks_belakang` butuh ruang ≥ 10%; wajah > 60% lebar frame → hindari kartu `terakota` |
| Durasi, orientasi, tempat tayang | Tahap 1 | mode (bagian 2) |
| Aset user | jawaban Tahap 2 | `kisah` hanya kalau ada cuplikan |

## 2. Tentukan bentuknya

| Keadaan | Bentuk | Isi |
|---|---|---|
| ≤ 3 menit untuk Reels/TikTok/Shorts, promo, personal | **Kreator berbabak** | 2–4 tema Kreator di `rencana.json` → `"babak"` |
| Penjelasan, korporat, edukasi, YouTube, banyak data; atau > 3 menit | **Gabungan** | 1 tema Studio untuk isi + 1–2 tema Kreator di hook, re-hook, dan penutup |
| Perlu reframe | **Studio** | 1 tema Studio (Kreator tidak mendukung reframe) |
| < 15 detik, atau satu gagasan saja | **Kreator satu tema** | tanpa `babak` |

Tema Studio dipakai satu per video karena menentukan seluruh identitas isinya. Variasinya datang dari babak Kreator dan jenis grafis.

## 3. Pilih tema

**Tema utama** (porsi terbesar, menentukan warna dan caption) dari topik:

| Topik / jenis video | Tema utama Kreator | Pendamping | Tema Studio (bentuk Gabungan) |
|---|---|---|---|
| Aplikasi, AI, tutorial alat | `terakota` | `elektrik`, `kreator` | `tekno`, `startup` |
| Promo produk, SaaS | `kreator` | `elektrik`, `halo` | `startup`, `promo` |
| Edukasi bisnis, profil perusahaan, opini ahli | `podium` | `halo`, `agensi` | `korporat`, `eksekutif` |
| Layanan B2B, penawaran | `agensi` | `podium`, `halo` | `korporat`, `startup` |
| Keuangan, data, hasil berangka | `podium` | `halo` | `finansial` |
| Tips, belajar, personal branding | `tipografi` | `kreator`, `halo` | `edukasi`, `editorial` |
| Pelatihan, webinar, LMS, kuliah | `tipografi` | `dokumenter` | `pelatihan`, `akademik` |
| Motivasi, opini tegas | `bara` | `dokumenter`, `puitis` | `motivasi` |
| Analisis, cerita bisnis, misteri | `neon` | `dokumenter`, `puitis` | `berita`, `tekno` |
| Profil, liputan, kelas | `dokumenter` | `halo`, `kisah` | `editorial`, `podcast` |
| Cerita personal | `puitis` | `dokumenter` | `retro`, `vlog` |
| Testimoni, rekap acara, pengajar (ada cuplikan) | `kisah` | `dokumenter`, `emas` | `pelatihan`, `kesehatan` |
| Kajian, refleksi | `emas` | `dokumenter`, `kisah` | `religi` |
| Properti, produk premium | `halo` | `emas`, `podium` | `mewah` |
| Kuliner, kecantikan, gaya hidup | `kreator` | `dokumenter`, `puitis` | `kuliner`, `kecantikan`, `vlog` |
| Kesehatan, parenting | `dokumenter` | `halo` | `kesehatan` |

Topik lain: `kreator-tema.md` bagian 9 dan `studio-tema.md` bagian 2.

**Tema babak** dari fungsi kalimatnya. Ganti tema hanya kalau fungsinya memang berganti:

| Fungsi babak | Tema yang kuat | Elemen |
|---|---|---|
| Hook berupa pertanyaan | `halo` | `orbit` "?", `teks_besar` |
| Hook berupa klaim atau janji | `elektrik`, `kreator`, `bara` | `teks_belakang`, `layar_kata` |
| Memperkenalkan produk atau fitur | `kreator`, `terakota` | `logo`, `kartu`, `judul_carousel` |
| Langkah, proses, demo aplikasi | `terakota` | `panggung` isi `terminal`, `chat`, `cek` |
| Data, dulu vs sekarang | `podium`, `halo` | `panggung` isi `ubah`, `deret`, `laporan`; `angka_naik` |
| Pencacahan, penawaran | `agensi`, `tipografi` | `chip`, `daftar_poin`, `sisipan` |
| Cerita, kilas balik | `dokumenter`, `puitis`, `kisah` | `bingkai_media`, `montase` |
| Masalah, risiko, ketegangan | `neon`, `bara` | `teks_besar`, `broll` bertekstur |
| Renungan, pesan inti | `emas`, `dokumenter` | caption, sedikit grafis |
| Penutup dan ajakan | sama dengan tema hook atau tema utama | `teks_besar`, `kartu_follow`, `kartu_penutup` |

## 4. Benang merah: yang membuatnya tetap profesional

1. **Satu warna aksen.** Warna brand user; kalau tidak ada, aksen tema utama. Tulis di `"gaya": {"aksen": ...}`; mesin mengganti aksen bawaan semua babak dengan warna ini. Jangan memberi aksen berbeda per babak.
2. **Maksimal 4 tema, biasanya 2–3.** Durasi ≤ 30 dtk: 2 tema. Babak ideal 6–20 dtk, minimal 2,5 dtk.
3. **Caption paling banyak dua gaya.** Hook dan penutup boleh memakai caption temanya; babak tengah memakai caption tema utama lewat `"caption_tema"`. Kalau ragu, isi `"caption_tema"` di tingkat atas supaya satu gaya caption dipakai sepanjang video.
4. **Berganti di awal kalimat baru**, saat topiknya berganti. `--cek` menolak pergantian di tengah kalimat.
5. **Kembali ke awal.** Tema penutup sama dengan tema hook atau tema utama, supaya videonya terasa selesai.
6. **Rasa yang serasi.** `emas` dan `kisah` (tenang) tidak dipadukan dengan `elektrik`, `neon`, atau `bara` (meledak).
7. **Satu `rona`, satu `suasana`, satu irama kamera** untuk seluruh video.
8. **Elemen mengikuti ucapan.** Tema tidak dipakai hanya supaya terlihat bervariasi. Tidak ada kalimat yang cocok → babak itu tidak perlu ada.

## 5. Menulis rencana berbabak

```json
{
  "info": "build/info_potong.json",
  "kata": "build/kata_potong.json",
  "tema": "kreator",
  "gaya": {"aksen": "#FFC83D"},
  "babak": [
    {"mulai": 0, "tema": "halo"},
    {"mulai": 8.85, "tema": "kreator", "caption_tema": "dokumenter"},
    {"mulai": 33.69, "tema": "halo"}
  ],
  "caption": {"tekan": ["mulus", "kosong"]},
  "kamera": {"otomatis": true, "siklus": [1.0, 1.14, 1.0, 1.24], "jarak_min": 3.0},
  "efek": [
    {"jenis": "orbit", "mulai": 4.15, "selesai": 6.5, "item": ["?"], "jumlah": 4},
    {"jenis": "kartu", "mulai": 10.2, "selesai": 12.3, "ikon": "hati", "judul": "Kulit mulus sekali"}
  ]
}
```

- `babak[].mulai` = awal kata pertama sebuah kalimat, dari `kata_potong.json`. Babak berakhir saat babak berikutnya mulai.
- `tema` di tingkat atas = tema utama (sumber aksen dan `suasana`). Kosong → tema dengan durasi terpanjang.
- Kunci opsional per babak: `gaya`, `caption`, `caption_tema`.
- `efek` tetap satu daftar. Setiap elemen memakai gaya babak tempat ia mulai dan harus selesai sebelum babak itu berakhir. `suasana`, `grade`, dan `catatan` boleh melintasi babak.
- `rona`, `lensa`, `dorong`, `kamera`, dan `caption.tekan` berlaku untuk seluruh video. Kamera otomatis memberi punch-in di pergantian babak.
- Contoh lengkap: `templates/rencana_otomatis.json`.

**Bentuk Gabungan:** isi `"babak"` di `rencana_kreator.json`, satu tema per rentang Kreator. Aksen otomatis mengikuti tema Studio. Pembagian rentang: `gabungan.md`.

## 6. Memberi tahu user

Sebelum pratinjau, satu pesan pendek:

> Tema saya pilihkan: pembuka `halo` karena videonya dimulai dengan pertanyaan, isi `kreator`, penutup kembali ke `halo`. Satu warna aksen emas. Kalau ingin gaya lain, sebutkan saja.

Lanjut tanpa menunggu jawaban. User minta melihat pilihan → tampilkan daftar di SKILL.md Tahap 2 dan kedua gambar katalog. User minta tema lain → ganti `babak`, elemen yang cocok tetap dipakai, ulangi `--cek`.

## 7. Periksa sebelum render

- `--cek` LULUS: pergantian di batas kalimat, babak ≥ 2,5 dtk, ≤ 4 tema, rasa tidak bertabrakan, tidak ada elemen terpotong.
- Lihat satu frame dari **setiap** babak berdampingan (`--frame`). Pertanyaannya: apakah semuanya tampak dari satu video? Kalau satu babak terasa asing, samakan `caption_tema`-nya atau ganti temanya.
- Lihat frame 0,1 dtk sebelum dan sesudah setiap pergantian.
