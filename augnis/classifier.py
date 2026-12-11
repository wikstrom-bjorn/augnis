"""Query classifier: Route questions to the right substrate mode.

Three modes:
1. PREDICTION — uncertain future → structural analogy, P(X), CI
2. KNOWLEDGE — needs update → delta injection, sources
3. FACT — model knows → don't interfere
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Callable


class QueryType(Enum):
    """Type of query determines how substrate responds."""
    
    PREDICTION = "prediction"   # Uncertain future → analogy + probability
    KNOWLEDGE = "knowledge"     # Needs update → delta injection
    FACT = "fact"               # Model knows → minimal interference


@dataclass
class ClassifiedQuery:
    """A classified query with routing decision."""
    
    query: str
    query_type: QueryType
    confidence: float           # How confident are we in classification
    
    # Extracted features
    is_future: bool = False
    is_uncertain: bool = False
    is_verifiable: bool = False
    has_deadline: bool = False
    
    # Reasoning
    signals: list[str] = None
    
    def __post_init__(self):
        if self.signals is None:
            self.signals = []


# =============================================================================
# SIGNAL PATTERNS
# =============================================================================

# Prediction signals (future, uncertain, probability)
PREDICTION_SIGNALS = {
    # Future markers
    r'\bwill\b': 0.3,
    r'\bgoing to\b': 0.3,
    r'\bby \d{4}\b': 0.4,           # "by 2027"
    r'\bwithin \d+': 0.3,           # "within 2 years"
    r'\bbefore\b': 0.2,
    r'\bby (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)': 0.3,
    
    # Swedish future
    r'\bkommer\b': 0.3,
    r'\bska\b': 0.2,
    r'\binnan\b': 0.2,
    r'\binom \d+': 0.3,
    
    # Uncertainty markers
    r'\blikely\b': 0.3,
    r'\bunlikely\b': 0.3,
    r'\bprobab(ly|ility)\b': 0.4,
    r'\bchance\b': 0.3,
    r'\brisk\b': 0.2,
    r'\bforecast\b': 0.5,
    r'\bpredict\b': 0.5,
    r'\bestimate\b': 0.3,
    
    # Question forms
    r'^will\b': 0.4,
    r'\?$': 0.1,
}

# Knowledge signals (how, what, explain, update)
KNOWLEDGE_SIGNALS = {
    r'\bhow does\b': 0.4,
    r'\bwhat is\b': 0.3,
    r'\bexplain\b': 0.3,
    r'\bdescribe\b': 0.3,
    r'\bwhat are\b': 0.3,
    r'\bcurrent\b': 0.2,
    r'\blatest\b': 0.3,
    r'\brecent\b': 0.3,
    r'\bupdate\b': 0.3,
    r'\bnew\b': 0.1,
    
    # Swedish
    r'\bhur fungerar\b': 0.4,
    r'\bvad är\b': 0.3,
    r'\bförklara\b': 0.3,
    r'\bsenaste\b': 0.3,
    r'\baktuell\b': 0.2,
}

# Fact signals (past, historical, did, was)
FACT_SIGNALS = {
    r'\bwas\b': 0.3,
    r'\bwere\b': 0.3,
    r'\bdid\b': 0.3,
    r'\bhappened\b': 0.3,
    r'\bin \d{4}\b': 0.2,           # "in 2018"
    r'\blast year\b': 0.2,
    r'\bhistor(y|ical)\b': 0.3,
    
    # Swedish
    r'\bvar\b': 0.2,
    r'\bblev\b': 0.3,
    r'\bhände\b': 0.3,
    r'\bförra\b': 0.2,
}


# =============================================================================
# CLASSIFIER
# =============================================================================

class QueryClassifier:
    """Classify queries to route to appropriate substrate mode."""
    
    def __init__(
        self,
        prediction_threshold: float = 0.4,
        knowledge_threshold: float = 0.3,
    ):
        self.prediction_threshold = prediction_threshold
        self.knowledge_threshold = knowledge_threshold
    
    def classify(self, query: str) -> ClassifiedQuery:
        """Classify a query."""
        
        query_lower = query.lower().strip()
        
        # Calculate scores
        pred_score, pred_signals = self._score(query_lower, PREDICTION_SIGNALS)
        know_score, know_signals = self._score(query_lower, KNOWLEDGE_SIGNALS)
        fact_score, fact_signals = self._score(query_lower, FACT_SIGNALS)
        
        # Normalize
        total = pred_score + know_score + fact_score + 0.1
        pred_norm = pred_score / total
        know_norm = know_score / total
        fact_norm = fact_score / total
        
        # Determine type
        if pred_score >= self.prediction_threshold and pred_norm > know_norm and pred_norm > fact_norm:
            query_type = QueryType.PREDICTION
            confidence = pred_norm
            signals = pred_signals
        elif know_score >= self.knowledge_threshold and know_norm > fact_norm:
            query_type = QueryType.KNOWLEDGE
            confidence = know_norm
            signals = know_signals
        else:
            query_type = QueryType.FACT
            confidence = max(fact_norm, 1 - pred_norm - know_norm)
            signals = fact_signals
        
        # Extract features
        is_future = any(re.search(p, query_lower) for p in [
            r'\bwill\b', r'\bgoing to\b', r'\bby \d{4}', r'\bkommer\b'
        ])
        
        has_deadline = bool(re.search(r'\bby \d{4}|\binom \d+|\bwithin \d+', query_lower))
        
        is_uncertain = any(re.search(p, query_lower) for p in [
            r'\blikely\b', r'\bunlikely\b', r'\bprobab', r'\bchance\b', r'\brisk\b'
        ])
        
        return ClassifiedQuery(
            query=query,
            query_type=query_type,
            confidence=confidence,
            is_future=is_future,
            is_uncertain=is_uncertain,
            has_deadline=has_deadline,
            signals=signals,
        )
    
    def _score(self, text: str, patterns: dict[str, float]) -> tuple[float, list[str]]:
        """Score text against patterns."""
        score = 0.0
        matched = []
        
        for pattern, weight in patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                score += weight
                matched.append(pattern)
        
        return score, matched


# =============================================================================
# INTEGRATION WITH SUBSTRATE
# =============================================================================

class SmartSubstrate:
    """Substrate with automatic query routing."""
    
    def __init__(self, substrate):
        self.substrate = substrate
        self.classifier = QueryClassifier()
    
    def ask(self, query: str) -> dict:
        """Route query to appropriate mode."""
        
        classified = self.classifier.classify(query)
        
        result = {
            "query": query,
            "classification": {
                "type": classified.query_type.value,
                "confidence": classified.confidence,
                "is_future": classified.is_future,
                "has_deadline": classified.has_deadline,
                "signals": classified.signals,
            },
            "context": None,
            "prediction": None,
            "mode_used": None,
        }
        
        if classified.query_type == QueryType.PREDICTION:
            # Use structural analogy
            result["mode_used"] = "structural_analogy"
            try:
                pred = self.substrate.predict(query)
                result["prediction"] = {
                    "probability": pred.probability,
                    "confidence_interval": pred.confidence_interval,
                    "analogs": [
                        {"name": a.name, "similarity": a.structural_similarity, "outcome": a.outcome}
                        for a in pred.analogs[:5]
                    ],
                    "reasoning": pred.reasoning,
                }
                result["context"] = self._format_prediction_context(pred)
            except Exception as e:
                result["error"] = str(e)
                result["context"] = self.substrate.context_for(query)
        
        elif classified.query_type == QueryType.KNOWLEDGE:
            # Use delta injection
            result["mode_used"] = "delta_injection"
            # TODO: Implement delta lookup
            result["context"] = self.substrate.context_for(query)
        
        else:  # FACT
            # Minimal interference
            result["mode_used"] = "minimal"
            result["context"] = ""  # Let model answer from its training
        
        return result
    
    def _format_prediction_context(self, pred) -> str:
        """Format prediction for model context."""
        lines = [
            "[STRUCTURAL PREDICTION]",
            f"Probability: {pred.probability:.0%}",
            f"Confidence interval: [{pred.confidence_interval[0]:.0%}, {pred.confidence_interval[1]:.0%}]",
        ]
        
        if pred.base_rate is not None:
            lines.append(f"Base rate from analogs: {pred.base_rate:.0%}")
        
        lines.append("\nKey analogs:")
        for a in pred.analogs[:4]:
            outcome = f" → {a.outcome}" if a.outcome else ""
            lines.append(f"  • {a.name} (τ={a.structural_similarity:.2f}){outcome}")
        
        if pred.reasoning:
            lines.append(f"\nReasoning: {pred.reasoning}")
        
        lines.append("[/STRUCTURAL PREDICTION]")
        
        return "\n".join(lines)


# =============================================================================
# DEMO
# =============================================================================

if __name__ == "__main__":
    classifier = QueryClassifier()
    
    test_queries = [
        # Predictions
        "Will Sweden implement the EU AI Act by August 2027?",
        "What is the probability that NIS2 causes delays?",
        "Kommer AI-regleringen att försenas?",
        
        # Knowledge
        "How does ATP synthesis work in mitochondria?",
        "What are the latest updates on AI Act enforcement?",
        "Hur fungerar EU:s AI-förordning?",
        
        # Facts
        "Was GDPR implemented on time in Sweden?",
        "When did the EU AI Act enter into force?",
        "What happened with NIS2 in 2024?",
    ]
    
    print("=" * 70)
    print("QUERY CLASSIFICATION")
    print("=" * 70)
    
    for query in test_queries:
        result = classifier.classify(query)
        print(f"\n{query}")
        print(f"  → {result.query_type.value.upper()} (confidence: {result.confidence:.0%})")
        print(f"    Future: {result.is_future}, Deadline: {result.has_deadline}")
        if result.signals:
            print(f"    Signals: {result.signals[:3]}")
