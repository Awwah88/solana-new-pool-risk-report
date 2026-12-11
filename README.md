# Solana New-Pool Risk Report

An automated research report that scans the Solana pools everyone is
about to ape — trending pools plus the newest pools — scores each one
with a transparent risk checklist, and publishes a dated Markdown + HTML
cohort-analytics report: headline stats, new-vs-trending cohort
benchmarking, a first-hours pool-lifecycle view, ranked survivors vs
flagged pools with plain-language "why flagged" reasons, and what the
numbers mean for Solana market structure. Every figure cites the CoinGecko endpoint it came from;
missing data is reported as "no data", never invented.

Built during the CoinGecko Long Tail Hackathon (1–15 Dec 2026),
Analytics, Data & Media track. This is a separate project from the
author's AI Agents track entry: that one answers "is this one token
safe?"; this one answers "what does today's whole new-pool landscape
look like, and how much of it is dangerous?"

Sample headline from the bundled 2026-12-11 snapshot: **20 pools
scanned, 10 (50%) flagged high-risk, median liquidity $24.0K, only
2 survivors. Cohort split: new pools median liquidity $1.3K and 70%
high-risk vs trending pools $59.0K and 30%.** Full sample: [samples/report-2026-12-11.md](samples/report-2026-12-11.md)
· [HTML version](samples/report-2026-12-11.html).

## Quick start

Zero dependencies — Python 3.10+ standard library only.

```bash
# Demo mode: saved real sample responses, no API key needed
python3 pool_report.py --demo
python3 pool_report.py --demo --out report.md --html report.html
python3 pool_report.py --demo --json

# Live mode with your CoinGecko API key
export COINGECKO_API_KEY=CG-...        # never commit this
export COINGECKO_PLAN=analyst          # analyst/lite/pro -> pro-api host
python3 pool_report.py --limit 20 --out report.md --html report.html

# Tests (demo mode, no key)
python3 tests/test_report.py
```

`--limit N` scans the top N trending pools plus the N newest pools
(deduplicated). Demo mode scores pool ages against the 2026-12-11
capture time so the sample report is reproducible.

## How CoinGecko API is used

CoinGecko data is the product — the report contains no other data
source, and each section cites its endpoints inline:

- `GET /onchain/networks/solana/trending_pools` — trending pools:
  liquidity reserve, 24h volume, price change, pool creation time.
- `GET /onchain/networks/solana/new_pools` — newest pools, same fields.
- `GET /onchain/networks/solana/tokens/{address}/info` — per base token:
  holder count and distribution, GT score, mint/freeze authority and
  honeypot flags, categories.

Auth follows the plan: Analyst/paid plans use
`pro-api.coingecko.com/api/v3` with the `x-cg-pro-api-key` header; the
Demo plan uses `api.coingecko.com/api/v3` with `x-cg-demo-api-key`. The
key is read from the `COINGECKO_API_KEY` environment variable only —
never printed, never committed (see `.env.example`).

Scoring is transparent and printed in every report: start at 100,
subtract for thin liquidity, volume churn vs liquidity (wash pattern),
pool age, 24h price move, top-10 holder concentration, active
mint/freeze authority, low GT score; a confirmed honeypot forces 0.
Bands: survivor ≥ 70, watch 45–69, high-risk < 45.

## How Solana is used

The report is Solana-native: every query is scoped to the `solana`
network, pools are Solana DEX pools (PumpSwap, Raydium, Meteora, Orca —
the DEX id is kept per row in `--json` output), tokens are identified
by Solana mint address, and the risk model is built for Solana launch
dynamics: bonding-curve launches minutes old, SOL-quoted pairs, and
mint/freeze authority on the mint account. Holder distribution and
pool reserves come from Solana onchain data indexed by
CoinGecko/GeckoTerminal.

## Screenshots

Headline stats and survivors from the 2026-12-11 demo snapshot:

![Headline](docs/screenshot-headline.png)

Flagged high-risk pools with per-pool reasons:

![High-risk](docs/screenshot-highrisk.png)

## Project layout

```
pool_report.py   CLI: collect -> score -> render (Markdown/HTML/JSON)
cg_client.py     CoinGecko API client + demo fixture client
risk.py          transparent scoring checklist
render.py        Markdown + standalone HTML report renderer
fixtures/        saved sample API responses for demo mode (see CAPTURED.md)
samples/         generated sample report (Markdown + HTML)
tests/           demo-mode tests, no key needed
docs/            screenshots
```

## Attribution

Market data by [CoinGecko](https://www.coingecko.com). Demo fixtures
are saved responses from the GeckoTerminal public API (CoinGecko's
onchain data layer) captured 2026-12-11; see `fixtures/CAPTURED.md`.
Verdicts are an automated checklist over API data, not financial advice.

## License

MIT
