"""Wereld-ETF met trendregel (alleen paper): lang houden, uitstappen als de trend slecht wordt.

Fonds: iShares Core MSCI World (IWDA, Euronext Amsterdam, in euro).
Regel (getest op aandelen 1972-2026): 9 stemmen = koers boven zijn gemiddelde van 4, 5, ... 12 maanden.
Zoveel negende van het geld zit in het fonds, de rest in cash. Eén keer per maand beslissen
(eerste koersdag van de maand), zodat het weinig kost. Daalt de markt een tijd, dan zakt het belegde deel
stap voor stap naar 0; komt de trend terug, dan stapt hij weer in.
Gebruik:  python etf_trend.py   Opnieuw beginnen: verwijder paper_staat_etf.json en paper_log_etf.csv.
"""
from __future__ import annotations

import json
import os
import warnings
from datetime import datetime, timezone

warnings.filterwarnings("ignore", message=".*OpenSSL.*")

import pandas as pd
import requests

import config

HIER = os.path.dirname(os.path.abspath(__file__))
STAAT = os.path.join(HIER, "paper_staat_etf.json")
LOG = os.path.join(HIER, "paper_log_etf.csv")
NAAM, SYMBOOL = "IWDA", "IWDA.AS"
MAANDEN = range(4, 13)      # 9 gemiddelden: 4 t.e.m. 12 maanden
KOST = 0.0035               # GOK: ~0,35% per trade (makelaar + beurstaks 0,12% + spread)


def dagkoersen() -> pd.Series:
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{SYMBOOL}",
                     params={"range": "2y", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    tz = res["meta"].get("exchangeTimezoneName", "Europe/Amsterdam")
    s = pd.Series(res["indicators"]["quote"][0]["close"],
                  index=pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz)).dropna()
    s.index = s.index.normalize()
    s = s[~s.index.duplicated(keep="last")]
    nu = pd.Timestamp.now(tz=tz)
    if len(s) and s.index[-1] == nu.normalize() and nu.hour < 18:   # vandaag nog niet gesloten
        s = s.iloc[:-1]
    return s


def stemmen(s: pd.Series) -> int:
    return sum(int(s.iloc[-1] > s.iloc[-21 * m:].mean()) for m in MAANDEN)


def main():
    s = dagkoersen()
    dag, p = str(s.index[-1].date()), float(s.iloc[-1])
    st = json.load(open(STAAT)) if os.path.exists(STAAT) else \
        {"cash": config.START_BEDRAG, "coins": {}, "laatste_dag": None, "laatste_maand": None}
    if st["laatste_dag"] == dag:
        print(f"ETF-trend: koersdag {dag} al verwerkt.")
        return
    n = stemmen(s)
    q = st["coins"].get(NAAM, 0.0)
    waarde = st["cash"] + q * p
    trades = []
    if st.get("laatste_maand") != dag[:7]:          # eerste koersdag van een nieuwe maand: beslissen
        doel = n / len(MAANDEN)
        verschil = doel * waarde - q * p
        if verschil < -1:
            verk = min(-verschil / p, q)
            st["coins"][NAAM] = q - verk
            st["cash"] += verk * p * (1 - KOST)
            trades.append(f"VERKOOP {NAAM} {verk:.4f} @ {p:.2f}")
        elif verschil > 1:
            eur = min(verschil, st["cash"])
            st["coins"][NAAM] = q + eur * (1 - KOST) / p
            st["cash"] -= eur
            trades.append(f"KOOP {NAAM} {eur * (1 - KOST) / p:.4f} @ {p:.2f}")
        st["laatste_maand"] = dag[:7]
        st["doel"] = {NAAM: round(doel, 4)}
    acties = "; ".join(trades) or "niets"
    st.update(laatste_dag=dag, prijzen={NAAM: p},
              bijgewerkt=datetime.now(timezone.utc).isoformat(timespec="seconds"),
              uitleg_signalen=f"Trend: {n} van 9 gemiddelden (4 tot 12 maanden) onder de koers. "
                              f"Beslist op de eerste koersdag van elke maand; volgende keer begin "
                              f"{'volgende maand' if st.get('laatste_maand') == dag[:7] else 'deze maand'}.")
    with open(STAAT, "w") as f:
        json.dump(st, f, indent=2)
    waarde = st["cash"] + st["coins"].get(NAAM, 0.0) * p
    nieuw = not os.path.exists(LOG)
    with open(LOG, "a") as f:
        if nieuw:
            f.write("tijd,dag,actie,prijzen,waarde\n")
        f.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')},{dag},{acties},"
                f"{NAAM}={p:.2f},{waarde:.2f}\n")
    print(f"ETF-trend {dag}: {n}/9 stemmen, {acties}, waarde {waarde:.2f}")


if __name__ == "__main__":
    main()
