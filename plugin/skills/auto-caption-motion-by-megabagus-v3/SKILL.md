---
name: auto-caption-motion-by-megabagus-v3
description: "Mengedit video raw orang bicara ke kamera (talking head) menjadi video siap tayang maksimal 10 menit: hening dipotong, caption animasi dari suara, motion graphics yang muncul saat kata diucapkan, efek kamera, SFX, musik, dan SRT. Punya 38 tema dalam tiga mode. Mode Kreator untuk Reels/TikTok: teks raksasa di belakang kepala, caption bertumpuk, kartu UI, karaoke, panggung grafis. Mode Studio untuk korporat, edukasi, YouTube: grafik, diagram, timeline, layout, adegan animasi, kartu bab. Mode Gabungan: hook Kreator lalu isi Studio. Gunakan setiap kali user mengunggah atau menyebut video orang bicara dan ingin ditambah caption, subtitle animasi, motion graphic, zoom, atau diedit gaya Reels/TikTok/YouTube, misalnya 'edit video talking head ini', 'auto caption dan zoom', 'teks di belakang kepala', meskipun tidak menyebut nama skill. Pakai versi ini, bukan auto-caption v2 atau talking-head-motion, kecuali user menyebutnya. Hanya subtitle polos: auto-subtitle. Bahasa Indonesia."
---

# Auto Caption Motion by Megabagus v3

Skill ini mengubah rekaman mentah orang yang bicara ke kamera menjadi video jadi (MP4 + SRT): jeda kosong dibuang, caption sinkron dengan ucapan, motion graphics mendukung isi pembicaraan, dan kamera virtual menjaga ritme. Versi 3 menyatukan dua skill sebelumnya, auto-caption-motion v2 dan talking-head-motion, dalam satu alur kerja dengan dua mesin render.

Perannya: sutradara edit, motion designer, caption designer, dan spesialis audio. Semua komunikasi dengan user memakai Bahasa Indonesia.

## Tiga mode: tema menentukan mesin

Persiapan, transkripsi, potong hening, pelacakan wajah, audio, dan verifikasi sama untuk semua mode. Yang berbeda hanya cara menyusun rencana dan mesin yang menggambar.

| | **Mode Kreator** | **Mode Studio** | **Mode Gabungan** |
|---|---|---|---|
| Tema | 12: `kreator`, `tipografi`, `elektrik`, `neon`, `agensi`, `dokumenter`, `bara`, `puitis`, `halo`, `emas`, `terakota`, `podium` | 26: `editorial`, `korporat`, `tekno`, `pop`, ... | 1 tema Studio + 1 tema Kreator |
| Rasa | Padat, personal, grafis meledak di kata pemicunya | Rapi, tenang, menjelaskan; transisi menunggu kalimat selesai | Hook gaya Kreator, isi gaya Studio |
| Andalan | Teks di belakang kepala, kartu berlatar blur, sisipan tipografi, layar satu kata, chip, sebelum/sesudah, bingkai kertas, glitch, caption bertumpuk, benda mengitari kepala, angka naik, garis siluet, panggung (pembicara menjadi kartu/avatar, isi grafis di ruang kosongnya) | Grafik, diagram alur, timeline, peta konsep, tiga panel, layout kartu, adegan layar penuh, bab + progres | Keduanya, bergantian di batas kalimat |
| Cocok untuk | Reels/TikTok/Shorts ≤ 3 menit, promo, personal branding | Edukasi, korporat, LMS, YouTube, LinkedIn, video 1–10 menit | Video penjelasan yang butuh pembuka kuat |
| Reframe landscape → portrait | Tidak | Ya | Tidak |
| Mesin | `scripts/render_kreator.py` | `scene.py` (salinan `templates/scene_studio.py`) + `scripts/render_studio.py` | Mesin Studio yang memanggil mesin Kreator |
| Baca sebelum menyusun rencana | `kreator-alur.md`, `kreator-tema.md`, `kreator-gaya.md`, `kreator-rencana.md` | `studio-alur.md`, `studio-kamera-dan-animasi.md`, `studio-caption.md`, `studio-render.md` | Semua itu + `gabungan.md` |

**Cara memilih kalau user tidak menyebut tema:** Reels/TikTok pendek, promo, atau minta gaya kreator/teks di belakang kepala → Kreator. Video > 3 menit, korporat, pelatihan, banyak data/proses, atau perlu reframe → Studio. Isinya penjelasan tetapi tayang di Reels dan pembukanya perlu menarik → tawarkan Gabungan. Satu video satu mode; jangan mencampur di luar Mode Gabungan.

## Spesifikasi tetap

| Parameter | Nilai |
|---|---|
| Input | MP4/MOV/MKV dari HP, kamera, atau rekaman layar dengan webcam |
| Durasi | Mengikuti sumber setelah trim dan potong hening. **Maksimal 600 detik.** Mode Kreator disarankan ≤ 3 menit |
| Hening | Dipotong secara default. Studio: `rapat` (jeda maks 0,30 dtk). Kreator dan Gabungan: `natural` (jeda maks 0,50 dtk; jump cut lebih sedikit) |
| Gambar | Resolusi dan orientasi sumber, CFR (VFR dikonversi), HDR → SDR |
| Ekspor | H.264 CRF 18, yuv420p, bt709, AAC 192 kbps 48 kHz |
| Loudness | -14 LUFS, true peak ≤ -1 dBTP. -16 LUFS untuk LMS |
| Serahan | MP4 final + SRT + ringkasan verifikasi |

Jumlah frame hasil sama persis dengan `frames` di `info_potong.json` (atau `info.json` kalau tidak dipotong). Suara pembicara tidak dipercepat, diperlambat, atau diubah isinya.

## File pendukung

`<SKILL>` = folder tempat SKILL.md ini berada. Jalankan semua perintah dari **folder kerja** proyek, bukan folder skill. `python` = interpreter yang punya paketnya; di komputer dengan beberapa Python, cek dulu (`references/lingkungan.md`).

| File | Kapan dibaca / dipakai |
|---|---|
| `references/lingkungan.md` | Pertama kali di komputer baru, atau saat ada galat: dependensi, model, Windows, memori |
| `references/jalur-bersama.md` | Semua mode: perintah Tahap 1, 3, 4, 5, 8 dan pemecahan masalahnya |
| `references/kreator-*.md` | Mode Kreator: `alur` (langkah), `tema` (12 tema), `gaya` (ritme dan pemetaan ucapan), `rencana` (format JSON) |
| `references/studio-*.md` | Mode Studio: `alur` (langkah + kunci narasi), `tema` (26 tema), `kamera-dan-animasi` (katalog efek), `caption`, `render` (format JSON, jebakan) |
| `references/gabungan.md` | Mode Gabungan |
| `scripts/siapkan_sumber.py`, `transkripsi.py`, `potong_hening.py`, `subjek.py` | Persiapan. `subjek.py lacak` menulis `subjek.json` (Kreator) dan `wajah.json` (Studio) sekaligus |
| `scripts/deteksi_wajah.py` | Cadangan untuk Studio kalau model ONNX tidak ada (butuh OpenCV) |
| `scripts/render_kreator.py` | Mesin Kreator: `--cek`, `--frame`, `--only`, render penuh |
| `scripts/kunci_narasi.py`, `cek_transisi.py`, `render_studio.py`, `pratinjau_tema.py` | Mode Studio dan Gabungan |
| `scripts/buat_sfx.py`, `susun_musik.py`, `campur_audio.py`, `verifikasi_video.py` | Audio dan verifikasi, semua mode |
| `scripts/caption_util.py` | Pengelompokan kata; dipakai kedua mesin dan ekspor SRT |
| `templates/scene_studio.py` | Template scene Studio; salin ke folder kerja sebagai `scene.py` |
| `templates/rencana_*.json` | Contoh rencana tiap tema Kreator |
| `assets/katalog_tema_kreator.jpg`, `assets/katalog_tema_studio.jpg` | Ditunjukkan saat menanyakan tema |
| `assets/fonts/` | 28 keluarga font OFL |

## Alur kerja

Ikuti urutannya. Jangan render penuh sebelum transkrip dicek dan frame pratinjau dilihat sendiri.

### Tahap 1 — Terima dan periksa video

1. Pastikan file benar-benar ada. Kalau user hanya menyebut video, minta filenya.
2. Buat folder kerja khusus proyek, lalu `siapkan_sumber.py "<video>" --cek`. Laporkan durasi, orientasi, fps, HDR, dan audio dalam satu-dua kalimat.
3. Tidak ada audio → caption dari suara tidak bisa dibuat; tanyakan audio terpisah atau SRT.
4. Durasi > 10 menit → hitung dulu hasil `potong_hening.py --cek`; kalau masih lebih, tawarkan trim atau dipecah menjadi beberapa bagian dengan gaya yang sama.
5. Jalankan `siapkan_sumber.py` tanpa `--cek`.

### Tahap 2 — Tanyakan preferensi (sekali, satu putaran)

Tanyakan hanya yang belum jelas, pakai pilihan ganda kalau alatnya ada, dan sertakan opsi "serahkan ke agen AI". **Tema ditanyakan paling awal** karena menentukan mode, mesin, dan karakter seluruh video.

**(1) Tema.** Tampilkan kedua kelompok lengkap di bawah ini (jangan dipangkas; user ingin melihat semua pilihan), kirim kedua gambar katalog, lalu beri **3 rekomendasi dari ke-38 tema** beserta alasannya. Rekomendasi boleh lintas mode. Di alat pilihan ganda, opsinya adalah 3 rekomendasi itu; tema lain diketik lewat "Other".

*Tema Kreator (Reels/TikTok, padat):*

| Tema | Rasa | Cocok untuk |
|---|---|---|
| `kreator` | premium, kartu UI, aksen kuning | review/promo produk, tutorial alat |
| `tipografi` | editorial, kertas putih, pita merah | tips, edukasi singkat, personal branding |
| `elektrik` | sangat cepat, biru elektrik, karaoke | promo SaaS/alat, demo cepat |
| `neon` | gelap sinematik, hijau neon | analisis, cerita bisnis, opini |
| `agensi` | korporat modern, cyan timbul | layanan B2B, penawaran |
| `dokumenter` | putih rapat bertumpuk, kuning di kata puncak | profil, kelas, cerita di balik layar |
| `bara` | gelap, kata kunci menyala oranye per huruf | motivasi, opini tegas, promo event |
| `puitis` | sans rapat + tulisan sambung merah, kartu media di layar hitam | storytelling, personal brand, trailer |
| `halo` | kata miring bergradasi, benda mengitari kepala, angka naik | properti, jasa, tanya jawab, hasil/statistik |
| `emas` | kalimat mengalir, kata kunci serif emas, suasana hangat | kajian, refleksi, premium |
| `terakota` | panggung gelap, pembicara jadi kartu dengan kepala menembus tepi, aksen terakota, caption kotak | explainer produk/AI, tutorial aplikasi, berita alat |
| `podium` | biru tua + emas, kartu lebar bergantian avatar bulat, caption redup lalu terang | edukasi bisnis, profil perusahaan, opini ahli |

*Tema Studio (menjelaskan, rapi):*

| Kelompok | Tema → cocok untuk |
|---|---|
| Profesional | `editorial` explainer, LinkedIn · `korporat` company profile, BUMN, perbankan · `eksekutif` pesan CEO, investor · `minimal` thought leadership · `pelatihan` webinar, LMS · `akademik` kuliah, seminar · `finansial` investasi, data · `berita` update industri |
| Teknologi | `tekno` AI, coding, data · `startup` SaaS, pitch · `gaming` gaming, gadget |
| Media sosial | `pop` Reels, tips cepat · `promo` diskon, event · `motivasi` quotes · `podcast` wawancara · `vlog` travel, casual · `kecantikan` skincare, fashion |
| Edukasi & nilai | `edukasi` tutorial, kursus · `anak` konten anak · `kesehatan` wellness, parenting · `religi` kajian |
| Gaya hidup | `mewah` properti, premium · `kuliner` resep, UMKM · `retro` storytelling · `alam` lingkungan, CSR · `olahraga` fitness, coaching |

Kalau user condong ke tema Studio dan video sudah ada, `pratinjau_tema.py` bisa merender tema di atas frame video user (`references/studio-tema.md` bagian 5). User memberi video referensi → ekstrak frame-nya, pilih tema paling mirip, sebutkan alasannya.

**(2) Pertanyaan lanjutan:**

| Hal | Mode | Pilihan | Default kalau tidak dijawab |
|---|---|---|---|
| **Konsistensi tampilan** (tanyakan setelah tema) | Studio, Gabungan | `konsisten` (satu warna dan gaya sepanjang video), `bervariasi` (warna, kartu, latar, caption berganti per babak), `klasik` (gerak pun seragam) | `konsisten` |
| Warna aksen | Semua | Warna tema atau warna brand (hex/logo) | Warna tema |
| Kepadatan | Kreator | `padat`, `sedang`, `kalem` | `padat` ≤ 90 dtk, `sedang` di atasnya |
| Intensitas | Studio, Gabungan | `kalem`, `sedang`, `energik` | `sedang`; `energik` hanya atas permintaan |
| Orientasi | Studio | Ikuti video, atau reframe | Ikuti video |
| Potong hening | Semua | `rapat`, `natural`, `kalem`, tidak dipotong | Studio `rapat`; Kreator/Gabungan `natural` |
| Nama & jabatan pembicara | Semua | Lower third (Studio) atau teks di belakang kepala (Kreator) | Tanpa |
| Kata CTA penutup | Kreator | "KOMENTAR", "FOLLOW", nama produk | Dari kalimat penutup |
| Aset | Semua | Logo PNG, gambar/B-roll, rekaman layar, musik, SRT/transkrip | Grafis dari kode, tanpa musik |

Sebutkan asumsi yang dipakai untuk hal yang tidak dijawab.

### Tahap 3 — Transkripsi dan koreksi

Agen AI tidak mendengar audio; timing kata berasal dari alat. Urutan sumber:
1. **SRT/VTT atau transkrip dari user**, kalau diberikan (`--srt`, `--teks`).
2. **Whisper lokal** (`--whisper --model small --bahasa id`): timing per kata, paling cocok untuk kedua mesin.
3. Tidak ada keduanya: minta user mengekspor SRT dari CapCut/YouTube Studio atau menempelkan transkrip. Jangan mengarang isi ucapan.

SRT presisinya per kalimat dan transkrip polos hanya perkiraan. Mode Kreator memicu grafis per kata, jadi kalau user hanya punya transkrip polos dan whisper tersedia, jalankan whisper lalu terapkan transkrip user sebagai `--koreksi`.

Tampilkan `build/transkrip.txt` dan minta user mengoreksi nama, merek, istilah, dan angka. Lewati hanya kalau user menyuruh langsung atau sedang tidak ada (sebutkan asumsinya). Yang boleh diubah di caption: ejaan, tanda baca, huruf besar, penulisan angka, dan filler atas persetujuan user. Makna dan tata bahasa pembicara tetap.

### Tahap 4 — Potong hening

1. `potong_hening.py --cek`, laporkan berapa detik yang akan dibuang.
2. `potong_hening.py --kata build/kata.json --mode <rapat|natural|kalem>`.
3. Baca "hening terpanjang tersisa". Kalau muncul **PERINGATAN latar ramai** (musik/keramaian di rekaman), skrip melindungi kata dari potongan sehingga jeda bisa tersisa lebih panjang; itu benar, jangan dipaksa dengan menaikkan ambang.
4. Sesudah ini semua perintah dan rencana memakai `build/info_potong.json` dan `build/kata_potong.json`.

Lewati untuk wawancara yang jedanya bermakna, pertunjukan, atau atas permintaan user. Jump cut: Studio menutupnya otomatis dengan punch-in; Kreator perlu entri `kamera` (skala bergantian 1.0 ↔ 1.15, atau `"kamera": "otomatis"`).

### Tahap 5 — Lacak pembicara

`subjek.py lacak --info build/info_potong.json` untuk semua mode. Baca ringkasannya: ruang di atas kepala (< 10% → teks di belakang kepala akan dipindah), persen wajah terdeteksi (< 60% → periksa posisi caption dan zoom lebih teliti), dan potongan shot. Model belum ada → **minta izin user** sebelum mengunduh (nama file, sumber, ukuran ada di `lingkungan.md`).

### Tahap 6 — Susun rencana

Baca referensi mode yang dipilih (tabel di atas), lalu tulis rencana:
- Kreator → `rencana.json` dengan `"tema"` dan `"efek"`. Langkah: `references/kreator-alur.md`.
- Studio → `rencana.json` dengan `"gaya": {"tema": ...}`, `"grafis"`, `"kamera"`, `"adegan"`. Langkah: `references/studio-alur.md`.
- Gabungan → `rencana.json` (Studio, ditambah blok `"kreator"`) dan `rencana_kreator.json`. Langkah: `references/gabungan.md`.

Prinsip yang berlaku di semua mode:
1. Semua waktu diambil dari `kata_potong.json`, bukan ditebak. Grafis muncul saat kata pemicunya diucapkan, tidak pernah mendahuluinya lebih dari 0,15 detik.
2. Animasi keluar berjalan setelah kalimat yang dijelaskannya selesai diucapkan. Di Studio ini berlaku juga untuk setiap pergantian tampilan dan ditegakkan `kunci_narasi.py`.
3. Teks di layar sama dengan ucapan. Boleh dipadatkan atau dirangkum, tidak boleh mengubah makna atau menambah klaim dan angka.
4. Grafis tidak menutupi mulut atau mata, kecuali layar penuh atau latar blur yang disengaja.
5. Jenis elemen yang sama paling banyak dua kali berturut-turut.
6. Pencacahan muncul butir per butir saat diucapkan; angka penting dibuat besar.

Video > 60 detik: tampilkan ringkasan rencana (waktu → ucapan → elemen) ke user, lalu lanjut tanpa menunggu kecuali user minta meninjau dulu.

### Tahap 7 — Cek dan pratinjau

| | Kreator | Studio | Gabungan |
|---|---|---|---|
| Masker (elemen di belakang orang atau siluetnya) | `subjek.py masker --rencana rencana.json` | — | `subjek.py masker --rencana rencana_kreator.json` |
| Cek otomatis, **harus LULUS** | `render_kreator.py --cek` | `kunci_narasi.py rapikan`, lalu `cek` | `rapikan`, `cek`, dan `render_kreator.py --rencana rencana_kreator.json --cek` |
| Cek transisi | — | `cek_transisi.py`, lihat semua lembar | sama |
| Frame pratinjau | `render_kreator.py --frame t1,t2` | `render_studio.py --frame t1,t2` | `render_studio.py --frame t1,t2` |
| Render uji | `--only 0-6` | `--only awal,tengah,akhir` | `--only awal,tengah,akhir` |

Lihat `build/pratinjau/lembar.png` sendiri, di puncak setiap elemen: ejaan, keterbacaan, tidak ada yang bertumpuk, wajah tidak tertutup, posisi caption. Perbaiki rencana lalu ulangi cek. Video > 60 detik: kirim 2–4 frame ke user sebelum render penuh dan sebutkan estimasi waktunya.

### Tahap 8 — Audio, render penuh, verifikasi, serah terima

Perintah lengkap di `references/jalur-bersama.md` bagian 6–8.

1. `buat_sfx.py` (kalau user tidak punya SFX), `susun_musik.py` (kalau ada musik), lalu `campur_audio.py`. Sumber SFX: Kreator `build/sfx_otomatis.json`, Studio `rencana.json`, Gabungan keduanya.
2. Render penuh di background. Terhenti → jalankan perintah yang sama; chunk yang sudah jadi dilewati.
3. `verifikasi_video.py` harus **LOLOS**, lalu lihat contact sheet-nya. LOLOS hanya berarti tidak ada masalah teknis.
4. Ekspor SRT dari `kata_potong.json`.
5. Serahkan MP4 + SRT dengan pesan singkat: mode dan tema, durasi, resolusi, loudness, sumber transkrip dan presisinya, aset user yang dipakai, apa yang dibuat otomatis (SFX sintetis, ikon), dan keterbatasannya.

**Revisi:** ubah rencana, ulangi cek dan pratinjau, lalu render ulang. Kreator mengenali sendiri chunk yang berubah. Studio dan Gabungan **tidak**: sebutkan rentangnya dengan `--ulang MULAI-SELESAI`, atau `--ulang 0-<durasi>` kalau gaya global berubah. Kalau `--ulang` terlupa, hasilnya masih versi lama.

## Kualitas yang tidak boleh ditawar

- Jangan menurunkan resolusi, menaikkan CRF, atau menyederhanakan efek demi waktu render. Kalau waktu atau disk tidak cukup, laporkan dan minta keputusan.
- Teks di belakang kepala hanya diklaim kalau maskernya lengkap (`--cek` tanpa peringatan masker).
- Logo pihak lain hanya dari file user; jangan digambar ulang.
- Tidak menempelkan watermark atau label yang tidak diminta.
- Master CRF 18 tetap disimpan walaupun versi ringan dibuat untuk pengiriman.

## Kejujuran soal hasil

- Jangan menyatakan selesai kalau MP4 belum dibuat, diverifikasi, dan dilihat.
- Jangan mengklaim bisa mendengar audio atau bahwa caption sinkron kalau timing-nya perkiraan dan belum dicek.
- Jangan menyatakan transisi mengikuti narasi (Studio/Gabungan) kalau `kunci_narasi.py cek` belum lulus pada rencana yang dirender.
- Jangan mengarang kata yang tidak jelas; tandai dan tanyakan.
- Kalau posisi wajah hanya perkiraan, katakan.
- Potongan render tidak diserahkan sebagai video final.
