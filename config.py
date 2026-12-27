"""Instellingen voor de bot. Waarden met GOK zijn aannames die je nog kan aanpassen."""
from __future__ import annotations


START_BEDRAG = 1000.0       # startbedrag in euro (12 dec 2026)
FEE = 0.0025                # Bitvavo taker-fee bij klein volume (0,25%, gecheckt dec 2026)
SLIPPAGE = 0.0005           # GOK: 0,05% prijsverschil bij uitvoeren

# Welke coins, en welk deel van het geld elke coin maximaal krijgt.
COINS = {"BTC": 0.7, "ETH": 0.3}   # ongeveer hun verhouding in marktwaarde

# Strategie v2: "ensemble-trend".
# In plaats van één paar gemiddelden (bv. 20/100) stemmen 16 paren mee.
# Hoe meer paren een stijgende trend zien, hoe meer van het budget in die coin gaat.
# Zo hangt het resultaat niet af van één toevallig goede instelling.
SMA_KORT = [5, 10, 20, 40]
SMA_LANG = [50, 100, 150, 200]

# Risicobeheer: bij wilde koersschommelingen minder inzetten.
# 0.6 = mik op hoogstens 60% jaarlijkse beweeglijkheid per coin.
DOEL_VOLATILITEIT = 0.6
VOL_VENSTER = 30            # dagen

# Kosten beperken: alleen handelen als het gewenste gewicht minstens 10%-punt verschilt.
HANDELS_DREMPEL = 0.10

BITVAVO_MARKT = {c: f"{c}-EUR" for c in ["BTC", "ETH", "XRP", "BNB", "ADA", "DOGE", "TRX", "LINK", "LTC", "BCH", "XLM", "DOT"]}
BINANCE_SYMBOL = {c: f"{c}EUR" for c in BITVAVO_MARKT}

# Winst nemen: aan het einde van elke maand dit deel van de winst boven het startbedrag
# opnemen (0 = nooit, 1 = alles). Opgenomen geld doet niet meer mee.
WINST_OPNEMEN = 0.25

# ---- Variant 3: elke week de sterkste coins uit een bredere lijst (alleen paper) ----
# Gebruik: python backtest.py --v3   en   python paper.py --v3
V3_COINS = ["BTC", "ETH", "XRP", "BNB", "ADA", "DOGE", "TRX", "LINK", "LTC", "BCH", "XLM", "DOT"]
V3_AANTAL = 3               # zoveel coins tegelijk
V3_MOMENTUM = [30, 90]      # rangschik op gemiddelde stijging over 30 en 90 dagen
V3_MIN_HISTORIE = 200       # een coin moet minstens 200 dagen koersen hebben

# ---- Middelsnelle versie (alleen paper): zoals versie 2, maar kortere trends ----
# Gebruik: python paper.py --snel
SNEL_KORT = [3, 5, 10]
SNEL_LANG = [20, 30, 50]

# ---- Uitbraak-versie (alleen paper): python paper.py --uitbraak ----
UITBRAAK_COINS = {"BTC": 0.5, "ETH": 0.5}
UITBRAAK_IN = [20, 55, 100]     # kopen bij een nieuwe top van zoveel dagen
UITBRAAK_UIT = [10, 20, 50]     # verkopen bij een nieuwe bodem van zoveel dagen

# ---- MVRV-filter (alleen paper): python paper.py --mvrv ----
MVRV_COINS = {"BTC": 0.5, "ETH": 0.5}
MVRV_GEMIDDELDEN = [30, 50, 100, 150, 200, 365]   # dagen

# ---- Meldingen op je telefoon via de gratis app ntfy (https://ntfy.sh) ----
# Het onderwerp is geheim en staat NIET in de code: op GitHub zit het in de geheime
# instelling NTFY_ONDERWERP (Settings > Secrets and variables > Actions). Leeg = geen meldingen.
NTFY_ONDERWERP = ""

# ---- Vergelijking "gewoon kopen en houden" per bot ----
HOUDEN = {"v2": {"BTC": 0.7, "ETH": 0.3}, "snel": {"BTC": 0.7, "ETH": 0.3},
          "uitbraak": {"BTC": 0.5, "ETH": 0.5}, "mvrv": {"BTC": 0.5, "ETH": 0.5},
          "kansen": {"BTC": 0.5, "ETH": 0.5},
          "v3": {c: 1 / len(V3_COINS) for c in V3_COINS},
          "mix": {"IWDA": 0.6, "GOUD": 0.4}, "dca": {"BTC": 0.7, "ETH": 0.3},
          "etf": {"IWDA": 1.0}}
