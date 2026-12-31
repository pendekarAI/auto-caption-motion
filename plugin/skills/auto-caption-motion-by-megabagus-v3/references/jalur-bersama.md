# Jalur bersama: persiapan, transkripsi, audio, verifikasi

Dipakai semua mode. Setiap perintah satu baris dan bisa dijalankan di PowerShell maupun Bash dari folder kerja. Ganti `<SKILL>` dengan path folder skill. Di Windows, set dulu di setiap sesi terminal:

```powershell
$env:PYTHONUTF8="1"; $env:KMP_DUPLICATE_LIB_OK="TRUE"
```

## Daftar isi
1. Menyiapkan video kerja
2. Transkripsi dan koreksi
3. Potong hening
4. Lacak pembicara
5. File yang dihasilkan
6. SFX, musik, dan campuran audio
7. Render penuh dan penggabungan
8. Verifikasi, SRT, dan pengiriman
9. Masalah umum

## 1. Menyiapkan video kerja

```
python <SKILL>/scripts/siapkan_sumber.py "Video Raw.mp4" --cek
python <SKILL>/scripts/siapkan_sumber.py "Video Raw.mp4"
python <SKILL>/scripts/siapkan_sumber.py "Video Raw.mov" --trim-awal 1.5 --trim-akhir 2 --fps 30
```

- **Rotasi**: metadata rotasi HP diterapkan; `info.json` mencatat ukuran setelah diputar.
- **VFR → CFR**: ke frame rate standar terdekat, supaya frame ke-n selalu di waktu n/fps.
- **HDR → SDR**: HLG/PQ di-tonemap ke bt709 (butuh `zscale` di ffmpeg). Tanpa ini warnanya pucat.
- Video kerja CRF 12, GOP 1 detik; audio WAV 48 kHz sepanjang video. Sisakan ruang disk ≥ 8 GB untuk video 10 menit.

## 2. Transkripsi dan koreksi

```
python <SKILL>/scripts/transkripsi.py --info build/info.json --whisper --model small --bahasa id
python <SKILL>/scripts/transkripsi.py --info build/info.json --srt "Caption.srt"
python <SKILL>/scripts/transkripsi.py --info build/info.json --teks "Transkrip.txt"
python <SKILL>/scripts/transkripsi.py --info build/info.json --koreksi transkrip_koreksi.txt
```

| Sumber | Presisi (`presisi` di `kata.json`) | Akibat |
|---|---|---|
| `--whisper` | per kata | Cocok untuk semua efek |
| `--srt` | per cue; kata di dalamnya diperkirakan | Cukup untuk Studio; di Kreator periksa elemen per kata |
| `--teks` | perkiraan dari bagian bersuara | Studio mematikan sorot per kata; hindari untuk Kreator |

- Transkripsi dijalankan pada video sebelum dipotong. `potong_hening.py` yang memetakan ulang timing.
- Koreksi: salin `build/transkrip_polos.txt`, perbaiki, simpan dengan nama lain, lalu `--koreksi`. Kata yang tidak berubah mempertahankan timing-nya.
- SRT dari aplikasi lain mengacu ke video asli. Kalau video kerja di-trim, kurangi semua `s` dan `e` sebesar `trim_awal`.
- Whisper kode keluar 3 = paket/model tidak tersedia. Jangan mencari jalan memutar kalau unduhan ditolak; pakai SRT atau transkrip user.
- `medium` dan `large-v3` lebih akurat tetapi jauh lebih lambat di CPU. `base` untuk memori sempit; sebutkan ke user bahwa akurasinya di bawah `small`.

## 3. Potong hening

```
python <SKILL>/scripts/potong_hening.py --info build/info.json --cek
python <SKILL>/scripts/potong_hening.py --info build/info.json --kata build/kata.json --mode natural
```

| Mode | Hening yang dipotong | Sisa tiap sisi | Untuk |
|---|---|---|---|
| `rapat` | > 0,30 dtk | 0,06 dtk | Default Studio; Reels padat |
| `natural` | > 0,50 dtk | 0,10 dtk | Default Kreator dan Gabungan; LinkedIn/YouTube |
| `kalem` | > 0,80 dtk | 0,18 dtk | Pelatihan, pembicara tenang |

- Ambang dihitung otomatis dari lantai derau rekaman. Batas potong dibulatkan ke frame; sambungan audio diberi fade 6 ms.
- Selalu sertakan `--kata` kalau transkrip sudah ada: tanpa itu `kata_potong.json` tidak dibuat dan kata tidak bisa dilindungi.
- **Latar ramai** (musik, keramaian): ambang otomatis terdesak ke dekat level bicara, sehingga suku kata pelan terbaca sebagai hening. Untuk timing per kata, skrip mencetak PERINGATAN dan melindungi rentang kata (`kata_dilindungi` di laporan). Bisa jadi hampir tidak ada yang terpotong. Untuk transkrip SRT/polos perlindungan ini tidak aktif karena timing-nya tidak cukup tepat; pakai `kalem` atau jangan dipotong, dan minta user mendengarkan hasilnya.
- Dengung AC/kipas tanpa peringatan tetapi jeda masih tersisa: `--ambang -38`, lalu -35. Awal/akhir kata terpangkas: `--sisa 0.09` atau `natural`.

Jump cut: Studio memasang punch-in bergantian otomatis (`kamera_potong`). Mode Kreator: isi `kamera` dengan skala bergantian di titik `peta_potong.json`, atau `"kamera": "otomatis"`.

## 4. Lacak pembicara

```
python <SKILL>/scripts/subjek.py lacak --info build/info_potong.json
```

Menghasilkan `subjek.json` (puncak kepala, wajah, dagu, bahu, potongan shot; dipakai Kreator) dan `wajah.json` (pusat zoom, reframe, penempatan caption; dipakai Studio).

Kalau model ONNX tidak ada dan user tidak mengizinkan unduhan, Mode Studio masih bisa memakai `python <SKILL>/scripts/deteksi_wajah.py --info build/info_potong.json` (butuh OpenCV). Tanpa keduanya, Studio memusatkan zoom di tengah frame.

Masker orang (hanya untuk `teks_belakang` atau `"lapis": "belakang"`), setelah rencana final:

```
python <SKILL>/scripts/subjek.py masker --info build/info_potong.json --rencana rencana.json
```

Kalau `info` berganti (misalnya dipotong ulang), tambahkan `--ulang`.

## 5. File yang dihasilkan

| File | Isi |
|---|---|
| `build/sumber.mp4`, `build/audio_asli.wav`, `build/info.json` | Video kerja |
| `build/kata.json`, `build/transkrip.txt`, `build/transkrip_polos.txt` | Transkrip |
| `build/info_potong.json`, `build/kata_potong.json`, `build/peta_potong.json` | Setelah potong hening |
| `build/subjek.json`, `build/wajah.json`, `build/masker/` | Pelacakan |
| `build/pratinjau/lembar.png` | Frame pratinjau kedua mesin |
| `build/chunks/` | Potongan render. **Satu folder kerja untuk satu mode**; ganti mode → folder kerja baru, supaya chunk lama tidak ikut terpakai |

## 6. SFX, musik, dan campuran audio

```
python <SKILL>/scripts/pustaka_sfx.py siapkan --rencana rencana.json --rencana build/sfx_otomatis.json --out build/sfx
python <SKILL>/scripts/susun_musik.py --durasi <durasi> --out build/musik_loop.wav "Musik Latar.mp3"
```

Baris pertama memakai rekaman di `assets/sfx/` kalau ada, selain itu SFX sintetis (`sfx.md`). Mode Studio tanpa `--rencana build/sfx_otomatis.json`; Gabungan ditambah `--rencana rencana_kreator.json`.

`<durasi>` diambil dari kunci `durasi` di `info_potong.json`. Campur sesuai mode:

```
python <SKILL>/scripts/campur_audio.py --info build/info_potong.json --rencana build/sfx_otomatis.json --sfx-dir build/sfx --out build/audio_final.wav
python <SKILL>/scripts/campur_audio.py --info build/info_potong.json --rencana rencana.json --sfx-dir build/sfx --out build/audio_final.wav
python <SKILL>/scripts/campur_audio.py --info build/info_potong.json --rencana rencana.json --rencana build/sfx_otomatis.json --sfx-dir build/sfx --out build/audio_final.wav
```

Berurutan: Kreator, Studio, Gabungan. `build/sfx_otomatis.json` ditulis `render_kreator.py` setiap dijalankan (termasuk `--cek`).

- Dengan musik: `--musik build/musik_loop.wav --musik-db -20`. Musik di-duck saat ada suara.
- `--target -14` (default) atau `-16` untuk LMS.
- Tanpa musik dan SFX, tetap jalankan supaya loudness normal.
- Suara bising atau bergema: jangan menjanjikan perbaikan. Noise reduction ringan hanya atas persetujuan, dengan contoh sebelum dan sesudah.

## 7. Render penuh dan penggabungan

```
python <SKILL>/scripts/render_kreator.py --rencana rencana.json --audio build/audio_final.wav --out "Judul.mp4"
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --audio build/audio_final.wav --hasil "Judul.mp4"
```

Baris pertama untuk Kreator, kedua untuk Studio dan Gabungan. Keduanya merender per chunk, memeriksa jumlah frame, lalu menggabungkan audio tanpa encode ulang gambar. Jalankan di background untuk video > 1 menit. Terhenti → perintah yang sama.

`render_studio.py --workers N` mengatur proses paralel (default setengah jumlah core); kurangi kalau memori sempit.

## 8. Verifikasi, SRT, dan pengiriman

```
python <SKILL>/scripts/verifikasi_video.py "Judul.mp4" --info build/info_potong.json --width 1080 --height 1920 --chunk-detik 20 --bab 1.2,30.5 --out build/cek
python <SKILL>/scripts/transkripsi.py --info build/info_potong.json --kata build/kata_potong.json --ekspor-srt "Judul.srt" --maks-kata 5 --maks-karakter 32
```

- `--chunk-detik`: 8 untuk Kreator, 20 untuk Studio dan Gabungan. `--bab` = detik elemen penting yang ingin diambil frame-nya.
- Diperiksa: durasi, jumlah frame, fps, codec, resolusi, frame hitam, visual diam > 6 detik, lonjakan di sambungan chunk, loudness, contact sheet.
- "Sambungan chunk perlu dilihat": ekstrak frame di sekitarnya dan pastikan itu animasi, bukan loncatan.
- SRT memakai kelompok lebih panjang daripada caption di video supaya tidak berkedip di pemutar platform. Mode Studio boleh memakai `--maks-kata 4` agar identik dengan caption di video.

Periksa sendiri dari contact sheet: caption terbaca dan sinkron (bandingkan dengan `kata_potong.json`), ejaan benar, tidak ada tabrakan, wajah tidak terpotong, tidak ada elemen tertinggal sesudah transisi, warna sesuai pilihan user, bagian akhir serapi bagian awal.

File terlalu besar untuk dikirim:

```
ffmpeg -y -i "Judul.mp4" -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart "Judul_ringan.mp4"
```

Verifikasi versi ringan juga. Naikkan CRF paling tinggi sampai 26; resolusi tidak diturunkan tanpa persetujuan.

## 9. Masalah umum

| Gejala | Sebab | Perbaikan |
|---|---|---|
| Warna pucat | HDR tidak di-tonemap | cek `hdr_asli` di `info.json` dan ketersediaan `zscale` |
| Caption bergeser konsisten | SRT ber-offset atau video di-trim | geser semua `s`/`e`, atau transkrip ulang dari `build/audio_asli.wav` |
| Caption menutupi mulut | wajah tidak terdeteksi | cek `wajah_terdeteksi` di `subjek.json`; atur posisi manual (`caption.posisi` Kreator, `caption.posisi_y` Studio) |
| Jumlah frame berbeda | proses terhenti atau video kerja rusak | jalankan ulang perintah yang sama; kalau tetap, ulangi `siapkan_sumber.py` |
| Revisi tidak tampak di hasil Studio | chunk lama dilewati | `--ulang MULAI-SELESAI` |
| SFX terlambat | waktu diambil dari linimasa sebelum dipotong | ambil dari `kata_potong.json` |
| Loudness meleset | musik atau SFX terlalu keras | turunkan `--musik-db` atau `db` SFX |
