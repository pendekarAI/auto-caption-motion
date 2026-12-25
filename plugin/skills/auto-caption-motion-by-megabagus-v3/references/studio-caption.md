# Caption Mode Studio

Baca sebelum menyusun caption. Caption di video bicara punya dua tugas sekaligus: membuat video bisa dinikmati tanpa suara (sebagian besar penonton media sosial menonton dalam mode bisu), dan menjadi elemen motion graphics yang menjaga ritme.

## Daftar isi
1. Preset caption
2. Pengelompokan kata
3. Ukuran dan posisi
4. Zona aman platform
5. Penekanan kata
6. Ejaan, angka, dan filler
7. Interaksi dengan grafis dan layout
8. Kesalahan umum

## 1. Preset caption

Diatur di `rencana.json` → `"caption": {"preset": ...}`. Default Mode Studio: **`dinamis`**. Caption Mode Kreator diatur di `kreator-rencana.md`.

### Preset `dinamis` (default)

Dynamic caption yang dirancang supaya enak dibaca, bukan sekadar ramai:

| Elemen | Perilaku | Alasan |
|---|---|---|
| Jumlah kata | 2–4 kata per tampilan (portrait), maksimal 2 baris dengan lebar baris seimbang | Mata menangkap satu frasa sekaligus tanpa membaca kalimat panjang |
| Kotak sorot | Kotak warna aksen di belakang kata yang sedang diucapkan, **meluncur** halus (0,13 dtk) dari kata sebelumnya ke kata berikutnya, bukan meloncat | Gerak yang kontinu lebih nyaman diikuti daripada kedip per kata |
| Kata aktif | Teks gelap di atas kotak, sedikit berdenyut (maks. 6%) saat mulai diucapkan | Penekanan tanpa mengubah tata letak baris |
| Kata berikutnya | Sedikit redup (55%) sampai diucapkan; kata yang sudah lewat tetap terang | Penonton tetap bisa membaca ke depan, tapi tahu posisi ucapan |
| Kata kunci dan angka | Berwarna aksen (kalau tidak sedang aktif) | Informasi penting tertangkap walau sekilas |
| Masuk kelompok | Membesar halus 92% → 100% dengan sedikit overshoot + fade 0,14 dtk | Dinamis tanpa mengagetkan |
| Pergantian kelompok | Celah < 0,5 dtk diisi, sehingga caption tidak berkedip hilang–muncul; fade keluar hanya kalau memang ada jeda sesudahnya | Mata tidak lelah karena kedipan |
| Kontras | Teks putih dengan stroke gelap + bayangan lembut; di atas latar layout terang otomatis berganti teks gelap tanpa stroke | Terbaca di latar apa pun |
| Warna dan gaya sorot | Satu warna dan satu gaya sepanjang video; `kunci_narasi.py rapikan` memasangnya kalau rencana belum mengisinya. Rotasi per kalimat hanya kalau diminta: `"warna_per_kalimat": true` dan daftar `variasi_sorot` | Tenang dan mudah diikuti |
| Selaras dengan layar | Selama layout atau adegan penuh aktif, warna caption mengikuti aksen layout/adegan itu | Satu layar = satu aksen, tidak bertabrakan warna dengan grafis |
| Saat transisi | Caption memudar singkat di tengah transisi layout/adegan, lalu muncul di posisi barunya | Tidak terlihat meloncat posisi atau warna |

Gaya sorot di `variasi_sorot`:

| Gaya | Tampilan |
|---|---|
| `kotak` | Kotak aksen meluncur di belakang kata aktif, teks kata aktif gelap |
| `garis` | Garis tebal aksen meluncur di bawah kata aktif, kata aktif berwarna aksen (teks gelap di latar terang) |
| `warna` | Tanpa bentuk; kata aktif berwarna aksen dan berdenyut lebih kuat (12%). Di latar terang otomatis jadi `kotak` karena kontrasnya kurang |

Mengunci satu gaya: `"caption": {"variasi_sorot": ["kotak"], "warna_per_kalimat": false}`. Mode `"gaya": {"variasi": "konsisten"}` juga mengunci caption ke satu warna (`aksen`) dan satu gaya sorot (elemen pertama `variasi_sorot`, default `kotak`) dari awal sampai akhir.

**Sorot per kata otomatis menyesuaikan presisi timing** (`"sorot_per_kata": "auto"`):
- `presisi: kata` (ASR) atau `cue` (SRT dari aplikasi): kotak sorot dan kata redup aktif.
- `presisi: perkiraan` (transkrip polos): kotak sorot dan kata redup dimatikan, karena sorot yang meleset dari suara justru mengganggu. Caption tetap dinamis lewat animasi kelompok dan warna kata kunci.
- Bisa dipaksa dengan `true`/`false`.

### Preset lain

| Preset | Tampilan | Cocok untuk |
|---|---|---|
| `sorot_kata` | Seperti `dinamis`, tetapi kotak meloncat per kata dan tanpa kata redup | Gaya klasik CapCut |
| `pop` | Kata muncul satu per satu tepat saat diucapkan, overshoot | Konten sangat energik. Paling sensitif terhadap timing |
| `subtitle` | 1–2 baris, teks putih di atas kotak gelap transparan | Webinar, rekaman kelas, video sangat panjang |
| `editorial` | Kata muncul bertahap (geser naik + fade), kata kunci berwarna aksen | Konten brand/premium |

Tema desain dapat mengubah font caption (`"font": "judul"` memakai font display tema, misalnya Anton di `pop` dan Bebas Neue di `motivasi`), huruf besar, skala ukuran (`"skala"`), dan urutan `variasi_sorot`. Pilihan preset caption dari user tetap berlaku di atas tema.

Opsi lain di blok `caption`: `huruf_besar` (true/false), `ukuran` (px; 0 = otomatis), `posisi_y` (0..1 tinggi layar; 0 = otomatis), `maks_kata`, `maks_karakter`, `buang_filler`, `sorot` (daftar kata yang selalu ditekankan), `sorot_per_kata`.

## 2. Pengelompokan kata

Dilakukan `caption_util.kelompokkan()` (dipakai render dan ekspor SRT, jadi hasilnya identik):
- Akhir kalimat (`. ? ! …`) selalu memutus kelompok.
- Jeda > 0,35 detik sebelum kata berikutnya memutus kelompok (caption mengikuti napas pembicara).
- Batas jumlah kata dan karakter: portrait 4 kata / 22 karakter, landscape 7 kata / 42 karakter.
- Koma memutus kelompok kalau kelompok sudah berisi ≥ 2 kata.
- Tampil minimal 0,6 detik, berakhir 0,15 detik setelah kata terakhir, tidak tumpang tindih dengan kelompok berikutnya.
- Celah antar kelompok yang lebih pendek dari 0,5 detik diisi: caption sebelumnya tetap tampil sampai caption berikutnya muncul. Setelah potong hening, hampir semua celah memang pendek, jadi caption mengalir tanpa kedip.

Kalau caption terasa terlalu cepat berganti (pembicara cepat), naikkan `maks_kata` sedikit atau pakai `subtitle`. Jangan memperlambat audio.

## 3. Ukuran dan posisi

- Ukuran otomatis `dinamis`: portrait 7% lebar layar (±76 px di 1080 lebar), landscape 5% tinggi layar (±54 px di 1080 tinggi). Preset lain sedikit lebih besar (7,2% / 5,2%). Minimal yang masih nyaman dibaca di HP: ±5,5% lebar untuk portrait.
- Maksimal 2 baris. Lebar maksimal portrait 80% lebar layar, landscape 76%. Preset `dinamis` membagi dua baris dengan lebar paling seimbang (bukan baris pertama penuh lalu baris kedua satu kata).
- Posisi otomatis: portrait di ±68% tinggi layar, landscape di ±86%. Kalau kotak caption bertabrakan dengan wajah (dari `wajah.json` setelah transformasi kamera), caption dipindah ke bawah dagu, atau ke atas dahi kalau bawah tidak muat.
- Posisi dihitung sekali per kelompok, jadi caption tidak meloncat di tengah kalimat walaupun kamera sedang zoom.

## 4. Zona aman platform

| Platform | Area yang tertutup UI | Aturan caption dan grafis |
|---|---|---|
| Reels / TikTok / Shorts (9:16) | Atas ±12% (judul, status), bawah ±20% (nama akun, deskripsi, musik), kanan ±12% (tombol like/komentar) | Caption di 15–78% tinggi, lebar ≤ 80% dan berpusat; grafis penting jangan di pojok kanan bawah |
| YouTube (16:9) | Bawah ±10% saat kontrol pemutar muncul; pojok kanan atas untuk kartu/info | Caption di 80–92% tinggi |
| LinkedIn / Instagram feed (1:1, 4:5) | Relatif bebas | Caption di bawah sepertiga, jangan menempel tepi |

## 5. Penekanan kata

- `sorot` di rencana: kata yang selalu ditekankan (istilah utama, nama produk, angka penting). Angka otomatis dianggap penting.
- Tekankan sedikit saja: 1 kata per kelompok sudah cukup. Kalau semua kata ditekankan, tidak ada yang menonjol.
- Penekanan harus sejalan dengan yang ditekankan pembicara (nada, jeda, pengulangan), bukan kata acak.

## 6. Ejaan, angka, dan filler

- Ikuti ejaan koreksi user untuk nama orang, merek, dan istilah. Istilah asing ditulis seperti lazimnya (Machine Learning, dashboard), tidak dipaksakan ke bentuk baku kalau pembicara memakai istilah asing.
- Angka yang diucapkan sebagai kata boleh ditulis sebagai angka di caption ("tujuh puluh tiga persen" → "73%") lewat koreksi, karena lebih cepat dibaca. Pastikan angkanya sama dengan yang diucapkan.
- Filler (eh, em, anu, hmm) boleh dibuang dari caption dengan `buang_filler: true` hanya atas persetujuan user. Kata yang bermakna ("jadi", "nah", "oke") jangan dibuang.
- Jangan memperbaiki tata bahasa pembicara atau menyusun ulang kalimatnya. Caption adalah apa yang diucapkan.
- Kata yang tidak jelas terdengar di ASR: tandai di transkrip untuk dicek user, jangan ditebak.

## 7. Interaksi dengan grafis dan layout

- Grafis yang menampilkan kata yang sama dengan ucapan (misalnya `pertanyaan` atau `kata_kunci` layar penuh) boleh menyembunyikan caption untuk sementara dengan `"tutup_caption": true`, supaya tidak ada teks ganda.
- Saat layout aktif, caption pindah ke posisi milik layout (`split_atas`: di antara kartu pembicara dan area grafis; `kartu_kanan/kiri`: di bawah area grafis; `blur_latar`: di bawah grafis).
- Di layout dengan latar polos terang, caption otomatis berganti ke teks gelap tanpa stroke.
- Caption tidak boleh bertabrakan dengan lower third. Lower third portrait ada di ±15% tinggi, landscape di ±68%, jauh dari posisi caption default.

## 8. Kesalahan umum

- Caption mendahului suara: biasanya timing perkiraan atau SRT yang offset. Cek di render uji, geser timing (semua kata `s`/`e` dikurangi offset) kalau konsisten terlambat/terlalu cepat.
- Satu kata panjang (misalnya "mendemonstrasikan") melebihi lebar: ukuran otomatis tetap, kata ditaruh di baris sendiri; kalau masih terlalu lebar, kecilkan `ukuran`.
- Caption menutupi mulut saat zoom besar: turunkan `maks_zoom` atau set `posisi_y` manual.
- Warna berganti terlalu cepat: rotasi warna (kalau diaktifkan) paling cepat per kalimat, jangan per kata atau per kelompok; mata jadi lelah.
- Warna caption tidak sesuai harapan user: cek jawaban konsistensi tampilan di awal. `konsisten` = satu warna sepanjang video; `bervariasi` = caption mengikuti warna layout/adegan yang aktif.
