# Demo video script (≤3 minutes) — Solana New-Pool Risk Report

Cara rekam (buat Agus): video demo sudah dibuatkan otomatis
(`demo-video.mp4`, narasi Inggris). Naskah di bawah ini isinya, kalau
mau rekam ulang pakai suara sendiri: rekam layar, tampilkan terminal,
baca baris Inggrisnya pelan-pelan. Target total di bawah 3 menit.

## 0:00–0:20 — Problem
Tampilkan: judul proyek / README.
Baca: "Every day, hundreds of new pools launch on Solana. This is a market-level research report: what is happening across new Solana pools right now, and how does the newest cohort compare with established trending pools?"

## 0:20–1:00 — Headline
Jalankan: `python3 pool_report.py --demo`
Baca: "One command pulls trending pools and the newest pools from CoinGecko, checks holder distribution and security flags for every base token, and benchmarks the cohorts. In this snapshot, new pools have median liquidity of just thirteen hundred dollars and seventy percent are high risk, against fifty nine thousand and thirty percent for trending pools. Across twenty pools, only two survive the checklist."

## 1:00–1:40 — Flagged pools
Tampilkan: tabel high-risk / HTML report.
Baca: "Every flagged pool says exactly why: liquidity under two thousand dollars, volume a hundred times the liquidity, top ten holders owning everything, pools only minutes old. And every figure cites the CoinGecko endpoint it came from. Missing data is reported as no data, never invented."

## 1:40–2:10 — How it works + close
Tampilkan: README bagian "How CoinGecko API is used".
Baca: "It runs on the Python standard library alone, has a demo mode with saved real responses so judges need no key, and exports Markdown and HTML for newsletters and dashboards. Market data by CoinGecko. Thank you."

## Checklist sebelum upload
- [ ] Video ≤3:00, suara jelas
- [ ] Tidak ada API key terlihat di layar
- [ ] Upload (YouTube unlisted / Loom), link siap buat submission Superteam
