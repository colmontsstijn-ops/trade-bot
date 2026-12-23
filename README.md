# Crypto-tradingbot v2 (experiment)

**Paper trading: geen echt geld, geen API-sleutels, geen echte orders.**

## De strategie in het kort
1. **Trend volgen met 16 stemmen.** Per coin vergelijkt de bot 16 combinaties van een kort
   gemiddelde (5, 10, 20, 40 dagen) met een lang gemiddelde (50, 100, 150, 200 dagen).
   Zien 12 van de 16 een stijgende trend, dan zet hij 75% van het budget van die coin in.
   Zo hangt het resultaat niet af van één toevallig goede instelling.
2. **Minder inzetten als het wild wordt.** Schommelt een coin heftiger dan 60% per jaar,
   dan schaalt de bot terug. Dat halveerde ongeveer de grootste dalingen in de backtest.
3. **Spreiding.** 70% budget voor BTC, 30% voor ETH (ongeveer hun verhouding in marktwaarde).
4. **Kosten beperken.** Eén beslissing per dag, en alleen handelen als het verschil
   minstens 10%-punt is. Rekent met Bitvavo-kosten: 0,25% + 0,05% slippage per trade.

5. **Winst nemen.** Aan het einde van elke maand gaat 25% van de winst boven het
   startbedrag eruit (instelbaar via `WINST_OPNEMEN`). `python backtest.py --maand`
   toont wat dat in het verleden opleverde.

## Backtest (start 100, historische dagkoersen in USD)
| Periode | Bot | Grootste daling | Kopen en houden | Grootste daling |
|---|---|---|---|---|
| 2018 tot mei 2026 | 698 | -54% | 481 | -85% |
| 2018 tot 2021 | 395 | -54% | 386 | -85% |
| 2022 tot mei 2026 | 176 | -27% | 129 | -68% |

Let op: een backtest is geen belofte. De instellingen zijn gekozen met kennis van het verleden,
en in een lange zijwaartse markt verliest een trendvolger door valse signalen en kosten.

## Variant 3: elke week de sterkste coins (proef, naast versie 2)
Elke maandag kiest de bot uit 12 grote coins (BTC, ETH, XRP, BNB, ADA, DOGE, TRX, LINK, LTC,
BCH, XLM, DOT) de 3 die het sterkst gestegen zijn over 30 en 90 dagen en in een stijgende
trend zitten. Zelfde risicoregels als versie 2.

| Periode | Versie 2 | Variant 3 |
|---|---|---|
| 2018 tot mei 2026 | 698 (daling -54%, 227 trades) | 779 (daling -48%, 465 trades) |
| 2018 tot 2021 | 395 | 423 |
| 2022 tot mei 2026 | 176 | 182 |

Kanttekeningen: met andere instellingen (top 2 of 5, andere periodes) varieert variant 3
tussen ongeveer 550 en 950, dus het voordeel is niet stevig. De lijst coins is van vandaag,
en coins die intussen verdwenen zijn zitten er niet in; dat flatteert het resultaat.
SOL ontbreekt omdat de gratis dataset er geen koers van heeft.

```
python backtest.py --v3       # vergelijking
python paper.py --v3          # aparte nep-portefeuille (paper_staat_v3.json)
```

## Middelsnelle versie (proef, naast de andere twee)
Zoals versie 2, maar met kortere trends (3, 5, 10 tegen 20, 30, 50 dagen). Handelt vaker.
In de backtest deed hij het vanaf 2022 slechter (136 tegenover 176), maar hij laat sneller
zien wat er gebeurt. `python paper.py --snel` (eigen nep-portefeuille: paper_staat_snel.json).

## Uitbraak-versie (proef, sinds 12 dec 2026)
BTC en ETH, elk de helft van het budget. Negen varianten van de klassieke uitbraakregel
stemmen samen: kopen bij een nieuwe top van 20, 55 of 100 dagen, verkopen bij een nieuwe
bodem van 10, 20 of 50 dagen. Uit een eerlijk onderzoek met walk-forward-validatie kwam dit
als meest robuuste aanpak. `python paper.py --uitbraak` (eigen nep-portefeuille).

## MVRV-filter (proef, sinds 13 dec 2026)
BTC en ETH, elk de helft. In de markt als de MVRV (marktwaarde gedeeld door de gemiddelde
aankoopprijs van alle munten) boven zijn eigen gemiddelde van 30 tot 365 dagen ligt; zes
gemiddelden stemmen samen. Gegevens: gratis Coin Metrics community-API.
`python paper.py --mvrv`, testen van de bron: `python haal_mvrv.py`.

## Gebruiken
```
python backtest.py            # resultaten hierboven
python paper.py               # één keer per dag, liefst kort na 01:00 Belgische tijd
```
`paper.py` haalt de dagkoersen van Bitvavo (publiek, geen account nodig) en houdt de
nep-portefeuille bij in `paper_staat.json`. Elke run komt in `paper_log.csv`.

## Automatisch elke dag op je Mac
Eenmalig, in Terminal:
```
mv ~/Downloads/tradebot ~/tradebot      # macOS laat automatische taken niet in Downloads lezen
cd ~/tradebot
bash install_mac.sh
```
Daarna draait de bot elke dag om 08:00. Sliep je Mac op dat moment, dan draait hij zodra
hij wakker wordt. Hij controleert ook om de 3 uur of de run van vandaag al gebeurd is.
Twee keer op dezelfde dag doet niets. Wat er gebeurde staat in `run.log`.
Stoppen: `bash uninstall_mac.sh`.

## Dashboard
Open `dashboard.html` (dubbelklik, of `open ~/tradebot/dashboard.html`). Het toont beide
nep-portefeuilles: waarde per dag, wat de bot bezit, de laatste trades en opgenomen winst.
Het wordt na elke run vernieuwd. Herlaad de pagina om de nieuwste cijfers te zien.

## Bestanden
- `config.py`: alle instellingen (startbedrag, coins, kosten, risico)
- `strategy.py`: berekent per dag hoeveel % in elke coin hoort
- `portfolio.py`: koop- en verkooplogica, gedeeld door backtest en paper trading
- `dashboard.py`: maakt `dashboard.html`
- `run_daily.sh`, `install_mac.sh`, `uninstall_mac.sh`: de automatische dagelijkse run
- `data.py`: koersdata (Coin Metrics voor historie, Bitvavo/Binance voor live)

## 60/40-mix (proef, sinds 18 dec 2026)
Geen crypto en geen trendregel: 60% iShares Core MSCI World (IWDA, Amsterdam) en 40% Xetra-Gold
(4GLD, fysiek goud), beide in euro. Herschikt bij de eerste run van een nieuw jaar, of als een
deel meer dan 10%-punt afwijkt. Rekent 0,35% kosten per trade (makelaar, beurstaks 0,12%, spread).
Koersen: Yahoo Finance (publiek). `python mix.py` (eigen nep-portefeuille: paper_staat_mix.json).
Het onderzoek erachter staat in de map tradebot_etf.

## Elk kwartier (live.sh, sinds 23 dec 2026)
- live.py: koersen van nu op het dashboard (handelt niet).
- kansen.py: kansen-jager (paper). Koopt BTC/ETH in stappen na een daling van 10-40% onder de top van de
  laatste 10-90 uur, verkoopt na 10-30 uur. Backtest uurkoersen dec 2023 - dec 2026, 0,3% kosten:
  1000 -> 1145 (grootste daling -5%), terwijl BTC/ETH kopen en houden 892 gaf. 18% van de tijd in de markt.
  Let op: instellingen gekozen na eerder onderzoek op dezelfde data; in de berenmarkt van 2018 verloor
  kopen-na-crash op dagbasis fors.
