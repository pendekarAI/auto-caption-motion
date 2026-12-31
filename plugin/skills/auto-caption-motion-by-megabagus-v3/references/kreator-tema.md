# Tema Mode Kreator (13 tema) — dipelajari dari video referensi

Satu kunci `"tema"` di `rencana.json` mengganti palet, font, preset caption, dan gaya bawaan elemen sekaligus. Setiap tema berasal dari satu video referensi talking head 9:16. Tema 1–4 di bawah diuraikan satu per satu, tema dengan caption `susun` di bagian 5, tema panggung di bagian 6, dan tema montase `kisah` di bagian 7. Nilai tema bisa ditimpa per kunci (`gaya`, `caption`, atau parameter elemen).

| Tema | Referensi | Rasa | Caption | Aksen | Cocok untuk |
|---|---|---|---|---|---|
| `kreator` (default) | promo kreator teknologi, studio gelap | premium, tenang, banyak kartu UI | `pil` 1–2 kata di bawah dagu | kuning `#FFD84D` | review produk, tutorial alat, promo |
| `tipografi` | "Motion Typography" (kreator konten, latar gelap hangat) | editorial, tipografi bersih | `bertingkat`, kata kunci putih tebal, angka/kata tekan berpita merah | merah `#E3262E` | tips menulis, edukasi, personal branding |
| `elektrik` | "100 reels in under an hour" (promo alat AI) | cepat, terang, UI aplikasi | `karaoke` huruf besar bergaris tepi, kata aktif hijau | biru elektrik `#1F3BFF` | promo SaaS/alat, demo cepat, iklan |
| `neon` | video bisnis/psikologi berbahasa Portugis, ruang hijau gelap | sinematik, misterius | `campur` kondensed, satu kata kunci lebih besar | hijau neon `#39FF88` | analisis, cerita bisnis, opini panjang (1–3 mnt) |
| `agensi` | "Text animation Reels" (agensi pemasaran) | korporat modern, rapi | `bertingkat`, kata kunci cyan timbul, masuk dengan blur | cyan `#1EC8F0` | layanan B2B, penawaran, edukasi bisnis |
| `dokumenter` | video kelas/acara bergaya dokumenter | hangat, jujur, tenang | `susun` tumpuk, putih rapat; kuning hanya di angka dan kata tekan; bergantian dagu/atas kepala | kuning `#F6C945` | profil, kelas, liputan acara, cerita |
| `bara` | kreator di studio gelap | intens, malam | `susun` tumpuk huruf kecil, kata kunci pijar muncul per huruf, bergilir tegak/miring/skrip | oranye `#FF6B1A` | motivasi, opini tegas, promo event |
| `puitis` | cerita personal berlatar gelap | sinematik, emosional | `susun` tumpuk di atas kepala, tulisan sambung merah bergilir dengan sans metalik | merah `#F0303A` | storytelling, personal brand, trailer |
| `halo` | before/after agensi properti | ringan, informatif | `susun` tumpuk, pengantar tipis miring + kata kunci tebal miring bergradasi | koral `#FF5A4F`, benda biru muda `#9BE8F5` | properti, jasa, tanya jawab, statistik |
| `emas` | video dakwah pendek | khidmat, hangat | `susun` alir: satu kalimat, kata naik lembut, kata kunci serif miring emas | emas `#F9C354` | kajian, refleksi, premium |
| `terakota` | explainer produk teknologi | gelap hangat, rapi, demonstratif | `kotak`: frasa utuh dua baris Huruf Awal Kapital di kotak hitam rapat, kata kunci terakota | terakota `#E07B54` di hitam kehijauan | explainer AI/aplikasi, tutorial, berita alat |
| `podium` | edukasi bisnis teknologi | berwibawa, bersih, premium | `redup`: satu baris kecil, kata yang belum diucapkan redup, lalu terang; kata kunci emas | emas `#F0C75A` di biru tua `#071A45`, cyan `#22E6F5` untuk pindai | edukasi bisnis, profil perusahaan, opini ahli |
| `kisah` | refleksi seorang pengajar: narasi di atas cuplikan kelas | hangat, reflektif, sinematik | `susun` tingkat: rata tengah, tumbuh baris demi baris, ditutup satu kata emas tebal | emas madu `#F2AF3E` | profil pengajar/pelatih, testimoni, rekap acara, cerita lembaga |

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

## 5. Tema caption `susun`: dokumenter, bara, puitis, halo, emas

Kelima tema ini memperlakukan caption sebagai komposisi: satu kata kunci besar dan rapat, kata lain kecil di sekitarnya, masuk per kata dan keluar serempak dengan blur. Karena caption sudah kuat, pakai 4–8 grafis per menit saja dan biarkan pembicara terlihat.

**dokumenter**
- Pengantar kecil menempel di atas kata kunci, ekor kecil rata kanan di bawahnya. Semua putih; warna aksen hanya di angka dan kata di `caption.tekan`, jadi isi `tekan` dengan 3–6 kata puncak saja.
- Pasangan: `"rona": "krem"`, `sketsa` untuk hook visual, `bingkai_media`, sisipan `latar: "blur"` untuk penutup.

**bara**
- Huruf kecil semua, kata kunci menyala dan memantulkan cahaya ke badan, titik akhir kalimat ikut diberi warna.
- Pasangan: `"rona": "malam"`, `suasana` debu, `putar_ulang` saat merujuk ucapan sebelumnya, `kilat` di potongan. Terbaik di ruangan yang memang gelap; di ruangan terang cahayanya kurang terasa.

**puitis**
- Skrip merah perlu latar gelap atau polos. Kalau pembicara berbaju merah/merah muda, ganti `gaya.aksen`.
- Pasangan: `bingkai_media` (caption menimpa tepi kartu), sisipan gelap dengan satu frasa skrip, `kilat` hangat antar adegan.

**halo**
- `orbit` "?" saat bertanya, `orbit` `putar` berisi ikon/foto saat menyebut banyak hal, `angka_naik` bergelombang saat menyebut hasil. Ketiganya di belakang orang, jadi butuh masker dan ruang di atas kepala ≥ 10%.
- `suasana` `bawah` dengan `logo` brand user untuk tanda tangan yang halus.

**emas**
- Kata mengalir dalam satu baris, naik sambil muncul. Cocok untuk kalimat panjang yang tenang; jangan dipadukan dengan `glitch`, `layar_kata`, atau `kilat`.
- Pasangan: `"rona": {"gaya": "emas", "kuat": 0.8}`, `suasana` tirai + debu, `daftar_poin` `tata: "tengah"`, `angka_naik` `visual: "grafik"`.

Tema `agensi` juga cocok dengan `jejak` dan `daftar_poin` `tata: "tengah"`.

## 6. Tema panggung: terakota dan podium

Kedua tema ini menjelaskan dengan gambar tanpa kehilangan pembicara. Elemen utamanya `panggung`: video menyusut, latar gelap bercahaya terbuka, lalu judul dan satu isi grafis tampil di ruang kosongnya. Satu panggung = satu gagasan, 2,5–6 detik. Panggung yang waktunya bersambungan (jeda ≤ 0,3 dtk) disambung langsung: pembicara berpindah posisi, tidak kembali ke layar penuh.

**terakota**
- Ritme: layar penuh (hook, emosi, kalimat pribadi) ↔ panggung `kartu` (penjelasan). Jangan lebih dari 3 panggung berturut-turut tanpa kembali ke wajah.
- Hook: `stiker` dua pita (`"Baru rilis!|Editor untuk pemula"`). Bab: `judul_atas` dengan `label` bernomor (`"01 · Pertama"`).
- Isi yang paling cocok: `terminal`, `chat`, `notifikasi`, `jaringan`, `kartu`, `media` (rekaman layar user). Status dengan `stiker` `gaya: "cap"`.
- Judul satu baris: tandai kata kunci dengan `*bintang*`; coret janji yang tidak berlaku dengan `~gelombang~`.

**podium**
- Dua tata letak bergantian: `lebar` (default; pembicara di kartu bergaris emas, judul di atasnya) untuk pernyataan, `avatar` untuk penjelasan bergambar besar.
- Judul dua baris `"Baris putih|baris emas"` + `label` kecil sebagai pengantar ("dulu", "sekarang").
- Isi yang paling cocok: `ubah` (dulu → sekarang), `cek` dengan `pindai`, `laporan`, `waktu`, `tangga`, `deret`, `tombol`.
- Tutup dengan panggung `lebar` yang judulnya mengulang pernyataan pembuka.

Tema lain juga boleh memakai `panggung`; warnanya mengikuti aksen tema, dan caption `susun`/`bertingkat` otomatis menjadi `kotak` selama panggung tampil karena bloknya terlalu besar. Pembicara yang sumbernya sangat dekat (kepala > 60% lebar frame) membuat kartunya menyempit; pakai `avatar`.

## 7. Tema montase: kisah (ref: refleksi pengajar, 63,6 dtk)

Narasi berjalan terus, gambarnya deretan cuplikan. Tidak ada kartu, ikon, atau teks raksasa: hanya cuplikan, satu caption, dan penutup logo.

**Yang diukur dari referensi** (720×1280, 30 fps)

| Hal | Nilai |
|---|---|
| Potongan | 38 potongan langsung dalam 57,5 dtk. Lama cuplikan: median 1,3 dtk, rentang 0,7–3,1 dtk. Tanpa transisi |
| Titik potong | Di sekitar awal frasa atau kata kuncinya; satu frasa sering melewati dua cuplikan |
| Isi cuplikan | Bergantian: tokoh berbicara (lebar, medium) ↔ reaksi orang lain (menulis, tertawa, berpelukan) ↔ foto bersama di kalimat terakhir |
| Caption | 1–7 kata, huruf kecil semua, pusat blok di 67% tinggi frame, posisi tetap di semua cuplikan |
| Ukuran huruf (pada lebar 1080) | baris pertama ±83 px, baris lanjutan ±99 px, kata emas ±133 px; jarak huruf −5%; antar baris hampir bersentuhan |
| Warna | ±55% frasa ditutup kata emas `#F2AF3E`; frasa penyambung ("dulu", "tapi", "jadi", "ternyata") putih saja |
| Gerak kata | Muncul per kata saat diucapkan, dari buram ke tajam ±0,25 dtk. Seluruh blok memudar buram bersama ±0,14 dtk |
| Alas gelap | Hitam 40%, mulai di 55% tinggi, rata sejak 70% sampai bawah, sepanjang video |
| Tepi lensa | Atas dan bawah sedikit buram dengan pergeseran merah-biru; tengah tajam |
| Kalimat terakhir | Empat baris dengan dua kata emas, ditahan ±2,5 dtk di foto bersama |
| Penutup | Kertas abu bertekstur 6 dtk: logo tertulis dari kiri (±2,5 dtk), lalu satu baris slogan |
| Loudness | −14,2 LUFS |

**Menerapkannya**
- `montase` berisi cuplikan user. Hitung kebutuhan: durasi ÷ 1,5 dtk; satu video panjang boleh dipakai berkali-kali dengan `dari` berbeda. Sisipkan `{"pembicara": true}` supaya wajah pembicara kembali, terutama di kalimat pertama dan kalimat pribadi.
- **User tidak punya cuplikan** → jangan memaksakan montase dan jangan mengambil gambar dari internet. Pakai pembicara dengan `"kamera": {"otomatis": true, "siklus": [1.0, 1.12, 1.0, 1.2], "jarak_min": 2.5}` dan `"dorong": 0.03`; caption, alas, dan penutupnya tetap membawa rasa tema. Katakan ke user bahwa hasilnya lebih kuat dengan 10–20 cuplikan.
- Isi `caption.tekan` dengan kata yang membawa makna (hasil, perasaan, tindakan), bukan kata benda biasa. Kata di `tekan` berwarna di setiap kemunculannya. Tanpa `tekan`, kata isi terakhir frasa ≥ 3 kata yang diberi warna.
- Frasa dipotong dari tanda baca transkrip. Baca lagi hasil koreksi: satu gagasan satu kalimat, titik di akhir frasa penyambung yang berdiri sendiri ("Dulu." "Tapi.").
- `huruf` bawaan `kecil`; kalau ada singkatan atau nama merek (AI, BNI), pakai `"huruf": "asli"`.
- `{"jenis": "suasana"}` memasang alas gelap. `"lensa": 0.8` memasang tepi lensa; tidak aktif sendiri, sebutkan ke user kalau dipakai.
- Pilih cuplikan yang wajahnya berada di atas 58% tinggi frame, karena caption selalu di 67%. Cuplikan close-up: geser dengan `fokus` atau pakai yang lain.
- Gaya ini dirancang untuk portrait. Di lanskap hurufnya otomatis 0,72× dan barisnya dua kali lebih panjang; periksa close-up di pratinjau.
- Musik piano/ambien pelan cocok, tetapi hanya dari file user. SFX hampir tidak ada: `montase` tidak berbunyi.
- Jangan dipadukan dengan `glitch`, `kilat`, `layar_kata`, `stiker`, atau `kartu`.

**Beda dengan `dokumenter`:** `dokumenter` untuk satu orang bicara ke kamera, kata kunci putih besar di tengah tumpukan, posisi bergantian dagu/atas kepala. `kisah` untuk narasi di atas banyak cuplikan, posisi tetap, kata kunci emas di akhir frasa.

## 8. Pemetaan ucapan → elemen baru (semua tema)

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
| "Dulu… sekarang…", dari A menjadi B | `panggung` isi `ubah` atau `deret` | `deret` kalau yang berubah jumlahnya |
| Langkah yang diperiksa satu per satu | `panggung` isi `cek` | `pindai` kalau diperiksa otomatis |
| Percakapan, perintah ke aplikasi/AI | `panggung` isi `chat` / `terminal` | isi percakapan dari ucapan, bukan tangkapan layar karangan |
| Rincian angka yang dijumlahkan | `panggung` isi `laporan` | angka hanya dari ucapan/user; beri `catatan: "contoh"` kalau ilustrasi |
| "Follow…" | `kartu_follow` | `nama` dari user; jangan mengarang akun atau jumlah pengikut |
| Pertanyaan ke penonton ("kenapa…?") | `orbit` "?" | 1,5–3 dtk, sekali atau dua kali per video |
| Hasil atau pertumbuhan berangka | `angka_naik` | `grafik` tanpa `data` hanya kurva ilustrasi; jangan dipakai seolah data asli |
| "Ada tiga hal" | `jejak` | lalu `daftar_poin` atau `chip` saat isinya disebut |
| Cerita dengan banyak momen ("dari kelas ke kelas", kilas balik, rekap acara) | `montase` | butuh cuplikan user; ±1,5 dtk per cuplikan |
| Kalimat yang butuh suasana (cerita, data gelap) | `broll` `tekstur: "cetak"` / `"grain"` | |

## 9. Memilih tema

- User menyebut atau memberi video referensi → pilih tema yang paling mirip, sebutkan alasannya.
- Belum ada preferensi → tema Otomatis (`otomatis.md`). Tema utama per topik: promo alat/produk → `kreator` atau `elektrik`; edukasi/tips personal → `tipografi`; analisis/cerita panjang → `neon`; layanan/penawaran bisnis → `agensi`; profil/liputan → `dokumenter`; motivasi/opini tegas → `bara`; cerita personal → `puitis`; tanya jawab/hasil berangka → `halo`; kajian/refleksi → `emas`; explainer aplikasi/AI → `terakota`; edukasi bisnis/opini ahli → `podium`; narasi reflektif dengan banyak cuplikan kegiatan → `kisah`.
- Warna brand user boleh menggantikan `aksen` tema mana pun (`"gaya": {"aksen": "#..."}`); memadukan beberapa tema Kreator dalam satu video dilakukan lewat `"babak"` dengan satu aksen (`otomatis.md`). Pasangan dengan tema Studio: `gabungan.md`.
