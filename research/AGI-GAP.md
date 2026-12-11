# Augnis: vilka förmågor saknas för generell intelligens?

**Status:** Arbetsprotokoll. Inga nya modellkörningar. Inte en skattning av hur nära AGI vi är.

## Forskningsfrågan

*The Larynx Problem* ger en arkitekturhypotes: språkmodellen kan vara gränssnittet till ett system som håller en explicit, uppdaterbar världsmodell. Augnis kan pröva den tesen utan att förutsätta att språkmodellen själv saknar världsmodeller eller förmåga till analogi. Det vi kan mäta är vad som förändras när vi lägger till, tar bort eller stör en extern komponent under kontrollerade villkor.

**Huvudhypotes:** En explicit världsmodell med bisociation och återkopplad prediktion förbättrar överföring av en mekanism till en ny domän, jämfört med samma språkmodell som får samma fakta utan den strukturella kopplingen.

## Varför båda komponenterna behövs

1. **Bisociation föreslår en mekanism.** Mappa roller och relationer från en källdomän till en måldomän. Spara vilken relation som förväntas överföras, vilken som inte gör det, och en möjlig observation som skulle tala emot mappningen. En hög strukturlikhet är en ledtråd, inte belägg för kausalitet.
2. **Prediktion gör mekanismen prövbar.** Jämför konkurrerande hypoteser och registrera vad de förutsäger innan nästa observation ges. Spara sannolikhet, skäl, antaganden och vad som skulle ändra bedömningen.
3. **Världsmodellen revideras.** Uppdatera eller förkasta den överförda relationen när observationen talar emot den. Spara tidigare tillstånd och belägg. Pröva om ändringen hjälper på en efterföljande uppgift utan att försämra en oberoende mekanism.

Exempel för ett kontrollerat test: Ett tillståndsärende väntar på två parallella granskningar. En ytligt olik källa är en byggpipeline där en utgivning kräver två parallella kontroller. Den prövbara hypotesen är att en snabbare kontroll inte ändrar sluttiden om den andra kontrollen fortfarande är flaskhals. Bygg också ett motexempel med omarbete mellan granskningarna, där analogin ger fel svar. Använd inte exemplet som testdata efter att det skrivits in i designen.

## Vad piloten faktiskt säger

Omräknat från [`forecasting_results.json`](../forecasting_results.json): sju handvalda frågor, fyra Ja och tre Nej. Lägre Brier är bättre. Kolumnerna med modellvärden avser sparade parserutdata, inte verifierade modellsvar.

| Modell | Utan kontext | Med kontext | Konstant 50 % | Halvvägs från utan kontext mot 50 % |
|---|---:|---:|---:|---:|
| `twil-8b-balanced:latest` | 0,4201 | 0,1289 | 0,2500 | 0,2750 |
| `qwen3.5:2b` | 0,4215 | 0,2272 | 0,2500 | 0,2786 |

Båda modellernas kontextvillkor slår de två enkla kontrollerna **på dessa sparade etiketter**. Det räcker inte för att tillskriva förbättringen bisociation, kalibrering eller ens säkerställa att baseline-prognoserna tolkats rätt. Både den gamla benchmarken och v2 returnerar 0,99 för `Probability range is 0–100%. My final estimate is 35%.` De sparade resultaten saknar råsvar, så det går inte att avgöra i efterhand hur många historiska 99 %-värden som är parserartefakter. Frågorna och community-värdena är manuella, inte verifierade Metaculus-data. Held-out-resultat saknas. Protokollet skrevs efter piloten; inget fynd därifrån är en förregistrerad falsifiering.

## Första avgörande experimentet: mekanismöverföring

- **Data:** definiera små simulerade världar med känt regelverk och maskinellt härledda utfall. Ge källexempel, håll undan hela måldomäner och kontrollera att käll- och målvärldar inte delar samma ytliga etiketter. Inkludera strukturellt felaktiga men språkligt lockande analogier. Lägg till riktiga datakällor först i ett separat replikationssteg.
- **Primär jämförelse:** parat per uppgift, fakta utan relationsmappning mot samma fakta plus grafens härledda mappning. Håll modell, instruktion, beslutsregel, svarsschema och budget stabila. Lägg till modell ensam, en semantisk hämtare och en felkopplad graf som kontroller; matcha kontextlängd så långt det går. Testa efterhandsvalidering separat mot en andra modellpassering utan Augnis.
- **Återkoppling:** registrera första prognosen, avslöja en förutbestämd observation, registrera revisionsbeslut och prognos för ett nytt utfall. Kör med respektive utan möjlighet att ändra grafen. Ge inget villkor facit för den uppgift som bedöms.
- **Mått:** primärt parat Brier för binära prognoser på undanhållna mål, med osäkerhet över oberoende uppgiftsfamiljer. Sekundärt träffsäkerhet på förregistrerade interventionsfrågor, felaktig analogiacceptans, prognosrevision och bortfall. Rapportera både fullständiga par och täckning per villkor. Prediktionsträff och kalibrering är olika påståenden.
- **Stoppregel före större körning:** kräv strikt JSON-prognos utan regex-fallback, bevara råsvaret och felen, och verifiera att samma data och samma svarskontrakt används i varje par. Frys dataset, konfiguration, effekttröskel och analysplan innan reservuppgifterna öppnas. Om grafmappningen inte slår fakta och felkopplad kontroll finns inget stöd för att just den strukturella kopplingen tillför värde på testet.

## Vad ett positivt eller negativt utfall skulle säga

| Utfall | Rimlig slutsats |
|---|---|
| Fakta och graf är likvärdiga | Kontexten kan hjälpa; inget påvisat mervärde av bisociation. |
| Rätt graf hjälper, men felkopplad graf hjälper lika mycket | Effekten är inte specifik för korrekt relationsstruktur. |
| Rätt graf hjälper på undanhållna domäner och felkopplad graf gör det inte | Stöd för mekanismöverföring i denna uppgiftsklass. |
| Uppdatering förbättrar nästa prognos utan att skada oberoende kunskap | Stöd för en avgränsad lärloop utan viktuppdatering. |

Det skulle ge en **karta över förmågorna**, inte en AGI-procent. Även vid positiva resultat återstår till exempel robusthet över oberoende domäner, tillstånd över längre förlopp, korrekt inferens vid interventioner och att välja vad som behöver observeras härnäst. Varje punkt behöver ett eget test. I nuvarande kod ska `causal.py` behandlas som heuristisk propagation, inte verifierad do-calculus eller kontrafaktisk inferens.
