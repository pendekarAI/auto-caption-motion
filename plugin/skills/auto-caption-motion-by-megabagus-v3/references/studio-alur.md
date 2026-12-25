# Mode Studio: kunci narasi, menyusun rencana, sampai pratinjau

Baca sesudah Tahap 5 di SKILL.md. Aturan di bagian 1 dan 2 berlaku di atas semua file `studio-*` lain.

## 1. Kunci narasi

**Tidak ada transisi sebelum narasi selesai.** Satuannya kalimat: dari tanda baca di transkrip, atau dari jeda bicara asli kalau transkrip tanpa tanda baca. Alasannya: penonton yang masih menyimak kalimat akan terganggu kalau layar sudah berpindah.

- Layout dan adegan penuh masuk di **awal kalimat**.
- Animasi keluar (kartu pembicara membesar, adegan menutup, grafis memudar, kartu bab, whip) dimulai **setelah kata terakhir** kalimat yang dijelaskannya. Cukup tulis `selesai` = waktu akhir kata terakhir; `kunci_narasi.py rapikan` menambahkan ekornya.
- Grafis baru menunggu grafis lama yang kalimatnya belum selesai. Kartu bab menunggu layar kosong.
- Grafis boleh **masuk** tepat di kata pemicunya. Yang dilarang adalah **pergantian** tampilan di tengah kalimat.
- Satu kalimat paling banyak satu perubahan tampilan besar.

## 2. Ritme tenang

Pilih momen, jangan mengisi setiap kalimat. Empat grafis yang tepat lebih baik daripada sepuluh yang saling menyela. Kalimat tanpa grafis itu normal.

| | Kalem (edukasi/LMS) | **Sedang (default)** | Energik (hanya atas permintaan) |
|---|---|---|---|
| Babak visual besar (grafis bebas, layout, adegan; lower third dan kartu bab tidak dihitung) | ≤ 2 per menit | ≤ 4 per menit | ≤ 7 per menit |
| Layar bersih minimal antar babak | 4 dtk | 2,5 dtk | 1,2 dtk |
| Punch-in di potongan (`kamera_potong`) | 1,06, jarak min 6 dtk | 1,08, jarak min 4 dtk | 1,12, jarak min 2,5 dtk |
| Shake | tidak dipakai | maks 1 per 45 dtk | hanya di momen impact |
| Miring | tidak dipakai | jarang | jarang |
| Gerak melayang | mati | halus | halus |
| Caption | satu warna, satu gaya sorot | satu warna, satu gaya sorot | satu warna; gaya sorot boleh berganti |
| SFX | hampir tidak ada | di grafis penting | di grafis dan punch-in penting |

- Jangan menumpuk grafis, zoom, shake, dan SFX di kalimat yang sama, kecuali satu-dua momen puncak per video.
- Mode `bervariasi` tetap memutar warna, kartu, dan latar per babak; caption tetap satu warna dan mengikuti warna wadahnya.

## 3. Menyiapkan folder kerja

```powershell
Copy-Item "<SKILL>/templates/scene_studio.py" scene.py; Copy-Item "<SKILL>/scripts/caption_util.py" .; Copy-Item "<SKILL>/assets/fonts" fonts -Recurse
```

Bash: `cp "<SKILL>/templates/scene_studio.py" scene.py && cp "<SKILL>/scripts/caption_util.py" . && cp -r "<SKILL>/assets/fonts" fonts`. Tanpa folder `fonts/`, tema jatuh ke font sistem.

## 4. Menyusun `rencana.json`

Kunci lengkap ada di `studio-render.md` bagian 1. Jawaban Tahap 2 diterjemahkan ke `"gaya"`:

| Jawaban user | `rencana.json` |
|---|---|
| Konsisten | `"gaya": {"tema": "korporat", "variasi": "konsisten"}`; tambah `"aksen"` kalau bukan warna utama tema, opsional `"kartu_konsisten"` (`terang`/`gelap`/`aksen`/`kaca`) |
| Bervariasi | `"gaya": {"tema": "pop", "variasi": "bervariasi"}`; opsional `"aksen"` (warna pertama) dan `"palet"` |
| Klasik | `"gaya": {"tema": "minimal", "variasi": "klasik"}` |

Selalu isi `"tema"` dan `"variasi"`, serta `"info": "build/info_potong.json"` dan `"kata": "build/kata_potong.json"`.

Lalu:
1. Tandai kalimat yang paling penting, baru beri grafis di sana. Sisanya biarkan pembicara yang tampil.
2. Pilih jenis grafis dari pemetaan di `studio-kamera-dan-animasi.md` bagian 11: angka → `angka`, tren → `grafik`, urutan → `poin`/`timeline`, proses → `diagram`, satu konsep dengan beberapa aspek → `peta_konsep`, tiga hal setara → `tiga_panel`, istilah → `istilah`, "vs" → `perbandingan`, kalimat kunci → `kata_kunci`, pertanyaan retoris → `pertanyaan`, contoh visual → `gambar`/`zoom_detail`.
3. Konsep yang butuh ruang penuh → **adegan** 3–8 detik; suara dan caption tetap berjalan.
4. Video > 2 menit dengan beberapa topik → isi `bab` (kartu bab dan progres otomatis).
5. Taruh grafis di wadah yang jelas: grafis untuk layout sepenuhnya di dalam rentang layout (mulai ≥ mulai layout + 0,4 dtk); grafis adegan di `adegan.grafis`; grafis bebas selesai sebelum wadah berikutnya; dua grafis di zona yang sama tidak bertumpuk.
6. Energi berbentuk gelombang: hook → penjelasan → re-hook tiap 30–45 detik → ringkasan → penutup. Re-hook ini tetap tunduk pada batas babak di bagian 2.
7. Warna, kulit kartu, gerak masuk, tipografi, dan transisi diputar template. Isi `"warna"`/`"kartu"` per item hanya kalau ada alasan (merah = risiko).
8. Jenis grafis yang belum ada boleh ditambahkan ke `GRAFIS` di `scene.py` milik proyek.

## 5. Rapikan, cek, pratinjau

```
python <SKILL>/scripts/kunci_narasi.py rapikan --scene scene.py --intensitas sedang
python <SKILL>/scripts/kunci_narasi.py cek --scene scene.py
python <SKILL>/scripts/cek_transisi.py --scene scene.py --info build/info_potong.json
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --frame 1.2,5.4,9
python <SKILL>/scripts/render_studio.py --scene scene.py --info build/info_potong.json --only awal,tengah,akhir
```

1. **`rapikan`** menggeser wadah, grafis, kartu bab, dan whip ke batas kalimat, menjaga napas antar babak, dan memasang default tenang. Baca daftar perubahannya. Grafis penting yang **DIBUANG**: buang grafis lain yang kurang penting, pindahkan ke kalimat kosong, atau gabungkan ke layout/adegan yang ada; jangan mengecilkan napas. Cadangan rencana ada di `rencana_sebelum_kunci.json`. Aman dijalankan berulang.
2. **`cek`** memeriksa jadwal final. Exit 0 = lulus. Exit 1 = ada transisi di tengah kalimat: perbaiki, ulangi `rapikan` dan `cek`. Exit 2 = lulus tetapi terlalu ramai: kurangi babak.
3. **`cek_transisi`** membuat contact sheet di setiap batas transisi (`build/cek_transisi/`). Lihat semua lembar (daftar periksa di `studio-render.md` bagian 2).
4. **`--frame`** untuk melihat grafis dan caption di puncaknya, lalu **`--only`** untuk render uji dan estimasi waktu.

Timing `presisi: perkiraan` membuat batas kalimat ikut perkiraan; sebutkan ke user dan periksa lebih ketat.

Setiap kali rencana berubah: `rapikan` → `cek` → `cek_transisi`, lalu render dengan `--ulang MULAI-SELESAI` untuk rentang yang berubah.

Lanjutkan ke Tahap 8 di SKILL.md.
