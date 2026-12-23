"""Haalt de koersen van NU op (elk kwartier), alleen voor het dashboard.

De bot handelt hier NIET mee: de handelsregels blijven één keer per dag beslissen.
Dit script schrijft live_prijzen.json; dashboard.py rekent daarmee de waarde van nu uit.
Gebruik:  python live.py
"""
from __future__ import annotations

import glob
import json
import os
import warnings
from datetime import datetime

warnings.filterwarnings("ignore", message=".*OpenSSL.*")

import requests

HIER = os.path.dirname(os.path.abspath(__file__))
UIT = os.path.join(HIER, "live_prijzen.json")
YAHOO = {"IWDA": "IWDA.AS", "GOUD": "4GLD.DE"}   # zelfde als in mix.py


def bitvavo_alle() -> dict:
    r = requests.get("https://api.bitvavo.com/v2/ticker/price", timeout=20)
    r.raise_for_status()
    uit = {}
    for x in r.json():
        if x.get("market", "").endswith("-EUR") and x.get("price"):
            uit[x["market"][:-4]] = float(x["price"])
    return uit


def yahoo_nu(symbool: str) -> float:
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbool}",
                     params={"range": "1d", "interval": "15m"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    r.raise_for_status()
    return float(r.json()["chart"]["result"][0]["meta"]["regularMarketPrice"])


def main():
    import config
    nodig = set(config.BITVAVO_MARKT) | set(YAHOO)   # alles, ook voor de vergelijking "gewoon houden"
    for pad in glob.glob(os.path.join(HIER, "paper_staat*.json")):
        try:
            nodig |= {c for c, q in json.load(open(pad)).get("coins", {}).items() if q}
        except (ValueError, OSError):
            pass
    prijzen = {}
    try:
        alle = bitvavo_alle()
        prijzen.update({c: alle[c] for c in nodig if c in alle})
    except Exception as e:  # geen internet of Bitvavo plat: dan gewoon de dagkoers houden
        print(f"Bitvavo-koersen niet gelukt: {e}")
    for naam, sym in YAHOO.items():
        try:
            prijzen[naam] = yahoo_nu(sym)
        except Exception as e:
            print(f"Yahoo-koers {sym} niet gelukt: {e}")
    tijd = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(UIT, "w") as f:
        json.dump({"tijd": tijd, "prijzen": prijzen}, f, indent=2)
    print(f"{tijd}: {len(prijzen)} koersen bijgewerkt ({', '.join(sorted(prijzen)) or 'geen posities'}).")


if __name__ == "__main__":
    main()
