"""CoinGecko API client for the Solana New-Pool Risk Report.

Live mode:
  - Analyst / paid plans: https://pro-api.coingecko.com/api/v3
    with header ``x-cg-pro-api-key``
  - Demo plan:            https://api.coingecko.com/api/v3
    with header ``x-cg-demo-api-key``

Key comes from COINGECKO_API_KEY env, never printed or written to disk.

Demo mode (FixtureClient) serves saved sample responses from ./fixtures
captured 2026-12-11 from the GeckoTerminal public API (CoinGecko's
onchain data layer, same schema as the CoinGecko onchain endpoints).
See fixtures/CAPTURED.md.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

NETWORK = "solana"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


class CoinGeckoError(RuntimeError):
    pass


class CoinGeckoClient:
    def __init__(self, api_key=None, plan=None):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.plan = (plan or os.environ.get("COINGECKO_PLAN", "analyst")).lower()
        if self.plan in ("analyst", "lite", "pro", "enterprise"):
            self.base_url = "https://pro-api.coingecko.com/api/v3"
            self._header = "x-cg-pro-api-key"
        else:
            self.base_url = "https://api.coingecko.com/api/v3"
            self._header = "x-cg-demo-api-key"
        self.mode = f"live ({self.plan} plan)"

    def _get(self, path, params=None):
        if not self.api_key:
            raise CoinGeckoError(
                "COINGECKO_API_KEY is not set. Export it, or run with --demo "
                "to use the saved sample responses.")
        url = self.base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(
            url, headers={"accept": "application/json", self._header: self.api_key})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300]
            raise CoinGeckoError(f"CoinGecko API HTTP {exc.code} for {path}: {body}") from exc
        except urllib.error.URLError as exc:
            raise CoinGeckoError(f"CoinGecko API unreachable for {path}: {exc.reason}") from exc

    def trending_pools(self):
        """GET /onchain/networks/solana/trending_pools"""
        return self._get(f"/onchain/networks/{NETWORK}/trending_pools")

    def new_pools(self):
        """GET /onchain/networks/solana/new_pools"""
        return self._get(f"/onchain/networks/{NETWORK}/new_pools")

    def token_info(self, address):
        """GET /onchain/networks/solana/tokens/{address}/info"""
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{address}/info")


class FixtureClient:
    """Demo mode: saved real sample responses, no key needed."""

    mode = "demo (saved sample responses, captured 2026-12-11)"

    def _load(self, name):
        path = FIXTURES / name
        if not path.exists():
            raise CoinGeckoError(f"demo fixture missing: {name}")
        return json.loads(path.read_text())

    def trending_pools(self):
        return self._load("solana_trending_pools.json")

    def new_pools(self):
        return self._load("solana_new_pools.json")

    def token_info(self, address):
        path = FIXTURES / "token_info" / f"{address}.json"
        if not path.exists():
            raise CoinGeckoError(f"no demo fixture for token {address}")
        return json.loads(path.read_text())
