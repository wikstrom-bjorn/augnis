# Augnis Research Protocol

**Version:** 1.0
**Datum:** 2026-12-11
**Status:** Historiskt arbetsutkast, skrivet efter piloten; inte förregistrerat. För granskad pilotdiagnostik och nästa experiment, se [AGI-GAP.md](AGI-GAP.md). Nedanstående slutsatser om kalibrering och falsifiering är inte fastställda.

---

## 1. Forskningsfråga

**Huvudfråga:** Kan ett externt kognitivt substrat förbättra LLM-kalibrering på prediktionsuppgifter?

**Delfrågor:**
1. Vilka komponenter ger värde? (struktur, analogi, kausalitet, fakta)
2. För vilka frågetyper fungerar det? (domän, svårighetsgrad, utfallstyp)
3. För vilka modellstorlekar fungerar det?
4. Hur jämför det mot befintliga metoder?

---

## 2. Hypoteser (förregistrerade)

### H1: Substrat förbättrar kalibrering
**Prediktion:** Modell + substrat har lägre Brier score än modell ensam
**Falsifierbart:** Om Brier(substrat) ≥ Brier(bara) på ≥50% av frågor

### H2: Strukturell analogi ger värde utöver fakta
**Prediktion:** Analogi-condition slår Fakta-condition
**Falsifierbart:** Om Brier(analogi) ≥ Brier(fakta)

### H3: Effekten är domänoberoende
**Prediktion:** Förbättring syns även på "blinda" domäner (utan graf)
**Falsifierbart:** Om förbättring endast syns på domäner med kunskapsgraf

### H4: Effekten är symmetrisk
**Prediktion:** Förbättring syns på både Ja- och Nej-utfall
**Falsifierbart:** Om förbättring endast syns på en utfallstyp
**Pilotstatus:** Ett explorativt mönster per utfallstyp, inte en falsifiering. Se [pilotgranskningen](AGI-GAP.md).

### H5: Små modeller gynnas mer
**Prediktion:** Δ Brier är större för små modeller (<10B) än stora (>10B)
**Falsifierbart:** Om Δ är lika eller större för stora modeller

---

## 3. Experimentell design

### 3.1 Frågepool
- **Källa:** Metaculus resolved questions, manuellt verifierade
- **Storlek:** Minst 100 frågor (power analysis krävs)
- **Stratifiering:**
  - 50% Ja-utfall, 50% Nej-utfall
  - 50% covered domains, 50% blind domains
  - 33% easy, 33% medium, 33% hard

### 3.2 Conditions
1. **BARE** — ingen hjälp
2. **FACTS** — relevanta fakta, ingen struktur
3. **ANALOGY** — strukturella analoger
4. **CAUSAL** — kausala faktorer
5. **FULL** — alla komponenter
6. **BASELINE** — Metaculus community prediction

### 3.3 Modeller
- qwen3.5:2b (2.7B)
- twil-8b (8B)
- phi3:14b (14B)
- qwen3:8b (8B)
- API: Claude Sonnet (om budget)

### 3.4 Metriker
- **Primär:** Brier score
- **Sekundär:** Log score, ECE (Expected Calibration Error)
- **Diagnostik:** Per-fråga breakdown, per-domän breakdown

---

## 4. Analysplan (förregistrerad)

### 4.1 Primär analys
```
För varje modell:
  1. Beräkna genomsnittlig Brier per condition
  2. Paired t-test: BARE vs FULL
  3. Rapportera effektstorlek (Cohen's d)
  4. 95% konfidensintervall
```

### 4.2 Sekundära analyser
```
1. Interaction: Condition × Utfallstyp
2. Interaction: Condition × Domän
3. Ablation: Vilken komponent driver effekten?
4. Modellstorlek-analys: Fungerar det bättre för små modeller?
```

### 4.3 Rapportering
- Alla förregistrerade analyser rapporteras, oavsett resultat
- Explorativa analyser markeras som sådana
- Negativa resultat publiceras

---

## 5. Kvalitetskontroll

### 5.1 Innan körning
- [ ] Frågepool godkänd
- [ ] Stratifiering verifierad
- [ ] Conditions implementerade och testade
- [ ] Analysscript skrivet och testat på dummy-data

### 5.2 Under körning
- [ ] Alla modellsvar loggas
- [ ] Timestamps för varje prediction
- [ ] Felhantering dokumenteras

### 5.3 Efter körning
- [ ] Blindad analys (utfall dolt under scoring)
- [ ] Oberoende replikering av nyckelfynd
- [ ] Sensitivitetsanalys

---

## 6. Resultatlog

### 2026-12-11: Initial pilot (n=7)

**Observation:**
- Brier BARE: 0.42 (båda modeller)
- Brier FULL: 0.13 (twil-8b), 0.23 (qwen)
- Förbättring: -69%, -46%

**Begränsningar:** De sparade parserutdata gav vinster främst på Nej-utfall. Råsvaren saknas och parsern kan ha feltolkat procentintervall. Piloten kan därför inte avgöra om effekten kom från modellerna, kontexten eller parsningsfelet. Se [pilotgranskningen](AGI-GAP.md).

**Nästa steg:**
1. Implementera base rate-medveten korrigering
2. Testa på balanserat dataset (50/50 Ja/Nej)
3. Jämföra mot community prediction baseline

---

## 7. Öppna frågor

1. Är "sänk överkonfidens" tillräckligt värdefullt i sig?
2. Hur implementera asymmetrisk korrigering?
3. Behöver vi fler/andra analoger för Ja-prediktioner?
4. Är base rate viktigare än strukturell analogi?

---

## 8. Kod och data

- **Repo:** https://github.com/wikstrom-bjorn/augnis
- **Benchmarks:** `benchmarks/`
- **Resultat:** `benchmark_results/`
- **Protokoll:** `research/PROTOCOL.md`

---

## 9. Författare

- Björn Wikström (Base76 Research Lab)

## 10. Versionshistorik

| Version | Datum | Ändring |
|---------|-------|---------|
| 1.0 | 2026-12-11 | Initialt protokoll efter pilot |
