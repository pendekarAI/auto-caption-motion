# Petunjuk untuk agen AI

Repo ini berisi satu skill: `auto-caption-motion-by-megabagus-v3`, untuk mengedit video orang bicara ke kamera (talking head). Folder skill-nya:

```text
plugin/skills/auto-caption-motion-by-megabagus-v3/
```

## Kalau user meminta memasang skill dari repo ini

Salin **seluruh** folder skill di atas (bukan hanya `SKILL.md`, dan bukan seluruh repo) ke folder skill milik aplikasi yang sedang dipakai:

| Aplikasi | Semua proyek | Satu proyek |
|---|---|---|
| ChatGPT desktop / Codex | `~/.agents/skills/` (atau lewat `$skill-installer`) | `<proyek>/.agents/skills/` |
| Google Antigravity | `~/.gemini/config/skills/` | `<proyek>/.agents/skills/` |
| Claude Code | `claude plugin marketplace add pendekarAI/auto-caption-motion`, lalu `claude plugin install auto-caption-motion-by-megabagus-v3@megabagus-auto-caption-motion` | `<proyek>/.claude/skills/` |

- Nama folder tujuan tetap `auto-caption-motion-by-megabagus-v3`.
- Kalau folder itu sudah ada, tanyakan ke user sebelum menggantinya.
- Setelah selesai, pastikan `SKILL.md` ada di folder tujuan, lalu minta user membuka percakapan baru.
- Jangan memasang paket Python atau mengunduh model saat pemasangan. Itu dilakukan saat skill dipakai, dengan izin user.

## Kalau user langsung meminta mengedit video

Baca `SKILL.md` di folder skill dan ikuti alurnya. Bekerjalah di folder proyek terpisah, bukan di dalam repo ini. Komunikasi dengan user memakai Bahasa Indonesia.

## Lisensi

Non-komersial, termasuk video hasilnya. Lihat `LICENSE`.
