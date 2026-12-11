# Evidensstyrd revision och växande kunskap

**Status:** Arkitekturhypotes. Ett avgränsat syntetiskt revisionstest är genomfört, se [resultat v1](REVISION-TEST-RESULT.md). Verifiering mot verkliga källor och nya härledningar är inte testade. Inte förregistrerat.

## Princip

Bisociation får föreslå en relation eller mekanism som inte finns i grafen. Prediktion gör hypotesen prövbar genom att förutsäga en observation som skiljer den från alternativet. Ett modellsvar, en analogi eller en andra modells instämmande räcker inte för att ändra kunskapsläget. En ändring som ska påverka framtida slutsatser måste vila på underlag som är oberoende av förslaget: till exempel en primärkälla, en mätning, ett loggspår eller ett reproducerbart test.

**Vid en relevant konflikt:** pausa den slutsats som beror på den omtvistade relationen. Kontrollera först att påståendena har samma referent, mått, giltighetstid och villkor. Hämta sedan belägg utanför den föreslående modellens svarskedja. Utan tillräckligt underlag förblir påståendet omtvistat; obesläktade uppgifter får fortsätta. Gör inte en avsaknad av belägg till ett motbevis.

## Vad katalogen sparar

| Typ | Innehåll | Får göra |
|---|---|---|
| Observation | Påstående, originalkälla eller spårbar loggreferens, observationstid, giltighetstid, omfattning och eventuell osäkerhet | Uppdatera sakläget efter verifiering inom sitt giltighetsområde |
| Hypotes | Föreslagen relation eller analogi, alternativ, testbar prediktion och brytvillkor | Styra vilken observation som efterfrågas; inte skrivas som ett faktum |
| Härledning | Slutsats, beroenden, regel eller beräkning och antaganden | Användas villkorligt så länge ingångar och antaganden gäller |
| Revision | Föregående och ny version, beslut, evidenslänkar och vilka slutsatser som påverkas | Göra ändringen granskningsbar och möjlig att återkalla |

Spara historiken i stället för att skriva över den. Skilj på en korrigering (den gamla uppgiften var fel), en tidsförändring (den upphörde att gälla) och en begränsning (den gäller bara under vissa villkor). Högre krav gäller för en generell eller kausal mekanism än för en avgränsad observation. Flera återpubliceringar av samma ursprung räknas inte som oberoende belägg. Lägg i första hand in den verifierade observationen; revidera bara de regler som den faktiskt prövar. Markera härledningar som inaktuella om deras beroenden ändras.

## Första experiment: förbättrar verifierad revision nästa prognos?

1. Ge alla villkor samma ursprungliga graf och spara en första prognos. Frys före körning vad observationen får visa och vad som räknas som godtagbar verifiering.
2. Leverera en senare observation från ett separat, tidsmärkt loggflöde i en simulerad värld. Flödet produceras utanför språkmodellen och hålls skilt från facit för nästa uppgift. I en separat verklig replikation används originalkällor eller mätningar. Ta med äkta ändringar, återanvända/osäkra uppgifter och fall där det gamla fortfarande gäller. Alla villkor får samma nya observation; den frysta grafen får inte skriva om sina relationer.
3. Jämför fyra villkor: fryst graf, okritisk revision, verifieringsstyrd revision och modell med samma belägg i vanligt textminne. Det senare skiljer tillgång till ny information från nyttan av att strukturera och revidera den. Ingen arm får nästa facit. Använd samma modellversion och beräkningsmotor där de ingår.
4. Mät nästa prognos mot ett nytt utfall. Logga rätt/fel uppdatering, avstående, beläggens ursprung och vad som hände med oberoende kunskap. Testa också om uppdateringen finns kvar i en ny körning, utan den gamla chathistoriken. Ett positivt resultat kräver både bättre nästa prognos och att obekräftade uppgifter inte förorenar grafen.

Exempel: Grafen antar att två granskningar löper parallellt. Ett källmaterial för en specifik processversion påstår i stället att den andra måste vänta. Kontrollera det mot tidsstämplade primärloggar och alternativa förklaringar. Spara bara den reviderade relation som underlaget faktiskt stöder. Testa sedan prognosen på ett *annat* ärende under samma processversion, inte på loggen som avslöjade ändringen.

## Andra experiment: nya slutsatser med oförändrade vikter

Skapa en ny regelkombination efter att modellversionen låsts. Låt olika källor bidra med varsin verifierad premiss; ingen källa eller prompt får innehålla den kombinerade slutsatsen. Bisociation föreslår en koppling, grafen spårar härledningen och ett senare, oberoende utfall prövar den. Jämför med ren textåterhämtning och en graf där de relevanta kopplingarna saknas. Prova därefter en annan modell med samma katalogsnapshot för att pröva portabilitet, utan att förutsätta att alla modeller kan använda katalogen lika väl.

Det vi då kan visa är att **systemet kan ta till sig ny extern information och härleda en ny prövbar slutsats utan att de underliggande modellvikterna ändras**. Det är inte ett bevis för att slutsatsen var omöjlig för modellen att härleda tidigare, och det ersätter inte omträning för andra förmågor. Nyheten är operationellt definierad: slutsatsen finns inte explicit i det givna materialet, och kan testas utan att modellen fått utfallet.
