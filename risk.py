"""Transparent risk scoring for Solana pools.

Every pool starts at 100 (safest). Each red flag subtracts points and
records a human-readable reason plus the endpoint the figure came from.
Missing fields never subtract and never get invented: the check is
reported as "no data".

Bands: score >= 70 "survivor", 45-69 "watch", < 45 "high-risk".
A confirmed honeypot forces score 0.
"""
from __future__ import annotations

from datetime import datetime, timezone

EP_POOLS = "GET /onchain/networks/solana/{trending_pools|new_pools}"
EP_INFO = "GET /onchain/networks/solana/tokens/{address}/info"


def _f(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def pool_age_days(created_at, now=None):
    if not created_at:
        return None
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    now = now or datetime.now(timezone.utc)
    return max(0.0, (now - created).total_seconds() / 86400)


def score_pool(pool, info, now=None):
    """pool: one entry from trending/new pools. info: token_info dict or None.

    Returns dict with score, band, flags [(points, reason, endpoint)],
    and the raw figures used, so the report can cite them.
    """
    attrs = pool.get("attributes", {})
    score = 100
    flags = []

    def flag(points, reason, endpoint):
        nonlocal score
        score -= points
        flags.append({"points": points, "reason": reason, "source": endpoint})

    liquidity = _f(attrs.get("reserve_in_usd"))
    volume24 = _f((attrs.get("volume_usd") or {}).get("h24"))
    change24 = _f((attrs.get("price_change_percentage") or {}).get("h24"))
    age = pool_age_days(attrs.get("pool_created_at"), now=now)
    fdv = _f(attrs.get("fdv_usd"))

    if liquidity is None:
        flags.append({"points": 0, "reason": "liquidity: no data", "source": EP_POOLS})
    elif liquidity < 5_000:
        flag(35, f"very thin liquidity (${liquidity:,.0f} reserve)", EP_POOLS)
    elif liquidity < 25_000:
        flag(20, f"thin liquidity (${liquidity:,.0f} reserve)", EP_POOLS)
    elif liquidity < 100_000:
        flag(10, f"modest liquidity (${liquidity:,.0f} reserve)", EP_POOLS)

    churn = None
    if liquidity and volume24 is not None and liquidity > 0:
        churn = volume24 / liquidity
        if churn > 20:
            flag(25, f"volume churn {churn:.0f}x liquidity in 24h (wash pattern)", EP_POOLS)
        elif churn > 5:
            flag(15, f"volume churn {churn:.1f}x liquidity in 24h", EP_POOLS)
        elif churn > 2:
            flag(8, f"volume churn {churn:.1f}x liquidity in 24h", EP_POOLS)

    if age is None:
        flags.append({"points": 0, "reason": "pool age: no data", "source": EP_POOLS})
    elif age < 1:
        flag(20, f"pool is {age * 24:.0f}h old", EP_POOLS)
    elif age < 7:
        flag(10, f"pool is {age:.0f} days old", EP_POOLS)
    elif age < 30:
        flag(5, f"pool is {age:.0f} days old", EP_POOLS)

    if change24 is not None:
        if abs(change24) > 300:
            flag(15, f"price moved {change24:+.0f}% in 24h", EP_POOLS)
        elif abs(change24) > 100:
            flag(8, f"price moved {change24:+.0f}% in 24h", EP_POOLS)

    top10 = holders = gt_score = None
    mint = freeze = honeypot = None
    if info:
        ia = (info.get("data") or {}).get("attributes", {})
        holders_obj = ia.get("holders") or {}
        holders = holders_obj.get("count")
        top10 = _f((holders_obj.get("distribution_percentage") or {}).get("top_10"))
        gt_score = _f(ia.get("gt_score"))
        mint, freeze, honeypot = ia.get("mint_authority"), ia.get("freeze_authority"), ia.get("is_honeypot")
        if top10 is None:
            flags.append({"points": 0, "reason": "holder concentration: no data", "source": EP_INFO})
        elif top10 > 50:
            flag(20, f"top 10 holders own {top10:.1f}%", EP_INFO)
        elif top10 > 30:
            flag(10, f"top 10 holders own {top10:.1f}%", EP_INFO)
        if mint == "yes":
            flag(25, "mint authority still active (supply can inflate)", EP_INFO)
        if freeze == "yes":
            flag(15, "freeze authority still active (wallets can be frozen)", EP_INFO)
        if gt_score is not None and gt_score < 30:
            flag(10, f"GT score {gt_score:.0f}/100", EP_INFO)
    else:
        flags.append({"points": 0, "reason": "token info: no data", "source": EP_INFO})

    if honeypot == "yes":
        score = 0
        flags.append({"points": 0, "reason": "HONEYPOT flagged by API", "source": EP_INFO})

    score = max(0, min(100, score))
    band = "survivor" if score >= 70 else "watch" if score >= 45 else "high-risk"
    base_id = ((pool.get("relationships") or {}).get("base_token") or {}).get("data", {}).get("id", "")
    return {
        "name": attrs.get("name", "?"),
        "pool_address": attrs.get("address"),
        "token_address": base_id.split("_", 1)[1] if "_" in base_id else None,
        "dex": ((pool.get("relationships") or {}).get("dex") or {}).get("data", {}).get("id"),
        "score": score,
        "band": band,
        "flags": flags,
        "liquidity_usd": liquidity,
        "volume24_usd": volume24,
        "churn": churn,
        "age_days": age,
        "change24_pct": change24,
        "fdv_usd": fdv,
        "holders": holders,
        "top10_pct": top10,
        "gt_score": gt_score,
    }
