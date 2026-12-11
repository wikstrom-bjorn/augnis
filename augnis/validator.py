"""Validator module for large models.

Large models (14B+, Opus, GPT-4) are already reasonably calibrated.
Injecting substrate context can INTERFERE with their reasoning.

Instead, we:
1. Let the model answer freely
2. Validate against world model structure
3. Flag inconsistencies and missing considerations
4. Optionally request correction

This is "substrate as critic" rather than "substrate as context".
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from .graph import KnowledgeGraph
from .causal import CausalDAG
from .predict import StructuralPredictor
from .classifier import QueryClassifier, QueryType


class ValidationSeverity(Enum):
    """How serious is the validation issue?"""
    
    INFO = "info"               # FYI, not wrong
    WARNING = "warning"         # Might be wrong
    ERROR = "error"             # Likely wrong
    CRITICAL = "critical"       # Definitely wrong


@dataclass
class ValidationIssue:
    """A single validation issue."""
    
    severity: ValidationSeverity
    category: str               # calibration, consistency, coverage, causality
    message: str
    evidence: str | None = None
    suggestion: str | None = None


@dataclass
class ValidationResult:
    """Result of validating a model response."""
    
    query: str
    response: str
    
    # Extracted from response
    probability: float | None = None
    confidence_interval: tuple[float, float] | None = None
    reasoning: str | None = None
    
    # Validation
    issues: list[ValidationIssue] = field(default_factory=list)
    passed: bool = True
    
    # Structural comparison
    structural_prediction: float | None = None
    structural_analogs: list[tuple[str, float]] = field(default_factory=list)
    
    # Causal check
    causal_consistency: float | None = None


def extract_probability(text: str) -> float | None:
    """Extract probability from text."""
    patterns = [
        r'(\d+(?:\.\d+)?)\s*%',
        r'probability[:\s]+(\d+(?:\.\d+)?)',
        r'(\d+(?:\.\d+)?)\s*percent',
        r'chance[:\s]+(\d+(?:\.\d+)?)',
        r'likelihood[:\s]+(\d+(?:\.\d+)?)',
        r'(\d+(?:\.\d+)?)\s*/\s*100',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            prob = float(match.group(1))
            if prob > 1:
                prob /= 100
            return max(0.01, min(0.99, prob))
    
    return None


def extract_confidence_interval(text: str) -> tuple[float, float] | None:
    """Extract CI from text."""
    patterns = [
        r'CI[:\s]*\[?\s*(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*%?\s*\]?',
        r'confidence interval[:\s]*\[?\s*(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)',
        r'between\s+(\d+(?:\.\d+)?)\s*%?\s+and\s+(\d+(?:\.\d+)?)\s*%?',
        r'(\d+(?:\.\d+)?)\s*%?\s*to\s*(\d+(?:\.\d+)?)\s*%?',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            low = float(match.group(1))
            high = float(match.group(2))
            if low > 1:
                low /= 100
            if high > 1:
                high /= 100
            return (low, high)
    
    return None


class Validator:
    """Validate model responses against world model.
    
    Usage:
        validator = Validator(graph, causal_dag)
        
        # Let model answer freely
        response = model.generate(query)
        
        # Validate
        result = validator.validate(query, response)
        
        if not result.passed:
            # Request correction or flag
            corrected = validator.request_correction(result, model)
    """
    
    def __init__(
        self,
        graph: KnowledgeGraph | None = None,
        causal: CausalDAG | None = None,
        predictor: StructuralPredictor | None = None,
        classifier: QueryClassifier | None = None,
    ):
        self.graph = graph
        self.causal = causal
        self.predictor = predictor or (StructuralPredictor(graph) if graph else None)
        self.classifier = classifier or QueryClassifier()
    
    def validate(self, query: str, response: str) -> ValidationResult:
        """Validate a model response against world model."""
        
        result = ValidationResult(query=query, response=response)
        
        # Extract claims from response
        result.probability = extract_probability(response)
        result.confidence_interval = extract_confidence_interval(response)
        
        # Classify query
        classified = self.classifier.classify(query)
        
        # Run validation checks based on query type
        if classified.query_type == QueryType.PREDICTION:
            self._validate_prediction(result)
        elif classified.query_type == QueryType.KNOWLEDGE:
            self._validate_knowledge(result)
        elif classified.query_type == QueryType.FACT:
            self._validate_fact(result)
        
        # Determine overall pass/fail
        result.passed = not any(
            issue.severity in (ValidationSeverity.ERROR, ValidationSeverity.CRITICAL)
            for issue in result.issues
        )
        
        return result
    
    def _validate_prediction(self, result: ValidationResult) -> None:
        """Validate a prediction response."""
        
        # Check 1: Did model give a probability?
        if result.probability is None:
            result.issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category="calibration",
                message="No probability given",
                suggestion="Prediction questions should include explicit P(X)",
            ))
        
        # Check 2: Did model give CI?
        if result.confidence_interval is None:
            result.issues.append(ValidationIssue(
                severity=ValidationSeverity.INFO,
                category="calibration",
                message="No confidence interval given",
                suggestion="Consider adding CI to express uncertainty range",
            ))
        
        # Check 3: Is probability extreme?
        if result.probability is not None:
            if result.probability > 0.95 or result.probability < 0.05:
                result.issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    category="calibration",
                    message=f"Extreme probability ({result.probability:.0%})",
                    suggestion="Extreme probabilities are rarely well-calibrated",
                ))
        
        # Check 4: Compare to structural prediction
        if self.predictor:
            try:
                structural = self.predictor.predict("unknown", result.query)
                result.structural_prediction = structural.probability
                result.structural_analogs = [
                    (a.concept_id, a.structural_similarity)
                    for a in structural.analogs[:5]
                ]
                
                # Check divergence
                if result.probability is not None:
                    divergence = abs(result.probability - structural.probability)
                    
                    if divergence > 0.4:
                        result.issues.append(ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            category="consistency",
                            message=f"Model ({result.probability:.0%}) diverges from structural prediction ({structural.probability:.0%})",
                            evidence=f"Structural analogs: {result.structural_analogs[:3]}",
                            suggestion="Consider the structural analogs in reasoning",
                        ))
            except Exception:
                pass
        
        # Check 5: Causal consistency
        if self.causal:
            self._check_causal_consistency(result)
    
    def _validate_knowledge(self, result: ValidationResult) -> None:
        """Validate a knowledge response."""
        
        # Check for recency indicators
        recency_words = ["recent", "latest", "current", "now", "today", "2024", "2025", "2026"]
        query_needs_recency = any(w in result.query.lower() for w in recency_words)
        
        if query_needs_recency:
            # Check if response acknowledges potential staleness
            hedges = ["as of", "may have changed", "my knowledge", "cutoff", "verify"]
            has_hedge = any(h in result.response.lower() for h in hedges)
            
            if not has_hedge:
                result.issues.append(ValidationIssue(
                    severity=ValidationSeverity.INFO,
                    category="coverage",
                    message="Query asks about recent events, but no recency hedge given",
                    suggestion="Consider adding 'as of [date]' or suggesting verification",
                ))
    
    def _validate_fact(self, result: ValidationResult) -> None:
        """Validate a factual response."""
        
        # For facts, we mostly let the model be
        # Only flag if it gives uncertainty where certainty exists
        
        uncertainty_words = ["might", "possibly", "maybe", "unclear", "uncertain"]
        has_uncertainty = any(w in result.response.lower() for w in uncertainty_words)
        
        # Check if we have this fact in graph
        if self.graph and has_uncertainty:
            # Could check if this is a known fact
            pass
    
    def _check_causal_consistency(self, result: ValidationResult) -> None:
        """Check if reasoning respects causal structure."""
        
        if not self.causal:
            return
        
        # Look for causal claims in response
        causal_patterns = [
            r'because\s+(\w+)',
            r'causes?\s+(\w+)',
            r'leads?\s+to\s+(\w+)',
            r'results?\s+in\s+(\w+)',
            r'due\s+to\s+(\w+)',
        ]
        
        claimed_causes = []
        for pattern in causal_patterns:
            matches = re.findall(pattern, result.response.lower())
            claimed_causes.extend(matches)
        
        # Check if claimed causes exist in DAG
        # (This is a simplified check)
        if claimed_causes:
            known_nodes = {n.lower() for n in self.causal.nodes.keys()}
            unknown = [c for c in claimed_causes if c not in known_nodes]
            
            if unknown:
                result.issues.append(ValidationIssue(
                    severity=ValidationSeverity.INFO,
                    category="causality",
                    message=f"Causal claims reference unknown factors: {unknown[:3]}",
                    suggestion="Consider whether these causal claims are grounded",
                ))
    
    # =========================================================================
    # CORRECTION
    # =========================================================================
    
    def build_correction_prompt(self, result: ValidationResult) -> str:
        """Build a prompt asking the model to reconsider."""
        
        lines = ["Your previous response had some potential issues:\n"]
        
        for issue in result.issues:
            if issue.severity in (ValidationSeverity.WARNING, ValidationSeverity.ERROR, ValidationSeverity.CRITICAL):
                lines.append(f"- {issue.message}")
                if issue.evidence:
                    lines.append(f"  Evidence: {issue.evidence}")
                if issue.suggestion:
                    lines.append(f"  Suggestion: {issue.suggestion}")
        
        if result.structural_prediction is not None:
            lines.append(f"\nStructural analysis suggests: {result.structural_prediction:.0%}")
            if result.structural_analogs:
                analogs_str = ", ".join(f"{a[0]} (τ={a[1]:.2f})" for a in result.structural_analogs[:3])
                lines.append(f"Based on analogs: {analogs_str}")
        
        lines.append("\nPlease reconsider your response in light of this structural evidence.")
        
        return "\n".join(lines)
    
    def request_correction(
        self,
        result: ValidationResult,
        model_fn: Callable[[str], str],
    ) -> str:
        """Request a corrected response from the model."""
        
        prompt = self.build_correction_prompt(result)
        full_prompt = f"""Original question: {result.query}

Your previous answer: {result.response}

{prompt}"""
        
        return model_fn(full_prompt)
    
    # =========================================================================
    # BATCH VALIDATION
    # =========================================================================
    
    def validate_batch(
        self,
        qa_pairs: list[tuple[str, str]],
    ) -> dict[str, Any]:
        """Validate multiple Q&A pairs and return statistics."""
        
        results = [self.validate(q, a) for q, a in qa_pairs]
        
        passed = sum(1 for r in results if r.passed)
        
        issue_counts = {}
        for r in results:
            for issue in r.issues:
                key = f"{issue.severity.value}:{issue.category}"
                issue_counts[key] = issue_counts.get(key, 0) + 1
        
        return {
            "total": len(results),
            "passed": passed,
            "pass_rate": passed / len(results) if results else 0,
            "issue_counts": issue_counts,
            "results": results,
        }


# =============================================================================
# INTEGRATION: SmartValidator for automatic mode selection
# =============================================================================

class SmartValidator:
    """Automatically choose substrate mode based on model capability.
    
    Small models (< 14B): Use substrate as CONTEXT (inject before)
    Large models (≥ 14B): Use substrate as VALIDATOR (check after)
    """
    
    def __init__(
        self,
        graph: KnowledgeGraph,
        causal: CausalDAG | None = None,
        small_model_threshold_b: float = 10.0,
    ):
        self.graph = graph
        self.causal = causal
        self.predictor = StructuralPredictor(graph)
        self.validator = Validator(graph, causal, self.predictor)
        self.threshold = small_model_threshold_b
    
    def process(
        self,
        query: str,
        model: str,
        model_fn: Callable[[str], str],
        model_size_b: float | None = None,
    ) -> dict[str, Any]:
        """Process query with appropriate substrate mode.
        
        Args:
            query: User question
            model: Model name
            model_fn: Function to call model
            model_size_b: Model size in billions (if known)
        
        Returns:
            {
                "mode": "context" | "validator",
                "response": final response,
                "validation": ValidationResult (if validator mode),
                "corrected": bool (if correction was needed),
            }
        """
        
        # Estimate model size if not given
        if model_size_b is None:
            model_size_b = self._estimate_size(model)
        
        if model_size_b < self.threshold:
            # Small model: inject context
            return self._process_with_context(query, model_fn)
        else:
            # Large model: validate after
            return self._process_with_validation(query, model_fn)
    
    def _estimate_size(self, model: str) -> float:
        """Estimate model size from name."""
        # Look for size patterns
        patterns = [
            (r'(\d+)b', lambda m: float(m.group(1))),
            (r'(\d+)B', lambda m: float(m.group(1))),
            (r':(\d+)b', lambda m: float(m.group(1))),
        ]
        
        for pattern, extract in patterns:
            match = re.search(pattern, model)
            if match:
                return extract(match)
        
        # Known models
        known = {
            "gpt-4": 1000,  # Treat as large
            "gpt-3.5": 175,
            "claude": 1000,
            "opus": 1000,
            "sonnet": 100,
            "haiku": 20,
            "phi3": 14,
            "qwen": 7,
            "llama": 7,
            "mistral": 7,
        }
        
        for name, size in known.items():
            if name.lower() in model.lower():
                return size
        
        return 7.0  # Default assumption
    
    def _process_with_context(
        self,
        query: str,
        model_fn: Callable[[str], str],
    ) -> dict[str, Any]:
        """Process with substrate as context (small models)."""
        
        # Build context
        context = self._build_context(query)
        
        prompt = f"""{context}

Question: {query}

Based on the structural knowledge above, give your best answer with calibrated probability if applicable."""
        
        response = model_fn(prompt)
        
        return {
            "mode": "context",
            "response": response,
            "corrected": False,
        }
    
    def _process_with_validation(
        self,
        query: str,
        model_fn: Callable[[str], str],
    ) -> dict[str, Any]:
        """Process with substrate as validator (large models)."""
        
        # Let model answer freely
        response = model_fn(query)
        
        # Validate
        validation = self.validator.validate(query, response)
        
        result = {
            "mode": "validator",
            "response": response,
            "validation": validation,
            "corrected": False,
        }
        
        # Request correction if needed
        if not validation.passed:
            corrected_response = self.validator.request_correction(
                validation, model_fn
            )
            result["response"] = corrected_response
            result["original_response"] = response
            result["corrected"] = True
        
        return result
    
    def _build_context(self, query: str) -> str:
        """Build structural context for query."""
        
        lines = ["[STRUCTURAL KNOWLEDGE]", ""]
        
        # Get prediction if applicable
        try:
            pred = self.predictor.predict("unknown", query)
            lines.append(f"Structural prediction: {pred.probability:.0%}")
            lines.append(f"Confidence interval: [{pred.confidence_interval[0]:.0%}, {pred.confidence_interval[1]:.0%}]")
            lines.append("")
            lines.append("Analogs:")
            for analog in pred.analogs[:3]:
                lines.append(f"  • {analog.concept_id} (τ={analog.structural_similarity:.2f})")
        except Exception:
            pass
        
        lines.append("")
        lines.append("[/STRUCTURAL KNOWLEDGE]")
        
        return "\n".join(lines)


# =============================================================================
# TEST
# =============================================================================

if __name__ == "__main__":
    # Test validation
    validator = Validator()
    
    # Good response
    good = ValidationResult(
        query="Will X happen by 2027?",
        response="I estimate 35% probability (CI 20-50%) based on historical patterns.",
    )
    good.probability = 0.35
    good.confidence_interval = (0.20, 0.50)
    
    result = validator.validate(good.query, good.response)
    print(f"Good response: passed={result.passed}, issues={len(result.issues)}")
    
    # Bad response
    bad_response = "Yes, definitely! This will absolutely happen, 99% certain."
    result = validator.validate("Will X happen?", bad_response)
    print(f"Bad response: passed={result.passed}")
    for issue in result.issues:
        print(f"  - [{issue.severity.value}] {issue.message}")
