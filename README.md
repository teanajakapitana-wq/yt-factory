# YT-Factory — High-RPM Faceless YouTube Automation + muse.ai Sync

Pipeline otomatis untuk membangun channel YouTube **English Tier-1 (US/UK/CA/AU)** niche **Dark Business & Corporate Breakdowns** (estimasi RPM $10–$20).

## Alur Kerja
1. `scout.py` — Scrape topik outlier dari YouTube via `yt-dlp`.
2. `script_gen.py` — Generate naskah dokumenter retensi tinggi + storyboard JSON + judul/SEO/tags via **Gemini API**.
3. `voice.py` — Generate voiceover English US (ElevenLabs / `edge-tts` / Windows SAPI fallback) + subtitle `.srt`.
4. `visuals.py` + `render.py` — Ambil footage 1080p dari **Pexels** (atau slide editorial gelap beranimasi Ken Burns) → render **16:9 Long-form MP4**, **9:16 Short MP4**, dan **1280x720 Thumbnail PNG** via `ffmpeg`.
5. `muse_client.py` — Upload hasil render ke **muse.ai** (cloud video vault, auto-transcription, AI search/indexing, dan trigger Make.com bila dipakai).
6. `yt_publisher.py` — Upload resumable ke **YouTube Data API v3**, pasang thumbnail, dan **schedule rilis** di jam prime-time US (`21:00 UTC` / `16:00 EST`).

## Setup Cepat
1. Salin `.env.example` menjadi `.env` lalu isi:
   - `GEMINI_API_KEY` (wajib untuk generate script original)
   - `PEXELS_API_KEY` (gratis, untuk stock video 1080p)
   - `MUSE_API_KEY` (dari dashboard `muse.ai` → Settings → API)
   - (Opsional) `ELEVENLABS_API_KEY` atau install `pip install edge-tts` untuk suara neural gratis.
2. Untuk auto-publish YouTube:
   - Buat OAuth2 Desktop App di Google Cloud Console (aktifkan **YouTube Data API v3**), download JSON-nya, simpan sebagai `client_secrets.json` di folder ini.
   - Login OAuth sekali saat pertama kali jalan dengan `--publish`.
3. Test offline end-to-end (tanpa API key):
   ```powershell
   python pipeline.py --demo
   ```
4. Produksi + Upload muse.ai + Schedule YouTube:
   ```powershell
   python pipeline.py --topic "How Toys R Us Was Killed From the Inside" --publish
   ```
5. Aktifkan mode full-otomatis (3x/minggu):
   ```powershell
   .\setup_scheduler.ps1
   ```
