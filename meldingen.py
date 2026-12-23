"""Stuurt meldingen naar je telefoon via de gratis app ntfy (alleen paper trading).

  python meldingen.py          nieuwe aankopen/verkopen en problemen melden
  python meldingen.py --week   weekoverzicht sturen
  python meldingen.py --fout   melden dat de run op GitHub mislukt is
  python meldingen.py --test   testmelding
Het onderwerp staat in config.NTFY_ONDERWERP.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime, timedelta

import requests

import config

HIER = os.path.dirname(os.path.abspath(__file__))
STAAT = os.path.join(HIER, "meldingen_staat.json")


def stuur(titel: str, tekst: str, tags: str = "chart_with_upwards_trend", prioriteit: int = 3):
    onderwerp = os.environ.get("NTFY_ONDERWERP") or getattr(config, "NTFY_ONDERWERP", "")
    if not onderwerp:
        print(f"(geen ntfy-onderwerp) {titel}: {tekst}")
        return
    try:
        r = requests.post("https://ntfy.sh/", timeout=15, json={
            "topic": onderwerp, "title": titel, "message": tekst,
            "tags": [tags], "priority": prioriteit,
            "click": "https://colmontsstijn-ops.github.io/trade-bot/"})
        r.raise_for_status()
        print(f"Melding verstuurd: {titel}")
    except Exception as e:
        print(f"Melding niet gelukt: {e}")


def logboeken():
    import dashboard
    for k, t, _, a in dashboard.VERSIES:
        yield k, t, os.path.join(HIER, f"paper_log{a}.csv")


def rijen(pad):
    if not os.path.exists(pad):
        return []
    with open(pad) as f:
        return list(csv.DictReader(f))


def is_trade(r):
    return r.get("actie") not in ("niets", "", None, "al gedraaid vandaag")


def nieuwe_trades():
    import dashboard
    st = json.load(open(STAAT)) if os.path.exists(STAAT) else {}
    eerste_keer = "gezien" not in st
    gezien = st.setdefault("gezien", {})
    for k, t, pad in logboeken():
        alle = rijen(pad)
        n = gezien.get(k, 0 if not eerste_keer else len(alle))
        for r in alle[n:]:
            if is_trade(r):
                regels = "\n".join(a.strip() for a in r["actie"].split(";"))
                stuur(f"{t}: trade (nep-geld)", f"{regels}\nWaarde nu: {dashboard.eur(float(r['waarde']))}",
                      tags="moneybag")
        gezien[k] = len(alle)
    # Problemen (bv. een bot die niet meer bijgewerkt wordt): hoogstens één keer per dag melden.
    import dashboard
    data = {k: dashboard.lees(a) for k, _, _, a in dashboard.VERSIES}
    s = dashboard.status(data)
    vandaag = datetime.now().strftime("%Y-%m-%d")
    if "let" in s and st.get("probleem_gemeld") != vandaag:
        import re
        stuur("Tradebot: let op", re.sub("<[^>]+>", "", s).replace("⚠️", "").strip(), tags="warning", prioriteit=4)
        st["probleem_gemeld"] = vandaag
    with open(STAAT, "w") as f:
        json.dump(st, f, indent=2)


def week():
    import dashboard
    data = {k: dashboard.lees(a) for k, _, _, a in dashboard.VERSIES}
    houden = dashboard.houden_waarden(data)
    grens = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    regels, totaal, n_trades = [], 0.0, 0
    stand = []
    for k, t, _, _ in dashboard.VERSIES:
        st, punten, alle = data[k]
        w = dashboard.waarde_van(st, punten)
        if w is None:
            continue
        totaal += w
        n_trades += sum(1 for r in alle if is_trade(r) and r["dag"] >= grens)
        stand.append((w, t, houden.get(k)))
    stand.sort(reverse=True)
    for w, t, h in stand:
        extra = f" (gewoon houden: {dashboard.eur(h)})" if h else ""
        regels.append(f"{t}: {dashboard.eur(w)}{extra}")
    start = config.START_BEDRAG * len(stand)
    tekst = (f"Totaal {dashboard.eur(totaal)} ({dashboard.pct(totaal / start - 1)}) · "
             f"{n_trades} trades deze week\n" + "\n".join(regels))
    stuur("Tradebot: weekoverzicht", tekst, tags="bar_chart")


if __name__ == "__main__":
    if "--week" in sys.argv:
        week()
    elif "--fout" in sys.argv:
        stuur("Tradebot: run mislukt", "De uurlijkse run op GitHub is mislukt. Ik kijk het na; "
              "details staan onder Actions in je repo.", tags="rotating_light", prioriteit=4)
    elif "--test" in sys.argv:
        stuur("Tradebot: het werkt!", "Vanaf nu krijg je hier een melding bij elke aankoop of verkoop "
              "van je nep-portefeuilles, en elke zondag een weekoverzicht.", tags="tada")
    else:
        nieuwe_trades()
