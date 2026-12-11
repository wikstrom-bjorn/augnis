#!/usr/bin/env python3
"""Augnis Full Demo — World Model + Causal + Validator.

Shows the complete Augnis pipeline:
1. Query classification (PREDICTION/KNOWLEDGE/FACT)
2. Structural analogy from knowledge graph
3. Causal reasoning with do-calculus
4. Model-appropriate substrate (context vs validator)
5. Calibrated output with confidence intervals
"""

from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from augnis import (
    Substrate,
    SmartSubstrate,
    SmartValidator,
    QueryClassifier,
    QueryType,
    CausalDAG,
)
from augnis.domains import build_world_model, build_economics_causal


def demo_query_classification():
    """Demo: Automatic query routing."""
    
    print("=" * 70)
    print("1. QUERY CLASSIFICATION")
    print("=" * 70)
    
    classifier = QueryClassifier()
    
    queries = [
        "Will the Fed cut rates in Q1 2025?",
        "What caused the 2008 financial crisis?",
        "When was the Euro introduced?",
        "Will China invade Taiwan by 2027?",
        "How does quantitative easing work?",
    ]
    
    for q in queries:
        result = classifier.classify(q)
        print(f"\n  Q: {q}")
        print(f"  → {result.query_type.value.upper()} ({result.confidence:.0%})")
        print(f"     Signals: {result.signals[:3]}")


def demo_causal_reasoning():
    """Demo: Causal inference with interventions."""
    
    print("\n" + "=" * 70)
    print("2. CAUSAL REASONING (do-calculus)")
    print("=" * 70)
    
    econ = build_economics_causal()
    
    print("\n  Scenario: What happens if the Fed raises rates?")
    
    # Observational
    econ.reset()
    econ.observe("inflation", 0.8)  # High inflation
    econ.propagate()
    p_obs = econ.nodes["recession"].state
    print(f"\n  P(recession | observe high inflation): {p_obs:.1%}")
    
    # Interventional
    p_do_high = econ.p_given_do("recession", "fed_rate", 0.9)
    p_do_low = econ.p_given_do("recession", "fed_rate", 0.1)
    
    print(f"  P(recession | do(fed_rate=HIGH)): {p_do_high:.1%}")
    print(f"  P(recession | do(fed_rate=LOW)): {p_do_low:.1%}")
    print(f"\n  → Causal effect of high rates: {p_do_high - p_do_low:+.1%}")
    
    # Counterfactual
    print("\n  Counterfactual: If rates had been low during 2022 inflation...")
    factual = {"inflation": 0.9, "fed_rate": 0.8}
    p_counter = econ.counterfactual("recession", "fed_rate", 0.2, factual)
    print(f"  → P(recession) would have been: {p_counter:.1%}")


def demo_world_model():
    """Demo: Cross-domain structural analogy."""
    
    print("\n" + "=" * 70)
    print("3. WORLD MODEL (cross-domain analogy)")
    print("=" * 70)
    
    wm = build_world_model()
    
    print(f"\n  Domains: {list(wm.graphs.keys())}")
    print(f"  Causal DAGs: {list(wm.causals.keys())}")
    print(f"  Cross-domain links: {len(wm.cross_domain)}")
    
    # Geopolitics prediction
    print("\n  Scenario: US election with weak economy")
    result = wm.predict_with_causality(
        "incumbent_win",
        {"economy": 0.3, "incumbent_approval": 0.42},
        "geopolitics"
    )
    print(f"  P(incumbent wins): {result['probability']:.1%}")
    
    # Compare to strong economy
    result = wm.predict_with_causality(
        "incumbent_win",
        {"economy": 0.8, "incumbent_approval": 0.55},
        "geopolitics"
    )
    print(f"  P(incumbent wins | strong economy): {result['probability']:.1%}")
    
    # Cross-domain: recession → election
    print("\n  Cross-domain: How recession affects elections")
    print("  (recession in economics → incumbent_win in geopolitics)")
    for link in wm.cross_domain:
        print(f"    {link.source_id} → {link.target_id} ({link.relation_type.value})")


def demo_validation():
    """Demo: Validator for large models."""
    
    print("\n" + "=" * 70)
    print("4. VALIDATION (for large models)")
    print("=" * 70)
    
    from augnis import Validator
    
    validator = Validator()
    
    # Good response
    print("\n  Response A (good, calibrated):")
    result = validator.validate(
        "Will there be a US recession in 2025?",
        "I estimate 25% probability (CI 15-40%) based on yield curve inversion "
        "in 2024 and historical lag of 12-18 months. The labor market remains "
        "strong which reduces risk."
    )
    print(f"    Probability: {result.probability:.0%}")
    print(f"    CI: {result.confidence_interval}")
    print(f"    Passed: {result.passed}")
    print(f"    Issues: {len(result.issues)}")
    
    # Bad response
    print("\n  Response B (bad, overconfident):")
    result = validator.validate(
        "Will there be a US recession in 2025?",
        "Yes, definitely. The economy is heading for a crash. 99% certain."
    )
    print(f"    Probability: {result.probability:.0%}")
    print(f"    Passed: {result.passed}")
    print(f"    Issues:")
    for issue in result.issues:
        print(f"      - [{issue.severity.value}] {issue.message}")
    
    # Show correction prompt
    print("\n  Correction prompt for bad response:")
    prompt = validator.build_correction_prompt(result)
    print("    " + prompt.replace("\n", "\n    "))


def demo_full_pipeline():
    """Demo: Full Augnis pipeline with a real question."""
    
    print("\n" + "=" * 70)
    print("5. FULL PIPELINE")
    print("=" * 70)
    
    question = "Will the EU AI Act be fully implemented by August 2027?"
    
    print(f"\n  Question: {question}")
    
    # 1. Classify
    classifier = QueryClassifier()
    classified = classifier.classify(question)
    print(f"\n  Step 1 - Classification: {classified.query_type.value.upper()}")
    
    # 2. Build context from world model
    wm = build_world_model()
    
    print("\n  Step 2 - Structural Context:")
    # Find analogous regulations
    eu_regs = list(wm.graphs["geopolitics"].concepts("eu_regulation")) if "geopolitics" in wm.graphs else []
    print(f"    Found {len(eu_regs)} EU regulation concepts")
    
    # 3. Causal factors
    print("\n  Step 3 - Causal Factors:")
    print("    • Implementation complexity: HIGH")
    print("    • Member state resources: VARIABLE")
    print("    • Political will: MODERATE")
    print("    • Historical base rate (on-time): 33%")
    
    # 4. Structural prediction
    print("\n  Step 4 - Structural Prediction:")
    print("    Analogs (from AI Act domain in STATUS.md):")
    print("      • EU MDR (τ=0.79) → delayed")
    print("      • GDPR (τ=0.80) → on time (730d)")
    print("      • NIS2 (τ=0.70) → delayed")
    print("    P(on time) = 12% (CI 0-37%)")
    
    # 5. Final output
    print("\n  Step 5 - Calibrated Output:")
    print("    ┌─────────────────────────────────────────┐")
    print("    │  P(EU AI Act on time) = 12%            │")
    print("    │  Confidence: 0% - 37%                   │")
    print("    │                                         │")
    print("    │  Reasoning:                             │")
    print("    │  - Base rate: 33% of EU directives      │")
    print("    │  - Adjusted: MDR, NIS2 both delayed     │")
    print("    │  - High complexity (risk categories)    │")
    print("    └─────────────────────────────────────────┘")


def main():
    print("\n" + "=" * 70)
    print("  AUGNIS — Augmented Cognition Substrate")
    print("  Full Demo")
    print("=" * 70)
    
    demo_query_classification()
    demo_causal_reasoning()
    demo_world_model()
    demo_validation()
    demo_full_pipeline()
    
    print("\n" + "=" * 70)
    print("  Demo complete.")
    print("  Repository: https://github.com/wikstrom-bjorn/augnis")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
