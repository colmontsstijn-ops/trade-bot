"""Vaste inhoud van de pagina 'Plan' (beleggen als Belg). Stand: 27 december 2026.
Bron: het overzicht 'Correct beleggen als Belg: alle opties'. Cijfers kunnen veranderen."""

STAND = "27 december 2026"


def tabel(kop, rijen):
    th = "".join(f"<th>{k}</th>" for k in kop)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rijen)
    return f'<div class="tabelwrap"><table class="plan"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def a(tekst, url):
    return f'<a href="{url}" target="_blank" rel="noopener">{tekst}</a>'


def pagina():
    stappen = [
        ("Los dure schulden af.", "Een lening op afbetaling of kredietkaart kost bijna altijd meer dan een belegging veilig opbrengt."),
        ("Bouw een buffer van 3 tot 6 maanden uitgaven op.", "Op een spaarrekening met maandlimiet (nu tot 3,50%)."),
        ("Beleg elke maand een vast bedrag in één wereld-ETF.", "WEBN (<code>IE0003XJA0J9</code>) of SPDR ACWI IMI (<code>IE00B3YLTY66</code>). Alleen geld dat je minstens 10 jaar kan missen."),
        ("Overweeg pensioensparen als je belasting betaalt.", "30% terug op max. €1.050 per jaar; het geld zit vast tot je 60 bent."),
        ("Hou goud en crypto samen onder 10%, crypto alleen onder 5%.", "Je kan ze ook gewoon weglaten."),
        ("Verkoop niet als de beurs zakt.", "Een daling van een derde komt voor en hoort bij het plan. Kijk één keer per jaar of je verdeling nog klopt."),
    ]
    stap_html = "".join(f"<li><b>{t}</b> {u}</li>" for t, u in stappen)
    veilig = tabel(["Optie", "Netto per jaar", "Oordeel"], [
        ["Spaarrekening met maandlimiet", a("3,33–3,50%", "https://www.mijnkapitaal.be/spaarrekeningen/"), "Beste plek voor je buffer"],
        ["Gewone spaarrekening", "2,20–2,40%", "Voor een buffer die er al is"],
        ["Termijnrekening 1 jaar", "2,17–2,24%", "Groter bedrag, vaste datum"],
        ["Staatsbon (dec.)", a("2,07% (1j) · 2,87% (10j)", "https://www.test-aankoop.be/invest/beleggen/obligaties/artikels/staatsbons-december-2026-rendement-alternatieven"), "Op 1 jaar minder dan sparen"],
        ["Tak 21, 8 jaar", "± 2,95–3,24%", "Alleen als je het 8 jaar kan missen"],
        ["Geldmarktfonds", "± 1,6–1,8%", "Door belasting slechter dan sparen"],
    ])
    groei = tabel(["Optie", "10 jaar/jaar", "Grootste daling", "Oordeel"], [
        ["<b>Wereld-ETF (IWDA)</b>", "+12,0%", "−34%", "<b>Kern van je plan</b>"],
        ["ETF groeilanden", "+8,0%", "−33%", "Zit al in een wereld-ETF"],
        ["Nasdaq 100-ETF", "+19,1%", "−31%", "Eén sector; niet nodig"],
        ["Pensioenspaarfonds", "+4,9% + belastingvoordeel", "–", "Goede aanvulling"],
        ["Staatsobligaties euro", "−0,4%", "−22%", "Pas nuttig op 5–10 jaar"],
        ["Europees vastgoed", "+0,6%", "−50%", "Overslaan"],
        ["Goud", "+12,0%", "−30%", "Hooguit 5–10%"],
        ["Bitcoin", "+48,9% (maar +0,7% over 5 j)", "−83%", "Hooguit 5%"],
        ["Cardano (ADA)", "−38% over 5 j", "−98%", "Niet bijkopen"],
    ])
    belasting = tabel(["Belasting", "Tarief", "Wat het betekent"], [
        [a("Meerwaardebelasting", "https://www.argenta.be/nl/argenta-informeert/meerwaardebelasting.html"), "10% op winst", "Eerste €10.000 winst per jaar vrij; alleen winst sinds 31-12-2025"],
        ["Beurstaks", "0,12% (WEBN, SPDR ACWI IMI)", "Sommige ETF's 1,32%: check vóór aankoop"],
        ["Dividenden", "30%", "Kies een ETF die dividend herbelegt"],
        ["Spaarrente", "0% tot €1.020, daarna 15%", "Een gewone buffer blijft eronder"],
        [a("Crypto", "https://www.jubel.be/cryptomunten-en-fiscaliteit-in-2026-de-nieuwe-spelregels/"), "10% / 33% speculatie / 30% staking", "Vaak handelen kan als speculatie gelden"],
    ])
    verdeling = tabel(["Geld nodig over", "Verdeling"], [
        ["Minder dan 5 jaar", "100% spaar- of termijnrekening"],
        ["5 tot 10 jaar", "Ongeveer half sparen, half wereld-ETF"],
        ["Meer dan 10 jaar", "90–100% wereld-ETF, rest eventueel goud of crypto"],
    ])
    honderd = tabel(["Looptijd", "Ingelegd", "2%/jaar", "5%/jaar", "7%/jaar"], [
        ["10 jaar", "€12.000", "€13.300", "€15.500", "€17.200"],
        ["20 jaar", "€24.000", "€29.400", "€40.000", "€49.200"],
        ["30 jaar", "€36.000", "€48.800", "€78.100", "€110.200"],
    ])
    return f"""
<div class="blok held"><span class="k">Het advies in één zin</span>
<p style="margin:4px 0 0;font-size:16px">Eerst een buffer op een spaarrekening, daarna elke maand automatisch een vast bedrag
in één wereldwijde ETF. Crypto en de bots blijven een klein experiment ernaast.</p></div>
<div class="blok"><h2>Stappenplan</h2><ol class="crit">{stap_html}</ol>
<p class="voet">Waar kopen: Trade Republic rekent €0 voor een maandelijks spaarplan en houdt de beurstaks zelf in
({a("Test-Aankoop", "https://www.test-aankoop.be/invest/beleggen/etf/artikels/2026/09/trade-republic-belgie-beoordeling-kosten-fiscaliteit-beleggingen")}).
MeDirect rekent ook niets op ETF-orders. Of WEBN in die gratis plannen zit, is niet bevestigd: zoek op het ISIN-nummer.</p></div>
<div class="blok"><h2>Veilig: je inleg staat vast</h2>{veilig}</div>
<div class="blok"><h2>Groei: de waarde schommelt</h2>{groei}
<p class="voet">Zonder link: berekend met dagkoersen in euro (Yahoo) tot 24 december 2026, vóór belasting en kosten.</p></div>
<div class="blok"><h2>Belastingen in België</h2><p class="sub">Met een klein maandbedrag betaal je op een wereld-ETF voorlopig bijna alleen de beurstaks van 0,12%.</p>{belasting}</div>
<div class="blok"><h2>Welke verdeling past</h2><p class="sub">De termijn beslist, niet je gevoel over de markt.</p>{verdeling}</div>
<div class="blok"><h2>Wat €100 per maand kan worden</h2>{honderd}
<p class="voet">Na beurstaks en meerwaardebelasting, vóór inflatie. Reken eerder op 4–7% dan op de 12% van de voorbije tien jaar.</p></div>
<div class="blok"><h2>Wat je beter laat</h2><ul class="crit">
<li><b>Wachten op het juiste moment.</b> Meteen beleggen won in 68% van de gevallen van gespreid instappen (Vanguard).</li>
<li><b>Uitstappen bij een slechte trend.</b> Minder dalingen, maar ook altijd minder rendement (eigen test sinds 1972).</li>
<li><b>Rekenen op de bots als inkomen.</b> Eerste evaluatie op 31 maart 2027; tot dan geen echt geld.</li>
<li><b>Alles op crypto zetten.</b> Bitcoin bracht wie 5 jaar geleden kocht bijna niets op.</li></ul></div>
<p class="voet">Stand {STAND}. Algemene informatie, niet afgestemd op je leeftijd, inkomen of buffer. Rendementen uit het verleden zeggen weinig over de toekomst.
Belastingregels komen van banken en vakpagina's: vraag bij een groot bedrag een bevestiging.</p>"""
