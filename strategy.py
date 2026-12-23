"""De strategie: berekent alleen gewenste gewichten, plaatst geen orders."""
from __future__ import annotations

import numpy as np
import pandas as pd
import config


def trend_score(prijs: pd.Series, kort=None, lang_=None) -> pd.Series:
    """Deel (0..1) van de SMA-paren dat een stijgende trend ziet."""
    stemmen = []
    for k in kort or config.SMA_KORT:
        for l in lang_ or config.SMA_LANG:
            lang = prijs.rolling(l).mean()
            stem = (prijs.rolling(k).mean() > lang).astype(float).where(lang.notna(), 0.0)
            stemmen.append(stem)
    return sum(stemmen) / len(stemmen)


def doelgewichten(prijzen: pd.DataFrame, kort=None, lang_=None) -> pd.DataFrame:
    """Gewenst deel van de portefeuille per coin, per dag. De rest staat in cash."""
    uit = {}
    for coin, budget in config.COINS.items():
        p = prijzen[coin]
        vol = p.pct_change().rolling(config.VOL_VENSTER).std() * np.sqrt(365)
        schaal = (config.DOEL_VOLATILITEIT / vol).clip(upper=1.0).fillna(0.0)
        uit[coin] = budget * trend_score(p, kort, lang_) * schaal
    return pd.DataFrame(uit)


def doelgewichten_v3(prijzen: pd.DataFrame) -> pd.DataFrame:
    """Variant 3: elke maandag de V3_AANTAL sterkste coins die in een stijgende trend zitten.

    Per gekozen coin: (1 / V3_AANTAL) x trendscore x volatiliteitsschaal, zoals in versie 2.
    """
    ts = pd.DataFrame({c: trend_score(prijzen[c].dropna()).reindex(prijzen.index)
                       for c in prijzen})
    rend = prijzen.pct_change(fill_method=None)
    vol = rend.rolling(config.VOL_VENSTER).std() * np.sqrt(365)
    schaal = (config.DOEL_VOLATILITEIT / vol).clip(upper=1.0)
    mom = sum(prijzen.pct_change(l, fill_method=None) for l in config.V3_MOMENTUM)
    mom = mom / len(config.V3_MOMENTUM)
    genoeg = prijzen.notna().rolling(config.V3_MIN_HISTORIE).sum() >= config.V3_MIN_HISTORIE
    mom = mom.where(genoeg & (ts > 0.5))
    gekozen = (mom.rank(axis=1, ascending=False) <= config.V3_AANTAL).astype(float)
    w = (gekozen * ts * schaal / config.V3_AANTAL).fillna(0.0)
    w.loc[w.index.dayofweek != 0] = np.nan   # alleen op maandag beslissen
    return w.ffill().fillna(0.0)


def doelgewichten_snel(prijzen: pd.DataFrame) -> pd.DataFrame:
    """Middelsnelle versie: zoals versie 2, maar met kortere trends (SNEL_KORT / SNEL_LANG)."""
    return doelgewichten(prijzen, config.SNEL_KORT, config.SNEL_LANG)


def doelgewichten_uitbraak(prijzen: pd.DataFrame) -> pd.DataFrame:
    """Uitbraak-versie (Donchian, zoals de bekende "turtle"-regels), 9 varianten die samen stemmen.

    Koop een deel als de koers boven het hoogste punt van de laatste N dagen uitbreekt,
    verkoop dat deel als hij onder het laagste punt van de laatste M dagen zakt.
    """
    uit = {}
    for coin, budget in config.UITBRAAK_COINS.items():
        p = prijzen[coin]
        stemmen = []
        for n in config.UITBRAAK_IN:
            for m in config.UITBRAAK_UIT:
                hoog = p.rolling(n).max().shift(1)
                laag = p.rolling(m).min().shift(1)
                pos = pd.Series(np.nan, index=p.index)
                pos[p < laag] = 0.0
                pos[p > hoog] = 1.0
                stemmen.append(pos.ffill().fillna(0.0))
        uit[coin] = budget * sum(stemmen) / len(stemmen)
    return pd.DataFrame(uit)


def doelgewichten_mvrv(prijzen: pd.DataFrame, mvrv: pd.DataFrame) -> pd.DataFrame:
    """MVRV-filter: in de markt als de MVRV boven zijn eigen gemiddelde ligt. 6 gemiddelden stemmen samen.

    MVRV = marktwaarde / gerealiseerde waarde (de gemiddelde prijs waarop alle munten laatst bewogen).
    """
    uit = {}
    for coin, budget in config.MVRV_COINS.items():
        m = mvrv[coin].reindex(prijzen.index).ffill()
        stemmen = [(m > m.rolling(L).mean()).astype(float).where(m.rolling(L).mean().notna(), 0.0)
                   for L in config.MVRV_GEMIDDELDEN]
        uit[coin] = budget * sum(stemmen) / len(stemmen)
    return pd.DataFrame(uit)
