"""Maakt dashboard.html: een overzicht van beide nep-portefeuilles. Open het met een dubbelklik.

Wordt automatisch gemaakt na elke dagelijkse run. Zelf maken:  python dashboard.py
Alles staat in één bestand, zonder internet nodig.
"""
from __future__ import annotations

import csv
import html
import json
import os
from datetime import datetime, timedelta

import config

HIER = os.path.dirname(os.path.abspath(__file__))
UIT = os.path.join(HIER, "dashboard.html")
VERSIES = [("v2", "Versie 2", "BTC 70% / ETH 30%", ""),
           ("v3", "Variant 3", f"Elke week de {config.V3_AANTAL} sterkste coins", "_v3"),
           ("snel", "Middelsnel", "Als versie 2, maar kortere trends (3 tot 50 dagen)", "_snel"),
           ("uitbraak", "Uitbraak", "BTC/ETH kopen bij een nieuwe top, verkopen bij een nieuwe bodem",
            "_uitbraak"),
           ("mvrv", "MVRV-filter", "BTC/ETH in de markt als de MVRV boven zijn gemiddelde ligt", "_mvrv"),
           ("mix", "60/40-mix", "60% wereldwijde aandelen-ETF, 40% goud (koersen van Yahoo Finance)", "_mix"),
           ("kansen", "Kansen-jager", "Koopt BTC/ETH alleen na een plotse daling van 10% of meer (elk uur gecheckt)",
            "_kansen"),
           ("dca", "Vast per week", "Elke week € 50 bijkopen (70% BTC, 30% ETH), wat de markt ook doet", "_dca"),
           ("etf", "Wereld-ETF trend", "Wereldwijde aandelen (IWDA); stapt uit als de trend slecht wordt, en terug in als hij herstelt",
            "_etf")]


def live():
    """Koersen van nu (live.py, elk kwartier). Ouder dan 2 uur: niet gebruiken."""
    pad = os.path.join(HIER, "live_prijzen.json")
    try:
        d = json.load(open(pad))
        if (datetime.now() - datetime.strptime(d["tijd"], "%Y-%m-%d %H:%M")).total_seconds() < 7200:
            return d
    except (OSError, ValueError, KeyError):
        pass
    return {"tijd": None, "prijzen": {}}


LIVE = live()


def lees(achtervoegsel):
    staat_pad = os.path.join(HIER, f"paper_staat{achtervoegsel}.json")
    log_pad = os.path.join(HIER, f"paper_log{achtervoegsel}.csv")
    st = json.load(open(staat_pad)) if os.path.exists(staat_pad) else None
    rijen = []
    if os.path.exists(log_pad):
        with open(log_pad) as f:
            for r in csv.DictReader(f):
                if r.get("actie") == "al gedraaid vandaag":
                    continue
                try:
                    r["waarde"] = float(r["waarde"])
                except (ValueError, KeyError):
                    continue
                rijen.append(r)
    # Eén punt per dag (de laatste run van die dag).
    per_dag = {}
    for r in rijen:
        per_dag[r["dag"]] = r
    return st, [per_dag[d] for d in sorted(per_dag)], rijen


def eur(x, teken=False):
    s = f"{x:+,.2f}" if teken else f"{x:,.2f}"
    return "€ " + s.replace(",", " ").replace(".", ",").replace(" ", ".")


def pct(x):
    if abs(x) < 0.0005:
        return "0,0%"
    return f"{x:+.1%}".replace(".", ",")


def grafiek(reeksen):
    """SVG-lijngrafiek van de waarde per dag. reeksen: lijst (naam, kleurvar, [(dag, waarde)])."""
    alle = [p for _, _, pts in reeksen for p in pts]
    if not alle:
        return '<p class="leeg">Nog geen gegevens. Na de eerste dagelijkse run verschijnt hier de grafiek.</p>'
    dagen = sorted({d for d, _ in alle})
    if len(dagen) == 1:
        dagen = dagen * 2
    W, H, L, R, T, B = 760, 300, 56, 150, 16, 30
    vals = [v for _, v in alle] + [config.START_BEDRAG]
    lo, hi = min(vals), max(vals)
    marge = max((hi - lo) * 0.15, config.START_BEDRAG * 0.02)
    lo, hi = lo - marge, hi + marge
    xi = {d: i for i, d in enumerate(sorted(set(dagen)))}
    n = max(len(xi) - 1, 1)
    X = lambda d: L + (W - L - R) * xi[d] / n
    Y = lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo))
    out = [f'<svg viewBox="0 0 {W} {H}" class="grafiek" role="img" '
           f'aria-label="Waarde van de nep-portefeuilles per dag">']
    # raster en as
    for i in range(5):
        v = lo + (hi - lo) * i / 4
        y = Y(v)
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" class="raster"/>')
        out.append(f'<text x="{L - 8}" y="{y + 4:.1f}" class="as" text-anchor="end">{v:,.0f}</text>')
    ys = Y(config.START_BEDRAG)
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{ys:.1f}" y2="{ys:.1f}" class="start"/>')
    out.append(f'<text x="{L + 4}" y="{ys - 5:.1f}" class="as">start</text>')
    sd = sorted(xi)
    for d in {sd[0], sd[len(sd) // 2], sd[-1]}:
        out.append(f'<text x="{X(d):.1f}" y="{H - 8}" class="as" text-anchor="middle">{d[5:]}</text>')
    # lijnen + eindlabels
    eindes = []
    for naam, kleur, pts in reeksen:
        if not pts:
            continue
        pad = " ".join(f"{'M' if i == 0 else 'L'}{X(d):.1f},{Y(v):.1f}" for i, (d, v) in enumerate(pts))
        out.append(f'<path d="{pad}" class="lijn" style="stroke:var({kleur})"/>')
        d, v = pts[-1]
        out.append(f'<circle cx="{X(d):.1f}" cy="{Y(v):.1f}" r="4" class="punt" style="fill:var({kleur})"/>')
        eindes.append([Y(v), naam, v])
    eindes.sort()
    for i in range(1, len(eindes)):  # labels niet laten overlappen
        if eindes[i][0] - eindes[i - 1][0] < 16:
            eindes[i][0] = eindes[i - 1][0] + 16
    for y, naam, v in eindes:
        out.append(f'<text x="{W - R + 10}" y="{y + 4:.1f}" class="label">{html.escape(naam)} '
                   f'{v:,.0f}</text>')
    # hover-laag
    out.append(f'<line id="kruis" x1="0" x2="0" y1="{T}" y2="{H - B}" class="kruis"/>')
    out.append(f'<rect x="{L}" y="{T}" width="{W - L - R}" height="{H - T - B}" fill="transparent" '
               f'id="hover"/>')
    out.append("</svg>")
    data = {"x": [X(d) for d in sd], "dagen": sd,
            "reeksen": [{"naam": n_, "w": dict(p)} for n_, _, p in reeksen]}
    out.append(f"<script>const GRAF={json.dumps(data)};</script>")
    return "\n".join(out)


def signalen(st):
    if st.get("uitleg_signalen"):
        return f"<p class='voet'>{html.escape(st['uitleg_signalen'])}</p>"
    tr = st.get("trend")
    if not tr:
        return "<p class='leeg'>Verschijnt na de volgende run.</p>"
    tot = st.get("signalen_totaal", 16)
    rijen = "".join(
        f"<div class='sig'><span>{c}</span><span class='balk'><i style='width:{n / tot:.0%}'></i></span>"
        f"<span class='r'>{n}/{tot}</span></div>" for c, n in sorted(tr.items(), key=lambda x: -x[1]))
    uitleg = ("Alle signalen staan op dalen: de bot wacht in cash tot de trend keert."
              if max(tr.values()) == 0 else
              "Hoe meer signalen op stijgen, hoe meer de bot in die coin stopt.")
    return f"<div class='sigs'>{rijen}</div><p class='voet'>{uitleg}</p>"


def kaart(sleutel, titel, uitleg, st, punten, rijen):
    if st is None:
        return (f'<section class="kaart"><h2>{titel}</h2><p class="sub">{uitleg}</p>'
                f'<p class="leeg">Nog niet gestart.</p></section>')
    prijzen = dict(st.get("prijzen", {}))
    prijzen.update({c: v for c, v in LIVE["prijzen"].items() if c in st["coins"]})
    waarde = st["cash"] + sum(q * prijzen.get(c, 0) for c, q in st["coins"].items())
    if not prijzen and punten:
        waarde = punten[-1]["waarde"]
    opgenomen = st.get("opgenomen", 0.0)
    resultaat = waarde + opgenomen - config.START_BEDRAG
    klasse = "plus" if resultaat >= 0 else "min"
    posities = []
    for c, q in sorted(st["coins"].items(), key=lambda x: -x[1] * prijzen.get(x[0], 0)):
        if q * prijzen.get(c, 0) < 0.01:
            continue
        w = q * prijzen.get(c, 0)
        posities.append(f"<tr><td>{c}</td><td class='r'>{q:.6f}</td><td class='r'>{eur(w)}</td>"
                        f"<td class='r'>{w / waarde:.0%}</td>"
                        f"<td class='r'>{st.get('doel', {}).get(c, 0):.0%}</td></tr>")
    posities.append(f"<tr><td>Cash</td><td></td><td class='r'>{eur(st['cash'])}</td>"
                    f"<td class='r'>{st['cash'] / waarde:.0%}</td><td></td></tr>")
    trades = [r for r in rijen if r["actie"] not in ("niets", "")][-12:][::-1]
    trade_rijen = "".join(
        f"<tr><td>{r['dag']}</td><td>{html.escape(r['actie']).replace('; ', '<br>')}</td></tr>"
        for r in trades) or "<tr><td colspan=2 class='leeg'>Nog geen trades.</td></tr>"
    laatst = st.get("laatste_dag") or "-"
    koers_nu = f" · waarde met koersen van {LIVE['tijd'][11:]}" if LIVE["tijd"] and any(
        c in LIVE["prijzen"] for c, q in st["coins"].items() if q) else ""
    return f"""
<section class="kaart">
  <div class="kop"><span class="stip" style="background:var(--{sleutel})"></span><h2>{titel}</h2></div>
  <p class="sub">{uitleg}</p>
  <div class="cijfers">
    <div><span class="k">Waarde nu</span><span class="v">{eur(waarde)}</span></div>
    <div><span class="k">Resultaat</span><span class="v {klasse}">{eur(resultaat, True)}
      <small>{pct(resultaat / config.START_BEDRAG)}</small></span></div>
    <div><span class="k">Winst opgenomen</span><span class="v">{eur(opgenomen)}</span></div>
  </div>
  <h3>Wat de bot nu bezit</h3>
  <table><thead><tr><th>Coin</th><th class='r'>Aantal</th><th class='r'>Waarde</th>
    <th class='r'>Deel</th><th class='r'>Doel</th></tr></thead><tbody>{''.join(posities)}</tbody></table>
  <h3>Trendsignalen op stijgen</h3>
  {signalen(st)}
  <h3>Laatste trades</h3>
  <table class="trades"><tbody>{trade_rijen}</tbody></table>
  <p class="voet">Laatste beslissing (koersdag): {laatst}{koers_nu}</p>
</section>"""


CSS = """
nav.tabs{position:fixed;left:0;right:0;bottom:0;display:flex;background:var(--surface);border-top:1px solid var(--lijn);
padding:6px 0 calc(6px + env(safe-area-inset-bottom));z-index:10}
nav.tabs a{flex:1;text-align:center;text-decoration:none;color:var(--tekst2);font-size:12px;display:flex;flex-direction:column;align-items:center;gap:2px}
nav.tabs a span{font-size:20px}
.tabelwrap{overflow-x:auto;margin:0 -4px}table.plan{font-size:13px}table.plan td,table.plan th{padding:7px 4px;vertical-align:top}
table.plan td:first-child{font-weight:550}a{color:var(--v2)}code{font-size:12px}nav.tabs a.aan{color:var(--v2);font-weight:650}
body{padding-bottom:calc(70px + env(safe-area-inset-bottom))}
.voortgang{height:8px;background:var(--lijn);border-radius:4px;overflow:hidden;margin-top:10px}
.voortgang i{display:block;height:100%;background:var(--v2);border-radius:4px}
.crit{margin:8px 0 0;padding-left:20px;font-size:14px}.crit li{margin-bottom:6px}
.evrij{padding:12px 0;border-bottom:1px solid var(--lijn)}.evrij:last-child{border-bottom:0}
.evcijf{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}
.evcijf div{background:var(--bg);border-radius:10px;padding:8px 10px}.evrij .voet{margin-top:6px}
.status{border-radius:12px;padding:10px 14px;margin:14px 0;font-size:14px;font-weight:550}
.status.ok{background:color-mix(in srgb,var(--plus) 12%,var(--surface));color:var(--tekst)}
.status.let{background:color-mix(in srgb,var(--mvrv) 22%,var(--surface));color:var(--tekst)}
.held{display:flex;flex-direction:column;gap:2px}.held .groot{font-size:32px;font-weight:700;font-variant-numeric:tabular-nums}
.rij{display:grid;grid-template-columns:1fr 92px auto;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid var(--lijn)}
.rij:last-child{border-bottom:0}.naam{display:flex;flex-wrap:wrap;align-items:center;gap:0 8px;min-width:0}
.naam small{flex-basis:100%;color:var(--tekst2);font-size:12px;padding-left:18px}
.spark{width:92px;height:30px;display:block}.bedrag{font-weight:650;white-space:nowrap;font-variant-numeric:tabular-nums}
.bedrag small{display:block;font-size:12px;font-weight:500}
.item{display:grid;grid-template-columns:46px 10px 1fr;gap:8px;align-items:start;padding:8px 0;border-bottom:1px solid var(--lijn);font-size:14px}
.item:last-child{border-bottom:0}.item .stip{margin-top:6px}.dag{color:var(--tekst2);font-variant-numeric:tabular-nums}
.act{color:var(--tekst2);font-size:13px}
.wrij{display:grid;grid-template-columns:10px 1fr auto 96px;gap:8px;align-items:center;padding:6px 0;font-size:14px;border-bottom:1px solid var(--lijn)}
.wrij:last-child{border-bottom:0}.wrij .r{font-variant-numeric:tabular-nums}
details summary{cursor:pointer;list-style:none}details summary h2{display:inline}details summary::after{content:" ▾";color:var(--tekst2)}
details[open] .raster2{margin-top:14px}details .kaart{border:1px solid var(--lijn)}

:root{color-scheme:light;--bg:#f6f6f4;--surface:#fff;--tekst:#191919;--tekst2:#666;--lijn:#e6e6e3;
--v2:#257de0;--v3:#f47230;--snel:#00b894;--uitbraak:#6a4ce2;--mvrv:#f2a600;--mix:#c2185b;--kansen:#7a6a00;--dca:#9c27b0;--etf:#0b8457;--plus:#008a17;--min:#c73536}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#111;--surface:#191919;--tekst:#efefef;
--tekst2:#9c9c9c;--lijn:#2c2c2c;--v2:#338ced;--v3:#e76624;--snel:#00a888;--uitbraak:#9887ef;--mvrv:#d28e05;--mix:#e05a8e;--kansen:#b9a22a;--dca:#c56ad6;--etf:#3cb37f;--plus:#0aac23;--min:#eb6263}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tekst);
font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:calc(20px + env(safe-area-inset-top)) 14px 48px}
@media(min-width:700px){main{padding:28px 20px 48px}}
table{display:table}.kaart{overflow-x:auto}
header h1{font-size:26px;margin:0}header p{margin:4px 0 0;color:var(--tekst2)}
.banner{margin:16px 0 20px;padding:10px 14px;border-radius:10px;background:var(--surface);
border:1px solid var(--lijn);color:var(--tekst2);font-size:14px}
.blok{background:var(--surface);border:1px solid var(--lijn);border-radius:14px;padding:18px 20px;margin-bottom:20px}
.blok h2{margin:0 0 2px;font-size:17px}
.legende{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--tekst2);margin:4px 0 8px}
.legende span{white-space:nowrap}.legende span::before{content:"";display:inline-block;width:14px;height:3px;border-radius:2px;
margin-right:6px;vertical-align:middle;background:var(--c)}
.grafiek{width:100%;height:auto;display:block}
.raster{stroke:var(--lijn);stroke-width:1}.start{stroke:var(--tekst2);stroke-dasharray:4 4;stroke-width:1;opacity:.6}
.as{fill:var(--tekst2);font-size:11px}.label{fill:var(--tekst);font-size:12px;font-weight:600}
.lijn{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.punt{stroke:var(--surface);stroke-width:2}.kruis{stroke:var(--tekst2);stroke-width:1;opacity:0}
#tip{position:fixed;pointer-events:none;background:var(--surface);border:1px solid var(--lijn);
border-radius:8px;padding:6px 10px;font-size:13px;box-shadow:0 4px 14px rgba(0,0,0,.12);display:none}
.raster2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(460px,100%),1fr));gap:20px}
.kaart{background:var(--surface);border:1px solid var(--lijn);border-radius:14px;padding:18px 20px}
.kop{display:flex;align-items:center;gap:8px}.kop h2{margin:0;font-size:18px}
.stip{width:10px;height:10px;border-radius:50%}
.sub{margin:2px 0 14px;color:var(--tekst2);font-size:14px}
.cijfers{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:8px;margin-bottom:8px}
.cijfers div{background:var(--bg);border-radius:10px;padding:8px 10px;min-width:0}
.k{display:block;font-size:12px;color:var(--tekst2)}.v{display:block;font-size:16px;font-weight:650;white-space:nowrap}
.v small{display:block;font-size:12px;font-weight:500}.plus{color:var(--plus)}.min{color:var(--min)}
h3{font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--tekst2);margin:18px 0 6px}
table{width:100%;border-collapse:collapse;font-size:14px}
th{font-weight:500;color:var(--tekst2);text-align:left;font-size:12px}
td,th{padding:6px 4px;border-bottom:1px solid var(--lijn)}.r{text-align:right;font-variant-numeric:tabular-nums}
.trades td:first-child{white-space:nowrap;color:var(--tekst2);width:96px;vertical-align:top}
.leeg{color:var(--tekst2)}
.sigs{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:4px 16px;font-size:13px}
.sig{display:grid;grid-template-columns:44px 1fr 36px;align-items:center;gap:6px}
.balk{height:6px;background:var(--lijn);border-radius:3px;overflow:hidden}
.balk i{display:block;height:100%;background:var(--tekst2);border-radius:3px}.voet{font-size:12px;color:var(--tekst2);margin:12px 0 0}
"""

JS = """
(function(){if(typeof GRAF==='undefined')return;const svg=document.querySelector('.grafiek');
const hv=document.getElementById('hover'),kr=document.getElementById('kruis'),tip=document.getElementById('tip');
const fmt=v=>'€ '+v.toLocaleString('nl-BE',{minimumFractionDigits:2,maximumFractionDigits:2});
hv.addEventListener('mousemove',e=>{const pt=svg.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;
const p=pt.matrixTransform(svg.getScreenCTM().inverse());let b=0;
GRAF.x.forEach((x,i)=>{if(Math.abs(x-p.x)<Math.abs(GRAF.x[b]-p.x))b=i});
const d=GRAF.dagen[b];kr.setAttribute('x1',GRAF.x[b]);kr.setAttribute('x2',GRAF.x[b]);kr.style.opacity=.5;
tip.innerHTML='<b>'+d+'</b>'+GRAF.reeksen.filter(r=>r.w[d]!==undefined)
.map(r=>'<br>'+r.naam+': '+fmt(r.w[d])).join('');tip.style.display='block';
tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px'});
hv.addEventListener('mouseleave',()=>{tip.style.display='none';kr.style.opacity=0});})();
"""


def waarde_van(st, punten):
    """Waarde nu (met de koersen van nu als die er zijn)."""
    if st is None:
        return None
    prijzen = dict(st.get("prijzen", {}))
    prijzen.update({c: v for c, v in LIVE["prijzen"].items() if c in st["coins"]})
    if not prijzen and punten:
        return punten[-1]["waarde"]
    return st["cash"] + sum(q * prijzen.get(c, 0) for c, q in st["coins"].items())


def belegd(st, waarde):
    if not st or not waarde:
        return 0.0
    return max(0.0, 1 - st["cash"] / waarde)


def is_trade(r):
    return r.get("actie") not in ("niets", "", None, "al gedraaid vandaag")


def sparkline(pts, lo, hi, kleur):
    W, H = 120, 34
    if len(pts) < 2:
        pts = pts * 2 if pts else [config.START_BEDRAG] * 2
    X = lambda i: 2 + (W - 4) * i / (len(pts) - 1)
    Y = lambda v: 3 + (H - 6) * (1 - (v - lo) / (hi - lo))
    pad = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(pts))
    ys = Y(config.START_BEDRAG)
    return (f'<svg viewBox="0 0 {W} {H}" class="spark" aria-hidden="true">'
            f'<line x1="0" x2="{W}" y1="{ys:.1f}" y2="{ys:.1f}" class="start"/>'
            f'<path d="{pad}" class="lijn" style="stroke:var({kleur})"/>'
            f'<circle cx="{X(len(pts) - 1):.1f}" cy="{Y(pts[-1]):.1f}" r="3" class="punt" style="fill:var({kleur})"/></svg>')


def houden_waarden(data):
    """Wat elke bot waard was als je op zijn startdag gewoon had gekocht en gehouden."""
    pad = os.path.join(HIER, "houden_start.json")
    try:
        start = json.load(open(pad))
    except (OSError, ValueError):
        return {}
    nu = {}
    for st, _, _ in data.values():
        if st:
            nu.update(st.get("prijzen", {}))
    nu.update(LIVE["prijzen"])
    uit = {}
    for k, s in start.items():
        w = config.HOUDEN.get(k, {})
        try:
            uit[k] = config.START_BEDRAG * sum(g * nu[c] / s["prijzen"][c] for c, g in w.items())
        except (KeyError, ZeroDivisionError):
            pass
    return uit


def overzicht(data):
    rijen, reeksen = [], {}
    houden = houden_waarden(data)
    for k, t, u, _ in VERSIES:
        st, punten, alle = data[k]
        w = waarde_van(st, punten)
        if w is None:
            continue
        op = st.get("opgenomen", 0.0)
        res = w + op - config.START_BEDRAG
        pts = [r["waarde"] for r in punten][-30:] + [w]
        reeksen[k] = pts
        trades = [r for r in alle if is_trade(r)]
        laatste = ("laatste trade " + trades[-1]["dag"][8:10] + "-" + trades[-1]["dag"][5:7]) if trades else "nog geen trades"
        h = houden.get(k)
        if h is not None:
            beter = "beter" if w + op > h + 0.5 else ("slechter" if w + op < h - 0.5 else "gelijk")
            laatste += (f"<br>Gewoon houden: {eur(h)} ({pct(h / config.START_BEDRAG - 1)})"
                        f" · bot doet het <b class='{ {'beter': 'plus', 'slechter': 'min'}.get(beter, '') }'>{beter}</b>")
        rijen.append((res, k, t, w, pts, belegd(st, w), laatste))
    alle_w = [v for _, _, _, _, pts, _, _ in rijen for v in pts] + [config.START_BEDRAG]
    lo, hi = min(alle_w), max(alle_w)
    m = max((hi - lo) * 0.1, config.START_BEDRAG * 0.005)
    lo, hi = lo - m, hi + m
    rijen.sort(key=lambda r: -r[0])
    html_r = []
    for res, k, t, w, pts, inv, laatste in rijen:
        kl = "plus" if res > 0.005 else ("min" if res < -0.005 else "")
        html_r.append(
            f'<div class="rij"><div class="naam"><span class="stip" style="background:var(--{k})"></span>'
            f'<b>{t}</b><small>{inv:.0%} belegd · {laatste}</small></div>'
            f'{sparkline(pts, lo, hi, f"--{k}")}'
            f'<div class="r bedrag">{eur(w)}<small class="{kl}">{pct(res / config.START_BEDRAG)}</small></div></div>')
    totaal_start = config.START_BEDRAG * len(rijen)
    totaal = sum(r[0] for r in rijen) + totaal_start
    tres = totaal - totaal_start
    return totaal, tres, totaal_start, "".join(html_r)


def tijdlijn(data, dagen=14):
    grens = (datetime.now() - timedelta(days=dagen)).strftime("%Y-%m-%d")
    items = []
    for k, t, _, _ in VERSIES:
        for r in data[k][2]:
            if is_trade(r) and r["dag"] >= grens:
                items.append((r["tijd"][:16], r["dag"], k, t, r["actie"]))
    items.sort(reverse=True)
    if not items:
        return "<p class='leeg'>Geen aankopen of verkopen in de laatste twee weken.</p>"
    out = []
    for tijd, dag, k, t, actie in items[:20]:
        regels = "<br>".join(html.escape(a.strip()) for a in actie.split(";"))
        out.append(f'<div class="item"><span class="dag">{dag[8:10]}-{dag[5:7]}</span>'
                   f'<span class="stip" style="background:var(--{k})"></span>'
                   f'<div><b>{t}</b><br><span class="act">{regels}</span></div></div>')
    return "".join(out)


def markt(data):
    v2 = data["v2"][0] or {}
    kans = data["kansen"][0] or {}
    dag = v2.get("prijzen", {})
    regels = []
    for c in ("BTC", "ETH"):
        nu = LIVE["prijzen"].get(c) or dag.get(c)
        if not nu:
            continue
        ver = f' <small class="{"plus" if nu >= dag[c] else "min"}">{pct(nu / dag[c] - 1)} sinds slot</small>' \
            if dag.get(c) and LIVE["prijzen"].get(c) else ""
        regels.append(f"<div><span class='k'>{c}</span><span class='v'>{eur(nu)}{ver}</span></div>")
    tr = v2.get("trend", {})
    tot = v2.get("signalen_totaal", 16)
    if tr:
        op = sum(tr.values())
        trend = (f"Trend: {op} van {tot * len(tr)} signalen op stijgen. "
                 + ("De trendbots wachten in cash." if op == 0 else "De trendbots zitten (deels) in de markt."))
    else:
        trend = ""
    kanstekst = html.escape(kans.get("uitleg_signalen", ""))
    return (f'<div class="cijfers">{"".join(regels)}</div>'
            f'<p class="voet">{trend}</p><p class="voet">Kansen-jager: {kanstekst}</p>')


def weekoverzicht(data):
    """Wat er de laatste 7 dagen veranderde: per bot de winst of het verlies, en het aantal trades."""
    grens = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    regels, tot_nu, tot_toen, n_tr = [], 0.0, 0.0, 0
    for k, t, _, _ in VERSIES:
        st, punten, alle = data[k]
        w = waarde_van(st, punten)
        if w is None:
            continue
        oud = [r["waarde"] for r in punten if r["dag"] <= grens]
        toen = oud[-1] if oud else config.START_BEDRAG
        n = sum(1 for r in alle if is_trade(r) and r["dag"] >= grens)
        tot_nu, tot_toen, n_tr = tot_nu + w, tot_toen + toen, n_tr + n
        regels.append((w - toen, k, t, n))
    if not regels:
        return ""
    regels.sort(key=lambda r: -r[0])
    verschil = tot_nu - tot_toen
    kl = "plus" if verschil > 0.005 else ("min" if verschil < -0.005 else "")
    rij = lambda d, k, t, n: (
        f'<div class="wrij"><span class="stip" style="background:var(--{k})"></span><span>{t}</span>'
        f'<span class="r act">{n} trade{"s" if n != 1 else ""}</span>'
        f'<span class="r {"plus" if d > 0.005 else ("min" if d < -0.005 else "")}">{eur(d, True)}</span></div>')
    return (f'<div class="blok"><h2>Deze week</h2><p class="sub">Laatste 7 dagen: samen '
            f'<b class="{kl}">{eur(verschil, True)}</b> · {n_tr} trade{"s" if n_tr != 1 else ""}</p>'
            + "".join(rij(*r) for r in regels) + "</div>")


def status(data):
    vandaag = datetime.now().date()
    problemen = []
    for k, t, _, _ in VERSIES:
        st = data[k][0]
        if not st or not st.get("laatste_dag"):
            problemen.append(f"{t} is nog niet gestart")
            continue
        oud = (vandaag - datetime.strptime(st["laatste_dag"][:10], "%Y-%m-%d").date()).days
        if oud > (4 if k in ("mix", "etf") else 2):
            problemen.append(f"{t} niet bijgewerkt sinds {st['laatste_dag']}")
    if not LIVE["tijd"]:
        problemen.append("geen koersen van het laatste uur")
    if problemen:
        return '<div class="status let">⚠️ ' + html.escape("; ".join(problemen)) + "</div>"
    return ('<div class="status ok">✓ Alles draait · koersen van ' + LIVE["tijd"][11:]
            + " · volgende controle binnen het uur</div>")


VERS_JS = """
// Altijd de nieuwste versie laden (de iPhone-app houdt anders een oude kopie vast).
const T0 = Date.now();
function vers() {
  if (location.protocol.startsWith('http')) {
    const f = (location.pathname.match(/[^/]*$/)[0] || 'inhoud.html');
    location.replace(f + '?t=' + Date.now());
  } else { location.reload(); }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - T0 > 60000) vers(); });
setTimeout(vers, 300000);
document.querySelectorAll('nav.tabs a').forEach(a => a.addEventListener('click', e => {
  if (location.protocol.startsWith('http')) { e.preventDefault(); location.href = a.getAttribute('href') + '?t=' + Date.now(); }
}));
"""


EVALUATIE_DATUM = "2027-03-31"
EVAL_UIT = os.path.join(HIER, "evaluatie.html")
PLAN_UIT = os.path.join(HIER, "plan.html")


def kop():
    return f"""<!DOCTYPE html><html lang="nl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Tradebot</title>
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Tradebot"><meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="theme-color" content="#f6f6f4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#111111" media="(prefers-color-scheme: dark)">
<link rel="apple-touch-icon" href="icoon.png"><link rel="icon" href="icoon.png"><link rel="manifest" href="manifest.json">
<style>{CSS}</style></head><body>"""


def menu(actief):
    items = [("inhoud.html", "Overzicht", "📊"), ("evaluatie.html", "Evaluatie", "🎯"), ("plan.html", "Plan", "💶")]
    return '<nav class="tabs">' + "".join(
        f'<a href="{h}" class="{"aan" if h == actief else ""}"><span>{i}</span>{t}</a>' for h, t, i in items) + "</nav>"


def max_daling(waarden):
    top, dd = waarden[0] if waarden else 0, 0.0
    for w in waarden:
        top = max(top, w)
        if top:
            dd = min(dd, w / top - 1)
    return dd


def evaluatie(data):
    vandaag = datetime.now().date()
    doel = datetime.strptime(EVALUATIE_DATUM, "%Y-%m-%d").date()
    eerste = datetime.strptime("2026-12-08", "%Y-%m-%d").date()
    nog = (doel - vandaag).days
    voortgang = min(1, max(0, (vandaag - eerste).days / (doel - eerste).days))
    houden = houden_waarden(data)
    # Wat deed de markt sinds de start (BTC uit het logboek van versie 2)?
    btc = []
    for r in data["v2"][2]:
        for x in str(r.get("prijzen", "")).split():
            if x.startswith("BTC="):
                btc.append(float(x[4:]))
    if LIVE["prijzen"].get("BTC"):
        btc.append(LIVE["prijzen"]["BTC"])
    markt = ""
    if len(btc) > 1:
        hoog, laag, nu_ = max(btc) / btc[0] - 1, min(btc) / btc[0] - 1, btc[-1] / btc[0] - 1
        stijg = "✓" if hoog >= 0.15 else "○"
        daal = "✓" if laag <= -0.15 else "○"
        markt = (f'<div class="blok"><h2>Wat de markt al deed</h2><p class="sub">BTC sinds de start op 8 december</p>'
                 f'<div class="cijfers"><div><span class="k">Nu</span><span class="v">{pct(nu_)}</span></div>'
                 f'<div><span class="k">Hoogste</span><span class="v">{pct(hoog)}</span></div>'
                 f'<div><span class="k">Laagste</span><span class="v">{pct(laag)}</span></div></div>'
                 f'<p class="voet">{stijg} Een stijging van 15% of meer meegemaakt<br>{daal} Een daling van 15% of meer '
                 f'meegemaakt<br>Pas als de bots allebei gezien hebben, zegt de vergelijking echt iets.</p></div>')
    rijen = []
    for k, t, _, _ in VERSIES:
        st, punten, alle = data[k]
        w = waarde_van(st, punten)
        if w is None or not alle:
            continue
        start = datetime.strptime(alle[0]["dag"][:10], "%Y-%m-%d").date()
        dagen = (vandaag - start).days
        res = (w + st.get("opgenomen", 0.0)) / config.START_BEDRAG - 1
        h = houden.get(k)
        hres = h / config.START_BEDRAG - 1 if h else None
        dd = max_daling([r["waarde"] for r in punten] + [w])
        hdd = None
        n_tr = sum(1 for r in alle if is_trade(r))
        gemist = ""
        if k in ("v2", "v3", "snel", "uitbraak", "mvrv"):
            dagen_log = {r["dag"][:10] for r in alle}
            verwacht = (vandaag - start).days - 1
            mis = max(0, verwacht - len(dagen_log))
            gemist = "✓ geen dag gemist" if mis == 0 else f"⚠️ {mis} dag{'en' if mis != 1 else ''} gemist"
        verschil = res - hres if hres is not None else None
        rijen.append((verschil if verschil is not None else -9, k, t, dagen, res, hres, dd, n_tr, gemist))
    rijen.sort(key=lambda r: -r[0])
    html_r = []
    for verschil, k, t, dagen, res, hres, dd, n_tr, gemist in rijen:
        vtekst = "" if hres is None else (
            f'<span class="{"plus" if verschil > 0.0005 else ("min" if verschil < -0.0005 else "")}">'
            f'{"+" if verschil >= 0 else "−"}{f"{abs(verschil) * 100:.1f}".replace(".", ",")}%-punt</span> t.o.v. gewoon houden ({pct(hres)})')
        html_r.append(
            f'<div class="evrij"><div class="naam"><span class="stip" style="background:var(--{k})"></span><b>{t}</b>'
            f'<small>{dagen} dagen · {n_tr} trade{"s" if n_tr != 1 else ""}{" · " + gemist if gemist else ""}</small></div>'
            f'<div class="evcijf"><div><span class="k">Resultaat</span><span class="v">{pct(res)}</span></div>'
            f'<div><span class="k">Grootste daling</span><span class="v">{pct(dd) if dd < -0.0005 else "0,0%"}</span></div></div>'
            f'<p class="voet">{vtekst}</p></div>')
    return f"""
<div class="blok held"><span class="k">Eerste evaluatie</span><span class="groot">31 maart 2027</span>
<span>{"nog " + str(nog) + " dagen" if nog > 0 else "het is zover"}</span>
<div class="voortgang"><i style="width:{voortgang:.0%}"></i></div></div>
<div class="blok"><h2>Waar we dan op letten</h2><ol class="crit">
<li><b>Betrouwbaar?</b> Draaide de bot elke dag, zonder gaten of fouten?</li>
<li><b>Beter dan gewoon houden?</b> Meer rendement, of hetzelfde met een kleinere daling onderweg.</li>
<li><b>Zoals in de test?</b> Gedraagt hij zich zoals de backtest voorspelde, in een stijgende én een dalende markt?</li>
<li><b>Genoeg gezien?</b> Te weinig trades of een markt die alleen in één richting ging, zegt nog niets.</li>
</ol><p class="voet">Na de evaluatie houden we de 2 à 3 beste bots, en stoppen we de rest. Echt geld komt pas daarna, en alleen als jij dat wil.</p></div>
{markt}
<div class="blok"><h2>Voorlopige stand</h2><p class="sub">Gesorteerd op verschil met gewoon houden. Na enkele weken is dit vooral toeval.</p>
{"".join(html_r)}</div>"""


def main():
    data = {k: lees(a) for k, _, _, a in VERSIES}
    kaarten = "".join(kaart(k, t, u, data[k][0], data[k][1], data[k][2]) for k, t, u, _ in VERSIES)
    nu = datetime.now().strftime("%d-%m %H:%M")
    totaal, tres, tstart, rijen = overzicht(data)
    kl = "plus" if tres > 0.005 else ("min" if tres < -0.005 else "")
    pagina = kop() + f"""<main>
<header><h1>Tradebot</h1><p>Nep-geld op echte koersen · bijgewerkt {nu}</p></header>
{status(data)}
<div class="blok held"><span class="k">Alle {len(VERSIES)} bots samen</span>
<span class="groot">{eur(totaal)}</span>
<span class="{kl}">{eur(tres, True)} ({pct(tres / tstart)}) sinds de start met {eur(tstart)}</span></div>
{weekoverzicht(data)}
<div class="blok"><h2>Stand per bot</h2><p class="sub">Waarde nu en verloop van de laatste 30 dagen (stippellijn = start {eur(config.START_BEDRAG)})</p>
{rijen}</div>
<div class="blok"><h2>Markt nu</h2>{markt(data)}</div>
<div class="blok"><h2>Aankopen en verkopen</h2><p class="sub">Laatste twee weken, nieuwste eerst</p>{tijdlijn(data)}</div>
<details class="blok"><summary><h2>Details per bot</h2></summary><div class="raster2">{kaarten}</div></details>
<p class="voet">Paper trading: er worden geen echte orders geplaatst. Crypto via Bitvavo, 60/40-mix via Yahoo Finance.</p>
</main>{menu("inhoud.html")}<script>{VERS_JS}</script></body></html>"""
    with open(UIT, "w", encoding="utf-8") as f:
        f.write(pagina)
    ev = kop() + f"""<main>
<header><h1>Evaluatie</h1><p>Wanneer en hoe we kiezen · bijgewerkt {nu}</p></header>
{evaluatie(data)}
</main>{menu("evaluatie.html")}<script>{VERS_JS}</script></body></html>"""
    with open(EVAL_UIT, "w", encoding="utf-8") as f:
        f.write(ev)
    import plan_inhoud
    pl = kop() + f"""<main>
<header><h1>Plan</h1><p>Correct beleggen als Belg · stand {plan_inhoud.STAND}</p></header>
{plan_inhoud.pagina()}
</main>{menu("plan.html")}<script>{VERS_JS}</script></body></html>"""
    with open(PLAN_UIT, "w", encoding="utf-8") as f:
        f.write(pl)
    print(f"Dashboard gemaakt: {UIT}")


if __name__ == "__main__":
    main()
