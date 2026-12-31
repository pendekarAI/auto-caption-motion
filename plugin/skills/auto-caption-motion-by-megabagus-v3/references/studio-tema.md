# Tema Mode Studio (26 tema)

Tema dipilih Claude dari isi video (`otomatis.md`) atau disebut user, dan ditulis di `rencana.json` → `"gaya": {"tema": "<kunci>"}`. Satu tema mengatur seluruh identitas visual video sekaligus: pasangan font (judul, teks tebal, teks biasa), warna aksen dan paletnya, warna kartu dan sudutnya, latar layout dan adegan penuh, energi gerak, dan gaya caption. Isi lain di `"gaya"` dan `"caption"` menimpa tema, jadi warna brand atau font khusus tetap bisa dipasang di atas tema mana pun.

Tema bekerja bersama pilihan **konsisten/bervariasi**:
- `konsisten`: hanya warna utama tema yang dipakai, ditambah satu kulit kartu khas tema dan satu jenis latar sepanjang video.
- `bervariasi`: palet tema (4–5 warna satu karakter) berputar per babak, kulit kartu dan latar ikut berganti.

Di kedua mode, gerak (animasi masuk, tipografi kinetik, transisi) mengikuti energi tema.

Font sudah dibundel di `assets/fonts/` (lisensi OFL). Salin folder itu ke folder kerja sebagai `fonts/` (lihat `studio-alur.md` bagian 3); tanpa folder itu, template jatuh ke font sistem.

## Daftar isi
1. Katalog tema
2. Saran tema per jenis video
3. Kalau user ingin memilih sendiri
4. Tema kustom / brand
5. Pratinjau tema

## 1. Katalog tema (26 tema)

Energi gerak: **Kalem** = masuk lambat dengan mask/fokus, transisi skala/tirai. **Sedang** = keenam gerak masuk, semua transisi. **Energik** = pop/sapu/geser cepat, transisi pantul. **Elegan** = fokus/mask lambat, transisi zoom/wipe.

### Profesional & korporat

| Kunci | Nama | Karakter visual | Energi | Cocok untuk |
|---|---|---|---|---|
| `editorial` | Editorial Modern | Plus Jakarta Sans, kuning cerah, kartu putih membulat, latar krem lembut | Sedang | Explainer, edukasi umum, konten LinkedIn; default serba bisa |
| `korporat` | Corporate Clean | IBM Plex Sans, biru korporat + teal, sudut tegas kecil, latar abu kebiruan, garis diagonal halus | Kalem | Company profile, laporan kinerja, BUMN, perbankan, komunikasi internal |
| `eksekutif` | Executive Dark | Judul serif Playfair + DM Sans, emas di atas navy gelap, kartu gelap bertepi | Elegan | Pesan pimpinan/CEO, investor update, private banking, rapat direksi |
| `minimal` | Minimal Mono | DM Sans, hitam-putih + satu aksen merah, sudut hampir siku, sorot garis bawah | Kalem | Thought leadership, opini, personal branding profesional |
| `pelatihan` | Training Pro | Plus Jakarta Sans, biru + teal + amber, caption kotak yang tenang | Kalem | Rekaman pelatihan, webinar, LMS, onboarding karyawan, kelas online korporat |
| `akademik` | Akademik | Judul serif Merriweather + IBM Plex, kuning emas, latar kertas krem, pola titik | Kalem | Kuliah, seminar ilmiah, webinar riset, presentasi dosen, sidang |
| `finansial` | Finance & Data | DM Sans, hijau naik + biru + emas, kartu gelap/kaca untuk angka | Sedang | Investasi, keuangan pribadi, analisis data, laporan bisnis |
| `berita` | News Update | Barlow Condensed huruf besar, merah berita, sudut siku, latar studio gelap, sapuan cepat | Sedang | Berita, update industri, rangkuman mingguan, explainer isu terkini |

### Teknologi & bisnis digital

| Kunci | Nama | Karakter visual | Energi | Cocok untuk |
|---|---|---|---|---|
| `tekno` | Tech Neon | Space Grotesk, cyan neon + magenta + lime, kartu kaca, latar gelap bergrid titik | Sedang | AI, teknologi, coding, cybersecurity, data science, review software |
| `startup` | Startup Fresh | Sora + Outfit, ungu + pink + cyan, sudut besar, latar cahaya gradien | Sedang | SaaS, peluncuran produk, pitch, demo aplikasi, konten founder |
| `gaming` | Gaming | Orbitron + Rubik, ungu + hijau neon, kartu kaca, latar ungu gelap bergaris | Energik | Gaming, esports, review gadget, konten Gen Z |

### Media sosial & kreator

| Kunci | Nama | Karakter visual | Energi | Cocok untuk |
|---|---|---|---|---|
| `pop` | Pop Energik | Anton (caption juga) huruf besar, kuning stabilo + pink + biru, kartu warna | Energik | Reels/TikTok/Shorts, tips cepat, konten viral, promo singkat |
| `promo` | Bold Promo | Archivo Black + Montserrat, kuning + pink, sudut siku, kartu warna di latar hitam | Energik | Pengumuman, promo/diskon, event, launching, ajakan daftar |
| `motivasi` | Motivasi | Bebas Neue besar (caption juga), amber hangat di latar gelap, cahaya gradien | Sedang | Quotes, motivasi, self-development, closing statement |
| `podcast` | Podcast Studio | Outfit, oranye hangat, kartu kaca, latar blur video, sorot kata berwarna | Kalem | Klip podcast, wawancara, talkshow, diskusi panel |
| `vlog` | Vlog Hangat | Judul tulisan tangan Caveat + Nunito, coral + kuning + pastel, sudut sangat bulat | Sedang | Vlog harian, travel, behind the scenes, lifestyle |
| `kecantikan` | Beauty & Fashion | Judul serif DM Serif Display + DM Sans, pink nude + mauve, kartu krem | Elegan | Kecantikan, skincare, fashion, review produk perawatan |

### Edukasi, keluarga, nilai

| Kunci | Nama | Karakter visual | Energi | Cocok untuk |
|---|---|---|---|---|
| `edukasi` | Edukasi Ceria | Lexend (dirancang untuk keterbacaan), palet cerah, latar bertitik | Sedang | Tutorial, materi kelas, kursus online, penjelasan konsep, bimbel |
| `anak` | Kids Fun | Fredoka bulat, warna primer, sudut paling bulat, pop memantul | Energik | Konten anak, edukasi PAUD/SD, dongeng, lagu |
| `kesehatan` | Wellness | Nunito, teal + mint + peach, sudut bulat, gerak lembut | Kalem | Kesehatan, wellness, parenting, psikologi populer |
| `religi` | Religi Elegan | Judul serif Cormorant + Nunito, emas di atas hijau zamrud gelap | Elegan | Kajian, konten Ramadan, nasihat, renungan |

### Gaya hidup & industri

| Kunci | Nama | Karakter visual | Energi | Cocok untuk |
|---|---|---|---|---|
| `mewah` | Luxury | Playfair + Josefin Sans, champagne gold di atas hitam, sudut tipis, gerak lambat | Elegan | Properti, produk premium, perhiasan, hotel, wedding |
| `kuliner` | Kuliner | Fredoka + Poppins, oranye + merah tomat + kuning, kartu krem | Energik | Restoran, resep, review makanan, UMKM kuliner |
| `retro` | Retro 70an | Righteous + Josefin Sans, oranye bata + mustard + teal, latar krem bergaris | Sedang | Storytelling, nostalgia, kuliner tradisional, brand vintage, sejarah |
| `alam` | Nature & Eco | Judul serif Lora + DM Sans, hijau daun + sage + biru langit | Kalem | Lingkungan, CSR, pertanian, wisata alam, keberlanjutan |
| `olahraga` | Sport & Fitness | Oswald + Rubik huruf besar, oranye + kuning, latar gelap, sudut siku | Energik | Fitness, olahraga, coaching, tips latihan |

## 2. Saran tema per jenis video

Pilihan pertama paling aman, pilihan kedua dan ketiga memberi nuansa berbeda.

| Jenis video | Pilihan 1 | Pilihan 2 | Pilihan 3 | Catatan |
|---|---|---|---|---|
| Corporate / company profile | `korporat` | `eksekutif` | `minimal` | Konsisten + warna brand |
| Pesan pimpinan / CEO | `eksekutif` | `korporat` | `minimal` | Intensitas Kalem |
| Perbankan / keuangan formal | `korporat` | `finansial` | `eksekutif` | Hindari palet terlalu ramai |
| Pelatihan / webinar / LMS | `pelatihan` | `edukasi` | `akademik` | Caption `subtitle` untuk video sangat panjang |
| Kuliah / seminar ilmiah | `akademik` | `pelatihan` | `minimal` | Kalem |
| Edukasi / tutorial / explainer | `edukasi` | `editorial` | `tekno` (topik teknologi) | Bervariasi cocok di Reels |
| AI / teknologi / data | `tekno` | `startup` | `finansial` (topik data) | |
| Startup / produk digital / pitch | `startup` | `tekno` | `promo` | |
| Thought leadership / LinkedIn | `minimal` | `editorial` | `eksekutif` | Konsisten |
| Podcast / wawancara / talkshow | `podcast` | `minimal` | `eksekutif` (tamu formal) | Lower third nama tamu |
| Vlog / lifestyle / travel | `vlog` | `pop` | `retro` | |
| Casual / ngobrol santai | `vlog` | `podcast` | `editorial` | |
| Reels / TikTok / Shorts umum | `pop` | `editorial` | `motivasi` | Bervariasi; atau Mode Kreator |
| Promo / pengumuman / event | `promo` | `pop` | `startup` | |
| Motivasi / quotes / inspirasi | `motivasi` | `eksekutif` | `religi` | |
| Berita / update industri | `berita` | `korporat` | `minimal` | |
| Keuangan pribadi / investasi | `finansial` | `korporat` | `tekno` | |
| Kesehatan / wellness / parenting | `kesehatan` | `alam` | `edukasi` | |
| Kecantikan / fashion | `kecantikan` | `mewah` | `vlog` | |
| Properti / produk premium | `mewah` | `eksekutif` | `minimal` | Elegan |
| Kuliner / UMKM makanan | `kuliner` | `retro` | `pop` | |
| Religi / kajian | `religi` | `alam` | `eksekutif` | Kalem |
| Konten anak | `anak` | `edukasi` | `kuliner` | |
| Gaming / gadget | `gaming` | `tekno` | `pop` | |
| Olahraga / fitness | `olahraga` | `pop` | `promo` | |
| Lingkungan / CSR | `alam` | `korporat` | `kesehatan` | |
| Storytelling / sejarah / nostalgia | `retro` | `editorial` | `alam` | |

Kalau jenis video belum jelas dari pesan user, tebak dari isi transkrip, pakaian/latar pembicara, dan platform tujuan, lalu pakai tema teratas dari tabel ini.

## 3. Kalau user ingin memilih sendiri

Secara default tema tidak ditanyakan. Bagian ini berlaku saat user meminta melihat pilihan.

Tema Studio ditawarkan bersama 13 tema Kreator (SKILL.md Tahap 2). Untuk bagian Studio:
1. **Daftar tema lengkap**, dikelompokkan seperti bagian 1. Untuk setiap tema cukup tampilkan: kunci, nama, karakter visual singkat, dan "cocok untuk". Jangan dipersingkat menjadi 3–4 tema saja; user ingin melihat semua pilihan.
2. **Rekomendasi**: 3 tema teratas dari ke-39 tema untuk jenis video user (bagian 2 untuk Studio, `kreator-tema.md` bagian 9 untuk Kreator), dengan satu kalimat alasan masing-masing.
3. **Pratinjau visual** kalau video sudah diunggah: jalankan `pratinjau_tema.py` di atas frame video user dan kirim gambarnya. Untuk menghemat waktu, boleh hanya 3 rekomendasi + 3–5 tema lain yang relevan; lembar lengkap 26 tema juga bisa (±10 detik).
4. Pertanyaan pilihan (AskUserQuestion): opsi = 3 rekomendasi (rekomendasi teratas diberi label "(Rekomendasi)"), user bisa mengetik kunci tema lain lewat "Other", atau memilih "serahkan ke Claude".

Lalu pertanyaan konsisten/bervariasi dan warna (kalau konsisten) seperti di SKILL.md. Warna default untuk mode konsisten adalah warna utama tema; tawarkan juga warna brand.

## 4. Tema kustom / brand

- **Warna brand di atas tema**: `"gaya": {"tema": "korporat", "aksen": "#00539F"}`. Warna brand menggantikan warna pertama palet; di mode konsisten hanya warna itu yang dipakai.
- **Palet brand lengkap**: `"gaya": {"tema": "korporat", "palet": ["#00539F", "#F7A800", "#00A19A"]}`.
- **Font brand**: `"gaya": {"font_judul": "/path/BrandSerif.ttf", "font_tebal": "...", "font_biasa": "..."}` atau kunci keluarga dari `assets/fonts` (mis. `"montserrat"`).
- **Gabungan**: ambil tema terdekat (misalnya `startup`), lalu timpa `aksen`, `palet`, `sudut`, `font_*`. Jangan membuat tema baru dari nol kecuali user meminta; tema yang ada sudah teruji kontras dan keterbacaannya.
- **Dari video referensi**: ekstrak frame, baca palet, font (serif/sans/condensed), sudut kartu, dan energinya, lalu pilih tema terdekat + override.

Kunci tema lengkap yang bisa ditimpa: `font_judul`, `font_tebal`, `font_biasa`, `aksen`, `palet`, `sudut`, `kartu`, `kartu_konsisten`, `kartu_gelap`, `latar_konsisten`, `latar_gelap`, `latar_adegan`, `pola_kartu`, `pola_latar_layout`, `pola_latar_adegan`, `pola_masuk`, `pola_tipo`, `pola_transisi_layout`, `pola_transisi_adegan`, `masuk`, `keluar`, `skala_judul`, `caption{font, huruf_besar, skala, variasi_sorot}`.

## 5. Pratinjau tema

Siapkan folder kerja dulu (`studio-alur.md` bagian 3), lalu:

```
python <SKILL>/scripts/pratinjau_tema.py --scene scene.py --video build/sumber.mp4
python <SKILL>/scripts/pratinjau_tema.py --scene scene.py --video build/sumber.mp4 --tema korporat,eksekutif,minimal
python <SKILL>/scripts/pratinjau_tema.py --scene scene.py --video build/sumber.mp4 --variasi bervariasi
```

Tiap tema dirender dalam tiga cuplikan di atas frame video user (layar pembicara dengan kata kunci + caption, layout dengan kartu perbandingan, adegan penuh dengan daftar poin), diberi nama tema dan saran pemakaiannya. Hasil: `build/pratinjau_tema.png`. Kirim ke user. Kalau video belum ada, `assets/katalog_tema_studio.jpg` berisi katalog yang sama di atas figur contoh.
