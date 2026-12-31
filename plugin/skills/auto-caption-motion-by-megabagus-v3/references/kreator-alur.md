# Mode Kreator: langkah menyusun rencana sampai pratinjau

Baca sesudah Tahap 5 di SKILL.md. Setiap grafis muncul **tepat saat kata yang sama diucapkan**, pembicara tetap pusat perhatian, ritme padat di awal lalu bernapas.

## Bahasa visual

1. **Satu ide visual per kalimat, di kata pemicunya.** "Siap unggah" → teks besar per kata; nama produk → logo; "langkah pertama" → panel langkah.
2. **Hook 0–6 detik paling padat:** teks raksasa di belakang kepala → kata tersebar → kartu berlatar blur → teks besar. Elemen baru tiap 1–2 detik.
3. **Sesudah hook, bernapas:** caption + punch-in di awal kalimat, re-hook tiap 5–10 detik. Penjelasan panjang → layar terbelah.
4. **Momen reflektif** → hitam-putih atau bingkai kertas doodle.
5. **Penutup:** satu kata CTA raksasa + caption ajakan.
6. **Fokus berpindah dengan blur:** kartu/kolase/carousel muncul → pembicara diburamkan; grafis pergi → tajam lagi.
7. **Palet tenang** dengan satu aksen (warna tema atau brand).
8. **Pencacahan dan angka dibuat terlihat:** butir muncul satu per satu; angka dan frasa inti mendapat sisipan layar penuh 1–3 detik.

Poin 2–7 menggambarkan tema `kreator`. Tema `dokumenter`, `bara`, `puitis`, `halo`, dan `emas` lebih bertumpu pada caption `susun`: captionnya sudah besar, jadi grafis tambahannya lebih jarang. Tema `terakota` dan `podium` bertumpu pada `panggung`: 40–60% durasi di `terakota`, 70–90% di `podium`. Tema `kisah` bertumpu pada `montase` cuplikan user dan caption `susun` tata `tingkat`, hampir tanpa grafis lain. Tema lain mengubah palet, caption, dan elemen andalan (`kreator-tema.md`); poin 1 dan 8 berlaku untuk semuanya.

## Elemen

| Jenis | Fungsi | Cocok untuk ucapan |
|---|---|---|
| `teks_belakang` | Teks raksasa di belakang kepala, per kata (butuh masker) | Hook, nama diri, klaim pertama |
| `teks_besar` | Teks raksasa di depan dada, opsional sub-pil | Frasa kunci, angka, pertanyaan retoris, CTA |
| `kata_tersebar` | Kata kecil bertebaran di sekitar wajah | Kalimat penyambung di hook |
| `kartu` | Kartu UI gelap (ikon, judul, gambar/poin/angka), latar blur | Fitur, fakta, contoh |
| `logo` | Lencana logo/teks di atas kepala | Menyebut produk, brand, singkatan |
| `judul_carousel` | Logo + judul + deretan kartu fitur | Memperkenalkan produk dan fiturnya |
| `kolase` | 2–3 kartu potret | "Beberapa versi", "contohnya" |
| `broll` | Gambar/video layar penuh | Demo, bukti visual |
| `montase` | Deretan cuplikan user, potong langsung mengikuti frasa | Cerita, kilas balik, rekap kegiatan |
| `split` | Layar terbelah: `gambar`/`video`/`langkah`/`kartu_judul` | Langkah, demo panjang |
| `bingkai` | Pembicara di bingkai kertas + panah doodle | Opini, punchline |
| `grade` | `hitam_putih`, `hangat`, `dingin`, `kontras`, `redup`, `cetak`, `buram`, `grain` | Refleksi, kilas balik |
| `sisipan` | Layar penuh tipografi, opsional objek/panel | Angka, frasa inti, demo aplikasi |
| `layar_kata` | Kartu satu kata layar penuh | Hook cepat, slogan |
| `chip` | Pil muncul satu per satu | Pencacahan pendek |
| `daftar_poin` | Daftar layar penuh yang bertambah | Pencacahan panjang |
| `bandingkan` | Sebelum/sesudah dengan garis geser | Kualitas, perubahan |
| `kartu_penutup` | Gradien + logo/teks + ajakan | Penutup brand |
| `glitch` | Pergeseran RGB 0,2–0,35 dtk | Pergantian topik |
| `orbit` | Tanda tanya, ikon, atau foto mengitari kepala (butuh masker) | Pertanyaan, kebingungan, banyak pilihan |
| `angka_naik` | Angka menghitung naik: gelombang di belakang orang, grafik, atau polos | Hasil, persentase, jumlah |
| `bingkai_media` | Media/pembicara dalam kartu bulat di layar hitam, caption menimpa tepinya | Cuplikan, kilas balik, jeda dramatis |
| `sketsa` | Garis tergambar sendiri (siluet, kotak, lingkaran, garis), lalu gambar terbuka | Hook, penjelasan komposisi/posisi |
| `jejak` | Lingkaran ?/nomor dihubungkan garis putus | "Ada 3 hal", tahapan singkat |
| `putar_ulang` | Kartu kaca memutar ulang bagian video ini | Merujuk ucapan sebelumnya |
| `kilat` | Kebocoran cahaya 0,3–0,5 dtk | Pergantian adegan |
| `suasana` | Tirai gelap, gelap di bawah + logo, cahaya, debu | Sepanjang video |
| `panggung` | Pembicara menyusut menjadi kartu, kartu lebar, atau avatar; judul + isi grafis mengisi sisanya | Menjelaskan sesuatu sambil pembicara tetap terlihat |
| `judul_atas` | Label + ikon + judul dua warna di atas kepala | Bab baru, nama topik |
| `stiker` | Pita miring atau cap karet | Kata seru, status |
| `kartu_follow` | Kartu profil, tombol ditekan kursor | Ajakan follow |
| `catatan` | Keterangan kecil di bawah | Sumber, syarat, sanggahan |
| `rona` (kunci terpisah) | Warna seluruh video: `krem`, `emas`, `malam` | Menyatukan suasana |
| `kamera` (kunci terpisah) | Punch-in/out per shot | Awal kalimat, menutup jump cut |

Parameter dan contoh: `kreator-rencana.md`.

## Menyusun `rencana.json`

Isi `"tema"` (atau `"babak"` untuk beberapa tema, `otomatis.md`), `"info": "build/info_potong.json"`, `"kata": "build/kata_potong.json"`, `"kamera"`, dan `"efek"`. Mulai dari contoh `templates/rencana_<tema>.json`.

1. Bagi transkrip menjadi kalimat. Tandai hook (0–6 dtk), kalimat inti tiap bagian, momen reflektif, dan CTA.
2. Pasang elemen dengan pemetaan ucapan di `kreator-gaya.md` bagian 4 dan `kreator-tema.md` bagian 8, utamakan elemen andalan tema.
3. Waktu: `mulai` = awal kata pemicu − 0,05 s/d 0,15 dtk; `selesai` = akhir kata terakhir kalimat yang dijelaskan + 0,25 dtk.
4. Kepadatan: `padat` = elemen baru tiap 1–2 dtk di hook lalu tiap 3–6 dtk; `sedang` = tiap 5–8 dtk; `kalem` = tiap 10–15 dtk. Bagian tanpa grafis > 10 dtk hanya kalau ada punch-in.

Aturan:
- Satu zona satu elemen pada satu waktu. Zona atas: kartu/logo/kolase/carousel/orbit/angka_naik/judul_atas/kartu_follow. Tengah: teks besar/belakang/chip/jejak/putar_ulang. Layar: split/bingkai/broll/montase/sisipan/layar_kata/daftar_poin/bandingkan/kartu_penutup/bingkai_media/sketsa/panggung. `--cek` menolak tumpang tindih.
- Jangan mengganti `kamera` saat `teks_belakang`, `logo`, `orbit`, `angka_naik`, atau `judul_atas` tampil; posisinya dihitung dari kepala.
- Ruang di atas kepala sempit → `teks_belakang` pindah otomatis (dada di portrait, samping di landscape). Pertimbangkan `teks_besar`, dan jangan punch-in selama hook.
- Sisipan layar penuh menyembunyikan pembicara: maksimal ±1/3 durasi, dan pembicara tampil ≥ 2 dtk di antara dua sisipan (kecuali hook tema `elektrik`). `montase` tidak terkena batas ini karena gambarnya memang isi cerita, tetapi pembicara tetap tampil di kalimat pertama. `glitch` maksimal 1 per ±20 dtk.
- Grafis layar penuh tidak menggantikan bukti: jangan membuat angka, logo, atau tangkapan layar yang tidak ada di ucapan atau aset user.

## Masker, cek, pratinjau

```
python <SKILL>/scripts/subjek.py masker --info build/info_potong.json --rencana rencana.json
python <SKILL>/scripts/render_kreator.py --rencana rencana.json --cek
python <SKILL>/scripts/render_kreator.py --rencana rencana.json --frame 0.9,2.4,5.1
python <SKILL>/scripts/render_kreator.py --rencana rencana.json --only 0-6
ffmpeg -y -i build/uji_0-6.mp4 -vf "fps=6,scale=180:-2,tile=12x3" -frames:v 1 build/pratinjau/gerak.png
```

1. Masker hanya perlu kalau ada `teks_belakang`, `orbit`, `angka_naik` bergelombang, `sketsa` bersiluet, `panggung` dengan `pembicara: "kartu"` (kepala menembus tepi), atau `"lapis": "belakang"` (±0,4 dtk per frame). Tangan yang bergerak cepat kadang lolos dari masker sehingga tertimpa grafis; periksa di frame pratinjau dan geser waktunya kalau terlihat.
2. `--cek` harus **LULUS**. Baca peringatannya: masker kurang, teks dipindah, bagian kosong.
3. `--frame` di puncak tiap elemen, ≥ 0,4 dtk setelah `mulai`. Lihat `build/pratinjau/lembar.png`: teks benar-benar di belakang kepala, caption di bawah dagu, kartu terbaca, ejaan benar.
4. Render uji di bagian terpadat, lalu lihat lembar gerak: kata muncul sesuai urutan ucapan.

Lanjutkan ke Tahap 8 di SKILL.md.
