"""Backtest: hoe had de strategie het gedaan op historische dagkoersen, inclusief kosten?

Gebruik:  python backtest.py                  (sinds 2018, plus opsplitsing per periode)
          python backtest.py 2022-01-01       (vanaf een andere startdatum)
"""
from __future__ import annotations

import sys
import pandas as pd
import config
from data import historisch_alle
from portfolio import herbalanceer
from strategy import doelgewichten, doelgewichten_v3


def neem_winst(cash, coins, p, deel):
    """Neem `deel` van de winst boven het startbedrag op. Verkoopt elke coin in verhouding."""
    waarde = cash + sum(coins.get(c, 0) * p[c] for c in coins)
    winst = waarde - config.START_BEDRAG
    if winst <= 0 or deel <= 0:
        return cash, coins, 0.0
    fractie = winst * deel / waarde
    kost = config.FEE + config.SLIPPAGE
    opname = cash * fractie
    cash -= opname
    for c in list(coins):
        q = coins[c] * fractie
        coins[c] -= q
        opname += q * p[c] * (1 - kost)
    return cash, coins, opname


def simuleer(prijzen: pd.DataFrame, start: str, eind: str | None = None,
             winst_deel: float = 0.0, opnames: list | None = None, strategie=doelgewichten):
    """winst_deel: deel van de winst boven het startbedrag dat je elke maand opneemt (0..1)."""
    doel = strategie(prijzen)
    # Beslissing op basis van de slotkoers van gisteren, uitgevoerd op de koers van vandaag.
    doel = doel.shift(1)
    dagen = prijzen.loc[start:eind].index
    cash, coins, n_trades, waarden = config.START_BEDRAG, {}, 0, []
    for d in dagen:
        p = prijzen.loc[d].to_dict()
        cash, coins, trades = herbalanceer(cash, coins, p, doel.loc[d].fillna(0).to_dict())
        n_trades += len(trades)
        if winst_deel > 0 and (d + pd.Timedelta(days=1)).month != d.month:
            cash, coins, op = neem_winst(cash, coins, p, winst_deel)
            if opnames is not None and op > 0:
                opnames.append((d, op))
        waarden.append(cash + sum(q * p[c] for c, q in coins.items() if q))
    return pd.Series(waarden, index=dagen), n_trades


def kopen_en_houden(prijzen, start, eind=None):
    p = prijzen.loc[start:eind]
    rend = sum(w * p[c] / p[c].iloc[0] for c, w in config.COINS.items())
    return config.START_BEDRAG * rend * (1 - config.FEE)


def stats(eq):
    jaren = (eq.index[-1] - eq.index[0]).days / 365.25
    return (eq.iloc[-1],
            (eq.iloc[-1] / eq.iloc[0]) ** (1 / jaren) - 1,
            (eq / eq.cummax() - 1).min())


def regel(naam, eq, trades=None):
    e, j, dd = stats(eq)
    t = f"  trades {trades}" if trades is not None else ""
    return f"  {naam:<22} eind {e:7.0f}   {j:+5.0%}/jaar   grootste daling {dd:5.0%}{t}"


def rapport(start="2018-01-01", eind=None):
    prijzen = historisch_alle(config.COINS).dropna()
    eq, n = simuleer(prijzen, start, eind)
    bh = kopen_en_houden(prijzen, start, eind)
    print(f"\n{'/'.join(config.COINS)}  {eq.index[0].date()} -> {eq.index[-1].date()}"
          f"  start {config.START_BEDRAG:.0f}")
    print(regel("Bot (ensemble-trend)", eq, n))
    print(regel("Kopen en houden", bh))
    return eq, bh


def maandrapport(start="2018-01-01", winst_deel=config.WINST_OPNEMEN):
    prijzen = historisch_alle(config.COINS).dropna()
    eq, _ = simuleer(prijzen, start)
    m = eq.resample("ME").last().pct_change().dropna()
    print(f"\nMaanden sinds {start}: {len(m)}, waarvan met winst: {(m > 0).mean():.0%}")
    print(f"  beste maand {m.max():+.0%}, slechtste maand {m.min():+.0%}")
    ops = []
    eq2, _ = simuleer(prijzen, start, winst_deel=winst_deel, opnames=ops)
    totaal = sum(o for _, o in ops)
    print(f"\nElke maand {winst_deel:.0%} van de winst boven {config.START_BEDRAG:.0f} opnemen:")
    print(f"  opgenomen in {len(ops)} van de {len(m)} maanden, samen {totaal:.0f}")
    print(f"  waarde op het einde {eq2.iloc[-1]:.0f}  (totaal {totaal + eq2.iloc[-1]:.0f},"
          f" zonder opnemen {eq.iloc[-1]:.0f})")
    per_jaar = pd.Series({d: o for d, o in ops}).groupby(lambda d: d.year).sum()
    print("  opgenomen per jaar: " + ", ".join(f"{j}: {v:.0f}" for j, v in per_jaar.items()))


def vergelijk_v3():
    v2 = historisch_alle(config.COINS).dropna()
    v3 = historisch_alle(config.V3_COINS)
    for start, eind in [("2018-01-01", None), ("2018-01-01", "2021-12-31"), ("2022-01-01", None)]:
        e2, n2 = simuleer(v2, start, eind)
        e3, n3 = simuleer(v3, start, eind, strategie=doelgewichten_v3)
        print(f"\n{e2.index[0].date()} -> {e2.index[-1].date()}  start {config.START_BEDRAG:.0f}")
        print(regel("Versie 2 (BTC/ETH)", e2, n2))
        print(regel(f"Variant 3 (top {config.V3_AANTAL})", e3, n3))


if __name__ == "__main__":
    if "--v3" in sys.argv:
        vergelijk_v3()
        sys.exit()
    if "--maand" in sys.argv:
        maandrapport()
        sys.exit()
    if len(sys.argv) > 1:
        rapport(sys.argv[1])
    else:
        rapport("2018-01-01")
        rapport("2018-01-01", "2021-12-31")
        rapport("2022-01-01")
