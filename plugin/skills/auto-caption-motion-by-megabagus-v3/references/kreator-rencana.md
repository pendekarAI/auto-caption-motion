# Format rencana Mode Kreator

Satu file JSON di folder kerja: `rencana.json` di Mode Kreator, `rencana_kreator.json` di Mode Gabungan. Semua waktu dalam detik pada linimasa video kerja (`info_potong.json`, atau `info.json` kalau hening tidak dipotong). Ambil waktu dari `kata_potong.json`, jangan ditebak.

```json
{
  "tema": "kreator",
  "info": "build/info_potong.json",
  "kata": "build/kata_potong.json",
  "gaya": {"aksen": "#FFD84D"},
  "caption": {"maks_kata": 2},
  "kamera": [{"mulai": 0, "skala": 1.0}, {"mulai": 9.06, "skala": 1.18}],
  "efek": [
    {"jenis": "teks_belakang", "mulai": 0.0, "selesai": 1.4, "baris": ["NAMA SAYA", "NINA"]},
    {"jenis": "kata_tersebar", "mulai": 1.45, "selesai": 3.25},
    {"jenis": "kartu", "mulai": 4.38, "selesai": 6.75, "ikon": "hati", "judul": "Senyum non-stop",
     "sub": "Dari tadi tidak pegal", "poin": ["Pipi tidak capek", "Mata tetap berbinar"]}
  ]
}
```

Contoh lengkap 15 elemen: `templates/rencana_kreator.json`; tema lain `templates/rencana_<tema>.json`.

## Kunci tingkat atas

| Kunci | Default | Arti |
|---|---|---|
| `tema` | `"kreator"` | `kreator`, `tipografi`, `elektrik`, `neon`, `agensi` — paket palet + font + caption + gaya elemen (lihat `kreator-tema.md`). Kunci lain di bawah menimpa nilai tema |
| `info` | `build/info.json` | isi `build/info_potong.json` kalau hening dipotong |
| `kata` | `build/kata.json` | isi `build/kata_potong.json` kalau hening dipotong |
| `subjek` | `build/subjek.json` | dari `subjek.py lacak` |
| `masker` | `build/masker` | dari `subjek.py masker` |
| `gaya` | lihat bawah | warna dan font |
| `caption` | lihat bawah | gaya caption |
| `kamera` | satu shot skala 1.0 | daftar shot, atau `"otomatis"` |
| `dorong` | 0 | dorongan zoom pelan per shot (mis. 0.03 = 3% sepanjang shot) |
| `blur_px` | 26 | kekuatan blur latar saat kartu/kolase/carousel (px pada 1080) |
| `sfx` | `"otomatis"` | `"mati"` untuk tanpa SFX otomatis |
| `sfx_manual` | `[]` | tambahan `{"t": 3.2, "file": "ding", "db": -10}` |
| `efek` | `[]` | daftar elemen |

### `gaya`

| Kunci | Default |
|---|---|
| `aksen` | `#FFD84D` (langkah aktif, angka di kartu, kata ditekan di caption) |
| `teks` | `#FFFFFF` |
| `kartu`, `kartu_garis`, `sub` | `#14161FF0`, `#FFFFFF1F`, `#A7ACB8` |
| `pil` | `#0A0A0A99` (latar caption pil) |
| `krem`, `tinta`, `label_hijau` | `#FBF7EE`, `#141414`, `#7ED957` (panel langkah) |
| `tag` | `["#67D4F0", "#F07DC0", "#7BD88F", "#F7C948", "#B69CFF"]` (nomor langkah) |
| `ikon` | daftar pasangan gradien kotak ikon, diputar per elemen |
| `kertas`, `strip` | `#D9BB8F`, `["#F2C94C", "#F28AB2"]` (bingkai) |
| `font_besar`, `font_ui`, `font_judul`, `font_stempel`, `font_tangan`, `font_kunci` | `anton`, `plus-jakarta-sans`, `archivo-black`, `dm-serif-display`, `caveat`, `plus-jakarta-sans` |
| `sorot` | `#3BE15A` (kata aktif caption karaoke) |
| `latar_sisipan` | `kertas` (latar bawaan `sisipan`) |

Nama font = nama file di `assets/fonts` tanpa `-tebal.ttf` (mis. `bebas-neue`, `oswald`, `montserrat`, `poppins`), atau path TTF.

### `caption`

| Kunci | Default | Arti |
|---|---|---|
| `aktif` | `true` | |
| `gaya` | `"pil"` (atau dari tema) | `pil` (pil gelap), `polos` (teks bayangan), `bertingkat` (kata kecil + kata kunci besar per kata), `karaoke` (huruf besar bergaris tepi, kata aktif berwarna `sorot`), `campur` (satu baris, kata kunci lebih besar) |
| `maks_kata`, `maks_huruf` | per gaya: pil 2/16, polos 3/20, bertingkat 5/34, karaoke 4/24, campur 3/22 | ukuran kelompok |
| `font_kunci`, `warna_kunci` | dari `gaya` | font dan warna kata kunci (bertingkat/campur) |
| `gaya_kunci` | `polos` | `polos`, `timbul`, `pita`, `neon` untuk kata kunci |
| `gaya_tekan` | sama dengan `gaya_kunci` | gaya kata kunci yang berupa angka atau ada di `tekan` (tema tipografi: `pita`) |
| `animasi_kunci` | `pop` | `pop`, `blur`, `naik` |
| `warna_aktif` | `gaya.sorot` | warna kata aktif karaoke |
| `huruf` | `"asli"` | `"kecil"`, `"besar"` |
| `ukuran` | 46 | px pada lebar 1080 |
| `posisi` | `"dagu"` | `"bawah"` (72% H) atau angka 0–1 |
| `tekan` | `[]` | kata yang diberi warna aksen |
| `buang_filler` | `false` | buang "eh, em, anu" dari caption |

Caption otomatis disembunyikan selama `teks_belakang`, `teks_besar`, `kata_tersebar` (termasuk kelompok caption yang kata pertamanya jatuh di rentang itu). Elemen lain bisa dipaksa menyembunyikan caption dengan `"caption": false`.

### `kamera`

Daftar shot: `{"mulai": 12.1, "skala": 1.2, "gerak": "potong", "durasi": 0.5, "dorong": 0.0}`.
- `skala` 1.0 = framing asli; 1.15–1.2 medium; 1.3–1.35 close-up. Zoom berpusat di wajah dan menjaga wajah di sepertiga atas.
- `gerak`: `"potong"` (default, berganti seketika, cocok di awal kalimat) atau `"halus"` (transisi `durasi` detik).
- `"kamera": "otomatis"` atau `{"otomatis": true, "siklus": [1.0, 1.18, 1.0, 1.32, 1.1], "jarak_min": 2.5}`: ganti framing di awal kalimat, menghindari rentang teks/logo.
- Saat `split`/`bingkai` aktif, kamera diabaikan (pembicara dipotong otomatis ke kotaknya).

## Kunci umum setiap elemen

| Kunci | Default | Arti |
|---|---|---|
| `jenis` | wajib | lihat bawah |
| `mulai`, `selesai` | wajib | `selesai` = saat elemen sudah hilang (animasi keluar berjalan `keluar` detik sebelum ini) |
| `masuk`, `keluar` | per jenis | durasi animasi |
| `blur_latar` | `true` untuk kartu/kolase/judul_carousel | blur pembicara selama tampil |
| `redup_latar` | 0.12 | penggelapan pembicara saat blur |
| `caption` | `false` untuk teks/kata tersebar | `true` = caption tetap tampil |
| `lapis` | `"belakang"` untuk teks_belakang | `"belakang"` = di balik orang (butuh masker) |
| `sfx` | per jenis | `false` atau nama SFX (`whoosh`, `swoosh`, `pop`, `klik`, `impact`, `ding`, `riser`) |
| `muncul` | dari transkrip | daftar waktu per kata (menimpa pencocokan otomatis) |
| `gaya_teks` | `polos` (atau dari tema) | untuk elemen teks: `polos`, `neon` (bercahaya), `timbul` (ekstrusi 3D), `pita` (pita aksen di belakang), `garis` (tepi hitam) |
| `animasi` | `pop` | masuk per kata: `pop`, `blur` (dari buram ke tajam), `naik` |

Kata kunci caption `bertingkat`/`campur` dipilih otomatis: kata di `caption.tekan`, lalu angka, lalu kata isi terpanjang (kata fungsi seperti "yang", "dan", "kenapa", "the" dilewati); dua kata isi bersebelahan yang pendek digabung ("revenue growth").

Teks per kata (`teks_belakang`, `teks_besar`, `kata_tersebar` dengan `teks`) dicocokkan otomatis dengan `kata.json` di sekitar `mulai`–`selesai`: tiap kata muncul saat diucapkan. Kata yang tidak ditemukan (mis. terjemahan) disebar merata.

## Jenis elemen

### `teks_belakang`
`baris`: daftar string atau `{"teks": "...", "posisi": "kepala"|"dada"}`; default baris pertama `kepala` (di belakang kepala), sisanya `dada` (di depan). Atau `teks` dengan `|` sebagai pemisah baris. Opsional: `ukuran` (batas tinggi kapital, fraksi H, default 0.16), `tumpang` (bagian huruf tertutup kepala, 0.32), `font`, `warna`.
Ruang atas kepala sempit: landscape → teks ke samping kepala (tetap di belakang badan); portrait → pindah ke dada. Tanpa masker → teks di atas kepala, tidak tertutup.

### `teks_besar`
`teks` (pakai `|` untuk memaksa baris baru; terlalu lebar dibungkus otomatis), `posisi`: `dada` (default) / `tengah` / `atas` / `bawah`, `ukuran` (0.115 H), `sub` (pil kecil di bawahnya, muncul setelah kata terakhir atau di `sub_t`), `lapis`.

### `kata_tersebar`
Tanpa `teks`: memakai kata transkrip di rentangnya. `maks_kata` per kelompok (3), `ukuran` (50), `huruf`. Kelompok bergantian kiri wajah → kanan wajah → tengah dada; kalau wajah terlalu lebar (close-up), semua di tengah dada.

### `kartu`
`judul`, `sub`, `ikon` (nama ikon vektor: play, cek, bintang, kilat, grafik, jam, teks, kamera, hati, api, ide, uang, panah, orang, chat; atau path PNG; atau `{"ikon": "kilat", "warna": ["#7B5CFF", "#FF5CA8"]}`), isi badan salah satu dari:
- `gambar`: satu path (rasio `rasio_gambar`, default 0.56) atau dua path + `label` `["Sebelum", "Sesudah"]`;
- `poin`: daftar baris dengan tanda cek;
- `angka`: teks angka besar warna aksen.
`posisi`: `atas` (default portrait) / `tengah` / `bawah` / `samping` (default landscape), `warna` latar kartu.

### `logo`
`gambar` (PNG logo dari user) atau `teks` (singkatan 1–3 huruf atau kata pendek), `label` (pil di bawah lencana), `label_dalam` (teks kecil di dalam lencana), `ukuran` (0.17 W), `latar`, `posisi`: `atas_kepala` (default) / `atas` / `tengah`.

### `judul_carousel`
`logo` (path atau teks), `atas` (baris kecil), `judul` (besar, ≤ 2 baris), `item`: `[{"judul": "Zoom", "sub": "Transisi dan zoom", "ikon": "kamera", "gambar": "..."}]`, `y` (posisi atas blok, fraksi H, 0.33).

### `kolase`
`item` 2–3: `{"gambar": path}` / `{"video": path}` / `{"pembicara": "asli"|"hitam_putih"|"hangat"|"dingin"|"kontras"}`, masing-masing opsional `label`. Tanpa `item`: tiga versi pembicara. `tinggi` (0.3 H), `rasio` ("9:16"), `posisi` (`atas`/`tengah`).

### `broll`
`gambar` atau `video` (layar penuh, cover), `gerak`: `zoom_in` (default) / `zoom_out` / `geser` / `diam`, `label` (pil kiri atas). Caption tetap tampil (pindah ke 70% H).

### `split`
`rasio` panel (0.5), `panel_di`: `atas` (default portrait) / `bawah` / `kiri` / `kanan` (default landscape), `zoom` pembicara (1.0), `posisi_kepala` (0.16), `panel`:
- `{"jenis": "video", "video": path, "mulai_dari": 0}` — rekaman layar/B-roll panjang;
- `{"jenis": "gambar", "gambar": path}`;
- `{"jenis": "langkah", "label": "Cara kerja", "judul": "Dari video ke konten", "item": [{"teks": "Upload video", "kata": "upload"}, {"teks": "Ketik perintah", "t": 17.2}]}` — kotak bernomor muncul saat `kata` diucapkan (atau di `t`), kotak terbaru berwarna aksen (`sorot_terakhir`);
- `{"jenis": "kartu_judul", "label": "AI Producer", "judul": "Edit video dengan satu perintah", "logo": path}` — panel hitam berbingkai putih, judul sebesar mungkin;
- `{"jenis": "warna", "warna": "#111111"}`.
Untuk panel berisi rekaman layar yang berganti isi, buat beberapa `split` berurutan atau satu video yang sudah disusun.

### `bingkai`
`stempel` (kata di label kertas), `panah` (jumlah panah doodle, 6). Pembicara mengecil ke tengah bingkai kertas kraft, strip kuning/merah muda, kotak seleksi dengan pegangan, panah digambar bertahap.

### `grade` (alias `hitam_putih`)
`gaya`: `hitam_putih` / `hangat` / `dingin` / `kontras` / `redup` / `cetak` (halftone hitam-putih di kertas hangat) / `buram` (resolusi rendah, pudar) / `grain`, `intensitas` (0–1). Berlaku untuk pembicara (dan isi `bingkai`/`split`), tidak untuk grafis. `broll` menerima kunci yang sama sebagai `tekstur`.

### `sisipan` (layar penuh tipografi)
`latar`: `kertas` / `grid` / `putih` / `gelap` / `warna` (+ `warna_latar`) / `blur` (pembicara diburamkan). `baris`: daftar `{"teks", "peran"}` dengan peran `kecil` (pengantar tipis), `besar` (kata inti; di latar terang default `pita`, di latar gelap `timbul`), `angka` (raksasa, timbul), `skrip` (tulisan tangan). Kata muncul per ucapan. Opsional satu dari: `gambar` (objek/ilustrasi PNG, melayang pelan), `ikon` (nama ikon vektor dalam ubin aksen), `panel` (tangkapan/rekaman layar gambar atau video dalam panel bulat). `dorong` (zoom pelan, 0.04), `y` (pusat vertikal, 0.47). Masuk/keluar berupa potongan cepat.

```json
{"jenis": "sisipan", "mulai": 5.0, "selesai": 7.1, "latar": "grid",
 "baris": [{"teks": "kita baru saja", "peran": "kecil"}, {"teks": "10K", "peran": "angka"}, {"teks": "followers", "peran": "skrip"}]}
```

### `layar_kata` (kartu satu kata layar penuh)
Tanpa `teks`: setiap kata yang diucapkan di rentangnya menjadi satu kartu. Dengan `teks`: kartu dipisah `|` ("Lagian|manusia asli|kan?"), tiap kartu muncul saat kata pertamanya diucapkan. `latar` (daftar warna yang bergantian), `warna_teks` (daftar, default otomatis terbaca), `font`, `ukuran` (150 px), `huruf`, `gaya_teks`, `animasi`.

### `daftar_poin`
`item`: string atau `{"teks", "kata" | "t"}`; tiap butir muncul saat kata isinya diucapkan (otomatis dari teks butir kalau `kata`/`t` kosong). `judul` (opsional, warna aksen), `latar`: `gelap` (default) / `kertas` / `putih` / `warna` / `blur` (di atas pembicara yang diburamkan), `ukuran` (50), `x` (0.16), `y` (0.45).

### `chip`
Pil yang muncul satu per satu. `item`: string atau `{"teks", "ikon", "kata" | "t"}`. `gaya`: `putih` (default) / `aksen` / `gelap`. `tata`: `baris` / `grid` (2 kolom) / `tumpuk` (otomatis dari jumlah dan panjang butir). `posisi`: `dada` (default) / `atas` / `bawah` / angka 0–1. `judul` (teks kecil di atas pil, warna aksen). Caption menghindari area chip.

### `bandingkan` (sebelum/sesudah)
`kiri` dan `kanan`: `{"pembicara": "<grade>"}` (default kiri `buram`, kanan `asli`), `{"gambar": path}`, atau `{"video": path}`. Garis aksen bergeser dari `dari` (0.22) ke `ke` (0.78) lebar layar; `label` dua teks (default "SEBELUM", "SESUDAH"); `zoom` mendekat ke wajah (tema elektrik 1.5). Caption tetap tampil.

### `kartu_penutup`
`teks` atau `logo` (PNG), `sub`, `cta` (pil), `latar` (dua warna gradien, default aksen → gelap), `font`, `ukuran`, `gaya_teks`. Garis gelombang bergerak di latar. Taruh di 2–4 dtk terakhir.

### `glitch`
Ledakan pergeseran RGB + irisan horizontal selama rentangnya (0,2–0,35 dtk), `kuat` (1.0). Dipakai di potongan shot atau pergantian topik; tidak dihitung tumpang tindih.

## Default animasi dan SFX

| Jenis | masuk / keluar (dtk) | SFX otomatis |
|---|---|---|
| teks_belakang, teks_besar | 0.16 / 0.18 (per kata: pop skala 1,3→1) | pop -10 dB / impact -9 dB di kata pertama |
| kata_tersebar | 0.14 / 0.18 | — |
| kartu, logo | 0.35 / 0.22, 0.35 / 0.2 | whoosh -9 / pop -7 |
| judul_carousel, kolase | 0.35 / 0.25, 0.4 / 0.25 | whoosh -9 |
| broll | 0.22 / 0.18 | swoosh -9 |
| split, bingkai | 0.4 / 0.35, 0.38 / 0.3 | swoosh -8; klik -11 per langkah |
| grade | 0.18 / 0.18 | — |
| sisipan | 0.06 / 0.06 (potong cepat) | swoosh -9 |
| layar_kata | 0.04 / 0.04 | klik -12 per kartu |
| daftar_poin | 0.12 / 0.15 | klik -11 per butir |
| chip | 0.2 / 0.18 | pop -12 per pil |
| bandingkan | 0.3 / 0.25 | whoosh -9 |
| kartu_penutup | 0.3 / 0.2 | ding -10 |
| glitch | 0.04 / 0.04 | swoosh -11 |

SFX berdekatan < 0,25 dtk digabung. Hasilnya ditulis ke `build/sfx_otomatis.json` setiap `render_kreator.py` dijalankan.
