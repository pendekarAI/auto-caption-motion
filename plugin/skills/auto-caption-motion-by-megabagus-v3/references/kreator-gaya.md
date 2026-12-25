# Gaya Kreator (tema `kreator`) — analisis video referensi pertama dan aturan turunannya

Sumber: video promo kreator teknologi, 9:16 (576×1024 @ 23,976 fps), 48,6 detik, satu pembicara di studio (medium shot, mikrofon di depan dada). Isinya: pembicara memperkenalkan fitur edit video otomatis. Analisis dibuat dari 97 frame (2 per detik) dan transkrip per kata.

## 1. Linimasa referensi (ucapan → grafis)

| Detik | Ucapan (ringkas) | Grafis | Elemen |
|---|---|---|---|
| 0,0–1,2 | "I think I just found" | Teks raksasa kondensed "I THINK" muncul per kata, bagian bawah hurufnya tertutup kepala; "I JUST FOUND" di dada | `teks_belakang` (2 baris) |
| 1,2–2,4 | "the easiest way to turn a" | Kata kecil putih bertebaran: kiri wajah lalu kanan wajah, setinggi dagu | `kata_tersebar` |
| 2,5–3,6 | "raw talking head video" | Kartu UI gelap "Scene restyle" (ikon, judul, sub, dua thumbnail sebelum→sesudah) muncul di atas; pembicara di-blur | `kartu` dengan 2 gambar |
| 3,6–5,0 | "into something that actually looks" | Potongan klip contoh bertumpuk di kanan atas | `kolase` / `broll` |
| 5,1–5,9 | "ready to post." | "READY TO POST" raksasa per kata di dada | `teks_besar` |
| 6,1–7,6 | "This is (produk)'s new feature" | Lencana logo produk pop di atas kepala; caption pil 1 kata | `logo` |
| 8,1–8,8 | "AI producer." | Logo + judul "AI Producer" + deretan kartu fitur bergeser; latar blur | `judul_carousel` |
| 9,2–12,0 | "instead of spending hours editing..." | Bersih: hanya caption pil + punch-in | (kamera) |
| 12,1–14,0 | "how I made this in just a few clicks" | Shot lebih lebar + tiga kartu potret di atas, latar blur | `kamera` + `kolase` |
| 14,5–35,0 | "First, upload... Next... I literally typed... it added captions..." | Layar terbelah: rekaman layar aplikasi di atas, pembicara di bawah; di tengahnya panel "FROM VIDEO TO CUT" dengan kotak langkah 01/02/03 yang muncul per langkah | `split` (panel `video` lalu `langkah`) |
| 35,5–38,1 | "honestly feels less like an editor and more like a producer" | Pembicara hitam-putih + kartu judul hitam berbingkai "AI VIDEO EDITING, ONE PROMPT"; lalu bingkai kertas kraft dengan panah doodle dan stempel "ONE" | `grade` + `split` panel `kartu_judul` + `bingkai` |
| 38,8–45,5 | "So if you're a content creator or social media manager..." | Bersih: caption pil, framing berganti (lebar → close-up → medium) di batas frasa | `kamera` |
| 45,6–48,0 | "comment PRODUCER and I'll send you the link" | "PRODUCER" raksasa saat kata itu diucapkan + caption "comment" | `teks_besar` (CTA) |

## 2. Pola yang dipelajari

**Sinkron kata.** Setiap grafis muncul di kata yang sama dengan isinya, bukan di awal kalimat. Teks raksasa bertambah per kata mengikuti ucapan. Ini aturan utama gaya ini.

**Gelombang energi.**
- 0–9 dtk: hook sangat padat, elemen baru tiap ±1,3 dtk (7 elemen dalam 9 dtk).
- 9–14 dtk: napas 3 dtk (caption saja), lalu re-hook (kolase).
- 14–35 dtk: satu layout panjang (split) untuk penjelasan; variasi terjadi di dalam panel (rekaman layar, panel langkah).
- 35–38 dtk: momen reflektif (hitam-putih, bingkai kertas).
- 38–45 dtk: bersih, hanya punch-in.
- 45–48 dtk: CTA raksasa.
Rata-rata ±12 elemen per menit, tetapi tersebar tidak merata: depan berat, tengah satu layout, akhir satu ledakan.

**Caption.** Kecil (tinggi huruf ±2,5% tinggi frame), 1–2 kata, huruf sesuai ucapan (kebanyakan kecil), putih tebal sans, pil hitam transparan, tepat di bawah dagu / di atas mikrofon. Caption hilang saat teks raksasa atau kata tersebar tampil, karena keduanya sudah menjadi caption.

**Kedalaman.** Teks raksasa diletakkan di belakang kepala (puncak kepala menutup ±30% tinggi huruf). Ini butuh masker orang per frame.

**Fokus.** Kartu, kolase, dan carousel selalu disertai blur pada pembicara (±25 px pada 1080 lebar) dan sedikit gelap. Begitu grafis keluar, blur hilang.

**Kamera.** Tidak ada zoom berjalan; yang ada potongan framing (lebar ±1,0, medium ±1,15–1,2, close-up ±1,3–1,35) di batas frasa. Ini juga menutup jump cut.

**Tipografi.**
- Teks raksasa: kondensed sangat tebal, huruf besar, putih, bayangan lembut (font skill: Anton).
- UI/caption: sans geometris tebal (Plus Jakarta Sans).
- Kartu judul: grotesk sangat tebal huruf besar (Archivo Black).
- Stempel: serif tebal (DM Serif Display).

**Warna.** Putih, hitam, kartu biru-hitam (#14161F), panel krem (#FBF7EE), label hijau (#7ED957), tag nomor biru muda/merah muda/hijau/kuning, aksen kuning (#FFD84D) untuk langkah aktif, kertas kraft (#D9BB8F) dengan strip kuning dan merah muda.

## 3. Ukuran dan posisi (pada kanvas 1080×1920)

| Elemen | Ukuran | Posisi |
|---|---|---|
| `teks_belakang` baris 1 | tinggi kapital s/d 16% H, lebar ≤ 88% W | bagian bawah huruf 32% tertutup puncak kepala |
| `teks_belakang` baris 2 | ±62% dari baris 1, maks 9% H | di dada, di depan |
| `teks_besar` | tinggi kapital ±11,5% H, lebar ≤ 90% W, bungkus otomatis | mulai sedikit di bawah dagu |
| `kata_tersebar` | 50 px | kiri/kanan wajah setinggi dagu, kelompok ≤ 3 kata, maks 2 kelompok tampil |
| caption pil | 46 px | 18% tinggi wajah di bawah dagu |
| `kartu` | lebar 84% W | atas (4,5% H dari tepi) |
| `logo` | 17% W | di atas puncak kepala |
| `kolase` | tinggi 30% H, 9:16 | atas, sedikit miring bergantian |
| `split` | panel 50% | atas (portrait) / kanan (landscape) |
| `bingkai` | pembicara di 72% W × 75% H | tengah, strip warna kiri-kanan, 6 panah |

## 4. Pemetaan ucapan → elemen

| Isi ucapan | Elemen | Catatan |
|---|---|---|
| Kalimat pertama (hook), nama diri, klaim besar | `teks_belakang` | 2–3 kata per baris; maks 2 baris |
| Kalimat penyambung di hook | `kata_tersebar` | biarkan transkrip yang mengisi (`teks` kosong) |
| Fitur / fakta / tips dengan judul singkat | `kartu` (`poin`, `gambar`, atau `angka`) | judul ≤ 4 kata, sub ≤ 8 kata |
| Sebelum vs sesudah, A → B | `kartu` dengan dua `gambar` + `label` | butuh aset; tanpa aset pakai `kolase` pembicara |
| Menyebut produk / brand / tokoh / istilah singkat | `logo` | logo hanya dari file user; tanpa file pakai `teks` singkatan |
| Memperkenalkan produk + daftar fitur | `judul_carousel` | 3–5 item |
| "Beberapa versi", "contohnya", pilihan | `kolase` | 3 item |
| Demo, rekaman layar, bukti | `broll` (pendek) atau `split` panel `video` (panjang) | `split` untuk > 4 dtk |
| "Pertama… kedua… ketiga", proses, cara kerja | `split` panel `langkah` | tiap item diberi `kata` pemicu |
| Pernyataan judul / tesis | `split` panel `kartu_judul` | judul ≤ 6 kata |
| Angka, hitungan, kata yang ditekankan, pertanyaan retoris | `teks_besar` | |
| Opini, pengakuan, refleksi | `grade` `hitam_putih` + opsional `bingkai` | sekali per video |
| Penjelasan > 2,5 dtk yang butuh gambar (proses, daftar, perbandingan, data) | `panggung` + `isi` yang sesuai | pembicara tetap terlihat; lihat tabel isi di `kreator-rencana.md` |
| Nama topik/bab baru saat pembicara tampil penuh | `judul_atas` | butuh ruang ≥ 10% di atas kepala |
| Kata seru, status, vonis ("gratis", "gagal", "masih aman") | `stiker` | pita untuk sorakan, cap untuk status |
| Pertanyaan ke penonton, kebingungan | `orbit` dengan "?" | tema lain juga boleh; butuh ruang di atas kepala |
| Angka hasil, persentase, pertumbuhan | `angka_naik` | sampai di nilai akhir saat angkanya diucapkan |
| "Ada tiga hal…" sebelum isinya disebut | `jejak` dengan isi "?" | sebagai pembuka daftar |
| Merujuk ucapan tadi ("seperti yang saya bilang") | `putar_ulang` | potongan video sumber sendiri |
| Menjelaskan bentuk, komposisi, posisi tubuh | `sketsa` | garis dulu, gambar menyusul |
| Ajakan (komentar, follow, link) | `teks_besar` dengan `sub` | kata kunci CTA saja yang besar |
| Kalimat penjelasan biasa | caption + `kamera` | jangan diisi grafis semua |

## 5. Larangan

- Grafis muncul sebelum kata pemicunya, atau keluar sebelum kalimatnya selesai.
- Dua elemen di zona yang sama bertumpuk.
- Teks raksasa menutupi mata/mulut (kecuali `teks_besar` di dada pada close-up ekstrem; periksa pratinjau).
- Caption menduplikasi teks raksasa yang sedang tampil.
- Punch-in saat `teks_belakang` atau `logo` tampil.
- Logo merek digambar ulang dari ingatan.
- Semua kalimat diberi grafis: gaya ini justru hidup karena ada jeda bersih.
