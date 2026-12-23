#!/bin/bash
# Wordt elk uur door GitHub Actions gestart (zie .github/workflows/tradebot.yml). Alleen paper trading.
cd "$(dirname "$0")" || exit 1
PY=python
UUR=$(date -u +%H)
echo "=== $(date -u '+%Y-%m-%d %H:%M') UTC ==="
# Kansen-jager: elk uur, handelt (op papier) alleen na een plotse grote daling.
$PY kansen.py || echo "Kansen-jager overgeslagen."
# Vast bedrag per week: koopt één keer per week (eerste run van de week), daarna niets.
$PY dca.py || echo "Vast per week overgeslagen."
# De dagelijkse bots: om 08:00, 11:00 en 14:00 Belgische tijd (2e en 3e keer = vangnet als de 1e faalt).
case "$UUR" in
  07|10|13)
    for opt in "" --v3 --snel --uitbraak --mvrv; do
      $PY paper.py $opt || echo "paper.py $opt overgeslagen."
    done
    $PY mix.py || echo "60/40-mix overgeslagen."
    ;;
esac
$PY live.py || echo "Live koersen overgeslagen."
$PY vergelijking.py || echo "Vergelijking overgeslagen."
$PY dashboard.py
# Meldingen op je telefoon (ntfy): nieuwe trades en problemen; zondag 18:00 een weekoverzicht.
$PY meldingen.py || echo "Meldingen overgeslagen."
if [ "$(date -u +%u)" = "7" ] && [ "$UUR" = "17" ]; then $PY meldingen.py --week; fi
mkdir -p docs && cp dashboard.html docs/inhoud.html
