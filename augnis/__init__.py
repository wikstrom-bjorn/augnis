"""Augnis — Augmented Cognition Substrate.

External cognitive substrate for LLMs. Structural analogy, calibrated
uncertainty, updatable knowledge. Turn any small model into a grounded reasoner.

Usage:
    from augnis import Substrate, SmartSubstrate
    
    # Create substrate
    substrate = Substrate("knowledge/")
    
    # Ask with automatic routing
    smart = SmartSubstrate(substrate)
    result = smart.ask("Will X happen by 2027?")
    # → Routes to prediction mode, returns P(X), CI, analogs
    
    # Or use directly
    pred = substrate.predict("Will X happen?", target_concept="x")
    context = substrate.context_for("How does Y work?")
"""

from .graph import (
    KnowledgeGraph,
    Concept,
    Relation,
    RelationType,
    StructuralVector,
)
from .predict import (
    StructuralPredictor,
    Prediction,
    Analog,
)
from .substrate import (
    Substrate,
    ollama,
)
from .classifier import (
    QueryClassifier,
    QueryType,
    ClassifiedQuery,
    SmartSubstrate,
)

__version__ = "0.1.0"

__all__ = [
    # Main interface
    "Substrate",
    "SmartSubstrate",
    # Graph
    "KnowledgeGraph",
    "Concept",
    "Relation",
    "RelationType",
    "StructuralVector",
    # Prediction
    "StructuralPredictor",
    "Prediction",
    "Analog",
    # Classification
    "QueryClassifier",
    "QueryType",
    "ClassifiedQuery",
    # Utilities
    "ollama",
]
