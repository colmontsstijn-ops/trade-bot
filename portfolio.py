"""Gedeelde handelslogica voor backtest en paper trading, zodat beide precies hetzelfde doen."""
from __future__ import annotations

import config


def herbalanceer(cash: float, coins: dict, prijzen: dict, doel: dict):
    """Pas de portefeuille aan naar de doelgewichten. Geeft (cash, coins, trades) terug.

    Handelt per coin alleen als het verschil groter is dan HANDELS_DREMPEL,
    of als het doel 0 is en we nog iets hebben (dan alles verkopen).
    Eerst verkopen, dan kopen, zodat er cash is.
    """
    kost = config.FEE + config.SLIPPAGE
    # Coins zonder koers (nog niet genoteerd) overslaan.
    doel = {c: w for c, w in doel.items() if prijzen.get(c) == prijzen.get(c) and prijzen.get(c)}
    waarde = cash + sum(coins.get(c, 0.0) * prijzen[c] for c in doel)
    if waarde <= 0:
        return cash, coins, []
    coins = dict(coins)
    plan = {}
    for c, w in doel.items():
        huidig = coins.get(c, 0.0) * prijzen[c] / waarde
        if abs(w - huidig) > config.HANDELS_DREMPEL or (w == 0 and huidig > 0):
            plan[c] = (w - huidig) * waarde  # + kopen, - verkopen (in euro)
    trades = []
    for c, eur in sorted(plan.items(), key=lambda x: x[1]):
        if eur < 0:
            hoeveel = min(-eur / prijzen[c], coins.get(c, 0.0))
            coins[c] = coins.get(c, 0.0) - hoeveel
            cash += hoeveel * prijzen[c] * (1 - kost)
            trades.append((c, "VERKOOP", hoeveel, prijzen[c]))
        else:
            eur = min(eur, cash)
            if eur <= 0:
                continue
            hoeveel = eur * (1 - kost) / prijzen[c]
            coins[c] = coins.get(c, 0.0) + hoeveel
            cash -= eur
            trades.append((c, "KOOP", hoeveel, prijzen[c]))
    return cash, coins, trades
