# Lingkungan, model, dan pemecahan masalah

## Dependensi

| Kebutuhan | Dipakai oleh | Cek |
|---|---|---|
| ffmpeg + ffprobe di PATH | semua | `ffmpeg -version` |
| Python 3.10+ dengan numpy, Pillow ≥ 10 | semua skrip | `python -c "import numpy, PIL"` |
| onnxruntime | `subjek.py` | `python -c "import onnxruntime"` |
| faster-whisper + model | `transkripsi.py --whisper` | `python -c "import faster_whisper"` |
| OpenCV | **opsional**: `deteksi_wajah.py`; mesin Studio memakainya kalau ada, selain itu memakai Pillow | `python -c "import cv2"` |

Tidak perlu PyTorch atau GPU. Kalau ada beberapa Python di komputer, pakai yang sudah punya paketnya; `python` di PATH belum tentu yang benar.

Memasang paket (`pip install numpy pillow onnxruntime faster-whisper`) adalah unduhan: **minta izin user dulu**. Untuk OpenCV pakai `"opencv-python-headless<5"`; versi 5 tidak membawa file cascade wajah.

## Model (diunduh sekali, hanya dengan izin user)

| File | Ukuran | Sumber | Simpan di |
|---|---|---|---|
| `u2net_human_seg.onnx` (memisahkan orang dari latar) | ±168 MB, MD5 `c09ddc2e0104f800e3e1bb4652583d1f` | `https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx` | `~/.u2net/` |
| `version-RFB-320.onnx` (detektor wajah, MIT) | ±1,2 MB | `https://raw.githubusercontent.com/Linzaer/Ultra-Light-Fast-Generic-Face-Detector-1MB/master/models/onnx/version-RFB-320.onnx` | `~/.u2net/` |
| Whisper `small` | ±480 MB | Hugging Face `Systran/faster-whisper-small` | cache Hugging Face |

Saat meminta izin, sebutkan nama file, sumber, dan ukurannya. Unduh dengan `curl -L --fail -o <tujuan> <url>`, lalu cek ukuran (dan MD5 untuk u2net).

| Yang tidak ada | Mode Kreator | Mode Studio |
|---|---|---|
| Model segmentasi | `subjek.py` berhenti (kode 5); render tetap jalan dengan posisi kepala perkiraan, teks tidak bisa di belakang kepala | pakai `deteksi_wajah.py` (OpenCV), atau zoom berpusat di tengah |
| Detektor wajah | dagu diperkirakan dari siluet (meleset pada rambut panjang dan close-up) | sama |
| Whisper | SRT atau transkrip dari user | sama |

## Windows

- Di setiap sesi: `$env:PYTHONUTF8="1"; $env:KMP_DUPLICATE_LIB_OK="TRUE"` (teks non-ASCII, dan bentrok OpenMP numpy/ctranslate2).
- Unduhan Hugging Face 401 karena token lama: set `HF_HUB_DISABLE_IMPLICIT_TOKEN=1`. `transkripsi.py` mencoba cache lokal dulu.
- Git Bash bisa kehilangan PATH; jalankan ffmpeg dan python dari PowerShell.
- Jangan memakai `python -I` untuk skrip skill (skrip mengimpor `caption_util.py` dari foldernya sendiri).

## Memori dan kecepatan

- `mkl_malloc: failed to allocate memory` saat memuat whisper = memori commit habis, walaupun RAM fisik tampak bebas. Cek `(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1KB` (MB); `small` butuh ±1,5 GB. Minta user menutup aplikasi berat; jangan menutupnya sendiri. Kalau tetap gagal, `--model base` (±0,6 GB).
- Jangan menjalankan transkripsi, `subjek.py`, dan render bersamaan di komputer bermemori sempit. Kurangi `--workers` di `render_studio.py`.

Acuan kasar CPU laptop, 1080×1920:

| Langkah | Waktu |
|---|---|
| whisper `small` | ±0,3× durasi video |
| `subjek.py lacak` | ±0,35 dtk per sampel, 2 sampel per detik video |
| `subjek.py masker` | ±0,4 dtk per frame, hanya di rentang yang perlu |
| Mesin Kreator | ±15–24 frame/dtk |
| Mesin Studio | ±9 frame/dtk per worker |

Ukur dari render uji sebelum menyebut estimasi ke user.

## Masalah khusus mesin

| Gejala | Sebab | Perbaikan |
|---|---|---|
| Teks raksasa menutupi wajah | masker belum dibuat atau rentangnya tidak cocok | `subjek.py masker` setelah rencana final; `--ulang` kalau `info` berganti |
| Teks belakang kecil atau pindah ke dada | ruang di atas kepala < ±10% tinggi | pakai `teks_besar` |
| Posisi grafis Kreator loncat di tengah elemen | potongan shot atau `kamera` berubah di tengah elemen | pindahkan ke batas shot (`potongan` di `subjek.json`) |
| Kata teks raksasa muncul di waktu salah | teks layar beda dengan ucapan | isi `muncul` dengan daftar waktu |
| `render_kreator.py tidak ditemukan` di Mode Gabungan | `kreator.skrip` salah | isi path lengkap folder `scripts/` |
| Font Studio jatuh ke font sistem | folder `fonts/` belum disalin | salin `assets/fonts` ke folder kerja |
| `Unrecognized option 'filter_complex_script'` | skrip skill versi lama di ffmpeg baru | pakai `potong_hening.py` dari skill ini |

Jebakan mesin Studio lainnya: `studio-render.md` bagian 3.
