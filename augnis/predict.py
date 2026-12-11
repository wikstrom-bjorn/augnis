"""Prediction based on structural analogy.

Uses the knowledge graph to predict outcomes based on 
structurally similar processes in other domains.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .graph import KnowledgeGraph, RelationType


@dataclass
class Analog:
    """A structural analog used for prediction."""
    concept_id: str
    name: str
    domain: str
    structural_similarity: float  # τ
    
    # Measured outcome (if known)
    outcome: str | None = None      # "on_time", "delayed", "partial"
    duration_days: int | None = None
    delay_days: int | None = None   # days past deadline
    
    # Path to outcome
    reasoning: str = ""


@dataclass
class Prediction:
    """A prediction based on structural analogy."""
    
    question: str
    target_concept_id: str
    
    # The prediction
    probability: float              # P(on time)
    confidence_interval: tuple[float, float] = (0.0, 1.0)
    
    # Evidence
    analogs: list[Analog] = field(default_factory=list)
    base_rate: float | None = None  # reference class base rate
    
    # Timing
    predicted_duration_days: int | None = None
    deadline: datetime | None = None
    
    # Metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    reasoning: str = ""
    
    def summary(self) -> str:
        lines = [
            f"PREDICTION: {self.question}",
            f"",
            f"  P(on time) = {self.probability:.0%}",
            f"  Confidence: [{self.confidence_interval[0]:.0%}, {self.confidence_interval[1]:.0%}]",
        ]
        
        if self.predicted_duration_days:
            lines.append(f"  Expected duration: {self.predicted_duration_days} days")
        
        if self.base_rate is not None:
            lines.append(f"  Base rate: {self.base_rate:.0%}")
        
        lines.append("")
        lines.append("  ANALOGS:")
        for a in self.analogs[:5]:
            outcome_str = f" → {a.outcome}" if a.outcome else ""
            duration_str = f" ({a.duration_days}d)" if a.duration_days else ""
            lines.append(
                f"    • {a.name} (τ={a.structural_similarity:.2f}){outcome_str}{duration_str}"
            )
        
        if self.reasoning:
            lines.append("")
            lines.append(f"  REASONING: {self.reasoning}")
        
        return "\n".join(lines)


class StructuralPredictor:
    """Predicts outcomes based on structural analogy in a knowledge graph."""
    
    def __init__(self, graph: KnowledgeGraph):
        self.g = graph
    
    def predict(
        self,
        target_concept_id: str,
        question: str,
        deadline: datetime | None = None,
    ) -> Prediction:
        """Predict outcome for a process based on structural analogs."""
        
        target = self.g.get_concept(target_concept_id)
        if not target:
            raise ValueError(f"Concept {target_concept_id} not found")
        
        # 1. Find structural analogs
        analogs = self._find_analogs(target_concept_id)
        
        # 2. Extract outcomes from analogs
        analogs_with_outcomes = self._extract_outcomes(analogs)
        
        # 3. Compute base rate from reference class
        base_rate = self._compute_base_rate(analogs_with_outcomes)
        
        # 4. Weight by structural similarity
        probability = self._weighted_probability(analogs_with_outcomes)
        
        # 5. Estimate duration
        predicted_duration = self._estimate_duration(analogs_with_outcomes)
        
        # 6. Confidence interval (simple: based on sample size and variance)
        ci = self._confidence_interval(analogs_with_outcomes, probability)
        
        # 7. Build reasoning
        reasoning = self._build_reasoning(analogs_with_outcomes, probability)
        
        return Prediction(
            question=question,
            target_concept_id=target_concept_id,
            probability=probability,
            confidence_interval=ci,
            analogs=analogs_with_outcomes,
            base_rate=base_rate,
            predicted_duration_days=predicted_duration,
            deadline=deadline,
            reasoning=reasoning,
        )
    
    def _find_analogs(self, concept_id: str) -> list[Analog]:
        """Find structurally similar concepts."""
        
        analogs = []
        
        # Method 1: Explicit ANALOGOUS_TO relations
        for rel in self.g.relations_from(concept_id):
            if rel.relation_type == RelationType.ANALOGOUS_TO:
                target = self.g.get_concept(rel.target_id)
                if target:
                    analogs.append(Analog(
                        concept_id=target.id,
                        name=target.name,
                        domain=target.domain,
                        structural_similarity=rel.weight,
                    ))
        
        # Method 2: Reverse ANALOGOUS_TO (things that point to us)
        for rel in self.g.relations_to(concept_id):
            if rel.relation_type == RelationType.ANALOGOUS_TO:
                source = self.g.get_concept(rel.source_id)
                if source:
                    analogs.append(Analog(
                        concept_id=source.id,
                        name=source.name,
                        domain=source.domain,
                        structural_similarity=rel.weight,
                    ))
        
        # Method 3: Computed structural similarity
        structural = self.g.analogous_structures(concept_id)
        for other_id, similarity in structural:
            # Don't duplicate explicit analogs
            if any(a.concept_id == other_id for a in analogs):
                continue
            
            other = self.g.get_concept(other_id)
            if other:
                analogs.append(Analog(
                    concept_id=other.id,
                    name=other.name,
                    domain=other.domain,
                    structural_similarity=similarity,
                ))
        
        return sorted(analogs, key=lambda a: -a.structural_similarity)
    
    def _extract_outcomes(self, analogs: list[Analog]) -> list[Analog]:
        """Extract measured outcomes for each analog."""
        
        for analog in analogs:
            # Look for INSTANCE_OF relations to outcome concepts
            for rel in self.g.relations_from(analog.concept_id):
                if rel.relation_type == RelationType.INSTANCE_OF:
                    target = self.g.get_concept(rel.target_id)
                    if target and target.domain == "outcomes":
                        analog.outcome = target.id
                        analog.duration_days = rel.duration_days
            
            # Also check if this concept TRIGGERS an implementation
            # and that implementation has an outcome
            for rel in self.g.relations_from(analog.concept_id):
                if rel.relation_type == RelationType.TRIGGERS:
                    impl = self.g.get_concept(rel.target_id)
                    if impl and "impl" in impl.id.lower():
                        # This is an implementation process, check its outcome
                        for impl_rel in self.g.relations_from(impl.id):
                            if impl_rel.relation_type == RelationType.INSTANCE_OF:
                                outcome = self.g.get_concept(impl_rel.target_id)
                                if outcome and outcome.domain == "outcomes":
                                    analog.outcome = outcome.id
                                    analog.duration_days = impl_rel.duration_days
        
        return analogs
    
    def _compute_base_rate(self, analogs: list[Analog]) -> float | None:
        """Compute base rate from analogs with known outcomes."""
        
        with_outcomes = [a for a in analogs if a.outcome is not None]
        if not with_outcomes:
            return None
        
        on_time = sum(1 for a in with_outcomes if a.outcome == "on_time")
        return on_time / len(with_outcomes)
    
    def _weighted_probability(self, analogs: list[Analog]) -> float:
        """Compute probability weighted by structural similarity."""
        
        with_outcomes = [a for a in analogs if a.outcome is not None]
        if not with_outcomes:
            return 0.5  # uninformative prior
        
        # Weight each analog's outcome by τ (structural similarity)
        total_weight = 0.0
        weighted_sum = 0.0
        
        for a in with_outcomes:
            outcome_value = 1.0 if a.outcome == "on_time" else 0.0
            weight = a.structural_similarity ** 2  # square to emphasize close analogs
            
            weighted_sum += outcome_value * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0.5
        
        return weighted_sum / total_weight
    
    def _estimate_duration(self, analogs: list[Analog]) -> int | None:
        """Estimate duration based on analogs."""
        
        with_duration = [a for a in analogs if a.duration_days is not None]
        if not with_duration:
            return None
        
        # Weighted average by τ
        total_weight = 0.0
        weighted_sum = 0.0
        
        for a in with_duration:
            weight = a.structural_similarity ** 2
            weighted_sum += a.duration_days * weight
            total_weight += weight
        
        if total_weight == 0:
            return None
        
        return int(weighted_sum / total_weight)
    
    def _confidence_interval(
        self, 
        analogs: list[Analog], 
        probability: float
    ) -> tuple[float, float]:
        """Simple confidence interval based on sample size."""
        
        with_outcomes = [a for a in analogs if a.outcome is not None]
        n = len(with_outcomes)
        
        if n == 0:
            return (0.0, 1.0)
        
        # Simple: wider interval for smaller samples
        # Using Wilson score interval approximation
        z = 1.96  # 95% confidence
        
        if n < 3:
            margin = 0.4
        elif n < 5:
            margin = 0.25
        elif n < 10:
            margin = 0.15
        else:
            margin = 0.10
        
        lower = max(0.0, probability - margin)
        upper = min(1.0, probability + margin)
        
        return (lower, upper)
    
    def _build_reasoning(self, analogs: list[Analog], probability: float) -> str:
        """Build human-readable reasoning."""
        
        with_outcomes = [a for a in analogs if a.outcome is not None]
        
        if not with_outcomes:
            return "No historical analogs with known outcomes."
        
        on_time = [a for a in with_outcomes if a.outcome == "on_time"]
        delayed = [a for a in with_outcomes if a.outcome == "delayed"]
        
        parts = []
        
        if on_time:
            names = ", ".join(a.name for a in on_time[:3])
            parts.append(f"On time: {names}")
        
        if delayed:
            names = ", ".join(a.name for a in delayed[:3])
            parts.append(f"Delayed: {names}")
        
        # Find strongest analog
        strongest = max(with_outcomes, key=lambda a: a.structural_similarity)
        parts.append(
            f"Strongest analog: {strongest.name} (τ={strongest.structural_similarity:.2f}) → {strongest.outcome}"
        )
        
        return "; ".join(parts)


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    from case_ai_act import build_ai_act_graph
    
    # Build the graph
    g = build_ai_act_graph("test_graph")
    
    # Create predictor
    predictor = StructuralPredictor(g)
    
    # Predict
    prediction = predictor.predict(
        target_concept_id="swedish_ai_act_impl",
        question="Will Sweden implement the EU AI Act on time (by August 2027)?",
        deadline=datetime(2027, 8, 2, tzinfo=timezone.utc),
    )
    
    print("=" * 70)
    print(prediction.summary())
    print("=" * 70)
