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
| `tema` | `"kreator"` | `kreator`, `tipografi`, `elektrik`, `neon`, `agensi`, `dokumenter`, `bara`, `puitis`, `halo`, `emas`, `terakota`, `podium`, `kisah` — paket palet + font + caption + gaya elemen (lihat `kreator-tema.md`). Kunci lain di bawah menimpa nilai tema |
| `babak` | tanpa | beberapa tema dalam satu video: `[{"mulai": 0, "tema": "halo"}, {"mulai": 8.85, "tema": "kreator", "caption_tema": "dokumenter"}]`. Lihat `otomatis.md` bagian 5. Dengan `babak`, `tema` = tema utama (sumber aksen dan `suasana`) |
| `caption_tema` | tanpa | memakai gaya dan font caption tema lain; bisa per babak |
| `info` | `build/info.json` | isi `build/info_potong.json` kalau hening dipotong |
| `kata` | `build/kata.json` | isi `build/kata_potong.json` kalau hening dipotong |
| `subjek` | `build/subjek.json` | dari `subjek.py lacak` |
| `masker` | `build/masker` | dari `subjek.py masker` |
| `gaya` | lihat bawah | warna dan font |
| `caption` | lihat bawah | gaya caption |
| `kamera` | satu shot skala 1.0 | daftar shot, atau `"otomatis"` |
| `dorong` | 0 | dorongan zoom pelan per shot (mis. 0.03 = 3% sepanjang shot) |
| `blur_px` | 26 | kekuatan blur latar saat kartu/kolase/carousel (px pada 1080) |
| `rona` | tanpa | warna seluruh video: `"krem"` (hangat pudar), `"emas"` (hangat pekat), `"malam"` (gelap kebiruan), nama `grade` lain, atau `{"gaya": "krem", "kuat": 0.7}`. Tidak pernah aktif sendiri; sebutkan ke user kalau dipakai |
| `lensa` | 0 | 0–1: tepi atas/bawah sedikit buram dengan pergeseran warna seperti lensa lama; caption dan grafis tetap tajam. Tidak pernah aktif sendiri; sebutkan ke user kalau dipakai. Render ±1,6× lebih lama |
| `sfx` | `"otomatis"` | `"mati"` untuk tanpa SFX otomatis |
| `sfx_manual` | `[]` | tambahan `{"t": 3.2, "file": "ding", "db": -10}`; `file` boleh id katalog rekaman (`ketik`, `kamera`, ...), lihat `sfx.md` |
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
| `aksen2` | tidak ada; tema halo `#9BE8F5` (benda `orbit`, gelombang `angka_naik`) |
| `sorot` | `#3BE15A` (kata aktif caption karaoke) |
| `latar_sisipan` | `kertas` (latar bawaan `sisipan`) |

Nama font = nama file di `assets/fonts` tanpa `-tebal.ttf` (mis. `bebas-neue`, `oswald`, `montserrat`, `poppins`), atau path TTF.

### `caption`

| Kunci | Default | Arti |
|---|---|---|
| `aktif` | `true` | |
| `gaya` | `"pil"` (atau dari tema) | `pil` (pil gelap), `polos` (teks bayangan), `bertingkat` (kata kecil + kata kunci besar per kata), `karaoke` (huruf besar bergaris tepi, kata aktif berwarna `sorot`), `campur` (satu baris, kata kunci lebih besar), `susun` (komposisi kata kunci besar rapat, lihat bawah), `kotak` (frasa dua baris di kotak rapat), `redup` (satu baris; kata redup lalu terang saat diucapkan) |
| `maks_kata`, `maks_huruf` | per gaya: pil 2/16, polos 3/20, bertingkat 5/34, karaoke 4/24, campur 3/22, susun 5/30, kotak 7/36, redup 5/32 | ukuran kelompok |
| `font_kunci`, `warna_kunci` | dari `gaya` | font dan warna kata kunci (bertingkat/campur) |
| `gaya_kunci` | `polos` | `polos`, `timbul`, `pita`, `neon` untuk kata kunci; `susun` memakai `polos`, `pijar`, `gradasi`, `gradasi_datar`, `kilau`, `lembut` |
| `gaya_tekan` | sama dengan `gaya_kunci` | gaya kata kunci yang berupa angka atau ada di `tekan` (tema tipografi: `pita`) |
| `animasi_kunci` | `pop` (`susun`: `blur`) | `pop`, `blur`, `naik`; `susun`: `blur`, `huruf`, `apung`, `pop` |
| `warna_aktif` | `gaya.sorot` | warna kata aktif karaoke |
| `huruf` | `"asli"` | `"kecil"`, `"besar"` |
| `ukuran` | 46 | px pada lebar 1080 |
| `posisi` | `"dagu"` | `"bawah"` (72% H) atau angka 0–1. Khusus `susun`: `"atas"` (atas kepala; kembali ke dagu kalau tidak muat) dan `"bergantian"` (dagu ↔ atas kepala per kalimat) |
| `tekan` | `[]` | kata yang diberi warna aksen |
| `buang_filler` | `false` | buang "eh, em, anu" dari caption |
| `jeda` | 0.3 (tema kisah 0.8) | jeda bicara (dtk) yang memutus frasa |
| `tahan` | 0.12 (tema kisah 0.6) | lama caption bertahan sesudah kata terakhir |

**Parameter gaya `susun`** (nilai bawaan → tema bisa berbeda):

| Kunci | Default | Arti |
|---|---|---|
| `tata` | `tumpuk` | `tumpuk` = pengantar / kata kunci / ekor bertumpuk; `alir` = satu kalimat mengalir, maks ±2 baris; `tingkat` = rata tengah, tumbuh ke bawah baris demi baris, setiap kata kunci di baris sendiri (boleh lebih dari satu, boleh tidak ada) |
| `sejajar` | `selang` | `selang` = pengantar rata kiri, ekor rata kanan; `tengah` |
| `skala_kunci`, `skala_kecil` | 2.7, 1.1 | kali `ukuran` (46 px) |
| `jarak`, `jarak_kecil` | -0.04, -0.02 | jarak huruf, fraksi ukuran huruf |
| `rapat` | 0.3 | jarak antar baris; makin kecil makin menempel |
| `tebal_kecil`, `miring_kecil` | `true`, 0 | bentuk kata kecil (0.16–0.2 = miring) |
| `variasi` | `[]` | gaya kata kunci bergilir per kelompok, mis. `[{}, {"miring": 0.2}, {"font": "dancing-script", "skala": 3.4}]`; kunci: `font`, `isi`, `gaya`, `miring`, `jarak`, `skala`, `animasi` |
| `khusus` | `{}` | gaya kata kunci yang berupa angka atau ada di `tekan` |
| `titik` | `false` | titik akhir kalimat berwarna |
| `cahaya` | 0 | cahaya aksen di belakang caption (0–0.6) |
| `bayang`, `keluar` | 0.5, 0.16 | kekuatan bayangan, lama memudar |
| `maks_baris`, `naik_baris`, `skala_tunggal` | 14, 1.2, 2.3 | hanya `tingkat`: huruf per baris, pembesaran baris putih lanjutan, ukuran frasa satu baris |
| `kunci_otomatis` | `true` | hanya `tingkat`: `false` = warna hanya untuk kata di `tekan` |
| `tebal_semu` | 0 | menebalkan kata kecil (fraksi ukuran, mis. 0.012) |

**Gaya `kotak`**: `latar` (`#0C0D0CEB`), `huruf` (`judul` = Huruf Awal Kapital), `warna_kata` (`{"berhasil": "#7FA35E"}` untuk kata tertentu), `kunci_otomatis` (true; satu kata kunci per frasa diwarnai kalau tidak ada kata `tekan`).

Warna boleh ditulis `"aksen"` atau `"aksen2"` supaya mengikuti warna brand, atau daftar warna untuk gradasi.

Caption otomatis disembunyikan selama `teks_belakang`, `teks_besar`, `kata_tersebar`, `angka_naik`, `sketsa` (termasuk kelompok caption yang kata pertamanya jatuh di rentang itu). Elemen lain bisa dipaksa menyembunyikan caption dengan `"caption": false`.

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
| `lapis` | `"belakang"` untuk teks_belakang, orbit, angka_naik bergelombang | `"belakang"` = di balik orang (butuh masker) |
| `sfx` | per jenis | `false` atau nama SFX (`whoosh`, `swoosh`, `pop`, `klik`, `impact`, `ding`, `riser`, `glitch`) atau id katalog rekaman (`sfx.md`) |
| `muncul` | dari transkrip | daftar waktu per kata (menimpa pencocokan otomatis) |
| `gaya_teks` | `polos` (atau dari tema) | untuk elemen teks: `polos`, `neon` (bercahaya), `timbul` (ekstrusi 3D), `pita` (pita aksen di belakang), `garis` (tepi hitam), `pijar` (menyala, inti terang), `gradasi` (atas ke bawah), `gradasi_datar` (kiri ke kanan), `kilau` (metalik diagonal), `lembut` (cahaya tipis). `warna` boleh berupa daftar warna |
| `animasi` | `pop` | masuk per kata: `pop`, `blur` (dari buram ke tajam), `naik`, `apung` (naik lembut), `huruf` (per huruf dari kiri) |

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

### `montase`
Deretan cuplikan layar penuh di bawah narasi, potong langsung, caption tetap tampil. `klip`: daftar path (video atau gambar) atau objek:
- `{"video": path, "dari": 12.5}` — mulai dari detik ke-12,5 file itu; file yang sama boleh dipakai berulang;
- `{"gambar": path}` — foto, didorong pelan masuk/keluar bergantian;
- `{"pembicara": true}` — kembali ke video utama untuk giliran itu.

Kunci tambahan per cuplikan: `fokus` `[x, y]` (0–1, titik yang dipertahankan saat foto dipotong dan didorong; video dipotong dari tengah), `dorong` (foto 0.08, video 0.03), `t` atau `kata` (waktu mulai). Tanpa `t`/`kata`, waktu ganti dibagi rata lalu ditempelkan ke awal frasa atau kata kunci terdekat; `jarak_min` (0.7 dtk). `--cek` mencetak semua waktu gantinya. Suara cuplikan tidak dipakai. `rona` ikut diterapkan ke cuplikan. Satu `montase` dihitung satu elemen.

```json
{"jenis": "montase", "mulai": 4.2, "selesai": 13.0,
 "klip": ["klip/kelas1.mp4", {"video": "klip/kelas1.mp4", "dari": 22}, "klip/foto_bersama.jpg", {"pembicara": true}]}
```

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
`item`: string atau `{"teks", "kata" | "t"}`; tiap butir muncul saat kata isinya diucapkan (otomatis dari teks butir kalau `kata`/`t` kosong). `judul` (opsional, warna aksen), `latar`: `gelap` (default) / `kertas` / `putih` / `warna` / `blur` (di atas pembicara yang diburamkan), `ukuran` (50), `x` (0.16), `y` (0.45). `tata: "tengah"` = butir rata tengah dan bernomor (`nomor: false` untuk tanpa nomor).

### `chip`
Pil yang muncul satu per satu. `item`: string atau `{"teks", "ikon", "kata" | "t"}`. `gaya`: `putih` (default) / `aksen` / `gelap`. `tata`: `baris` / `grid` (2 kolom) / `tumpuk` (otomatis dari jumlah dan panjang butir). `posisi`: `dada` (default) / `atas` / `bawah` / angka 0–1. `judul` (teks kecil di atas pil, warna aksen). Caption menghindari area chip.

### `bandingkan` (sebelum/sesudah)
`kiri` dan `kanan`: `{"pembicara": "<grade>"}` (default kiri `buram`, kanan `asli`), `{"gambar": path}`, atau `{"video": path}`. Garis aksen bergeser dari `dari` (0.22) ke `ke` (0.78) lebar layar; `label` dua teks (default "SEBELUM", "SESUDAH"); `zoom` mendekat ke wajah (tema elektrik 1.5). Caption tetap tampil.

### `kartu_penutup`
`teks` atau `logo` (PNG), `sub`, `cta` (pil), `latar` (dua warna gradien, default aksen → gelap; atau `serat` = kertas abu bertekstur, `kertas`, `putih`), `font`, `ukuran`, `gaya_teks`. Latar gradien bergaris gelombang; 2–4 dtk terakhir. Di latar terang teksnya gelap dan logo/teks **tertulis dari kiri** selama `tulis` detik (default ≤ 2,2), lalu `sub` muncul; beri 4–6 dtk dan pakai logo PNG transparan berwarna gelap. Sapuannya dari kiri ke kanan, bukan mengikuti goresan pena.

### `glitch`
Ledakan pergeseran RGB + irisan horizontal selama rentangnya (0,2–0,35 dtk), `kuat` (1.0). Dipakai di potongan shot atau pergantian topik; tidak dihitung tumpang tindih.

### `orbit` (butuh masker)
`item`: string atau `{"teks" | "ikon" | "gambar", "kata" | "t", "warna"}`; satu item + `jumlah` (5) = diulang. `bentuk`: `busur` (kipas di atas kepala, default) / `putar` (cincin berputar, `laju` 16 derajat/dtk, `cincin` true). `foto: true` untuk gambar sebagai kartu foto. `ukuran` (fraksi lebar), `jari` (1.0). Ruang di atas kepala sempit → ada peringatan; pakai `chip` atau `logo`.

### `angka_naik`
`ke` (wajib), `dari` (0), `desimal`, `awalan` ("Rp"), `akhiran` ("%"), `pemisah` ("." gaya Indonesia, "," gaya Inggris), `label`. `visual`: `gelombang` (default; angka dan gelombang di belakang orang, butuh masker) / `grafik` (layar penuh) / `polos`. Angka berhenti di `ke` saat `kata` diucapkan (otomatis mencari angkanya di transkrip), atau di `tiba`. `data` (daftar angka) menggambar titik asli di grafik; tanpa `data` garisnya hanya kurva ilustrasi. `ke` dan `data` hanya dari ucapan atau user.

```json
{"jenis": "angka_naik", "mulai": 12.0, "selesai": 15.0, "ke": 30, "akhiran": "%", "kata": "tiga puluh", "label": "penjualan"}
```

### `bingkai_media`
`gambar` atau `video` dalam kartu bulat di layar hitam (`latar`); tanpa keduanya: pembicara sendiri. `lebar` (0.66), `tinggi` (0.58), `y` (0.5), `tekstur` (nama grade). Caption pindah ke tepi bawah kartu.

### `sketsa`
`bentuk`: daftar, tiap butir muncul di `t` atau saat `kata`/`label` diucapkan:
- `{"jenis": "siluet"}` — garis tepi orang, mengikuti gerakan (butuh masker; default kalau `bentuk` kosong);
- `{"jenis": "kotak", "area": [x0, y0, x1, y1]}`, `{"jenis": "lingkaran", "pusat": [x, y], "jari": 0.12}`, `{"jenis": "titik", "pusat": [x, y]}`, `{"jenis": "garis", "titik": [[x, y], ...], "tutup": false}` — koordinat fraksi layar 0–1.
Opsional per bentuk: `label`, `label_di`, `warna`, `tebal`, `lama`. `latar`: `hitam` (default; gambar terbuka di `buka`) / `video` (garis langsung di atas video). `gambar` mengganti pembicara dengan gambar user.

### `jejak`
`jumlah` (3) lingkaran "?" bernomor, atau `item`: `{"isi": "?", "ikon", "teks", "kata" | "t"}`. `posisi`: `dada` / `atas` / `bawah` / angka 0–1.

### `putar_ulang`
Kartu kaca berisi potongan video ini sendiri: `dari`, `sampai` (detik, harus sebelum elemen tampil), `teks` pendek, `lebar`, `rasio` (0.58), `bidang` (lebar bidang yang dipotong). Tanpa suara: hanya gambar yang diulang.

### `kilat`
Kebocoran cahaya hangat menyapu layar 0,3–0,5 dtk, puncaknya di tengah rentang; letakkan tepat di potongan shot. `warna`, `kuat` (1.0). Maks 1 per ±15 dtk.

### `suasana`
`lapisan`: satu atau beberapa dari `tirai` (bayangan buram di sudut), `bawah` (gelap di bawah, opsional `logo`), `cahaya` (cahaya aksen di sekitar kepala, `warna`), `debu` (`butir`), `alas` (gelap rata 40% di bagian bawah, mulai `alas_dari` 0.55; supaya caption terbaca di cuplikan apa pun). Tanpa `mulai`/`selesai` = sepanjang video. `intensitas` (1.0). Tidak dihitung sebagai grafis.

### `panggung` (butuh masker kalau kepala menembus kartu)
| Kunci | Default | Isi |
|---|---|---|
| `pembicara` | `kartu` (`podium`: `lebar`) | `kartu` = kartu kecil di bawah, kepala keluar dari tepi atas; `lebar` = kartu melintang; `avatar` = lingkaran kecil di atas + gelombang suara |
| `judul` | — | `"satu *dua*"` (bintang = warna aksen), `~kata~` dicoret merah, `|` = baris baru. Dua baris tanpa bintang → baris terakhir beraksen |
| `label`, `ikon` | — | tulisan kecil di atas judul, ikon di kiri baris pertama |
| `isi` | — | satu objek dari tabel di bawah |
| `tembus` | true | false = kepala tetap di dalam kartu, tanpa masker |
| `nama` | — | nama/jabatan kecil di sudut kartu |
| `zoom` | otomatis | pembesaran pembicara di dalam kartu |
| `latar_panggung`, `cahaya`, `lantai` | dari tema | warna dasar, warna cahaya, `grid` / `perspektif` / `polos` |

Portrait: isi di atas kartu (`avatar`: di tengah). Landscape: isi di kiri, pembicara di kanan. Isi yang terlalu tinggi mengecil sendiri; untuk `kartu`/`lebar` pakai maks 3–4 butir, `avatar` maks 6.

| `isi.jenis` | Data | Tambahan |
|---|---|---|
| `chat` | `pesan`: `[{"dari": "saya" \| "lawan", "teks"}]` | titik mengetik sebelum pesan `lawan` |
| `terminal` | `baris`: awalan `> ` diketik, `+ ` hijau, `- ` merah, `v ` lolos, `x ` gagal | `judul` jendela |
| `cek` | `item`: `[{"teks", "benar": false}]` | `judul`; `pindai: "AI"` = garis turun mencentang semuanya |
| `ubah` | `dari`, `ke`: `{"label", "teks", "ikon" \| "gambar"}` | kartu kiri meredup saat kanan muncul |
| `waktu` | `titik`: `[{"label": "2024", "teks", "sini": true}]` | `sini` boleh teks penanda sendiri |
| `tangga` | `item` 3–5 | `ikon` yang melompat naik |
| `jaringan` | `pusat` (teks/`ikon`/`gambar`), `item` 1–6 ber-`ikon` | `arah: "masuk"` |
| `notifikasi` | `item`: `[{"teks", "sub", "ikon"}]` | `tombol`: `["Tolak", "Izinkan"]`, `pilih`, `t_klik` |
| `kartu` | `item` 2–4: `teks`, `ikon` \| `gambar` \| `angka`, `sub`, `tanda`: `cek`/`silang` | `sorot`: indeks yang disorot (mulai 0) |
| `deret` | `jumlah`, `aktif` (sisa), `ikon` \| `gambar` | `label`: `["5 orang", "tinggal 2"]` |
| `laporan` | `baris`: `[{"teks", "nilai": "Rp 120 juta"}]`, `total` | `catatan`, `salah: "Hitungannya salah"` = dilingkari + cap |
| `tombol` | `teks` | ditekan kursor |
| `media` | `gambar` atau `video` user, `rasio` (0.6) | `keterangan` sumber |

Butir muncul saat `kata` (atau teksnya) diucapkan, atau di `t`. Kejadian di dalam isi memakai pola yang sama: `t_<nama>` (detik) atau `kata_<nama>` (kata pemicu) untuk `pindai`, `sorot`, `aktif`, `total`, `salah`, `tombol`, `klik`.

```json
{"jenis": "panggung", "pembicara": "avatar", "mulai": 12.0, "selesai": 16.5, "judul": "Tugasnya|ngetes aplikasi",
 "isi": {"jenis": "cek", "pindai": "AI", "kata_pindai": "bantu", "item": ["Tampilan", "Data", "Laporan"]}}
```

### `judul_atas`
`judul`, `label`, `ikon` (sama seperti `panggung`), `gelap` (0.72, penggelapan bagian atas video). Ruang di atas kepala < 10% → judul pindah ke bawah dengan peringatan.

### `stiker`
`teks` (`|` = pita kedua putih), `gaya`: `pita` / `cap`, `warna` (`aksen`, `merah`, `hijau`, `putih`, hex), `putar` (-5), `x`, `y` (0–1), `ukuran` (66). Tanpa posisi: di atas kepala, atau di badan kalau tidak muat. Isi stiker mengulang kata yang diucapkan; jangan menambah klaim.

### `kartu_follow`
`nama` (wajib, dari user), `sub`, `avatar` (default: wajah pembicara), `topik` (daftar pendek), `tombol` ("Ikuti"), `sudah` ("Mengikuti"), `klik` (detik) atau `kata_klik`.

### `catatan`
`teks`, `y` (0.885), `ukuran` (30). Tidak dihitung sebagai grafis.

## Default animasi dan SFX

| Jenis | masuk / keluar (dtk) | SFX otomatis |
|---|---|---|
| teks_belakang, teks_besar | 0.16 / 0.18 (per kata: pop skala 1,3→1) | pop -10 dB / impact -9 dB di kata pertama |
| kata_tersebar | 0.14 / 0.18 | — |
| kartu, logo | 0.35 / 0.22, 0.35 / 0.2 | whoosh -9 / pop -7 |
| judul_carousel, kolase | 0.35 / 0.25, 0.4 / 0.25 | whoosh -9 |
| broll | 0.22 / 0.18 | swoosh -9 |
| montase | potong langsung | — |
| split, bingkai | 0.4 / 0.35, 0.38 / 0.3 | swoosh -8; klik -11 per langkah |
| grade | 0.18 / 0.18 | — |
| sisipan | 0.06 / 0.06 (potong cepat) | swoosh -9 |
| layar_kata | 0.04 / 0.04 | klik -12 per kartu |
| daftar_poin | 0.12 / 0.15 | klik -11 per butir |
| chip | 0.2 / 0.18 | pop -12 per pil |
| bandingkan | 0.3 / 0.25 | whoosh -9 |
| kartu_penutup | 0.3 / 0.2 | ding -10 |
| glitch | 0.04 / 0.04 | glitch -11 |
| orbit | 0.3 / 0.25 | pop -8 |
| angka_naik | 0.25 / 0.25 | whoosh -10, lalu ding -13 saat angka sampai |
| bingkai_media | 0.35 / 0.22 | swoosh -9 |
| sketsa | 0.1 / 0.25 | swoosh -10 |
| jejak | 0.2 / 0.2 | pop -10 per lingkaran |
| putar_ulang | 0.35 / 0.25 | whoosh -9 |
| kilat | 0.04 / 0.04 | whoosh -9 |
| suasana | 0.6 / 0.6 | — |
| panggung | 0.45 / 0.4 | swoosh -9, lalu pop -13 per butir |
| judul_atas | 0.2 / 0.2 | pop -9 |
| stiker | 0.16 / 0.16 | impact -12 |
| kartu_follow | 0.4 / 0.3 | whoosh -10, klik -8 |
| catatan | 0.25 / 0.2 | — |

SFX berdekatan < 0,25 dtk digabung. Hasilnya ditulis ke `build/sfx_otomatis.json` setiap `render_kreator.py` dijalankan.
