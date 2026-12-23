"""Paper trading: handelt met nep-geld op echte actuele Bitvavo-koersen.

Plaatst NOOIT echte orders en heeft geen API-sleutel nodig.
Draai dit één keer per dag (bv. elke ochtend):      python paper.py
Testen zonder internet (historische dataset):       python paper.py --offline
Variant 3 (sterkste coins), aparte nep-portefeuille: python paper.py --v3
Middelsnelle versie, aparte nep-portefeuille:        python paper.py --snel
Uitbraak-versie, aparte nep-portefeuille:            python paper.py --uitbraak
MVRV-filter, aparte nep-portefeuille:                python paper.py --mvrv
Opnieuw beginnen: verwijder paper_staat.json en paper_log.csv.
"""
from __future__ import annotations

import json
import warnings
import os
import sys
from datetime import datetime, timezone

warnings.filterwarnings("ignore", message=".*OpenSSL.*")  # onschuldige melding op macOS

import pandas as pd

import config
from portfolio import herbalanceer
from backtest import neem_winst
from strategy import (doelgewichten, doelgewichten_v3, doelgewichten_snel,
                      doelgewichten_uitbraak, doelgewichten_mvrv, trend_score)

HIER = os.path.dirname(os.path.abspath(__file__))
V3 = "--v3" in sys.argv     # variant 3 draait apart, met eigen nep-portefeuille
SNEL = "--snel" in sys.argv # middelsnelle versie, ook apart
UITBRAAK = "--uitbraak" in sys.argv  # uitbraak-versie, ook apart
MVRV = "--mvrv" in sys.argv          # MVRV-filter, ook apart
ACHTERVOEGSEL = ("_v3" if V3 else "_snel" if SNEL else "_uitbraak" if UITBRAAK
                 else "_mvrv" if MVRV else "")
KORT, LANG = (config.SNEL_KORT, config.SNEL_LANG) if SNEL else (config.SMA_KORT, config.SMA_LANG)
STAAT = os.path.join(HIER, f"paper_staat{ACHTERVOEGSEL}.json")
LOG = os.path.join(HIER, f"paper_log{ACHTERVOEGSEL}.csv")
COINS = (config.V3_COINS if V3 else list(config.UITBRAAK_COINS) if UITBRAAK
         else list(config.MVRV_COINS) if MVRV else list(config.COINS))
STRATEGIE = (doelgewichten_v3 if V3 else doelgewichten_snel if SNEL
             else doelgewichten_uitbraak if UITBRAAK else doelgewichten)
NAAM = ("variant 3" if V3 else "middelsnel" if SNEL
        else "uitbraak" if UITBRAAK else "MVRV-filter" if MVRV else "versie 2")


def laad():
    if os.path.exists(STAAT):
        with open(STAAT) as f:
            return json.load(f)
    return {"cash": config.START_BEDRAG, "coins": {}, "laatste_dag": None}


def log(dag, actie, p, waarde):
    nieuw = not os.path.exists(LOG)
    with open(LOG, "a") as f:
        if nieuw:
            f.write("tijd,dag,actie,prijzen,waarde\n")
        nu = datetime.now(timezone.utc).isoformat(timespec="seconds")
        pr = " ".join(f"{c}={v:.2f}" for c, v in p.items())
        f.write(f"{nu},{dag},{actie},{pr},{waarde:.2f}\n")


def melding(titel, tekst):
    """Toont een melding rechtsboven op de Mac (alleen op macOS, nooit bij --offline)."""
    if sys.platform != "darwin" or "--offline" in sys.argv:
        return
    import subprocess
    t = tekst.replace('"', "'")
    subprocess.run(["osascript", "-e", f'display notification "{t}" with title "{titel}" sound name "Glass"'],
                   check=False)


def main():
    if "--offline" in sys.argv:
        from data import historisch_alle
        prijzen = historisch_alle(COINS).iloc[-300:]
    else:
        from data import live_alle
        prijzen = live_alle(COINS)

    dag = str(prijzen.index[-1].date())
    p = prijzen.iloc[-1].to_dict()
    if MVRV:
        if "--offline" in sys.argv:
            from data import historisch_mvrv
            mv = historisch_mvrv()
        else:
            from data import live_mvrv
            mv = live_mvrv()
        if mv.index[-1] < prijzen.index[-1] - pd.Timedelta(days=3):
            sys.exit(f"MVRV-gegevens zijn te oud (laatste dag {mv.index[-1].date()}), vandaag niets gedaan.")
        doel = doelgewichten_mvrv(prijzen, mv).iloc[-1].to_dict()
    else:
        doel = STRATEGIE(prijzen).iloc[-1].to_dict()

    st = laad()
    if st["laatste_dag"] == dag:
        acties = "al gedraaid vandaag"
    else:
        st["cash"], st["coins"], trades = herbalanceer(st["cash"], st["coins"], p, doel)
        acties = "; ".join(f"{a} {c} {q:.6f} @ {pr:.2f}" for c, a, q, pr in trades) or "niets"
        # Nieuwe maand begonnen sinds de vorige run? Dan winst nemen.
        if st["laatste_dag"] and st["laatste_dag"][:7] != dag[:7]:
            st["cash"], st["coins"], op = neem_winst(st["cash"], st["coins"], p, config.WINST_OPNEMEN)
            if op > 0:
                st["opgenomen"] = st.get("opgenomen", 0.0) + op
                acties += f"; WINST OPGENOMEN {op:.2f}"
        st["laatste_dag"] = dag
        if trades:
            soorten = ", ".join(f"{a.lower()} {c}" for c, a, _, _ in trades)
            melding(f"Tradebot ({NAAM})", f"Nep-trade: {soorten}. Bekijk het dashboard.")
        with open(STAAT, "w") as f:
            json.dump(st, f, indent=2)

    waarde = st["cash"] + sum(q * p[c] for c, q in st["coins"].items() if q)
    if acties != "al gedraaid vandaag":   # dubbele runs niet in het logboek
        log(dag, acties, p, waarde)
        # Extra info voor het dashboard.
        st["doel"] = {c: round(w, 4) for c, w in doel.items() if w and w == w}
        # Hoeveel trendsignalen per coin op "stijgen" staan (voor het dashboard).
        if UITBRAAK or MVRV:
            budget = config.UITBRAAK_COINS if UITBRAAK else config.MVRV_COINS
            st["signalen_totaal"] = (len(config.UITBRAAK_IN) * len(config.UITBRAAK_UIT) if UITBRAAK
                                     else len(config.MVRV_GEMIDDELDEN))
            st["trend"] = {c: int(round(doel.get(c, 0) / budget[c]
                                        * st["signalen_totaal"])) for c in COINS}
        else:
            st["signalen_totaal"] = len(KORT) * len(LANG)
            st["trend"] = {c: int(round(trend_score(prijzen[c].dropna(), KORT, LANG).iloc[-1]
                                        * st["signalen_totaal"]))
                           for c in COINS if prijzen[c].notna().sum() > 0}
        st["prijzen"] = {c: v for c, v in p.items() if v == v}
        st["bijgewerkt"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(STAAT, "w") as f:
            json.dump(st, f, indent=2)
    print(f"Dag {dag}  ({NAAM})")
    for c in COINS:
        if not doel.get(c) and not st["coins"].get(c):
            continue
        houd = st["coins"].get(c, 0) * p[c]
        print(f"  {c}: koers {p[c]:,.2f}  doel {doel.get(c, 0):.0%}  nu {houd / waarde:.0%} ({houd:.2f})")
    print(f"  cash: {st['cash']:.2f}")
    print(f"  acties: {acties}")
    print(f"  totaal opgenomen winst: {st.get('opgenomen', 0.0):.2f}")
    print(f"  totale waarde: {waarde:.2f}  (start {config.START_BEDRAG:.0f}, "
          f"{waarde / config.START_BEDRAG - 1:+.1%})")


if __name__ == "__main__":
    main()
