"""Vast bedrag per week (alleen paper): elke week € 50 bijkopen, wat de markt ook doet.

Van de € 1.000 start wordt elke week € 50 gekocht (70% BTC, 30% ETH), tot het geld op is
(20 weken). Nooit verkopen. Zo zie je of gespreid instappen beter werkt dan wachten op een signaal.
Gebruik:  python dca.py      Opnieuw beginnen: verwijder paper_staat_dca.json en paper_log_dca.csv.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import config
from live import bitvavo_alle

HIER = os.path.dirname(os.path.abspath(__file__))
STAAT = os.path.join(HIER, "paper_staat_dca.json")
LOG = os.path.join(HIER, "paper_log_dca.csv")
PER_WEEK = 50.0
VERDELING = {"BTC": 0.7, "ETH": 0.3}


def main():
    st = json.load(open(STAAT)) if os.path.exists(STAAT) else \
        {"cash": config.START_BEDRAG, "coins": {}, "laatste_dag": None, "laatste_week": None}
    nu = datetime.now(timezone.utc)
    week = f"{nu.isocalendar()[0]}-W{nu.isocalendar()[1]:02d}"
    alle = bitvavo_alle()
    p = {c: alle[c] for c in VERDELING}
    kost = config.FEE + config.SLIPPAGE
    trades = []
    if st.get("laatste_week") != week and st["cash"] >= 1:
        bedrag = min(PER_WEEK, st["cash"])
        for c, w in VERDELING.items():
            q = bedrag * w * (1 - kost) / p[c]
            st["coins"][c] = st["coins"].get(c, 0.0) + q
            trades.append(f"KOOP {c} {q:.6f} @ {p[c]:.2f}")
        st["cash"] -= bedrag
        st["laatste_week"] = week
    dag = nu.strftime("%Y-%m-%d")
    waarde = st["cash"] + sum(q * p[c] for c, q in st["coins"].items())
    st.update(laatste_dag=dag, prijzen=p, doel=VERDELING,
              uitleg_signalen=f"Elke week € {PER_WEEK:.0f} bijkopen (70% BTC, 30% ETH). "
                              f"Nog € {st['cash']:.0f} over, genoeg voor {int(st['cash'] // PER_WEEK)} weken.")
    with open(STAAT, "w") as f:
        json.dump(st, f, indent=2)
    if trades:
        nieuw = not os.path.exists(LOG)
        with open(LOG, "a") as f:
            if nieuw:
                f.write("tijd,dag,actie,prijzen,waarde\n")
            pr = " ".join(f"{c}={v:.2f}" for c, v in p.items())
            f.write(f"{nu.isoformat(timespec='seconds')},{dag},{'; '.join(trades)},{pr},{waarde:.2f}\n")
    print(f"Vast bedrag {week}: {'; '.join(trades) or 'deze week al gekocht'} (waarde {waarde:.2f})")


if __name__ == "__main__":
    main()
