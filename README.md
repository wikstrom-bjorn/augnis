# Augnis

<p align="center">
  <img src="design/augnis-mark-open-a.svg" alt="Augnis logo mark" width="128">
</p>

<p align="center"><strong>Augmented Cognition Substrate for LLMs</strong></p>

An experimental external cognitive substrate for small and local language models: typed knowledge graphs, cross-domain structural analogy, explicit uncertainty, and updatable knowledge outside model weights.

> **Status:** Alpha. The graph, routing, prediction, and calibration primitives are implemented; the evaluation claims and higher-level learning loops are still experimental.

---

## The Problem

LLMs are **larynxes, not brains**. They model the *output channel* of intelligence (language), not intelligence itself. They:

- **Interpolate** between training data — they don't extrapolate
- Have **no explicit world model** — knowledge is implicit in weights
- Are **frozen at training** — can't update without retraining
- Have **no calibrated uncertainty** — "I think..." not "12% (CI 5-25%)"
- **Associate, don't bisociate** — combine similar things, don't collide different domains

## The Solution

**Augnis** is an external cognitive substrate that provides what LLMs lack:

| Capability | How |
|------------|-----|
| **Structural analogy** | Find similar processes across domains (bisociation) |
| **Calibrated uncertainty** | Probabilities with confidence intervals, Brier scores |
| **Updatable knowledge** | Delta layer — no retraining needed |
| **Explicit world model** | Knowledge graph with typed relations |
| **Query routing** | Automatically detect prediction vs knowledge vs fact |

## Research and evidence

Augnis tests whether an explicit, revisable world model helps the same language model transfer mechanisms across domains. The first planned study compares facts alone with the same facts plus either a correct or a deliberately incorrect mapping. See the [research plan and pilot audit](research/README.md).

Earlier benchmark scores are exploratory. In the forecasting pilot, the parser could read an echoed `0–100%` range as a forecast of 99%, and raw responses were not retained. The pilot does not establish improved calibration, an advantage over larger models, or a specific benefit from structural analogy.

## Quick Start

```bash
pip install augnis
```

```python
from augnis import Substrate, SmartSubstrate

# Create substrate with knowledge graph
substrate = Substrate("knowledge/")

# Build your domain (or load existing)
substrate.learn_concept(
    id="eu_ai_act",
    name="EU AI Act",
    domain="regulation",
    concept_type="regulation",
)

# Smart routing: automatically detects query type
smart = SmartSubstrate(substrate)

# Prediction question → structural analogy
result = smart.ask("Will Sweden implement AI Act by 2027?")
print(result["prediction"])
# → {"probability": 0.12, "confidence_interval": [0.0, 0.37], ...}

# Knowledge question → delta injection  
result = smart.ask("What are the latest AI Act updates?")
print(result["context"])
# → Relevant knowledge updates injected

# Fact question → minimal interference
result = smart.ask("When was GDPR enacted?")
# → Let the model answer from training (it knows this)
```

## With Local Models (Ollama)

```python
from augnis import Substrate, ollama

# Any local model
substrate = Substrate("knowledge/", llm=ollama("qwen3.5:2b"))

# Full pipeline
result = substrate.ask("Will the regulation pass on time?")
print(result["response"])  # Grounded response from small model
```

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                           AUGNIS                                    │
│                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │
│  │ Knowledge   │  │ Structural  │  │ Query       │  │ Delta     │  │
│  │ Graph       │  │ Predictor   │  │ Classifier  │  │ Store     │  │
│  │             │  │             │  │             │  │           │  │
│  │ • Concepts  │  │ • τ-search  │  │ • Predict?  │  │ • Updates │  │
│  │ • Relations │  │ • Bisociate │  │ • Knowledge?│  │ • Sources │  │
│  │ • Domains   │  │ • Calibrate │  │ • Fact?     │  │ • Verify  │  │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └─────┬─────┘  │
│         └────────────────┴────────────────┴───────────────┘        │
│                                   │                                 │
│                          SUBSTRATE API                              │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    │                             │
                    ▼                             ▼
           ┌─────────────┐               ┌─────────────┐
           │  Small LLM  │               │  Any Model  │
           │  (2-8B)     │      ...      │  (local or  │
           │             │               │   API)      │
           └─────────────┘               └─────────────┘
```

## Key Concepts

### Structural Analogy (τ)

Instead of semantic similarity (embeddings), Augnis uses **structural similarity**:

```python
# Find processes with similar structure in OTHER domains
analogs = graph.analogous_structures("ai_act_implementation")

# Returns:
# [("gdpr_implementation", τ=0.82),   # Same structure, different domain
#  ("mdr_implementation", τ=0.79),    # Medical device regulation
#  ("nis2_implementation", τ=0.71)]  # Cybersecurity directive
```

This enables **bisociation** — productive collision of unrelated domains for novel insight.

### Query Classification

Augnis automatically routes queries:

| Query Type | Signal | Action |
|------------|--------|--------|
| **Prediction** | "will", "by 2027", "probability" | Structural analogy → P(X), CI |
| **Knowledge** | "how does", "latest", "explain" | Delta injection → updated context |
| **Fact** | "was", "when did", historical | Minimal interference → let model answer |

### Calibration

Track prediction accuracy over time:

```python
# Make prediction
pred = substrate.predict("X by 2027?", target="x")
# → P=0.12, stored with ID

# Later: resolve with outcome
substrate.resolve(pred.id, outcome=True, source="...")

# Check calibration
cal = substrate.calibration()
# → {"brier": 0.15, "n": 42, ...}
```

## Building a Domain

```python
from augnis import KnowledgeGraph, Concept, Relation, RelationType

graph = KnowledgeGraph("my_domain/")

# Add concepts
graph.add_concept(Concept(
    id="concept_a",
    name="Concept A",
    domain="domain_x",
    concept_type="process",
))

# Add typed relations
graph.add_relation(Relation(
    source_id="concept_a",
    target_id="concept_b",
    relation_type=RelationType.ANALOGOUS_TO,
    weight=0.8,  # structural similarity
))

# Find structural analogs
analogs = graph.analogous_structures("concept_a")
```

## Theoretical Background

Augnis implements ideas from:

- **Koestler's bisociation** — creativity through collision of independent matrices
- **Tetlock's superforecasting** — calibrated probabilistic reasoning
- **External cognition** — cognitive processes distributed beyond the brain

For the full theoretical framework, see: [The Larynx Problem](link-to-paper)

## License

The Augnis research core, including original source code, examples, and benchmark tooling, is licensed under the [Apache License 2.0](LICENSE).

Third-party material, including externally sourced datasets, benchmark questions, and source documents, is not relicensed by this repository. Check the original source and its terms before redistributing such material.

## Citation

```bibtex
@software{augnis2024,
  author = {Wikström, Björn},
  title = {Augnis: Augmented Cognition Substrate for LLMs},
  year = {2024},
  url = {https://github.com/wikstrom-bjorn/augnis}
}
```
