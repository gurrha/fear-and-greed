# Market Mood – Fear & Greed Index (Marknadshumör)

Rädsla & girighet-index för **USA, Norden och Sverige**. Webbappen kan installeras på hemskärmen och fungerar offline. Den visar:

- dagens värde på en mätare, plus förra dagen, för en vecka, en månad och ett år sedan
- historik (1 mån–allt) och korrelation mot S&P 500, ett nordiskt sammanvägt index och OMXSPI
- alla sju underliggande indikatorer med grafer och förklaringar
- en prognos för de kommande tre handelsdagarna (fortsätter, står still eller vänder), med sannolikheter och hur ofta modellen träffat historiskt
- vad marknaden gjort den följande månaden förut, när indexet låg på samma nivå
- engelska och svenska, ljust och mörkt läge

Appen är fristående och har ingen koppling till CNN. Den hämtar inte CNN:s data och visar inte CNN:s siffra.

## Kom igång (cirka 10 minuter)

1. Skapa ett gratis konto på github.com om du inte har ett.
2. Skapa ett nytt **publikt** repository med namnet `fear-and-greed` och ladda upp alla filer från zip-filen (dra och släpp, inklusive mappen `.github`).
3. Gå till **Settings → Pages** och välj *Source: GitHub Actions*.
4. Gå till **Actions → Daily data update → Run workflow**. Efter några minuter ligger appen på `https://<ditt-användarnamn>.github.io/fear-and-greed/`.
5. Öppna adressen i Safari på iPhonen, tryck på **Dela → Lägg till på hemskärmen**.

Därefter uppdateras datan automatiskt varje vardag (efter nordisk och amerikansk stängning). Varje söndag kör revisionen och lägger en rapport som *issue* i repot. Vill du ha den på mejl slår du på *Watch* för repot.

## Så räknas indexet

Varje indikator jämförs med det senaste året: hur många standardavvikelser dagens värde ligger från ettårssnittet. En normalfördelning omvandlar det till 0–100. Indexet är snittet av de tillgängliga indikatorerna. Minst fyra av sju krävs.

| Indikator | USA | Norden / Sverige |
|---|---|---|
| Momentum | S&P 500 mot 125 dagars snitt | Nordiskt index / OMXSPI mot 125 dagars snitt |
| Kursstyrka | 50 stora bolag nära 52v-högsta minus nära 52v-lägsta | Samma, med 50 nordiska / 30 svenska bolag |
| Kursbredd | Volym i stigande minus fallande aktier (19 d) | Samma |
| Optioner | VIX / VIX3M (5 d snitt) | *Ersatt:* kronan (SEK, NOK) mot euro, eftersom fri nordisk optionsdata saknas |
| Volatilitet | VIX mot 50 dagars snitt | *Ersatt:* verklig volatilitet 20 d mot 50 d, eftersom fri nordisk VIX saknas |
| Säkra hamnar | Aktier minus TLT, 20 d | Aktier minus svensk 10-årig statsobligation (Riksbanken), 20 d |
| Skräpobligationer | ICE BofA US High Yield-spread (FRED) | ICE BofA Euro High Yield-spread (FRED) |

Norden räknar Sverige, Norge, Danmark, Finland och Island med lika vikt. Om ett land saknar data hoppas det över, och det syns under *Datastatus*.

**Prognosen** är en ridge-regression på indexets nivå och trend, indikatorernas riktning och marknadens avkastning. Den tränas om varje dag. Träffsäkerheten testas *walk-forward*, alltså bara med data som fanns vid varje tidpunkt, och visas i appen tillsammans med den bästa enkla regeln. När modellen inte slår regeln visar appen *Låg säkerhet*.

## Förtroende och kontroller

- `python -m pipeline.validate` stoppar publicering om något värde är orimligt, om datan är gammal, om för få indikatorer finns eller om den ser ut som testdata. Då ligger gårdagens version kvar och en *issue* skapas.
- S&P 500 i appen stäms av mot en oberoende källa (FRED, från S&P Dow Jones Indices) vid varje uppdatering.
- Veckorevisionen jämför också USA-indexet med CNN:s siffra, som en privat rimlighetskontroll i rapporten. CNN:s siffra visas aldrig i appen.
- Testerna (`pytest`) kontrollerar bland annat att inget använder framtida data (ingen *look-ahead*).

## Köra lokalt

```
pip install -r requirements.txt
python -m pipeline.build          # riktig data
python -m pipeline.build --demo   # testdata, tydligt märkt i appen
cd web && python -m http.server
```

## Vidare: riktig iPhone-app, widget och Apple Watch

Webbappen är grunden. Den riktiga appen (SwiftUI, WidgetKit och watchOS) läser samma `data/*.json`, så ingen beräkning behöver göras om. Det som krävs är ett Apple Developer-konto. Byggen kan göras med GitHub Actions på en macOS-maskin och skickas till TestFlight.

*Market Mood är endast information och inte investeringsrådgivning.*
