"""Koersdata ophalen. Geen API-sleutel nodig: alles is publiek."""
from __future__ import annotations

import os
import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))


def historisch(coin: str) -> pd.Series:
    """Dagelijkse slotkoers (USD) uit de gratis Coin Metrics community-dataset."""
    pad = os.path.join(HIER, "data", f"{coin.lower()}.csv")
    bron = pad if os.path.exists(pad) else \
        f"https://raw.githubusercontent.com/coinmetrics/data/master/csv/{coin.lower()}.csv"
    df = pd.read_csv(bron, usecols=["time", "PriceUSD"], low_memory=False).dropna()
    s = df.set_index(pd.to_datetime(df["time"]))["PriceUSD"].astype(float)
    s.name = coin
    return s


def historisch_alle(coins) -> pd.DataFrame:
    return pd.DataFrame({c: historisch(c) for c in coins})


def live_bitvavo(markt: str, dagen: int = 300) -> pd.Series:
    """Recente dagkoersen (EUR) van Bitvavo. Publiek endpoint, alleen lezen."""
    import requests
    r = requests.get(f"https://api.bitvavo.com/v2/{markt}/candles",
                     params={"interval": "1d", "limit": dagen}, timeout=15)
    r.raise_for_status()
    rows = sorted(r.json(), key=lambda x: x[0])[:-1]  # laatste kaars is nog niet af
    idx = pd.to_datetime([int(x[0]) for x in rows], unit="ms")
    return pd.Series([float(x[4]) for x in rows], index=idx, name=markt)


def live_binance(symbol: str, dagen: int = 300) -> pd.Series:
    """Reserve: recente dagkoersen (EUR) van Binance."""
    import requests
    r = requests.get("https://data-api.binance.vision/api/v3/klines",
                     params={"symbol": symbol, "interval": "1d", "limit": dagen}, timeout=15)
    r.raise_for_status()
    rows = r.json()[:-1]
    idx = pd.to_datetime([x[0] for x in rows], unit="ms")
    return pd.Series([float(x[4]) for x in rows], index=idx, name=symbol)


def live_alle(coins) -> pd.DataFrame:
    """Een coin die nergens lukt, wordt overgeslagen."""
    import config
    uit = {}
    for c in coins:
        try:
            uit[c] = live_bitvavo(config.BITVAVO_MARKT[c])
        except Exception as e:
            print(f"Bitvavo faalde voor {c} ({e}), ik gebruik Binance.")
            try:
                uit[c] = live_binance(config.BINANCE_SYMBOL[c])
            except Exception as e2:
                print(f"Ook Binance faalde voor {c} ({e2}), overgeslagen.")
    return pd.DataFrame(uit)


MVRV_URL = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"


def live_mvrv(coins=("btc", "eth"), start="2024-01-01") -> pd.DataFrame:
    """Dagelijkse MVRV (marktwaarde / gerealiseerde waarde) van Coin Metrics, gratis community-API."""
    import requests
    rijen, params = [], {"assets": ",".join(coins), "metrics": "CapMVRVCur", "frequency": "1d",
                         "start_time": start, "page_size": 10000}
    url = MVRV_URL
    while url:
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        js = r.json()
        rijen += js.get("data", [])
        url, params = js.get("next_page_url"), None
    df = pd.DataFrame(rijen)
    df["time"] = pd.to_datetime(df["time"]).dt.tz_localize(None).dt.normalize()
    df["CapMVRVCur"] = df["CapMVRVCur"].astype(float)
    out = df.pivot_table(index="time", columns="asset", values="CapMVRVCur")
    out.columns = [c.upper() for c in out.columns]
    return out


def historisch_mvrv(coins=("btc", "eth")) -> pd.DataFrame:
    """MVRV uit de lokale Coin Metrics-bestanden (voor backtests en --offline)."""
    uit = {}
    for c in coins:
        pad = os.path.join(HIER, "data", f"{c}.csv")
        df = pd.read_csv(pad, usecols=["time", "CapMVRVCur"], low_memory=False).dropna()
        uit[c.upper()] = df.set_index(pd.to_datetime(df["time"]))["CapMVRVCur"].astype(float)
    return pd.DataFrame(uit)
