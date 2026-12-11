"""Substrate API — the interface any model can use.

This is the external cognitive system that makes small models smart.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .graph import KnowledgeGraph, Concept, Relation, RelationType
from .predict import StructuralPredictor, Prediction


# =============================================================================
# SUBSTRATE — the main interface
# =============================================================================

class Substrate:
    """External cognitive substrate for any LLM.
    
    Provides:
    - Structural analogy (find similar processes in other domains)
    - Explicit uncertainty (probabilities, not assertions)
    - Updatable knowledge (without retraining)
    - Calibrated prediction (learns from outcomes)
    
    Usage:
        substrate = Substrate("knowledge/")
        
        # For any question
        context = substrate.context_for("Will X happen?")
        # → inject into prompt
        
        # For predictions
        pred = substrate.predict("Will X happen by Y?")
        # → structured prediction with confidence
        
        # Learn from outcomes
        substrate.resolve(prediction_id, actual_outcome)
    """
    
    def __init__(
        self, 
        path: str | Path,
        llm: Callable[[str], str] | None = None,
    ):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        
        self.graph = KnowledgeGraph(self.path / "graph")
        self.predictor = StructuralPredictor(self.graph)
        self.llm = llm
        
        # Simple forecast storage
        self.forecasts_path = self.path / "forecasts.json"
        self._forecasts: dict[str, dict] = {}
        self._load_forecasts()
    
    # -------------------------------------------------------------------------
    # CONTEXT — inject into any prompt
    # -------------------------------------------------------------------------
    
    def context_for(self, query: str) -> str:
        """Get structural context for a query.
        
        Returns a string to inject into the model's prompt.
        """
        # Find relevant concepts
        relevant = self._find_relevant_concepts(query)
        
        if not relevant:
            return ""
        
        lines = [
            "[STRUCTURAL KNOWLEDGE]",
            "",
        ]
        
        for concept, relations in relevant[:5]:
            lines.append(f"• {concept.name} ({concept.domain})")
            if concept.description:
                lines.append(f"  {concept.description}")
            
            # Show key relations
            for rel in relations[:3]:
                target = self.graph.get_concept(rel.target_id)
                if target:
                    lines.append(f"  → {rel.relation_type.value}: {target.name}")
            
            lines.append("")
        
        # Find cross-domain analogies
        if relevant:
            main_concept = relevant[0][0]
            analogies = self.graph.analogous_structures(main_concept.id)
            
            if analogies:
                lines.append("STRUCTURAL ANALOGIES:")
                for concept_id, similarity in analogies[:3]:
                    analog = self.graph.get_concept(concept_id)
                    if analog:
                        lines.append(f"  • {analog.name} (τ={similarity:.2f})")
                lines.append("")
        
        lines.append("[/STRUCTURAL KNOWLEDGE]")
        
        return "\n".join(lines)
    
    def _find_relevant_concepts(
        self, 
        query: str
    ) -> list[tuple[Concept, list[Relation]]]:
        """Find concepts relevant to a query.
        
        Simple keyword matching for now — could be improved with embeddings.
        """
        query_lower = query.lower()
        keywords = set(query_lower.split())
        
        results = []
        
        for concept in self.graph.concepts():
            # Score by keyword overlap
            concept_text = f"{concept.name} {concept.description}".lower()
            matches = sum(1 for kw in keywords if kw in concept_text)
            
            if matches > 0:
                relations = self.graph.relations_from(concept.id)
                results.append((concept, relations, matches))
        
        # Sort by match count
        results.sort(key=lambda x: -x[2])
        
        return [(c, r) for c, r, _ in results]
    
    # -------------------------------------------------------------------------
    # PREDICT — structured prediction with uncertainty
    # -------------------------------------------------------------------------
    
    def predict(
        self,
        question: str,
        target_concept: str | None = None,
        deadline: datetime | None = None,
    ) -> Prediction:
        """Make a structural prediction.
        
        If target_concept is not specified, tries to infer from question.
        """
        if target_concept is None:
            target_concept = self._infer_target_concept(question)
        
        if target_concept is None:
            raise ValueError(
                f"Could not infer target concept for: {question}. "
                "Please specify target_concept explicitly."
            )
        
        prediction = self.predictor.predict(
            target_concept_id=target_concept,
            question=question,
            deadline=deadline,
        )
        
        # Store for calibration
        self._store_forecast(prediction)
        
        return prediction
    
    def _infer_target_concept(self, question: str) -> str | None:
        """Try to infer which concept the question is about."""
        relevant = self._find_relevant_concepts(question)
        if relevant:
            return relevant[0][0].id
        return None
    
    # -------------------------------------------------------------------------
    # RESOLVE — learn from outcomes
    # -------------------------------------------------------------------------
    
    def resolve(
        self,
        forecast_id: str,
        outcome: bool,
        source: str | None = None,
    ) -> dict:
        """Resolve a forecast with actual outcome.
        
        Returns calibration metrics.
        """
        if forecast_id not in self._forecasts:
            raise ValueError(f"Forecast {forecast_id} not found")
        
        forecast = self._forecasts[forecast_id]
        forecast["outcome"] = outcome
        forecast["resolved_at"] = datetime.now(timezone.utc).isoformat()
        forecast["outcome_source"] = source
        
        # Calculate Brier score for this forecast
        p = forecast["probability"]
        brier = (p - (1.0 if outcome else 0.0)) ** 2
        forecast["brier_score"] = brier
        
        self._save_forecasts()
        
        return {
            "forecast_id": forecast_id,
            "predicted": p,
            "outcome": outcome,
            "brier_score": brier,
        }
    
    def calibration(self) -> dict:
        """Get calibration metrics across all resolved forecasts."""
        resolved = [f for f in self._forecasts.values() if f.get("outcome") is not None]
        
        if not resolved:
            return {"n": 0, "brier": None, "calibration": None}
        
        # Brier score
        brier_scores = [f["brier_score"] for f in resolved]
        avg_brier = sum(brier_scores) / len(brier_scores)
        
        # Simple calibration: group by probability bucket
        buckets: dict[str, list] = {}
        for f in resolved:
            p = f["probability"]
            bucket = f"{int(p * 10) / 10:.1f}"
            if bucket not in buckets:
                buckets[bucket] = []
            buckets[bucket].append(1.0 if f["outcome"] else 0.0)
        
        calibration = {}
        for bucket, outcomes in buckets.items():
            predicted = float(bucket)
            actual = sum(outcomes) / len(outcomes)
            calibration[bucket] = {
                "predicted": predicted,
                "actual": actual,
                "n": len(outcomes),
                "error": abs(predicted - actual),
            }
        
        return {
            "n": len(resolved),
            "brier": avg_brier,
            "calibration": calibration,
        }
    
    # -------------------------------------------------------------------------
    # LEARN — add knowledge without retraining
    # -------------------------------------------------------------------------
    
    def learn_concept(
        self,
        id: str,
        name: str,
        domain: str,
        concept_type: str,
        description: str = "",
    ) -> Concept:
        """Add a new concept to the knowledge graph."""
        concept = Concept(
            id=id,
            name=name,
            domain=domain,
            concept_type=concept_type,
            description=description,
        )
        self.graph.add_concept(concept)
        return concept
    
    def learn_relation(
        self,
        source_id: str,
        target_id: str,
        relation_type: str,
        weight: float = 1.0,
        duration_days: int | None = None,
        source_url: str | None = None,
    ) -> Relation:
        """Add a new relation to the knowledge graph."""
        rel = Relation(
            source_id=source_id,
            target_id=target_id,
            relation_type=RelationType(relation_type),
            weight=weight,
            duration_days=duration_days,
            source_url=source_url,
        )
        self.graph.add_relation(rel)
        return rel
    
    # -------------------------------------------------------------------------
    # ASK — full pipeline with optional LLM
    # -------------------------------------------------------------------------
    
    def ask(
        self,
        question: str,
        predict: bool = True,
    ) -> dict:
        """Full pipeline: context + prediction + optional LLM response.
        
        Returns structured output with all components.
        """
        result = {
            "question": question,
            "context": self.context_for(question),
            "prediction": None,
            "response": None,
        }
        
        # Try to make a prediction
        if predict:
            try:
                pred = self.predict(question)
                result["prediction"] = {
                    "probability": pred.probability,
                    "confidence_interval": pred.confidence_interval,
                    "analogs": [
                        {"name": a.name, "similarity": a.structural_similarity, "outcome": a.outcome}
                        for a in pred.analogs[:5]
                    ],
                    "reasoning": pred.reasoning,
                }
            except ValueError:
                pass  # No target concept found
        
        # Generate response with LLM if available
        if self.llm:
            prompt = self._build_prompt(question, result)
            result["response"] = self.llm(prompt)
        
        return result
    
    def _build_prompt(self, question: str, context: dict) -> str:
        """Build prompt for LLM with structural context."""
        parts = [
            "You have access to a structural knowledge substrate. Use it to ground your response.",
            "",
        ]
        
        if context.get("context"):
            parts.append(context["context"])
            parts.append("")
        
        if context.get("prediction"):
            pred = context["prediction"]
            parts.append("[STRUCTURAL PREDICTION]")
            parts.append(f"P(yes) = {pred['probability']:.0%}")
            parts.append(f"Confidence: [{pred['confidence_interval'][0]:.0%}, {pred['confidence_interval'][1]:.0%}]")
            parts.append(f"Reasoning: {pred['reasoning']}")
            parts.append("[/STRUCTURAL PREDICTION]")
            parts.append("")
        
        parts.append(f"Question: {question}")
        parts.append("")
        parts.append("Provide a grounded response. Be explicit about uncertainty. Cite structural analogs.")
        
        return "\n".join(parts)
    
    # -------------------------------------------------------------------------
    # STORAGE
    # -------------------------------------------------------------------------
    
    def _load_forecasts(self) -> None:
        if self.forecasts_path.exists():
            self._forecasts = json.loads(self.forecasts_path.read_text())
    
    def _save_forecasts(self) -> None:
        self.forecasts_path.write_text(json.dumps(self._forecasts, indent=2))
    
    def _store_forecast(self, prediction: Prediction) -> str:
        import hashlib
        
        forecast_id = "f-" + hashlib.sha256(
            f"{prediction.question}{prediction.created_at.isoformat()}".encode()
        ).hexdigest()[:12]
        
        self._forecasts[forecast_id] = {
            "id": forecast_id,
            "question": prediction.question,
            "probability": prediction.probability,
            "confidence_interval": prediction.confidence_interval,
            "target_concept": prediction.target_concept_id,
            "created_at": prediction.created_at.isoformat(),
            "deadline": prediction.deadline.isoformat() if prediction.deadline else None,
            "outcome": None,
            "resolved_at": None,
        }
        
        self._save_forecasts()
        return forecast_id
    
    # -------------------------------------------------------------------------
    # STATS
    # -------------------------------------------------------------------------
    
    def stats(self) -> dict:
        graph_stats = self.graph.stats()
        
        forecasts = list(self._forecasts.values())
        resolved = [f for f in forecasts if f.get("outcome") is not None]
        
        return {
            "graph": graph_stats,
            "forecasts": {
                "total": len(forecasts),
                "resolved": len(resolved),
                "pending": len(forecasts) - len(resolved),
            },
            "calibration": self.calibration(),
        }


# =============================================================================
# OLLAMA INTEGRATION
# =============================================================================

def ollama(model: str = "mistral:7b") -> Callable[[str], str]:
    """Create an Ollama LLM function.
    
    Usage:
        substrate = Substrate("knowledge/", llm=ollama("mistral:7b"))
    """
    def call(prompt: str) -> str:
        try:
            result = subprocess.run(
                ["ollama", "run", model],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=120,
            )
            return result.stdout.strip()
        except FileNotFoundError:
            return "[Ollama not installed]"
        except subprocess.TimeoutExpired:
            return "[Timeout]"
    
    return call


# =============================================================================
# DEMO
# =============================================================================

if __name__ == "__main__":
    from case_ai_act import build_ai_act_graph
    
    print("=" * 70)
    print("SUBSTRATE API — External Cognitive System")
    print("=" * 70)
    
    # Build knowledge graph
    print("\n1. Building knowledge graph...")
    g = build_ai_act_graph("demo_substrate/graph")
    
    # Create substrate
    print("2. Creating substrate...")
    substrate = Substrate("demo_substrate")
    substrate.graph = g
    substrate.predictor = StructuralPredictor(g)
    
    # Get context for a question
    print("\n3. Context for 'AI Act implementation':")
    print("-" * 50)
    context = substrate.context_for("AI Act implementation Sweden")
    print(context)
    
    # Make a prediction
    print("\n4. Structural prediction:")
    print("-" * 50)
    pred = substrate.predict(
        question="Will Sweden implement the EU AI Act on time?",
        target_concept="swedish_ai_act_impl",
        deadline=datetime(2027, 8, 2, tzinfo=timezone.utc),
    )
    print(pred.summary())
    
    # Full pipeline
    print("\n5. Full ask() pipeline:")
    print("-" * 50)
    result = substrate.ask("Will Sweden implement AI Act before the deadline?")
    print(f"Question: {result['question']}")
    print(f"Prediction: {result['prediction']['probability']:.0%}" if result['prediction'] else "No prediction")
    print(f"Reasoning: {result['prediction']['reasoning']}" if result['prediction'] else "")
    
    # Stats
    print("\n6. Substrate stats:")
    print("-" * 50)
    stats = substrate.stats()
    print(f"Concepts: {stats['graph']['concepts']}")
    print(f"Relations: {stats['graph']['relations']}")
    print(f"Domains: {', '.join(stats['graph']['domains'])}")
    print(f"Forecasts: {stats['forecasts']['total']} ({stats['forecasts']['pending']} pending)")
    
    print("\n" + "=" * 70)
    print("Substrate ready. Connect any LLM:")
    print("  substrate = Substrate('demo_substrate', llm=ollama('mistral:7b'))")
    print("  result = substrate.ask('Your question here')")
    print("=" * 70)
