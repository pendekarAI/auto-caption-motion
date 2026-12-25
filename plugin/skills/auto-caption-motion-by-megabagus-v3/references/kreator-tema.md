# Tema Mode Kreator (5 tema) — dipelajari dari video referensi

Satu kunci `"tema"` di `rencana.json` mengganti palet, font, preset caption, dan gaya bawaan elemen sekaligus. Setiap tema berasal dari satu video referensi talking head 9:16. Nilai tema bisa ditimpa per kunci (`gaya`, `caption`, atau parameter elemen).

| Tema | Referensi | Rasa | Caption | Aksen | Cocok untuk |
|---|---|---|---|---|---|
| `kreator` (default) | promo kreator teknologi, studio gelap | premium, tenang, banyak kartu UI | `pil` 1–2 kata di bawah dagu | kuning `#FFD84D` | review produk, tutorial alat, promo |
| `tipografi` | "Motion Typography" (kreator konten, latar gelap hangat) | editorial, tipografi bersih | `bertingkat`, kata kunci putih tebal, angka/kata tekan berpita merah | merah `#E3262E` | tips menulis, edukasi, personal branding |
| `elektrik` | "100 reels in under an hour" (promo alat AI) | cepat, terang, UI aplikasi | `karaoke` huruf besar bergaris tepi, kata aktif hijau | biru elektrik `#1F3BFF` | promo SaaS/alat, demo cepat, iklan |
| `neon` | video bisnis/psikologi berbahasa Portugis, ruang hijau gelap | sinematik, misterius | `campur` kondensed, satu kata kunci lebih besar | hijau neon `#39FF88` | analisis, cerita bisnis, opini panjang (1–3 mnt) |
| `agensi` | "Text animation Reels" (agensi pemasaran) | korporat modern, rapi | `bertingkat`, kata kunci cyan timbul, masuk dengan blur | cyan `#1EC8F0` | layanan B2B, penawaran, edukasi bisnis |

## 1. tipografi (ref: Motion Typography, 35 dtk)

- **Caption bertingkat** di dada: kata pengantar kecil tipis (spasi lebar) → kata kunci besar tebal → kadang kata kecil penutup atau kata bergaya tulisan tangan ("journey"). Kata kunci angka ("$15,000") atau kata yang ditekankan memakai pita merah.
- **Sisipan kertas putih** (1–3 dtk, pembicara hilang) di kalimat yang memuat angka atau frasa inti: "growing &" berpita merah, "10K" raksasa merah timbul di atas kertas bergaris, ikon + "scripting" berpita, "rewrite in a *simple way*" dengan kata skrip. Kata muncul satu per satu sesuai ucapan, komposisi mendorong (zoom) pelan.
- Ritme: sisipan tiap ±5–9 dtk, di antaranya pembicara + caption bertingkat. Tanpa kartu, tanpa blur.
- Elemen skill: caption `bertingkat` + `sisipan` (`latar` `kertas`/`grid`, peran `kecil`/`besar`/`angka`/`skrip`) + `teks_besar` `gaya_teks: "pita"`.

## 2. elektrik (ref: 100 reels, 38 dtk)

- Hook: kata raksasa putih di belakang kepala ("is", "100 reels", "hour").
- **Kartu satu kata layar penuh** bergantian biru elektrik ↔ putih, tiap kata yang diucapkan mengganti kartu ("whole", "that", "is", "100 clips", "1 hour", "Opus").
- **Rekaman layar dalam panel** di latar putih dengan kata besar biru bercahaya di atasnya (kata = yang sedang diucapkan).
- Saat bicara soal kualitas: close-up wajah + **pembanding sebelum/sesudah** dengan garis biru menggeser, pil "BEFORE/AFTER" di bawah.
- **Caption karaoke** 2 baris huruf besar bergaris tepi hitam, kata aktif hijau.
- Ritme paling padat: visual baru tiap ±1 dtk. Penutup kembali ke kata raksasa di belakang kepala.
- Elemen skill: `teks_belakang`, `layar_kata`, `sisipan` dengan `panel`, `bandingkan`, caption `karaoke`.

## 3. neon (ref: bisnis/psikologi, 2 mnt 6 dtk)

- Grade ruang hijau gelap; **teks neon hijau bercahaya** bercampur kata putih kecil miring, muncul dekat dada di frasa kunci ("te *força* a continuar comprando Apple", "7x mais caro").
- **Caption campur**: kata putih kondensed kecil, satu kata kunci lebih besar.
- **B-roll berat** (±40% durasi): gambar ilustratif penuh layar dengan tekstur cetak/halftone hitam-putih atau warna pudar, caption tetap di atasnya.
- Glitch singkat di pergantian tertentu; ditutup **kartu penutup** brand hijau bergelombang.
- Elemen skill: `teks_besar`/`kata_tersebar` `gaya_teks: "neon"`, caption `campur`, `broll` `tekstur: "cetak"`, `glitch`, `kartu_penutup`.

## 4. agensi (ref: Text animation Reels, 1 mnt 12 dtk)

- **Caption bertingkat**: kata kecil putih berjarak lebar muncul satu per satu, kata kunci cyan tebal timbul masuk dengan blur ("marketing", "differently", "revenue growth"), kata kecil penutup di bawahnya. Kadang ditaruh di atas kepala ("Business owners").
- **Ikon lencana** kecil di bawah kata kunci; **chip/pil putih** berikon muncul satu per satu saat pencacahan diucapkan ("posts, reels, branding, exposure"); **pil cyan** bertumpuk untuk daftar tindakan ("We rebuild your offer", "We fix your acquisition"), "click below" di akhir.
- **Daftar poin layar penuh** latar gelap, butir bertambah saat diucapkan ("Chasing leads… No asset").
- **Sisipan gelap dengan objek 3D** + teks ("measurable revenue", "in the next 90 days", piala "worth something"), judul bagian "Second".
- Glitch/potongan bergaris di pergantian bagian; B-roll tim/kantor dengan caption sama.
- Elemen skill: caption `bertingkat` (`timbul`, `blur`), `chip`, `daftar_poin`, `sisipan` `latar: "gelap"` + `gambar` objek, `teks_besar` `posisi: "atas"`, `glitch`.

## 5. Pemetaan ucapan → elemen baru (semua tema)

| Isi ucapan | Elemen | Catatan |
|---|---|---|
| Pencacahan 2–6 butir pendek ("posts, reels, branding") | `chip` | butir = kata yang diucapkan, muncul otomatis saat diucapkan |
| Pencacahan butir panjang / masalah berderet | `daftar_poin` | layar penuh; maks 6 butir |
| Langkah tindakan ("kami perbaiki X, kami pasang Y") | `chip` `gaya: "aksen"`, `tata: "tumpuk"` | |
| Angka, metrik, tenggat ("10K", "90 hari", "7x") | `sisipan` dengan peran `angka` | 1–3 dtk |
| Frasa inti / tesis singkat | `sisipan` (`kecil` + `besar` + opsional `skrip`) | sekali per 5–10 dtk, jangan berturut-turut |
| Rentetan kata cepat / slogan / hook | `layar_kata` | 2–5 dtk; tiap kata satu kartu |
| Demo aplikasi / situs | `sisipan` dengan `panel` (gambar/video rekaman layar) | butuh aset user |
| Kualitas, perubahan, sebelum vs sesudah | `bandingkan` | `kiri`/`kanan` pembicara dengan grade berbeda atau dua aset |
| Penanda bagian ("Pertama", "Kedua", "Kesimpulannya") | `teks_besar` `posisi: "atas"` | |
| Penutup brand / nama kanal | `kartu_penutup` | 2–4 dtk terakhir |
| Pergantian topik besar / potongan shot | `glitch` 0,2–0,35 dtk | maks 1 per ±20 dtk |
| Kalimat yang butuh suasana (cerita, data gelap) | `broll` `tekstur: "cetak"` / `"grain"` | |

## 6. Memilih tema

- User menyebut atau memberi video referensi → pilih tema yang paling mirip, sebutkan alasannya.
- Belum ada preferensi: promo alat/produk → `kreator` atau `elektrik`; edukasi/tips personal → `tipografi`; analisis/cerita panjang → `neon`; layanan/penawaran bisnis → `agensi`.
- Warna brand user boleh menggantikan `aksen` tema mana pun (`"gaya": {"aksen": "#..."}`); jangan mencampur dua tema Kreator dalam satu video. Pasangan dengan tema Studio: `gabungan.md`.
