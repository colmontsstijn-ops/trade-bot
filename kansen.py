"""Kansen-jager (alleen paper): koopt BTC/ETH in stapjes na een plotse, grote daling.

Draait elk kwartier mee met live.py, maar beslist alleen als er een nieuw uur af is.
Regel (gemiddelde van 18 varianten, om niet op één instelling te gokken):
  - koers zakt 10%, 15% of 20% onder de top van de laatste 10, 30 of 90 uur
    -> per stap een derde kopen (spreiden: bij een verdere val koopt hij bij)
  - na 10 of 30 uur zonder nieuwe daling weer verkopen.
Elke coin krijgt maximaal de helft van de portefeuille. Meestal staat alles in cash.

Getest (uurkoersen Bitvavo, dec 2023 - dec 2026, 0,3% kosten per kant): zie README.
Gebruik:  python kansen.py         Opnieuw beginnen: verwijder paper_staat_kansen.json en paper_log_kansen.csv.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from datetime import datetime

warnings.filterwarnings("ignore", message=".*OpenSSL.*")

import pandas as pd

import config
import portfolio

HIER = os.path.dirname(os.path.abspath(__file__))
STAAT = os.path.join(HIER, "paper_staat_kansen.json")
LOG = os.path.join(HIER, "paper_log_kansen.csv")
COINS = ["BTC", "ETH"]
DALINGEN = (0.10, 0.15, 0.20)
TOPS = (10, 30, 90)          # uren
HOUDEN = (10, 30)            # uren
DREMPEL = 0.03               # pas handelen bij minstens 3%-punt verschil


def kans_gewicht(P: pd.Series) -> pd.Series:
    """0..1 per uur: hoeveel van het budget van deze coin erin moet."""
    som = 0.0
    n = 0
    for drop in DALINGEN:
        for look in TOPS:
            for houd in HOUDEN:
                for d in (drop, drop * 1.5, drop * 2):
                    top = P.rolling(look).max()
                    pos = (P < top * (1 - d)).astype(float).replace(0, float("nan"))
                    som = som + pos.ffill(limit=houd).fillna(0.0)
                n += 3
    return som / n


def doelgewichten(P: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({c: kans_gewicht(P[c].dropna()) for c in P.columns}).fillna(0.0) / len(P.columns)


def uurkoersen(markt: str, uren: int = 200) -> pd.Series:
    import requests
    r = requests.get(f"https://api.bitvavo.com/v2/{markt}/candles",
                     params={"interval": "1h", "limit": uren}, timeout=15)
    r.raise_for_status()
    rows = sorted(r.json(), key=lambda x: x[0])[:-1]  # het lopende uur is nog niet af
    idx = pd.to_datetime([int(x[0]) for x in rows], unit="ms")
    return pd.Series([float(x[4]) for x in rows], index=idx)


def melding(titel, tekst):
    if sys.platform != "darwin":
        return
    import subprocess
    t = tekst.replace('"', "'")
    subprocess.run(["osascript", "-e", f'display notification "{t}" with title "{titel}" sound name "Glass"'],
                   check=False)


def main():
    st = json.load(open(STAAT)) if os.path.exists(STAAT) else \
        {"cash": config.START_BEDRAG, "coins": {}, "laatste_dag": None}
    P = pd.DataFrame({c: uurkoersen(config.BITVAVO_MARKT[c]) for c in COINS})
    uur = str(P.index[-1])[:16]
    if st.get("laatste_uur") == uur:
        print(f"Kansen: uur {uur} al verwerkt.")
        return
    p = P.iloc[-1].to_dict()
    doel = doelgewichten(P).iloc[-1].to_dict()
    config.HANDELS_DREMPEL = DREMPEL
    st["cash"], st["coins"], trades = portfolio.herbalanceer(st["cash"], st["coins"], p, doel)
    waarde = st["cash"] + sum(q * p[c] for c, q in st["coins"].items() if q)
    tekst = "; ".join(f"{s} {q:.6f} {c} @ {pr:,.2f}" for c, s, q, pr in trades) or "niets"
    top = {c: P[c].iloc[-90:].max() for c in COINS}
    st.update(laatste_dag=uur[:10], laatste_uur=uur, prijzen=p, doel=doel,
              uitleg_signalen="Onder de top van de laatste 90 uur: " + ", ".join(
                  f"{c} {p[c] / top[c] - 1:+.1%}" for c in COINS) + ". Hij koopt vanaf -10%.")
    with open(STAAT, "w") as f:
        json.dump(st, f, indent=2)
    nieuw = not os.path.exists(LOG)
    with open(LOG, "a") as f:
        if nieuw:
            f.write("tijd,dag,actie,prijzen,waarde\n")
        pr = " ".join(f"{c}={v:.2f}" for c, v in p.items())
        f.write(f"{datetime.now():%Y-%m-%d %H:%M},{uur[:10]},\"{tekst}\",{pr},{waarde:.2f}\n")
    print(f"Kansen {uur}: {tekst} (waarde {waarde:.2f})")
    if trades:
        melding("Tradebot: kansen-jager", tekst)


if __name__ == "__main__":
    main()
