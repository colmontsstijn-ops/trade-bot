"""Test: haalt dagelijkse MVRV-gegevens (BTC en ETH) gratis op bij Coin Metrics.

Gebruik:  venv/bin/python haal_mvrv.py
Schrijft data/mvrv.csv en toont de laatste datum. Geen account of sleutel nodig.
"""
from __future__ import annotations

import warnings

warnings.filterwarnings("ignore", message=".*OpenSSL.*")
from data import live_mvrv, HIER
import os

df = live_mvrv()
pad = os.path.join(HIER, "data", "mvrv.csv")
df.to_csv(pad)
print(df.tail(3))
print(f"OK: {len(df)} dagen, laatste dag {df.index[-1].date()}. Opgeslagen in {pad}")
print("Laat Claude weten wat hier staat.")
