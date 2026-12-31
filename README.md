# Auto Caption Motion by Megabagus v3

**Dari rekaman mentah orang bicara ke kamera menjadi video siap tayang.** Agen AI memotong jeda kosong, mentranskrip ucapan, lalu menambahkan caption animasi, motion graphics yang muncul saat katanya diucapkan, gerak kamera, SFX, dan file SRT. Semua dirender lewat kode di komputer Anda, tanpa aplikasi edit.

Bisa dipakai di **ChatGPT / Codex**, **Google Antigravity**, dan **Claude**.

![Tiga belas tema Mode Kreator](plugin/skills/auto-caption-motion-by-megabagus-v3/assets/katalog_tema_kreator.jpg)

## Tiga mode, 39 tema

Tema tidak perlu dihafal. Kalau Anda tidak menyebutkannya, agen membaca isi video lalu memilih dan memadukan beberapa tema yang cocok, dengan satu warna aksen supaya tetap menyatu.

| Mode | Tema | Rasa | Cocok untuk |
|---|---|---|---|
| **Kreator** | 13: `kreator`, `tipografi`, `elektrik`, `neon`, `agensi`, `dokumenter`, `bara`, `puitis`, `halo`, `emas`, `terakota`, `podium`, `kisah` | Padat: teks raksasa di belakang kepala, caption bertumpuk, kartu blur, karaoke, benda mengitari kepala, angka naik, panggung grafis (pembicara menjadi kartu atau avatar) | Reels/TikTok/Shorts sampai 3 menit, promo, personal branding |
| **Studio** | 26: `editorial`, `korporat`, `eksekutif`, `tekno`, `edukasi`, `pop`, `finansial`, dan lainnya | Rapi: grafik, diagram alur, timeline, layout kartu, adegan animasi, kartu bab | Edukasi, korporat, LMS, YouTube, LinkedIn, video 1–10 menit |
| **Gabungan** | 1 tema Studio + 1 tema Kreator | Hook gaya Kreator, isi gaya Studio | Video penjelasan yang butuh pembuka kuat |

Ke-26 tema Studio bisa dilihat di [katalog tema Studio](plugin/skills/auto-caption-motion-by-megabagus-v3/assets/katalog_tema_studio.jpg).

## Pasang

### ChatGPT (aplikasi desktop) dan Codex

Ketik di Codex:

```text
$skill-installer install https://github.com/pendekarAI/auto-caption-motion/tree/main/plugin/skills/auto-caption-motion-by-megabagus-v3
```

Atau salin folder [`plugin/skills/auto-caption-motion-by-megabagus-v3`](plugin/skills/auto-caption-motion-by-megabagus-v3) ke `~/.agents/skills/` (di Windows: `%USERPROFILE%\.agents\skills\`). Setelah itu buka percakapan baru, lalu panggil skill-nya: ketik `@` di ChatGPT atau `$` di Codex.

Untuk update, hapus dulu folder skill yang lama lalu pasang ulang, karena installer menolak menimpa folder yang sudah ada.

### ChatGPT (web)

Unduh `auto-caption-motion-by-megabagus-v3-skill.zip` dari halaman [Releases](https://github.com/pendekarAI/auto-caption-motion/releases), lalu buka **Plugins → Skills → Add → Upload from your computer**.

Menurut [bantuan OpenAI](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), unggah skill tersedia untuk akun Business, Enterprise, Healthcare, dan Edu, tergantung pengaturan workspace. Render belum pernah diuji di ChatGPT web; aplikasi desktop atau Codex di komputer sendiri lebih disarankan karena skill ini butuh ffmpeg, Python, dan model.

### Google Antigravity

Ketik di panel agen:

```text
Install skill dari repo ini: https://github.com/pendekarAI/auto-caption-motion
```

Atau salin folder [`plugin/skills/auto-caption-motion-by-megabagus-v3`](plugin/skills/auto-caption-motion-by-megabagus-v3) ke salah satu lokasi ini, lalu mulai percakapan baru:

- semua proyek: `~/.gemini/config/skills/` (Windows: `%USERPROFILE%\.gemini\config\skills\`)
- satu proyek: `<folder-proyek>/.agents/skills/`

### Claude Code

```sh
claude plugin marketplace add pendekarAI/auto-caption-motion
claude plugin install auto-caption-motion-by-megabagus-v3@megabagus-auto-caption-motion
```

### Claude (claude.ai dan aplikasi desktop)

Unduh `auto-caption-motion-by-megabagus-v3-skill.zip` dari halaman [Releases](https://github.com/pendekarAI/auto-caption-motion/releases), lalu unggah di pengaturan **Skills**.

## Cara pakai

Lampirkan video atau sebutkan lokasinya, lalu tulis misalnya:

```text
Edit video talking head ini. Pakai tema korporat, warna brand #0EA5E9.
```

```text
Edit video ini untuk Reels: teks besar di belakang kepala dan caption karaoke.
```

```text
Auto caption video ini, pilihkan tema yang paling cocok.
```

Agen akan memilihkan tema (atau memakai pilihan Anda), menampilkan transkrip untuk dikoreksi, memperlihatkan pratinjau, lalu menyerahkan MP4 dan SRT beserta hasil verifikasinya.

## Kebutuhan

- **ffmpeg** dan **Python 3.10+** dengan `numpy`, `Pillow`, `onnxruntime`, dan `faster-whisper`. Tidak perlu GPU atau PyTorch; OpenCV opsional.
- Model yang diunduh sekali, **dengan izin Anda**: `u2net_human_seg.onnx` (±168 MB) untuk teks di belakang kepala, `version-RFB-320.onnx` (±1,2 MB) untuk posisi wajah, dan Whisper `small` (±480 MB) untuk transkripsi. Tanpa Whisper, Anda bisa memberi file SRT.
- 100 rekaman SFX sudah disertakan, jadi tidak ada SFX yang perlu diunduh. Anda juga bisa memakai file sendiri.
- Video sumber: MP4/MOV/MKV, portrait atau landscape, hasil akhir maksimal 10 menit.

Rincian per sistem dan pemecahan masalah ada di [`lingkungan.md`](plugin/skills/auto-caption-motion-by-megabagus-v3/references/lingkungan.md).

## Isi repo

| Lokasi | Isi |
|---|---|
| [`SKILL.md`](plugin/skills/auto-caption-motion-by-megabagus-v3/SKILL.md) | Alur kerja utama dan pemilihan mode |
| [`references/`](plugin/skills/auto-caption-motion-by-megabagus-v3/references) | Panduan tiap mode, katalog efek, format rencana |
| [`scripts/`](plugin/skills/auto-caption-motion-by-megabagus-v3/scripts) | Persiapan video, transkripsi, dua mesin render, audio, verifikasi |
| [`templates/`](plugin/skills/auto-caption-motion-by-megabagus-v3/templates) | Template scene Studio dan contoh rencana Kreator |
| [`assets/`](plugin/skills/auto-caption-motion-by-megabagus-v3/assets) | 28 keluarga font OFL, 100 rekaman SFX, dan katalog tema |
| [`AGENTS.md`](AGENTS.md) | Petunjuk untuk agen AI yang diarahkan ke repo ini |

Versi ini menggabungkan auto-caption-motion v2 dan [talking-head-motion](https://github.com/pendekarAI/talking-head-motion).

---

Dikembangkan oleh **Mega Bagus Herlambang** · [megabagus.id](https://megabagus.id) · [github.com/pendekarAI](https://github.com/pendekarAI)

<sub>**Lisensi.** Hanya untuk pemakaian non-komersial, termasuk video yang diedit dengannya. Kode: PolyForm Noncommercial 1.0.0. Panduan dan katalog: CC BY-NC 4.0. Font: SIL OFL 1.1. Rekaman SFX: hak Artlist, di luar lisensi repo ini. Pemakaian komersial perlu izin tertulis. Detail di [LICENSE](LICENSE).</sub>
