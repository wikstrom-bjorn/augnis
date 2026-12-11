# Augnis — Project Status

**Senast uppdaterad:** 2026-12-11
**Repo:** https://github.com/wikstrom-bjorn/augnis
**Lokal sökväg:** `~/Work/Projects/augnis/`

---

## Vad är Augnis?

**Augnis** (Augmented Cognition) är ett externt kognitivt substrat för LLM:er som ger dem förmågor de saknar:

| LLM-problem | Augnis-lösning |
|-------------|----------------|
| Ingen världsmodell | Kunskapsgraf med typade relationer |
| Ingen kalibrering | Explicit P(X) med konfidensintervall |
| Frysta vid träning | Delta-lager för uppdaterbar kunskap |
| Associerar (liknande) | Bisocierar (strukturellt lika, olika domäner) |
| Extrem överkonfidens | Strukturell analogi → kalibrerade svar |

**Ursprunglig kärnidé:** en liten modell (2–7B) med Augnis skulle kunna överträffa en stor modell (14B+) på prediktionsuppgifter.

**Nuvarande forskningsläge:** den idén har inte fått stöd. Inget experiment med en rättvis kontroll har visat en fördel som kräver en typad, versionerad kunskapsgraf. Det som är belagt är smalare: Augnis skyddar kanoniska värden och källhänvisningar från att skrivas om av modellen, och symbolisk exekvering slår lokala modeller utan verktyg på de prövade uppgifterna. Se [research/README.md](research/README.md) och [research/PARTIAL-REVISION-RESULT.md](research/PARTIAL-REVISION-RESULT.md).

---

## Vad är byggt

### Kärnmoduler (`augnis/augnis/`)

| Fil | Funktion | Status |
|-----|----------|--------|
| `graph.py` | KnowledgeGraph med Concept, Relation, 12 RelationType, 29-dim strukturella vektorer | ✓ Klar |
| `predict.py` | StructuralPredictor, τ-likhet för analogier, viktade prediktioner | ✓ Klar |
| `substrate.py` | Substrate API — `context_for()`, `predict()`, `ask()`, `learn()` | ✓ Klar |
| `classifier.py` | QueryClassifier — PREDICTION/KNOWLEDGE/FACT routing | ✓ Klar |
| `causal.py` | CausalDAG — do-calculus, counterfactuals, Bayesian update | ✓ Ny |
| `validator.py` | Validator/SmartValidator — för stora modeller | ✓ Ny |
| `__init__.py` | Public exports | ✓ Klar |

### Exempel (`augnis/examples/`)

| Fil | Innehåll |
|-----|----------|
| `case_ai_act.py` | 41 koncept, 45 relationer för EU AI Act-implementering |

### Benchmarks (`augnis/benchmarks/`)

| Fil | Funktion | Status |
|-----|----------|--------|
| `metaculus_benchmark.py` | Forecasting benchmark med 7 resolved frågor | ✓ Körs |

---

## Testresultat

För att ta vid i forskningsprojektet, börja med [research/README.md](research/README.md).

> **Forskningsrevision:** Resultaten nedan är explorativa och delvis ogiltiga. Parsern kan tolka `0–100%` som en prognos på 99 %, och råsvaren sparades inte. Piloten fastställer inte kalibrering eller bisociationens effekt. Siffrorna står kvar som historik, inte som underlag. Senare studier med rättvisa kontroller finns i [research/data/](research/data/). Se [granskningen och nästa experiment](research/AGI-GAP.md).

### Forecasting Benchmark (Metaculus-stil)

**7 resolved questions, 2 models:**

| Modell | Utan Augnis | Med Augnis | Förbättring |
|--------|-------------|------------|-------------|
| twil-8b (5.3GB) | Brier 0.42 | Brier 0.13 | **-69%** |
| qwen3.5:2b (2.7GB) | Brier 0.42 | Brier 0.23 | **-46%** |

**Bästa enskilda resultat:**

| Fråga | Utfall | Utan | Med | Δ Brier |
|-------|--------|------|-----|---------|
| Fusion milestone 2024 | Nej | 99% (0.98) | 10% (0.01) | **-99%** |
| UK AI Safety Bill 2024 | Nej | 99% (0.98) | 30% (0.09) | **-91%** |
| GPT-5 2024 | Nej | 99% (0.98) | 40% (0.16) | **-84%** |

**Tolkning:** De sparade parserutdata gav lägre Brier med kontext i piloten. Utan råsvaren går det inte att avgöra om de extrema värdena kom från modellerna eller parsern.

### AI Act Prediction Benchmark

```
Model: twil-8b-balanced (5.3GB)
Question: "Will Sweden implement AI Act on time by 2027?"

WITHOUT Augnis:
  → 40/100 score, no calibration, no analogs

WITH Augnis:
  → 100/100 score
  → P(on time) = 12% (CI 0-37%)
  → Analogs: EU MDR (τ=0.79), GDPR (τ=0.80), NIS2 (τ=0.70)
```

### Forecasting Benchmark (preliminärt)

| Fråga | Utfall | Utan Augnis | Med Augnis | Δ Brier |
|-------|--------|-------------|------------|---------|
| UK AI Safety Bill 2024 | Nej | 99% (0.980) | 30% (0.090) | **-91%** |
| China AI Regulation 2024 | Ja | 99% (0.000) | 70% (0.090) | - |
| EU AI Office 2024 | Ja | 99% (0.000) | 65% (0.122) | - |

### Modellstorlek

De explorativa försöken ger inget underlag för en generell jämförelse mellan modellstorlekar. Det kräver en kontrollerad jämförelse på samma uppgifter och med robust tolkning av modellsvaren.

---

## Vad återstår

### Högt prioriterat

1. **Fler benchmark-domäner**
   - [ ] Geopolitik (val, konflikter)
   - [ ] Ekonomi (räntor, recession)
   - [ ] Tech (produktlanseringar)
   - [ ] Vetenskap (genombrott)

2. **Metaculus-integration**
   - [ ] Hämta verkliga resolved questions via API
   - [ ] Bygga domänspecifika kunskapsgrafer
   - [ ] Mäta Brier score på 100+ frågor

3. **Kalibreringsverifiering**
   - [ ] Tracka prediktioner över tid
   - [ ] Beräkna Brier score när utfall är kända
   - [ ] Jämföra med Metaculus community prediction

### Nyligen slutfört

4. **Kausalmodul** ✓
   - [x] CausalDAG med typade kausala kanter
   - [x] do-calculus: P(Y | do(X))
   - [x] Counterfactual reasoning
   - [x] Bayesiansk uppdatering med evidens

5. **Validator-läge** ✓
   - [x] Validator för att granska modellsvar
   - [x] SmartValidator: auto-väljer context vs validator
   - [x] Flaggar överkonfidens, saknad CI, etc.

### Medelprioritet

4. **Delta-lager**
   - [ ] SQLite-baserad faktauppdatering
   - [ ] Källhänvisningar med datum
   - [ ] FreshQA-benchmark

5. **PyPI-publicering**
   - [ ] `pip install augnis`
   - [ ] Dokumentation
   - [ ] CI/CD

6. **Fler modeller**
   - [ ] Testa med qwen3:8b, phi4:14b
   - [ ] Hitta tröskel (minsta modell som följer substrat)
   - [ ] Testa via API (Claude, GPT-4)

### Lägre prioritet

7. **TDA-integration** (Topological Data Analysis)
   - [ ] Persistent homology för strukturell likhet
   - [ ] Ersätt 29-dim vektorer med TDA-features

8. **Multi-hop reasoning**
   - [ ] ARC-benchmark
   - [ ] Cross-domain analogifrågor

---

## Hur man fortsätter

### Köra benchmarks

```bash
cd ~/Work/Projects/augnis

# Forecasting benchmark
python benchmarks/metaculus_benchmark.py

# AI Act example
python examples/case_ai_act.py
```

### Testa interaktivt

```python
from augnis import Substrate, SmartSubstrate

substrate = Substrate("knowledge/")
smart = SmartSubstrate(substrate)

result = smart.ask("Will X happen by 2027?")
print(result["prediction"])  # P(X), CI, analogs
```

### Lägga till ny domän

```python
from augnis import KnowledgeGraph, Concept, Relation, RelationType

g = KnowledgeGraph("domains/my_domain/")

# Lägg till koncept
g.add_concept(Concept(
    id="concept_a",
    name="Concept A",
    domain="my_domain",
    concept_type="process",
    properties={"key": "value"}
))

# Lägg till relationer
g.add_relation(Relation(
    source_id="concept_a",
    target_id="concept_b",
    relation_type=RelationType.ANALOGOUS_TO,
    weight=0.8
))

# Hitta strukturella analoger
analogs = g.analogous_structures("concept_a")
```

---

## Filstruktur

```
~/Work/Projects/augnis/
├── augnis/
│   ├── __init__.py          # Public API
│   ├── graph.py              # KnowledgeGraph, 29-dim vektorer
│   ├── predict.py            # StructuralPredictor, τ-likhet
│   ├── substrate.py          # Substrate API
│   └── classifier.py         # PREDICTION/KNOWLEDGE/FACT
├── benchmarks/
│   └── metaculus_benchmark.py
├── examples/
│   └── case_ai_act.py        # 41 koncept, 45 relationer
├── README.md
├── pyproject.toml
├── LICENSE
└── STATUS.md                 # ← denna fil
```

---

## Teoretisk bakgrund

Augnis implementerar idéer från:

- **Larynx-problemet** — LLM = output-kanal, inte intelligens
  - Publicerad: [doi:10.5281/zenodo.19413234](https://doi.org/10.5281/zenodo.19413234) · [PhilArchive](https://philpapers.org/rec/WIKTLP)
  - Lokalt manus: `~/Work/forskning/bibliotek/papers/preprints/larynx-problem/paper_larynx_problem.md`
- **Koestlers bisociation** — kreativitet genom kollision av oberoende matriser
- **Tetlocks superforecasting** — kalibrerad probabilistisk reasoning
- **Extern kognition** — kognitiva processer distribuerade utanför hjärnan

---

## Kontakt

Björn Wikström
- GitHub: @wikstrom-bjorn
- Projekt: Base76 Research Lab, Sjöbo
- ORCID: [0009-0000-4015-2357](https://orcid.org/0009-0000-4015-2357) · [PhilPapers](https://philpeople.org/profiles/bjorn-wikstrom) · [base76.se](http://www.base76.se/)
