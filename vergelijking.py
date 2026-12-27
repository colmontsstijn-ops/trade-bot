"""Legt per bot de startkoersen vast voor de vergelijking "gewoon kopen en houden".

Schrijft houden_start.json: per bot de startdag en de slotkoersen van die dag.
Het dashboard rekent daarmee uit wat je had als je op de startdag gewoon had gekocht en gehouden.
"""
from __future__ import annotations

import csv
import json
import os
import warnings

warnings.filterwarnings("ignore", message=".*OpenSSL.*")

import config

HIER = os.path.dirname(os.path.abspath(__file__))
UIT = os.path.join(HIER, "houden_start.json")
ACHTERVOEGSEL = {"v2": "", "v3": "_v3", "snel": "_snel", "uitbraak": "_uitbraak", "mvrv": "_mvrv",
                 "mix": "_mix", "kansen": "_kansen", "dca": "_dca", "etf": "_etf"}


def eerste_rij(k):
    pad = os.path.join(HIER, f"paper_log{ACHTERVOEGSEL[k]}.csv")
    if not os.path.exists(pad):
        return None
    with open(pad) as f:
        for r in csv.DictReader(f):
            return r
    return None


def main():
    uit = json.load(open(UIT)) if os.path.exists(UIT) else {}
    reeksen = {}
    for k, gewichten in config.HOUDEN.items():
        if k in uit:
            continue
        r = eerste_rij(k)
        if not r:
            continue
        dag = r["dag"]
        if k in ("mix", "etf"):
            p = dict(x.split("=") for x in r["prijzen"].split())
            uit[k] = {"dag": dag, "prijzen": {c: float(p[c]) for c in gewichten}}
            continue
        from data import live_bitvavo
        import pandas as pd
        prijzen = {}
        for c in gewichten:
            if c not in reeksen:
                reeksen[c] = live_bitvavo(config.BITVAVO_MARKT[c], 300)
            s = reeksen[c][reeksen[c].index <= pd.Timestamp(dag) + pd.Timedelta(hours=23)]
            if len(s):
                prijzen[c] = float(s.iloc[-1])
        if len(prijzen) == len(gewichten):
            uit[k] = {"dag": dag, "prijzen": prijzen}
            print(f"Vergelijking {k}: start {dag} vastgelegd.")
    with open(UIT, "w") as f:
        json.dump(uit, f, indent=2)


if __name__ == "__main__":
    main()
