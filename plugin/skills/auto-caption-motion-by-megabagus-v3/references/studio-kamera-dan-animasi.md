# Mode Studio: Kamera Virtual, Layout, dan Motion Graphics

Baca sebelum menyusun `rencana.json`. Aturan waktu dan kepadatan ada di `studio-alur.md` bagian 1–2 dan mengalahkan angka di file ini. Setiap gerak punya alasan dan mengikuti suara. Pusat perhatian adalah wajah dan ucapan pembicara; efek melayaninya, bukan bersaing.

## Daftar isi
1. Prinsip
2. Kamera virtual
3. Layout
4. Motion graphics pendukung (4b adegan penuh, 4c bab dan progres)
5. Tipografi kinetik
6. Menganimasikan aset user
7. Transisi
8. Sinkronisasi dengan ucapan
9. SFX, musik, dan mixing
10. Kepadatan per intensitas
11. Pemetaan isi ucapan ke efek
12. Membaca video referensi
13. Gaya default dan sistem visual
14. Konsistensi video panjang (3–10 menit)
15. Kesalahan umum

## 1. Prinsip

- Wajah dan mata pembicara adalah titik fokus. Zoom, crop, grafis, dan caption tidak boleh memotong atau menutupi wajah (kecuali layout atau grafis layar penuh yang disengaja dan singkat).
- Satu gerakan besar dalam satu waktu. Jangan menumpuk punch-in, shake, dan grafis besar di detik yang sama, kecuali momen puncak yang memang dirancang (misalnya angka mengejutkan: zoom + shake + angka + impact).
- Efek harus menjawab "kenapa sekarang?": ada kata kunci, pergantian poin, angka, pertanyaan, atau perubahan emosi.
- Easing profesional (percepatan, perlambatan, overshoot, antisipasi, settling), bukan gerak linear, kecuali punch-in yang memang potongan instan.
- Variasi: efek kamera dan jenis grafis yang sama tidak lebih dari dua kali berturut-turut.

## 2. Kamera virtual

Kamera virtual = crop, skala, geser, dan rotasi frame asli. Pusatnya mengikuti wajah (`wajah.json`), dan posisi crop selalu dijaga di dalam frame sehingga tidak pernah muncul tepi kosong.

| Efek (`jenis`) | Parameter | Kapan dipakai | Batas |
|---|---|---|---|
| `punch_in` | `skala` (1,08–1,20), opsional `selesai`, `kembali` | Kata kunci, awal poin baru, punchline, menutupi jump cut | Instan (potongan). Jangan di tengah kata; taruh di awal kata/frasa |
| `zoom` | `skala`, `durasi` (0,4–0,8), `ease` | Membangun penekanan, menuju kalimat penting | Selesaikan sebelum kata kuncinya diucapkan |
| `push_in` | `mulai`, `selesai`, `skala` (1,04–1,10) | Cerita, penjelasan panjang, momen personal | Sangat pelan (5–15 detik), hampir tidak terasa |
| `zoom_out` | `skala` (biasanya 1,0), `durasi` | Kembali ke framing lebar, memberi napas, sebelum daftar/ringkasan | — |
| `reset` | opsional `durasi` | Mengembalikan zoom, geser, dan miring ke netral | Instan atau halus |
| `geser` | `x`, `y` (relatif layar, ±0,05), `durasi` | Memberi ruang di satu sisi untuk grafis tanpa layout | Kecil; crop dijaga di dalam frame |
| `miring` | `derajat` (1–3), `durasi` | Aksen dinamis, humor, transisi topik | Jarang; kembalikan dengan `reset` |
| `shake` | `durasi` (0,3–0,6), `kuat` (0,5–1,2) | Momen "impact": angka mengejutkan, punchline, kata tegas | Maksimal beberapa kali per menit; tidak saat ada teks panjang untuk dibaca |
| `whip` | `durasi` (0,25–0,35), `arah` (1/-1) | Pindah topik/bab, sebelum layout atau B-roll | Pasangkan dengan SFX whoosh |
| `layout` | `mode`, `mulai`, `selesai`, `transisi` | Grafis butuh ruang (lihat bagian 3) | Minimal ±3 detik supaya tidak terasa berkedip |

`kamera_potong` (skala dan `min_jarak` diisi `kunci_narasi.py` sesuai intensitas; bawaan template 1,12 dan 1,5 dtk): kalau video kerja adalah hasil `potong_hening.py`, setiap titik potong otomatis mendapat punch-in bergantian (1,00 ↔ `skala`), sehingga jump cut terasa seperti pergantian sudut kamera. Potongan yang jaraknya < `min_jarak` dari pergantian zoom sebelumnya tidak mengganti zoom (kamera tidak berkedip tiap detik), dan potongan yang berdekatan (±0,6 dtk) dengan efek kamera manual dilewati supaya efek manual tetap terasa. Matikan dengan `"aktif": false`.

**Batas zoom dan kualitas.** Zoom membesarkan piksel asli. Default `maks_zoom` 1,25 untuk sumber 1080p dan 1,5 untuk sumber 4K. Di atas itu wajah mulai lembek. Reframe landscape 1080p → portrait 1080×1920 sudah memperbesar ±1,78×; sampaikan ke user bahwa sumber 4K akan jauh lebih tajam untuk kebutuhan ini, dan jangan menambah zoom besar di atas reframe.

**Posisi wajah.** `GAYA["kamera"]["posisi_wajah_y"]` (default 0,40): saat zoom, mata/wajah ditempatkan di ±40% tinggi layar (headroom yang lazim). `ikuti_wajah: false` untuk zoom di tengah frame (misalnya rekaman layar dengan webcam kecil).

## 3. Layout

Layout mengubah pembicara menjadi kartu atau latar supaya grafis punya ruang. Transisinya halus (0,5 detik): frame penuh menyusut menjadi kartu berujung bulat dengan bayangan lembut, lalu kembali.

| Mode | Orientasi | Susunan | Untuk grafis |
|---|---|---|---|
| `split_atas` | Portrait | Pembicara di kartu atas (±7–47% tinggi), caption di tengah, grafis di bawah (±56–80%) | `poin`, `perbandingan`, `angka`, `gambar`, `istilah` |
| `kartu_kanan` | Landscape | Pembicara di kanan, grafis di kiri, caption di bawah area grafis | Semua grafis berukuran sedang–besar |
| `kartu_kiri` | Landscape | Kebalikan `kartu_kanan` (pakai kalau wajah condong ke kiri frame) | Sama |
| `blur_latar` | Semua | Frame pembicara di-blur dan digelapkan, grafis besar di tengah | `pertanyaan`, `kata_kunci` layar penuh, takeaway |

Latar layout: `GAYA["latar_layout"]` hex untuk latar polos (default krem muda, rapi dan editorial), atau `"blur"` untuk latar video blur. Latar polos membuat grafis paling terbaca; latar blur terasa lebih menyatu dengan footage.

## 4. Motion graphics pendukung

Grafis diatur di `rencana.json` → `"grafis"`. Semua grafis muncul dengan animasi masuk (skala dari 0,92 dengan overshoot + fade + sedikit geser, ±0,45 detik) dan keluar (±0,3 detik). Area grafis dipilih otomatis: area layout kalau layout aktif; kalau tidak, portrait di atas kepala, landscape di sisi yang berlawanan dengan wajah. Area bisa dipaksa dengan `"area": [x0, y0, x1, y1]` (0..1).

| Jenis | Isi | Animasi khas |
|---|---|---|
| `lower_third` | `nama`, `peran` | Kartu terbuka dari kiri dengan mask, garis aksen |
| `kata_kunci` | `teks`, `sorot`, opsional `kata_t` | Kata muncul satu per satu dengan overshoot, kata sorot diberi blok aksen |
| `angka` | `nilai`, `awalan`, `akhiran`, `desimal`, `label` | Counter naik dari 0, garis aksen menyapu |
| `poin` | `judul`, `poin[]`, `poin_t[]` (detik relatif) | Poin muncul tepat saat diucapkan, nomor dalam lingkaran aksen |
| `istilah` | `istilah`, `arti` | Kartu dengan garis aksen kiri, definisi muncul per baris |
| `perbandingan` | `kiri{judul,poin}`, `kanan{judul,poin}` | Dua kartu masuk dari arah berlawanan, lencana VS memantul |
| `gambar` | `file`, `gaya` (`kartu`/`penuh`) | Kartu: mask tumbuh dari tengah + Ken Burns pelan. Penuh: B-roll menutupi pembicara dengan crossfade |
| `pertanyaan` | `teks`, `sorot` | Tipografi kinetik besar, biasanya di atas `blur_latar` |
| `ikon` | `ikon` (nama atau daftar), `label`, opsional `ikon_t` | Lencana ikon dalam lingkaran aksen muncul berurutan dengan pop |
| `diagram` | `node` (teks atau `{teks, ikon}`), `node_t`, opsional `arah` (`auto`/`mendatar`/`menurun`) | Node muncul bertahap, panah tergambar dari node sebelumnya; node sempit otomatis bertumpuk (ikon di atas teks) |
| `timeline` | `langkah` (teks atau `{judul, teks}`), `langkah_t`, opsional `judul` | Garis progres aksen tumbuh ke titik bernomor berikutnya saat langkah itu diucapkan |
| `grafik` | `tipe` (`batang`/`garis`), `label[]`, `nilai[]`, `satuan`, `desimal`, `sorot` (indeks), `judul`, opsional `nilai_t` | Batang tumbuh bergiliran dengan angka berjalan, atau garis tergambar kiri ke kanan dengan titik yang memantul; nilai yang disorot berwarna aksen |
| `peta_konsep` | `pusat`, opsional `ikon`, `cabang` (teks atau `{teks, ikon}`), `cabang_t` | Lingkaran pusat memantul, garis tumbuh ke luar, cabang muncul satu per satu |
| `tiga_panel` | `panel` (2–4 `{ikon, judul, teks}`), opsional `panel_t` | Panel masuk bergiliran; berjajar di area lebar, bertumpuk di area sempit |
| `zoom_detail` | `file`, `titik` [x, y] (0..1), `skala`, `label`, opsional `lensa_t`, `ukuran_lensa` | Gambar user dalam kartu, lalu lensa pembesar muncul menyorot satu detail dengan garis penunjuk |
| `kartu_bab` | `no`, `judul`, `gaya` (`pita`/`chip`) | Pita: blok aksen selebar layar menyapu masuk-keluar. Chip: label ringkas di bawah indikator progres. Biasanya dibuat otomatis dari daftar `bab` |
| `logo` (blok terpisah) | `file`, `posisi`, `lebar`, `opasitas` | Watermark statis kecil |

Waktu `*_t` (`node_t`, `langkah_t`, `cabang_t`, `poin_t`, dll.) adalah detik **relatif terhadap `mulai` grafis**, diambil dari waktu kata di `kata_potong.json`, supaya setiap elemen muncul tepat saat diucapkan. Kalau tidak diisi, elemen dibagi rata sepanjang durasi grafis.

**Ikon vektor** (digambar lewat kode, tajam di resolusi berapa pun): `data`, `ai`, `grafik`, `target`, `gear`, `orang`, `tim`, `dokumen`, `ide`, `uang`, `jam`, `centang`, `silang`, `kunci`, `chat`, `awan`, `cari`, `panah`, `bintang`, `laptop`, `peringatan`. Ikon dipakai di `ikon`, `diagram`, `peta_konsep`, dan `tiga_panel`. Nama yang tidak dikenal ditampilkan sebagai dua huruf awalnya; untuk ikon lain, tambahkan cabang baru di fungsi `ikon()` dengan gaya garis yang sama.

### 4b. Adegan penuh

Untuk konsep yang butuh ruang penuh, video berpindah dari pembicara ke **adegan animasi layar penuh** selama beberapa detik. Suara pembicara dan caption tetap berjalan, jadi penonton mendengar penjelasan sambil melihat visualnya. Setelah itu video kembali ke pembicara.

```json
"adegan": [
  {"mulai": 42.0, "selesai": 49.5, "transisi": "bentuk", "latar": "#F2F1EC", "grafis": [
     {"jenis": "grafik", "mulai": 42.4, "selesai": 46.0, "tipe": "batang", "label": ["2023", "2024", "2025"], "nilai": [12, 23, 31], "satuan": "%", "sorot": 2},
     {"jenis": "peta_konsep", "mulai": 46.1, "selesai": 49.5, "pusat": "Data", "cabang": ["Keputusan", "Efisiensi", "Inovasi"]}]}
]
```

| Transisi | Tampilan |
|---|---|
| `bentuk` (default) | Lingkaran membesar dari wajah pembicara dengan cincin aksen, lalu menyusut kembali ke wajah saat keluar |
| `wipe` | Bidang miring menyapu dengan garis aksen di tepinya |
| `zoom` | Adegan membesar dari tengah sambil memudar masuk |

- Latar adegan (default `GAYA["latar_adegan"] = "auto"`: tint lembut dari aksen adegan dan versi gelap bergantian antar adegan; bisa ditimpa per adegan dengan `"latar"` hex, `"tint"`, atau `"gelap"`, dan `"warna"` untuk aksennya) dengan bentuk lembut berlapis yang bergerak dengan kecepatan berbeda (parallax), sehingga adegan terasa hidup tanpa mengganggu grafis. Matikan dengan `"parallax": false`.
- Latar terang → caption otomatis teks gelap. Latar gelap (misalnya `"#1E2430"`) → caption putih dan kartu grafis tetap putih.
- Panjang ideal 3–8 detik. Lebih lama dari itu, penonton kehilangan kontak dengan pembicara. Untuk video 10 menit, 1 adegan per 1–2 menit sudah cukup.
- Grafis di dalam `adegan.grafis` otomatis memakai area adegan dan hanya tampil saat adegan aktif. Waktunya tetap waktu absolut video. Grafis ini digambar di atas latar adegan **sebelum** mask transisi, jadi ikut terbuka/tertutup bersama lingkaran atau wipe. Grafis di daftar `grafis` utama yang ≥ 50% durasinya jatuh di dalam adegan juga otomatis dipindahkan ke adegan itu.
- Mulai adegan di awal kalimat yang menjelaskan konsep itu, dan akhiri di akhir kalimat, supaya pergantian visual mengikuti ucapan.

### 4c. Bab dan indikator progres

```json
"bab": [{"judul": "Kenapa data penting", "mulai": 0}, {"judul": "Tiga langkah", "mulai": 74.2}, {"judul": "Studi kasus", "mulai": 188.0}]
```

- Indikator progres: bar bersegmen tipis di atas (portrait ±12,5% tinggi, di bawah zona UI; landscape ±4,5%), panjang segmen sebanding durasi bab, tiap bab terisi dengan warna paletnya sendiri. Matikan dengan `"progres": {"aktif": false}`. Memudar saat layout atau adegan penuh aktif, dan area grafis bebas otomatis dimulai di bawahnya.
- Kartu bab dibuat otomatis di awal tiap bab dan bertahan sampai kalimat pertamanya selesai (kecuali bab pertama di detik 0). Gaya `pita` dipakai kalau layar sedang kosong dari grafis lain; kalau ada grafis, layout, atau adegan yang bersamaan, otomatis memakai gaya `chip` supaya tidak bertabrakan. Matikan dengan `"kartu_bab_otomatis": false`.
- `selesai` tiap bab diisi otomatis dengan `mulai` bab berikutnya. Waktu `mulai` diambil dari kalimat pertama bab di `kata_potong.json`.
- Untuk video < 2 menit, bab biasanya tidak perlu.

Menambah jenis baru (misalnya kutipan, avatar, peta lokasi): tulis fungsi `g_<nama>(lapis, t, g, ar, W, H, gelap)` di `scene.py`, daftarkan di `GRAFIS`, pakai `masuk_keluar()`, `kartu_rgba()`, `tempel()`, dan `font_muat()` supaya gaya dan animasinya konsisten.

Aturan grafis:
- Grafis tidak menutupi wajah. Kalau area tidak cukup, pakai layout.
- Teks grafis singkat: judul ≤ 6 kata, poin ≤ 4 kata per baris, definisi ≤ 2 baris. Grafis adalah ringkasan visual, bukan transkrip.
- Lama tampil minimal cukup untuk dibaca dua kali: ±0,3 detik per kata + 1 detik.
- Jarak antar grafis besar: baris "layar bersih minimal" di `studio-alur.md` bagian 2.

## 5. Tipografi kinetik

Tipografi adalah elemen bercerita, bukan sekadar subtitle. Teknik yang dipakai sesuai konteks: teks muncul bersamaan dengan kata yang diucapkan, reveal dengan mask, animasi kata atau huruf bertahap, skala dengan overshoot terkontrol, animasi spasi antar huruf, teks masuk dari balik objek, clipping dan layering kreatif, penekanan lewat ketebalan, warna, atau ukuran.

Aturan:
- Font modern, tebal, sangat terbaca, dirender lewat kode (bukan teks hasil generate gambar), sehingga huruf tidak pernah rusak.
- Pertahankan ejaan dan makna persis seperti ucapan/koreksi user.
- Frasa pendek; sorot hanya kata kunci.
- Hierarki tegas: judul, kata kunci, teks pendukung, label kecil.
- Hindari huruf besar acak, font sulit dibaca, dan dekorasi berlebihan.
- Font: `GAYA["font_tebal"]`/`font_biasa"]` menerima path TTF/OTF. Paket npm `@fontsource/*` berisi WOFF2; konversi dulu ke TTF dengan `fontTools` (pip `fonttools brotli`) sebelum dipakai Pillow.

## 6. Menganimasikan aset user

Aset penting tidak dibiarkan diam kecuali ada jeda yang disengaja. Teknik: scale in/out, gerak terarah dan rotasi halus, parallax dan lapisan kedalaman, reveal dengan mask, zoom kamera terkontrol (Ken Burns), cropping kreatif, gerak melayang dan gerak sekunder, motion blur dan bayangan lembut, hubungan visual antara aset dan teks.

Boleh memotong, mengubah ukuran, memposisikan, memasking, dan menumpuk aset user selama makna dan detail pentingnya tidak hilang. Jangan memotong objek penting, meregangkan gambar, atau membiarkan elemen bertabrakan. Kalau tool pemotong latar tidak tersedia, pakai masking/framing, dan jangan menjanjikan cut-out.

Gambar user dipetakan ke kalimat yang membicarakannya. Kalau gambar sedikit, satu gambar boleh muncul lagi dengan crop/perlakuan berbeda hanya ketika ucapan kembali ke topik itu.

## 7. Transisi

Pilihan: match cut, whip (kamera `whip`), wipe terarah, reveal dengan mask, transisi bentuk, transisi skala (punch-in/zoom), transisi yang digerakkan tipografi, transisi parallax berlapis, transisi motion blur, elemen grafis yang berpindah antar momen, layout yang menyusut/membesar.

Ini pilihan, bukan daftar centang. Pilih yang cocok dengan isi dan jaga kesatuan gaya. Hindari glitch berlebihan, putaran acak, kilatan tanpa alasan, dan transisi yang menutupi penjelasan. Transisi tidak menambah durasi video: semuanya terjadi di atas footage yang berjalan.

## 8. Sinkronisasi dengan ucapan

- Waktu diambil dari `kata_potong.json`. Grafis dan efek dimulai di awal kata pemicu (atau 0,1–0,2 detik sebelumnya untuk grafis yang butuh waktu masuk). Punch-in tepat di awal kata.
- Poin daftar muncul saat poin itu diucapkan (`poin_t` = waktu kata relatif terhadap `mulai` grafis), bukan sekaligus.
- Beri jeda visual saat pembicara jeda atau penonton butuh mencerna.
- Kecepatan animasi mengikuti ritme bicara: pembicara cepat → animasi lebih singkat; pembicara tenang → animasi lebih lega.
- Gerak harus terasa merespons suara, bukan berputar acak.

## 9. SFX, musik, dan mixing

- Suara pembicara selalu dominan dan tidak diubah tempo, kata, maupun jedanya. Pemrosesan hanya high-pass ringan dan gain linear ke target loudness.
- SFX hemat dan di bawah suara: `pop` (kata kunci/ikon muncul), `klik` (poin daftar), `swoosh` (grafis/layout masuk), `whoosh` (whip/pindah topik), `impact` (angka/punchline + shake), `ding` (kesimpulan), `riser` (membangun ketegangan sebelum reveal). Tidak di setiap grafis. Bunyi nyata sesuai ucapan (mengetik, foto, hujan) dari katalog rekaman: `sfx.md`.
- Musik opsional, jauh di bawah suara (default 20 dB di bawah target suara) dan di-duck saat ada suara. Loop memakai crossfade (`susun_musik.py`). Fade-out 2,5 detik di akhir.
- Selaraskan beberapa aksen animasi dengan beat musik bila pas dengan ucapan.
- Audio berakhir tepat di detik terakhir video, tanpa clipping, distorsi, atau perubahan volume mendadak.
- SFX/musik sintetis: katakan terus terang bahwa itu sintetis sederhana. Yang dipakai (rekaman atau sintetis) tercatat di `build/sfx/sumber.json`.

## 10. Kepadatan per intensitas

Tabel batas babak, napas, punch-in, shake, dan SFX per intensitas ada di `studio-alur.md` bagian 2, dan ditegakkan `kunci_narasi.py`. Tambahan:

- Hook (3 detik pertama) di intensitas Sedang/Energik: punch-in atau `kata_kunci` di kalimat pertama, supaya penonton langsung tahu isi video. Hook yang lebih kuat (teks di belakang kepala, kartu berlatar blur) → Mode Gabungan.
- Caption: `dinamis` untuk semua intensitas; `subtitle` untuk webinar panjang; `pop` hanya untuk Energik dengan timing per kata.
- Musik: sangat pelan atau tanpa (Kalem), pelan (Sedang), pelan tetapi lebih berenergi (Energik).

## 11. Pemetaan isi ucapan ke efek

| Yang diucapkan | Efek yang cocok |
|---|---|
| Perkenalan diri ("Saya Mega, ...") | `lower_third` 3–4 detik |
| Kalimat pembuka/hook | `punch_in` + `kata_kunci` singkat |
| Angka, persentase, statistik | `angka` (+ `zoom` atau `shake` + `impact` kalau mengejutkan) |
| "Pertama, kedua, ketiga" / langkah | `layout` + `poin` dengan `poin_t` per poin, `klik` per poin |
| Istilah baru / definisi | `istilah` |
| "Dibandingkan", "vs", "bedanya" | `layout` + `perbandingan` |
| Contoh nyata yang punya gambar | `gambar` kartu, atau `penuh` sebagai B-roll singkat |
| Pertanyaan retoris | `blur_latar` + `pertanyaan` + `tutup_caption` |
| Takeaway / kesimpulan | `zoom` pelan + `kata_kunci` atau `pertanyaan`, `ding` |
| Cerita pribadi | `push_in` pelan, grafis minimal |
| Pindah topik | `whip` + `whoosh`, lalu `reset` |
| Jump cut (hasil potong hening) | `kamera_potong` (otomatis) |
| Ajakan (follow, daftar, komentar) | `kata_kunci` di area atas, tanpa menutupi wajah |
| Proses atau alur ("dari A, lalu B, kemudian C") | `layout` + `diagram`, atau adegan penuh kalau node > 4 |
| Urutan waktu, tahapan, roadmap | `timeline` |
| Tren, pertumbuhan, perbandingan beberapa angka | `grafik` (garis untuk tren, batang untuk perbandingan), sering di adegan penuh |
| Satu konsep dengan beberapa aspek/manfaat | `peta_konsep` |
| Tiga hal setara (pilar, prinsip, manfaat) | `tiga_panel` dengan ikon |
| Menyebut beberapa kata benda singkat (data, model, insight) | `ikon` berderet |
| Menunjuk detail di gambar/screenshot ("lihat bagian ini") | `zoom_detail` |
| Penjelasan konsep yang panjang dan visual | adegan penuh + grafis yang sesuai |
| Pergantian topik besar di video > 2 menit | `bab` (kartu bab otomatis + progres) |

## 12. Membaca video referensi

Kalau user memberi video referensi gaya, ekstrak frame-nya dan pelajari: palet warna, gaya caption (ukuran, warna sorot, posisi), frekuensi punch-in, jenis grafis, transisi, dan SFX. Referensi adalah tolok ukur kualitas, bukan cetakan: ambil prinsipnya, jangan menyalin komposisi, penempatan teks, atau urutan efek frame demi frame.

## 13. Gaya default dan sistem visual

Identitas visual dasar dipilih lewat **tema desain** (26 pilihan, `studio-tema.md`) di awal. Tema mengisi blok `GAYA` (font, palet, kartu, latar, energi gerak, caption); uraian di bawah adalah perilaku tema default `editorial`.

Tanpa referensi: editorial modern, minimalis, premium, dengan eksekusi yang berani. Kartu dengan sudut membulat dan bayangan lembut dalam empat kulit (terang, gelap, aksen, kaca), tipografi tebal yang kadang rata kiri asimetris, palet aksen cerah yang berputar per babak (diawali kuning `#FFC629` atau warna brand user), sapuan blok aksen sebagai *signature move*, dan caption putih dengan stroke gelap. Lihat "Variasi visual" di bawah. Semua angka gaya ada di blok `GAYA` di `scene.py` (atau `rencana.json` → `"gaya"`): palet, font, radius sudut, durasi masuk/keluar, gaya caption, perilaku kamera. Jangan menebak ukuran per grafis; semua mengacu ke sistem ini.

### Variasi visual

**Mode dipilih user di awal** (SKILL.md Tahap 2) lewat `"gaya": {"variasi": ...}`:

| Mode | Tampilan (warna, kulit kartu, latar, gaya caption, komposisi) | Gerak (animasi masuk, tipografi kinetik, transisi) |
|---|---|---|
| `konsisten` (alias `satu_warna`; dipakai kalau user tidak menjawab) | Tetap dari awal sampai akhir: satu warna `aksen`, kulit `kartu_konsisten` (default `terang`), latar layout tint aksen, satu pola latar adegan, caption satu warna dan satu gaya sorot, tipografi rata tengah | Bervariasi |
| `bervariasi` (alias `auto`; ini bawaan template kalau kunci `variasi` kosong, jadi selalu isi kuncinya) | Berganti per babak sesuai tabel di bawah | Bervariasi |
| `klasik` | Tetap | Tetap (naik, skala, bentuk) |

Tabel di bawah menjelaskan apa saja yang berputar di mode `bervariasi`; di mode `konsisten` hanya baris gerak (gerak masuk, tipografi kinetik, transisi layout, transisi adegan, gerak sekunder) yang berputar.

Standar variasinya: setiap momen grafis punya ide visual sendiri, tidak ada kesan slideshow, dan jenis gerak/transisi yang sama tidak muncul lebih dari dua kali berturut-turut. Variasi dijalankan oleh template, bukan ditulis per scene. Satuannya **babak**: satu layout, satu adegan penuh, atau satu grafis bebas.

Setiap babak mendapat kombinasi dari lima pola yang berputar dengan panjang berbeda, sehingga babak ke-n tidak selalu "kuning + kartu putih + naik":

| Dimensi | Pilihan (urutan putar default) | Kunci `gaya` | Override per item |
|---|---|---|---|
| Aksen | Preset `cerah`: kuning `#FFC629` (atau warna brand), mint, biru langit, coral, lilac. Preset lain: `hangat`, `sejuk`, `tonal` (satu keluarga warna dari warna brand) | `palet` (nama preset atau daftar hex) | `"warna": "#hex"` |
| Kulit kartu | `terang` (putih), `gelap` (#16181D, teks putih), `aksen` (kartu berwarna aksen, elemen di dalamnya gelap), `kaca` (gelap tembus pandang dengan tepi tipis, hanya di atas video) | `pola_kartu` | `"kartu"` |
| Gerak masuk/keluar kartu | `naik` (skala + geser naik), `sapu` (blok aksen menyapu lalu membuka kartu; *signature move*), `pop` (membesar dengan pantulan), `mask` (isi naik dari balik tepinya), `geser` (dari samping dengan motion blur), `fokus` (dari blur ke tajam) | `pola_masuk` | `"masuk"` |
| Tipografi kinetik (`kata_kunci`, `pertanyaan`) | `kata` (per kata dengan overshoot), `mask` (per baris naik dari balik garis), `huruf` (per huruf, kotak sorot tumbuh mengikuti huruf), `skala` (kata "dibanting" 160% → 100%, kotak sorot menyapu setelah mendarat) | `pola_tipo` | `"tipo"` |
| Komposisi tipografi | `tengah`, atau `kiri` (asimetris, garis aksen vertikal tumbuh di kiri) | `pola_rata` | `"rata"` |
| Transisi layout | `skala` (mengecil mulus), `tirai` (latar naik dari bawah dengan garis aksen di tepinya), `pantul` (kartu memantul sebelum diam) | `pola_transisi_layout` | `"gaya_transisi"` di item layout |
| Transisi adegan | `bentuk` (lingkaran dari wajah), `wipe` (bidang miring), `tirai` (lima pita menyapu bergantian), `zoom` | `pola_transisi_adegan` | `"transisi"` di adegan |
| Latar adegan | `bentuk` (parallax), `titik` (grid titik mengalir), `garis` (garis diagonal mengalir), `gradien` (cahaya aksen melayang), `polos` | `pola_latar_adegan` | `"pola"` di adegan |
| Latar layout | `tint` aksen → `gelap` → `blur` video | `pola_latar_layout` | `"latar"` di item layout |
| Gerak sekunder | Grafis melayang halus (±0,2% layar, periode ±4 dtk) setelah masuk, sebagai satu kesatuan (panah tetap menempel ke kartunya) | `melayang` (true/false) | — |
| Caption | Satu warna dan gaya sorot (rotasi per kalimat hanya kalau diaktifkan); ikut aksen layout/adegan saat aktif | `caption.variasi_sorot`, `caption.warna_per_kalimat` | — |
| Kartu bab & progres | Warna mengikuti nomor bab | — | — |

Aturan yang dijaga otomatis:
- **Satu layar = satu aksen.** Grafis di dalam satu layout/adegan berbagi warna dan kulit kartu, tetapi gerak masuk dan tipografinya tetap berganti per grafis.
- **Kontras selalu aman.** Kulit `kaca` di latar terang dan kulit gelap di latar gelap otomatis menjadi `terang`. Teks di atas aksen dipilih dari luminans warna (gelap untuk warna cerah, putih untuk warna tua).
- Lencana kecil (VS, pusat peta konsep, node peta) memakai gerak tetap supaya tidak ramai.

Tugas Claude saat menyusun rencana: memilih **jenis grafis** yang bervariasi dan bermakna (aturan bagian 11), dan menaruhnya di wadah yang tepat. Warna, kulit, gerak, tipografi, dan transisi tidak perlu diisi manual. Isi override hanya kalau ada alasan: warna brand, makna warna (merah = risiko, hijau = berhasil), atau momen yang butuh penekanan khusus (misalnya `"masuk": "sapu"` di angka kunci). Kalau user memilih konsisten, jangan menambahkan `"warna"` atau `"kartu"` berbeda per item kecuali user memintanya (misalnya merah khusus untuk satu peringatan); itu justru merusak konsistensi yang dipilih.

### Transisi bersih (tidak ada elemen tertinggal)

Template mengikat setiap grafis ke **satu wadah** dan merapikan jadwalnya otomatis saat `setup()`:

| Wadah | Aturan |
|---|---|
| Layar bebas (pembicara) | Grafis yang melintasi awal layout/adegan dipotong supaya selesai saat wadah mulai masuk, dan memudar habis begitu kartu pembicara mulai mengecil. Area grafis dihitung sekali per grafis (tidak ikut meloncat saat punch-in) |
| Layout | Grafis yang ≥ 50% durasinya di dalam layout diikat ke layout itu: selalu memakai area layout, baru masuk setelah kartu pembicara selesai mengecil (`mulai ≥ mulai_layout + 0,8 × transisi`) dan sudah keluar sebelum kartu membesar lagi (`selesai ≤ selesai_layout − 0,9 × transisi`) |
| Adegan penuh | Digambar di atas latar adegan sebelum mask transisi, jadi tidak pernah mendahului lingkaran/wipe dan tidak tertinggal saat adegan menutup |
| Zona yang sama | Dua grafis di wadah yang sama tidak boleh tampil bersamaan: yang lama dipercepat keluar tepat saat yang baru masuk (lower third minimal 1,5 dtk). Kartu bab dilewati kalau zonanya sedang dipakai grafis isi. Pakai `"tumpuk": true` atau `"area"` eksplisit kalau tumpang tindih memang disengaja |

Tambahan: transisi layout minimal 0,4 dtk dan adegan minimal 0,45 dtk (lebih cepat terlihat seperti loncatan); `tutup_caption` tetap mengikuti waktu asli grafis walaupun grafisnya digeser.

Setiap penyesuaian dicatat dan bisa dibaca dengan `scripts/cek_transisi.py`. Kalau ada grafis yang **digeser cukup jauh atau dibuang**, perbaiki waktunya di `rencana.json` (misalnya mulai layout sedikit lebih awal, atau pindahkan grafis ke dalam layout), jangan dibiarkan.

## 14. Konsistensi video panjang (3–10 menit)

- Sistem visual sama dari menit pertama sampai terakhir. Bagian akhir tidak boleh lebih "murah".
- Struktur ritme berbentuk gelombang: hook kuat → penjelasan tenang → re-hook (punch-in, angka, pertanyaan) setiap 30–45 detik → ringkasan → penutup mantap.
- Pergantian suasana yang lebih besar (layout, whip, B-roll) setiap 90–120 detik.
- Hindari satu jenis grafis mengisi lebih dari ±25% total grafis. Dengan 16 jenis grafis dan adegan penuh, variasi selalu tersedia.
- Pakai daftar `bab` untuk video > 2 menit supaya penonton tahu posisinya.
- Untuk seri video, simpan `rencana.json` → `"gaya"` dan `"caption"` sebagai template dan pakai ulang.

## 15. Kesalahan umum

- Zoom terlalu sering dan terlalu besar sehingga penonton pusing. Patuhi tabel intensitas di `studio-alur.md`.
- Punch-in di tengah kata. Selalu di awal kata.
- Grafis menutupi mulut atau mata. Cek frame di setiap grafis pada render uji.
- Caption dan grafis membawa teks yang sama dan tampil bersamaan. Pakai `tutup_caption`.
- Shake dipakai sebagai "bumbu" di mana-mana. Shake hanya untuk impact.
- Layout terlalu singkat (< 3 detik) sehingga terasa berkedip.
- Grafis yang waktunya melewati batas layout/adegan (misalnya kartu perbandingan dijadwalkan 0,1 dtk sebelum layout mulai). Template merapikannya otomatis, tetapi cek `cek_transisi.py` dan rapikan rencananya kalau ada yang digeser jauh.
- Semua babak memakai warna yang sama karena `"warna"` diisi manual di setiap grafis. Biarkan kosong supaya palet berputar.
- SFX di setiap elemen. Penonton cepat lelah; pakai di momen penting saja.
