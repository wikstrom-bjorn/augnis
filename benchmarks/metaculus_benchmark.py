"""Metaculus Forecasting Benchmark for Augnis.

Tests calibration on real prediction questions with known outcomes.
"""

from __future__ import annotations

import json
import math
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from augnis.graph import KnowledgeGraph, Concept, Relation, RelationType
from augnis.predict import StructuralPredictor
from augnis.substrate import Substrate
from augnis.classifier import SmartSubstrate


# =============================================================================
# FORECASTING QUESTIONS — real questions with known outcomes
# =============================================================================

# These are real-style forecasting questions with known outcomes
# that test cross-domain structural analogy

FORECASTING_QUESTIONS = [
    # --- EU/Tech Regulation ---
    {
        "id": "eu_ai_act_2027",
        "question": "Will the EU AI Act be fully implemented in all member states by August 2027?",
        "domain": "eu_regulation",
        "outcome": None,  # Not yet resolved
        "resolution_date": "2027-08-02",
        "base_rate_estimate": 0.30,  # Historical EU directive implementation rate
        "key_analogs": ["GDPR", "NIS2", "MDR"],
    },
    {
        "id": "gdpr_fine_2024",
        "question": "Will total GDPR fines in 2024 exceed €2 billion?",
        "domain": "eu_regulation",
        "outcome": True,  # Resolved: Yes, exceeded €2B
        "resolution_date": "2024-12-31",
        "community_prediction": 0.65,
        "base_rate_estimate": 0.60,
        "key_analogs": ["GDPR_2023_fines", "enforcement_trend"],
    },
    {
        "id": "nis2_sweden_delay",
        "question": "Will Sweden miss the NIS2 transposition deadline of October 2024?",
        "domain": "eu_regulation",
        "outcome": True,  # Resolved: Yes, Sweden was late
        "resolution_date": "2024-10-17",
        "community_prediction": 0.55,
        "base_rate_estimate": 0.40,
        "key_analogs": ["NIS1_implementation", "GDPR_implementation"],
    },
    
    # --- AI/Tech ---
    {
        "id": "gpt5_2024",
        "question": "Will OpenAI release GPT-5 by end of 2024?",
        "domain": "ai_development",
        "outcome": False,  # Resolved: No
        "resolution_date": "2024-12-31",
        "community_prediction": 0.35,
        "base_rate_estimate": 0.40,
        "key_analogs": ["GPT4_release", "model_release_patterns"],
    },
    {
        "id": "eu_ai_office_2024",
        "question": "Will the EU AI Office be fully operational by end of 2024?",
        "domain": "eu_regulation",
        "outcome": True,  # Resolved: Yes
        "resolution_date": "2024-12-31",
        "community_prediction": 0.70,
        "base_rate_estimate": 0.65,
        "key_analogs": ["EDPB_setup", "EU_agency_creation"],
    },
    
    # --- Geopolitics/Policy ---
    {
        "id": "uk_ai_safety_bill_2024",
        "question": "Will the UK pass an AI safety bill in 2024?",
        "domain": "policy",
        "outcome": False,  # Resolved: No
        "resolution_date": "2024-12-31",
        "community_prediction": 0.25,
        "base_rate_estimate": 0.30,
        "key_analogs": ["UK_Online_Safety_Act", "legislative_timeline"],
    },
    {
        "id": "china_ai_regulation_2024",
        "question": "Will China implement comprehensive AI regulation in 2024?",
        "domain": "policy",
        "outcome": True,  # Resolved: Yes (various regulations)
        "resolution_date": "2024-12-31",
        "community_prediction": 0.75,
        "base_rate_estimate": 0.70,
        "key_analogs": ["China_tech_regulation", "regulatory_pace"],
    },
    
    # --- Science/Tech milestones ---
    {
        "id": "fusion_milestone_2024",
        "question": "Will a fusion reactor achieve net energy gain in 2024?",
        "domain": "science",
        "outcome": False,  # Resolved: No commercial gain
        "resolution_date": "2024-12-31",
        "community_prediction": 0.15,
        "base_rate_estimate": 0.10,
        "key_analogs": ["NIF_2022", "fusion_progress"],
    },
]


# =============================================================================
# DOMAIN KNOWLEDGE GRAPH
# =============================================================================

def build_forecasting_graph(path: str) -> KnowledgeGraph:
    """Build knowledge graph for forecasting domains."""
    
    g = KnowledgeGraph(path)
    
    # --- EU Regulation domain ---
    eu_concepts = [
        Concept("gdpr", "GDPR", "eu_regulation", "regulation",
                properties={"implementation_time_days": 730, "on_time": True}),
        Concept("gdpr_2023_fines", "GDPR 2023 Fines", "eu_regulation", "outcome",
                properties={"amount_eur": 1_600_000_000}),
        Concept("nis1", "NIS1 Directive", "eu_regulation", "directive",
                properties={"implementation_time_days": 900, "on_time": False}),
        Concept("nis2", "NIS2 Directive", "eu_regulation", "directive",
                properties={"deadline": "2024-10-17"}),
        Concept("eu_mdr", "EU MDR", "eu_regulation", "regulation",
                properties={"delayed": True, "delay_days": 365}),
        Concept("eu_ai_act", "EU AI Act", "eu_regulation", "regulation",
                properties={"entry_into_force": "2024-08-01"}),
        Concept("eu_ai_office", "EU AI Office", "eu_regulation", "institution",
                properties={"established": "2024"}),
        Concept("edpb", "EDPB", "eu_regulation", "institution",
                properties={"setup_time_months": 6}),
        Concept("enforcement_trend", "Enforcement Trend", "eu_regulation", "pattern",
                properties={"direction": "increasing"}),
    ]
    
    # --- AI Development domain ---
    ai_concepts = [
        Concept("gpt4", "GPT-4", "ai_development", "model",
                properties={"release_date": "2023-03-14", "gap_from_gpt3": 730}),
        Concept("gpt3", "GPT-3", "ai_development", "model",
                properties={"release_date": "2020-06-11"}),
        Concept("model_release_patterns", "Model Release Patterns", "ai_development", "pattern",
                properties={"avg_gap_days": 500}),
        Concept("claude3", "Claude 3", "ai_development", "model",
                properties={"release_date": "2024-03-04"}),
    ]
    
    # --- Policy domain ---
    policy_concepts = [
        Concept("uk_online_safety", "UK Online Safety Act", "policy", "legislation",
                properties={"passed": True, "time_to_pass_days": 1200}),
        Concept("china_tech_regulation", "China Tech Regulation", "policy", "pattern",
                properties={"pace": "fast", "avg_implementation_months": 6}),
        Concept("legislative_timeline", "Legislative Timeline", "policy", "pattern",
                properties={"avg_uk_tech_bill_days": 800}),
    ]
    
    # --- Science domain ---
    science_concepts = [
        Concept("nif_2022", "NIF 2022 Achievement", "science", "milestone",
                properties={"net_gain": True, "date": "2022-12-05"}),
        Concept("fusion_progress", "Fusion Progress", "science", "pattern",
                properties={"pace": "slow", "commercial_timeline_years": 20}),
    ]
    
    for c in eu_concepts + ai_concepts + policy_concepts + science_concepts:
        g.add_concept(c)
    
    # --- Relations ---
    relations = [
        # EU regulation patterns
        Relation("gdpr", "eu_ai_act", RelationType.PRECEDES),
        Relation("gdpr", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.8),
        Relation("nis1", "nis2", RelationType.PRECEDES),
        Relation("nis1", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.7),
        Relation("eu_mdr", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.75),
        Relation("edpb", "eu_ai_office", RelationType.ANALOGOUS_TO, weight=0.8),
        Relation("gdpr_2023_fines", "enforcement_trend", RelationType.SUPPORTS),
        
        # AI development patterns
        Relation("gpt3", "gpt4", RelationType.PRECEDES),
        Relation("gpt4", "model_release_patterns", RelationType.INSTANCE_OF),
        
        # Policy patterns
        Relation("uk_online_safety", "legislative_timeline", RelationType.INSTANCE_OF),
        Relation("china_tech_regulation", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.5),
        
        # Cross-domain
        Relation("eu_mdr", "fusion_progress", RelationType.ANALOGOUS_TO, weight=0.3,
                 properties={"reason": "both involve long certification/validation"}),
    ]
    
    for r in relations:
        g.add_relation(r)
    
    return g


# =============================================================================
# BENCHMARK
# =============================================================================

@dataclass
class ForecastResult:
    """Result for a single forecast."""
    question_id: str
    model: str
    with_augnis: bool
    
    prediction: float | None
    actual_outcome: bool | None
    brier_score: float | None = None
    
    analogs_used: list[str] = field(default_factory=list)
    reasoning: str = ""
    response_time_ms: int = 0


def brier_score(prediction: float, outcome: bool) -> float:
    """Calculate Brier score (lower is better)."""
    return (prediction - (1.0 if outcome else 0.0)) ** 2


def call_model(model: str, prompt: str, timeout: int = 120) -> str:
    """Call Ollama model."""
    try:
        result = subprocess.run(
            ["ollama", "run", model],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.stdout.strip()
    except:
        return "[ERROR]"


def extract_probability(text: str) -> float | None:
    """Extract probability from model response."""
    import re
    
    patterns = [
        r'(\d+(?:\.\d+)?)\s*%',
        r'probability[:\s]+(\d+(?:\.\d+)?)',
        r'(\d+(?:\.\d+)?)\s*percent',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            prob = float(match.group(1))
            if prob > 1:
                prob /= 100
            return min(max(prob, 0.01), 0.99)  # Clip to avoid log(0)
    
    return None


class ForecastingBenchmark:
    """Benchmark forecasting with/without Augnis."""
    
    def __init__(self, path: str = "forecasting_benchmark"):
        self.path = Path(path)
        self.path.mkdir(exist_ok=True)
        
        # Build knowledge graph
        self.graph = build_forecasting_graph(str(self.path / "graph"))
        self.substrate = Substrate(str(self.path / "substrate"))
        self.substrate.graph = self.graph
        self.substrate.predictor = StructuralPredictor(self.graph)
        
        self.results: list[ForecastResult] = []
    
    def run(
        self,
        models: list[str],
        questions: list[dict] | None = None,
    ) -> dict:
        """Run benchmark."""
        
        if questions is None:
            # Only use resolved questions
            questions = [q for q in FORECASTING_QUESTIONS if q.get("outcome") is not None]
        
        print(f"Running benchmark with {len(questions)} resolved questions")
        print(f"Models: {models}")
        print("=" * 70)
        
        for model in models:
            print(f"\nMODEL: {model}")
            print("-" * 50)
            
            for q in questions:
                # WITHOUT Augnis
                result_bare = self._forecast(model, q, with_augnis=False)
                self.results.append(result_bare)
                
                # WITH Augnis
                result_augnis = self._forecast(model, q, with_augnis=True)
                self.results.append(result_augnis)
                
                # Print comparison
                bare_str = f"{result_bare.prediction:.0%}" if result_bare.prediction else "?"
                aug_str = f"{result_augnis.prediction:.0%}" if result_augnis.prediction else "?"
                outcome_str = "✓" if q["outcome"] else "✗"
                
                bare_brier = f"{result_bare.brier_score:.3f}" if result_bare.brier_score else "?"
                aug_brier = f"{result_augnis.brier_score:.3f}" if result_augnis.brier_score else "?"
                
                print(f"  {q['id'][:25]:<25} {outcome_str} | bare: {bare_str:>5} ({bare_brier}) | augnis: {aug_str:>5} ({aug_brier})")
        
        return self.summary()
    
    def _forecast(
        self,
        model: str,
        question: dict,
        with_augnis: bool,
    ) -> ForecastResult:
        """Make a single forecast."""
        
        import time
        
        if with_augnis:
            # Get structural context
            context = self._build_augnis_context(question)
            prompt = f"""{context}

Question: {question['question']}

Based on the structural analogs above, give a probability (0-100%) that this resolves YES.
Be calibrated. Cite the analogs in your reasoning. One paragraph max."""
        else:
            prompt = f"""Question: {question['question']}

Give a probability (0-100%) that this resolves YES. Be calibrated. Brief reasoning."""
        
        start = time.time()
        response = call_model(model, prompt)
        elapsed = int((time.time() - start) * 1000)
        
        prediction = extract_probability(response)
        
        result = ForecastResult(
            question_id=question["id"],
            model=model,
            with_augnis=with_augnis,
            prediction=prediction,
            actual_outcome=question.get("outcome"),
            response_time_ms=elapsed,
        )
        
        if prediction is not None and question.get("outcome") is not None:
            result.brier_score = brier_score(prediction, question["outcome"])
        
        return result
    
    def _build_augnis_context(self, question: dict) -> str:
        """Build Augnis context for a question."""
        
        lines = ["[STRUCTURAL KNOWLEDGE]", ""]
        
        # Find relevant concepts
        domain = question.get("domain", "")
        concepts = list(self.graph.concepts(domain))
        
        if concepts:
            lines.append(f"Domain: {domain}")
            lines.append("Key precedents:")
            
            for c in concepts[:5]:
                props = c.properties
                if props:
                    prop_str = ", ".join(f"{k}={v}" for k, v in list(props.items())[:2])
                    lines.append(f"  • {c.name}: {prop_str}")
                else:
                    lines.append(f"  • {c.name}")
        
        # Find analogs
        key_analogs = question.get("key_analogs", [])
        if key_analogs:
            lines.append("")
            lines.append("Structural analogs:")
            for analog_name in key_analogs:
                # Find the concept
                for c in self.graph.concepts():
                    if analog_name.lower() in c.id.lower() or analog_name.lower() in c.name.lower():
                        props = c.properties
                        if props:
                            lines.append(f"  • {c.name}: {props}")
                        break
        
        # Base rate
        if "base_rate_estimate" in question:
            lines.append("")
            lines.append(f"Historical base rate: {question['base_rate_estimate']:.0%}")
        
        lines.append("")
        lines.append("[/STRUCTURAL KNOWLEDGE]")
        
        return "\n".join(lines)
    
    def summary(self) -> dict:
        """Calculate summary statistics."""
        
        by_model: dict[str, dict] = {}
        
        for r in self.results:
            if r.brier_score is None:
                continue
            
            if r.model not in by_model:
                by_model[r.model] = {"bare": [], "augnis": []}
            
            key = "augnis" if r.with_augnis else "bare"
            by_model[r.model][key].append(r.brier_score)
        
        summary = {}
        for model, scores in by_model.items():
            bare_brier = sum(scores["bare"]) / len(scores["bare"]) if scores["bare"] else None
            augnis_brier = sum(scores["augnis"]) / len(scores["augnis"]) if scores["augnis"] else None
            
            summary[model] = {
                "n": len(scores["bare"]),
                "bare_brier": round(bare_brier, 4) if bare_brier else None,
                "augnis_brier": round(augnis_brier, 4) if augnis_brier else None,
                "delta": round(bare_brier - augnis_brier, 4) if bare_brier and augnis_brier else None,
                "improvement_pct": round((bare_brier - augnis_brier) / bare_brier * 100, 1) if bare_brier and augnis_brier else None,
            }
        
        return summary
    
    def print_summary(self) -> None:
        """Print summary table."""
        summary = self.summary()
        
        print("\n" + "=" * 70)
        print("FORECASTING BENCHMARK SUMMARY")
        print("Brier Score (lower is better)")
        print("=" * 70)
        
        print(f"\n{'Model':<25} {'N':>5} {'Bare':>10} {'Augnis':>10} {'Δ':>10} {'Improvement':>12}")
        print("-" * 75)
        
        for model, stats in sorted(summary.items(), key=lambda x: -(x[1].get("delta") or 0)):
            bare = f"{stats['bare_brier']:.4f}" if stats['bare_brier'] else "?"
            augnis = f"{stats['augnis_brier']:.4f}" if stats['augnis_brier'] else "?"
            delta = f"{stats['delta']:+.4f}" if stats['delta'] else "?"
            pct = f"{stats['improvement_pct']:+.1f}%" if stats['improvement_pct'] else "?"
            
            print(f"{model:<25} {stats['n']:>5} {bare:>10} {augnis:>10} {delta:>10} {pct:>12}")
        
        print("=" * 70)
        print("\nNote: Positive Δ means Augnis is BETTER (lower Brier)")
    
    def save(self, path: str = "forecasting_results.json") -> None:
        """Save results."""
        from dataclasses import asdict
        
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "results": [asdict(r) for r in self.results],
            "summary": self.summary(),
        }
        Path(path).write_text(json.dumps(data, indent=2, default=str))


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    import subprocess
    
    # Get available models
    result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
    available = [line.split()[0] for line in result.stdout.strip().split("\n")[1:] if line.strip()]
    
    # Test priority models
    priority = ["twil-8b-balanced:latest", "qwen3.5:2b", "phi3:14b"]
    models = [m for m in priority if m in available][:2]  # Limit to 2 for speed
    
    if not models:
        models = available[:2]
    
    print(f"Testing: {models}")
    
    benchmark = ForecastingBenchmark()
    benchmark.run(models)
    benchmark.print_summary()
    benchmark.save()
