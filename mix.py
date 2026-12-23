"""Nep-portefeuille 60/40: 60% wereldwijde aandelen-ETF, 40% goud. Geen trendregel.

Plaatst NOOIT echte orders. Haalt de slotkoersen op bij Yahoo Finance (publiek, geen account).
Regels: bij de start 60/40 kopen. Daarna alleen herschikken naar 60/40
  - bij de eerste run van een nieuw jaar, of
  - als de verdeling meer dan MIX_DREMPEL afwijkt.
Kosten per trade: MIX_KOST (makelaar + beurstaks 0,12% + spread).
Gebruik:  python mix.py      Opnieuw beginnen: verwijder paper_staat_mix.json en paper_log_mix.csv.
"""
from __future__ import annotations

import json
import os
import warnings
from datetime import datetime, timezone

warnings.filterwarnings("ignore", message=".*OpenSSL.*")

import config

HIER = os.path.dirname(os.path.abspath(__file__))
STAAT = os.path.join(HIER, "paper_staat_mix.json")
LOG = os.path.join(HIER, "paper_log_mix.csv")

# Naam in de portefeuille -> Yahoo-symbool. Beide noteren in euro.
MIX = {"IWDA": ("IWDA.AS", 0.6),   # iShares Core MSCI World (Euronext Amsterdam)
       "GOUD": ("4GLD.DE", 0.4)}   # Xetra-Gold, fysiek goud (Xetra)
MIX_KOST = 0.0035    # GOK: ~0,35% per trade (makelaar + beurstaks 0,12% + spread)
MIX_DREMPEL = 0.10   # tussentijds herschikken als een deel 10%-punt afwijkt


def slotkoers(symbool: str):
    """Laatste afgesloten dagkoers (datum, prijs) van Yahoo Finance.

    Yahoo vult de slotkoers van de laatste dagen soms pas laat in (leeg in de dagreeks).
    Daarom ook de 'laatste prijs' uit de metadata gebruiken als die van een afgesloten dag is.
    """
    import requests
    import pandas as pd
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbool}",
                     params={"range": "10d", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    meta = res["meta"]
    tz = meta.get("exchangeTimezoneName", "Europe/Amsterdam")
    s = pd.Series(res["indicators"]["quote"][0]["close"],
                  index=pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz)).dropna()
    s.index = s.index.normalize()
    nu = pd.Timestamp.now(tz=tz)
    vandaag = nu.normalize()
    # Een koers van vandaag is pas definitief na het slot (rond 17:40); neem dan de vorige.
    if len(s) and s.index[-1] == vandaag and nu.hour < 18:
        s = s.iloc[:-1]
    # Laatste handelsprijs uit de metadata: telt als slotkoers als die dag al gesloten is.
    if meta.get("regularMarketTime") and meta.get("regularMarketPrice"):
        t = pd.Timestamp(meta["regularMarketTime"], unit="s", tz="UTC").tz_convert(tz)
        if (t.normalize() < vandaag or nu.hour >= 18) and (not len(s) or t.normalize() > s.index[-1]):
            s.loc[t.normalize()] = float(meta["regularMarketPrice"])
    return str(s.index[-1].date()), float(s.iloc[-1])


def main():
    koersen = {naam: slotkoers(sym) for naam, (sym, _) in MIX.items()}
    p = {n: k[1] for n, k in koersen.items()}
    dag = max(k[0] for k in koersen.values())
    doel = {n: w for n, (_, w) in MIX.items()}

    st = json.load(open(STAAT)) if os.path.exists(STAAT) else \
        {"cash": config.START_BEDRAG, "coins": {}, "laatste_dag": None}
    if st["laatste_dag"] == dag:
        print(f"60/40-mix: koersdag {dag} al verwerkt.")
        return
    waarde = st["cash"] + sum(q * p[n] for n, q in st["coins"].items())
    deel = {n: st["coins"].get(n, 0) * p[n] / waarde for n in MIX}
    nieuw_jaar = st["laatste_dag"] is not None and st["laatste_dag"][:4] != dag[:4]
    te_ver = any(abs(deel[n] - doel[n]) > MIX_DREMPEL for n in MIX)
    trades = []
    if st["laatste_dag"] is None or nieuw_jaar or te_ver:
        # Eerst verkopen wat te veel is, dan kopen met de cash.
        for n in sorted(MIX, key=lambda n: deel[n] - doel[n], reverse=True):
            verschil = (doel[n] - deel[n]) * waarde
            if verschil < -1:
                q = -verschil / p[n]
                st["coins"][n] -= q
                st["cash"] += q * p[n] * (1 - MIX_KOST)
                trades.append(f"VERKOOP {n} {q:.4f} @ {p[n]:.2f}")
            elif verschil > 1:
                eur = min(verschil, st["cash"])
                q = eur * (1 - MIX_KOST) / p[n]
                st["coins"][n] = st["coins"].get(n, 0) + q
                st["cash"] -= eur
                trades.append(f"KOOP {n} {q:.4f} @ {p[n]:.2f}")
    acties = "; ".join(trades) or "niets"
    st.update(laatste_dag=dag, prijzen=p, doel=doel,
              bijgewerkt=datetime.now(timezone.utc).isoformat(timespec="seconds"),
              uitleg_signalen="Geen trendregel: vaste verdeling 60% aandelen, 40% goud. "
                              "Herschikt bij de eerste run van een nieuw jaar, of als een deel "
                              "meer dan 10%-punt afwijkt.")
    with open(STAAT, "w") as f:
        json.dump(st, f, indent=2)
    waarde = st["cash"] + sum(q * p[n] for n, q in st["coins"].items())
    nieuw_log = not os.path.exists(LOG)
    with open(LOG, "a") as f:
        if nieuw_log:
            f.write("tijd,dag,actie,prijzen,waarde\n")
        nu = datetime.now(timezone.utc).isoformat(timespec="seconds")
        f.write(f"{nu},{dag},{acties},{' '.join(f'{n}={v:.2f}' for n, v in p.items())},{waarde:.2f}\n")
    print(f"Dag {dag}  (60/40-mix)")
    for n in MIX:
        print(f"  {n}: koers {p[n]:,.2f}  bezit {st['coins'].get(n, 0) * p[n]:.2f}")
    print(f"  acties: {acties}")
    print(f"  totale waarde: {waarde:.2f}  (start {config.START_BEDRAG:.0f}, "
          f"{waarde / config.START_BEDRAG - 1:+.1%})")


if __name__ == "__main__":
    main()
