"""Render the dated risk report as Markdown and standalone HTML.

Every figure in the report cites the CoinGecko endpoint it came from.
Missing values print as "no data".
"""
from __future__ import annotations

import html
import statistics

EP_POOLS = "GET /onchain/networks/solana/{trending_pools|new_pools}"
EP_INFO = "GET /onchain/networks/solana/tokens/{address}/info"


def money(v):
    if v is None:
        return "no data"
    if v >= 1_000_000:
        return f"${v / 1_000_000:.2f}M"
    if v >= 1_000:
        return f"${v / 1_000:.1f}K"
    return f"${v:,.0f}"


def headline(rows):
    liqs = [r["liquidity_usd"] for r in rows if r["liquidity_usd"] is not None]
    high = [r for r in rows if r["band"] == "high-risk"]
    watch = [r for r in rows if r["band"] == "watch"]
    surv = [r for r in rows if r["band"] == "survivor"]
    return {
        "scanned": len(rows),
        "high_risk": len(high),
        "watch": len(watch),
        "survivors": len(surv),
        "high_risk_share_pct": (100 * len(high) / len(rows)) if rows else 0,
        "median_liquidity_usd": statistics.median(liqs) if liqs else None,
        "total_liquidity_usd": sum(liqs) if liqs else None,
        "median_score": statistics.median([r["score"] for r in rows]) if rows else None,
    }


def _median(vals):
    vals=[v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def cohort_rows(rows):
    """Cohort benchmarking: newest pools vs established trending pools."""
    out=[]
    for cohort,label in (("new","New pools (just launched)"),
                         ("trending","Trending pools (established attention)")):
        sub=[r for r in rows if r.get("cohort")==cohort]
        if not sub: continue
        out.append({
            "label":label,"n":len(sub),
            "median_liquidity":_median([r["liquidity_usd"] for r in sub]),
            "median_churn":_median([r["churn"] for r in sub]),
            "median_age_days":_median([r["age_days"] for r in sub]),
            "median_top10":_median([r["top10_pct"] for r in sub]),
            "median_score":_median([r["score"] for r in sub]),
            "high_risk_share":100*sum(1 for r in sub if r["band"]=="high-risk")/len(sub),
        })
    return out


def age_buckets(rows):
    """First-hours lifecycle view: metrics by pool age bucket."""
    buckets=[("<1h",0,1/24),("1-24h",1/24,1),("1-7d",1,7),("7d+",7,float("inf"))]
    out=[]
    for label,lo,hi in buckets:
        sub=[r for r in rows if r["age_days"] is not None and lo<=r["age_days"]<hi]
        if not sub: continue
        out.append({"label":label,"n":len(sub),
                    "median_liquidity":_median([r["liquidity_usd"] for r in sub]),
                    "median_churn":_median([r["churn"] for r in sub]),
                    "median_score":_median([r["score"] for r in sub]),
                    "high_risk_share":100*sum(1 for r in sub if r["band"]=="high-risk")/len(sub)})
    return out


def _row_md(r):
    age = "no data" if r["age_days"] is None else (
        f"{r['age_days'] * 24:.0f}h" if r["age_days"] < 1 else f"{r['age_days']:.0f}d")
    churn = "no data" if r["churn"] is None else f"{r['churn']:.1f}x"
    top10 = "no data" if r["top10_pct"] is None else f"{r['top10_pct']:.1f}%"
    reasons = "; ".join(f["reason"] for f in r["flags"] if f["points"] > 0) or "no red flags"
    return (f"| {r['name']} | {r['score']} | {money(r['liquidity_usd'])} | {churn} "
            f"| {age} | {top10} | {reasons} |")


def render_markdown(rows, meta):
    h = headline(rows)
    ranked = sorted(rows, key=lambda r: -r["score"])
    lines = [
        f"# Solana New-Pool Risk Report — {meta['date']}",
        "",
        f"Generated {meta['generated_utc']} UTC · data mode: {meta['mode']} · "
        f"Market data by CoinGecko. Not financial advice.",
        "",
        "## Headline",
        "",
        f"- **Pools scanned:** {h['scanned']} (trending + newest Solana pools, "
        f"base-token info checked for each)",
        f"- **Flagged high-risk:** {h['high_risk']} ({h['high_risk_share_pct']:.0f}% of scanned) · "
        f"**watch:** {h['watch']} · **survivors:** {h['survivors']}",
        f"- **Median pool liquidity:** {money(h['median_liquidity_usd'])} · "
        f"**total liquidity scanned:** {money(h['total_liquidity_usd'])}",
        f"- **Median safety score:** {h['median_score']:.0f}/100" if h["median_score"] is not None
        else "- **Median safety score:** no data",
        "",
        f"Source: `{EP_POOLS}`, `{EP_INFO}`.",
        "",
        "## Cohort benchmarking: new vs trending",
        "",
        "Market structure in one table — the newest pools against the "
        "established trending cohort, same metrics, same scan:",
        "",
        "| Cohort | Pools | Median liquidity | Median vol churn | Median age | Median top-10 | Median score | High-risk share |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for c in cohort_rows(rows):
        age = "no data" if c["median_age_days"] is None else (
            f"{c['median_age_days']*24:.0f}h" if c["median_age_days"] < 1 else f"{c['median_age_days']:.0f}d")
        churn = "no data" if c["median_churn"] is None else f"{c['median_churn']:.1f}x"
        top10 = "no data" if c["median_top10"] is None else f"{c['median_top10']:.1f}%"
        lines.append(f"| {c['label']} | {c['n']} | {money(c['median_liquidity'])} | {churn} "
                     f"| {age} | {top10} | {c['median_score']:.0f} | {c['high_risk_share']:.0f}% |")
    lines += [
        "",
        "## Pool lifecycle: first hours vs established",
        "",
        "| Age bucket | Pools | Median liquidity | Median vol churn | Median score | High-risk share |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for b in age_buckets(rows):
        churn = "no data" if b["median_churn"] is None else f"{b['median_churn']:.1f}x"
        lines.append(f"| {b['label']} | {b['n']} | {money(b['median_liquidity'])} | {churn} "
                     f"| {b['median_score']:.0f} | {b['high_risk_share']:.0f}% |")
    lines += [
        "",
        "## Survivors (score ≥ 70)",
        "",
        "| Pool | Score | Liquidity | Vol churn 24h | Age | Top-10 holders | Flags |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    surv = [r for r in ranked if r["band"] == "survivor"]
    lines += [_row_md(r) for r in surv] or ["| _none in this scan_ | | | | | | |"]
    lines += ["", "## Watch (45–69)", "",
              "| Pool | Score | Liquidity | Vol churn 24h | Age | Top-10 holders | Flags |",
              "|---|---:|---:|---:|---:|---:|---|"]
    watch = [r for r in ranked if r["band"] == "watch"]
    lines += [_row_md(r) for r in watch] or ["| _none in this scan_ | | | | | | |"]
    lines += ["", "## Flagged high-risk (< 45)", "",
              "| Pool | Score | Liquidity | Vol churn 24h | Age | Top-10 holders | Flags |",
              "|---|---:|---:|---:|---:|---:|---|"]
    high = [r for r in ranked if r["band"] == "high-risk"]
    lines += [_row_md(r) for r in high] or ["| _none in this scan_ | | | | | | |"]
    lines += [
        "",
        "## What the numbers mean",
        "",
        f"Out of {h['scanned']} pools that are trending or brand new on Solana right now, "
        f"{h['high_risk']} ({h['high_risk_share_pct']:.0f}%) fail basic safety checks — usually "
        f"because liquidity is thin (median {money(h['median_liquidity_usd'])}), the pool is "
        "hours old, or 24h volume is many times the liquidity, a classic wash-trading pattern. "
        f"Only {h['survivors']} pools clear the bar. That is the long tail in one picture: "
        "attention arrives long before safety does, so the first check matters more than the "
        "first trade.",
        "",
        "## Methodology appendix",
        "",
        "Each pool starts at 100. Points are subtracted for: thin liquidity "
        "(< $5K −35, < $25K −20, < $100K −10), volume churn vs liquidity "
        "(>20x −25, >5x −15, >2x −8), pool age (<1d −20, <7d −10, <30d −5), "
        "24h price move (>300% −15, >100% −8), top-10 holder concentration "
        "(>50% −20, >30% −10), active mint authority (−25), active freeze "
        "authority (−15), GT score < 30 (−10). A confirmed honeypot forces 0. "
        "Missing fields are reported as \"no data\" and never guessed.",
        "",
        f"Endpoints: `{EP_POOLS}` for pool liquidity, volume, age and price change; "
        f"`{EP_INFO}` for holders, GT score and authority/honeypot flags. "
        f"Scan generated {meta['generated_utc']} UTC; pool ages are measured "
        "against scan time (demo mode: against the 2026-12-11 capture time). "
        "Cohorts: 'new' = new_pools feed, 'trending' = trending_pools feed; "
        "a pool appearing in both is counted once, in the trending cohort.",
        "",
        "---",
        "Generated by Solana New-Pool Risk Report. Market data by CoinGecko "
        "(https://www.coingecko.com). Figures are only as fresh as the API "
        "response; re-run before acting.",
        "",
    ]
    return "\n".join(lines)


def render_html(rows, meta):
    md = render_markdown(rows, meta)
    # Minimal, dependency-free Markdown-to-HTML for our own report shape:
    # headings, tables, bullets, paragraphs. Not a general converter.
    out, in_table = [], False
    for line in md.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            tag = "th" if not in_table else "td"
            if not in_table:
                out.append("<table>")
                in_table = True
            out.append("<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            out.append(f"<p class='bullet'>• {html.escape(line[2:])}</p>")
        elif line.strip() in ("", "---"):
            continue
        else:
            out.append(f"<p>{html.escape(line)}</p>")
    if in_table:
        out.append("</table>")
    body = "\n".join(out)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Solana New-Pool Risk Report — {html.escape(meta['date'])}</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;
background:#0d1117;color:#c9d1d9;line-height:1.5}}
h1,h2{{color:#58a6ff}} table{{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9em}}
th,td{{border:1px solid #30363d;padding:.4rem .6rem;text-align:left}}
th{{background:#161b22}} .bullet{{margin:.2rem 0}}
</style></head><body>
{body}
</body></html>
"""
