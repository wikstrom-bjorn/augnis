"""Causal reasoning module for Augnis.

Implements:
- Causal DAG with typed edges (CAUSES, PREVENTS, ENABLES)
- do-calculus: P(Y | do(X))
- Counterfactual reasoning: "If X hadn't happened, would Y?"
- Bayesian updating with evidence

Based on Pearl's causal inference framework.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable


class CausalType(Enum):
    """Types of causal relationships."""
    
    CAUSES = "causes"           # A → B: A causes B
    PREVENTS = "prevents"       # A -| B: A prevents B
    ENABLES = "enables"         # A is necessary for B
    TRIGGERS = "triggers"       # A starts B (temporal)
    MAINTAINS = "maintains"     # A keeps B active
    MODULATES = "modulates"     # A affects strength of B


@dataclass
class CausalEdge:
    """A causal relationship between two nodes."""
    
    source: str
    target: str
    causal_type: CausalType
    strength: float = 1.0       # 0-1, how strong the effect
    confidence: float = 0.8     # 0-1, how certain we are
    lag_days: int | None = None # Temporal delay
    evidence: list[str] = field(default_factory=list)
    
    def effect_size(self) -> float:
        """Net effect considering type."""
        if self.causal_type == CausalType.PREVENTS:
            return -self.strength
        return self.strength


@dataclass
class CausalNode:
    """A node in the causal graph."""
    
    id: str
    name: str
    domain: str
    
    # State
    state: float = 0.5          # 0-1, current activation/probability
    observed: bool = False      # Is this observed (evidence)?
    intervened: bool = False    # Is this under intervention (do)?
    
    # Prior
    base_rate: float = 0.5      # Prior probability
    
    # Metadata
    properties: dict = field(default_factory=dict)


class CausalDAG:
    """Directed Acyclic Graph for causal reasoning.
    
    Supports:
    - Observational: P(Y | X) — seeing X tells us about Y
    - Interventional: P(Y | do(X)) — setting X affects Y
    - Counterfactual: P(Y_x | X', Y') — if X had been x, would Y be y?
    """
    
    def __init__(self, path: str | None = None):
        self.path = Path(path) if path else None
        self.nodes: dict[str, CausalNode] = {}
        self.edges: list[CausalEdge] = []
        
        # Indices
        self._parents: dict[str, list[str]] = {}
        self._children: dict[str, list[str]] = {}
        
        if self.path and self.path.exists():
            self._load()
    
    def add_node(self, node: CausalNode) -> None:
        """Add a causal node."""
        self.nodes[node.id] = node
        if node.id not in self._parents:
            self._parents[node.id] = []
        if node.id not in self._children:
            self._children[node.id] = []
    
    def add_edge(self, edge: CausalEdge) -> None:
        """Add a causal edge."""
        # Validate
        if edge.source not in self.nodes:
            raise ValueError(f"Source node {edge.source} not found")
        if edge.target not in self.nodes:
            raise ValueError(f"Target node {edge.target} not found")
        
        # Check for cycles
        if self._would_create_cycle(edge.source, edge.target):
            raise ValueError(f"Edge {edge.source} → {edge.target} would create cycle")
        
        self.edges.append(edge)
        self._parents[edge.target].append(edge.source)
        self._children[edge.source].append(edge.target)
    
    def _would_create_cycle(self, source: str, target: str) -> bool:
        """Check if adding source → target creates a cycle."""
        # DFS from target to see if we can reach source
        visited = set()
        stack = [target]
        
        while stack:
            node = stack.pop()
            if node == source:
                return True
            if node in visited:
                continue
            visited.add(node)
            stack.extend(self._children.get(node, []))
        
        return False
    
    def parents(self, node_id: str) -> list[str]:
        """Get parent nodes (direct causes)."""
        return self._parents.get(node_id, [])
    
    def children(self, node_id: str) -> list[str]:
        """Get child nodes (direct effects)."""
        return self._children.get(node_id, [])
    
    def ancestors(self, node_id: str) -> set[str]:
        """Get all ancestor nodes (all causes)."""
        result = set()
        stack = list(self.parents(node_id))
        
        while stack:
            node = stack.pop()
            if node not in result:
                result.add(node)
                stack.extend(self.parents(node))
        
        return result
    
    def descendants(self, node_id: str) -> set[str]:
        """Get all descendant nodes (all effects)."""
        result = set()
        stack = list(self.children(node_id))
        
        while stack:
            node = stack.pop()
            if node not in result:
                result.add(node)
                stack.extend(self.children(node))
        
        return result
    
    def edge_between(self, source: str, target: str) -> CausalEdge | None:
        """Get edge between two nodes."""
        for edge in self.edges:
            if edge.source == source and edge.target == target:
                return edge
        return None
    
    # =========================================================================
    # CAUSAL INFERENCE
    # =========================================================================
    
    def observe(self, node_id: str, value: float) -> None:
        """Observe a node's value (conditioning)."""
        if node_id not in self.nodes:
            raise ValueError(f"Node {node_id} not found")
        
        node = self.nodes[node_id]
        node.state = value
        node.observed = True
        node.intervened = False
    
    def intervene(self, node_id: str, value: float) -> None:
        """Intervene on a node (do-operator).
        
        Unlike observation, intervention breaks incoming causal edges.
        """
        if node_id not in self.nodes:
            raise ValueError(f"Node {node_id} not found")
        
        node = self.nodes[node_id]
        node.state = value
        node.observed = False
        node.intervened = True
    
    def reset(self) -> None:
        """Reset all observations and interventions."""
        for node in self.nodes.values():
            node.state = node.base_rate
            node.observed = False
            node.intervened = False
    
    def propagate(self) -> dict[str, float]:
        """Propagate causal effects through the graph.
        
        Returns updated probabilities for all nodes.
        """
        # Topological sort
        order = self._topological_sort()
        
        # Propagate in order
        for node_id in order:
            node = self.nodes[node_id]
            
            # Skip if observed or intervened
            if node.observed or node.intervened:
                continue
            
            # Calculate from parents
            parent_ids = self.parents(node_id)
            if not parent_ids:
                # No parents — use base rate
                node.state = node.base_rate
            else:
                # Combine parent effects
                total_effect = 0.0
                total_weight = 0.0
                
                for parent_id in parent_ids:
                    parent = self.nodes[parent_id]
                    edge = self.edge_between(parent_id, node_id)
                    
                    if edge:
                        effect = edge.effect_size() * parent.state * edge.confidence
                        total_effect += effect
                        total_weight += edge.confidence
                
                if total_weight > 0:
                    # Weighted average shifted by base rate
                    avg_effect = total_effect / total_weight
                    node.state = node.base_rate + avg_effect * (1 - node.base_rate)
                    node.state = max(0.01, min(0.99, node.state))
                else:
                    node.state = node.base_rate
        
        return {n: self.nodes[n].state for n in self.nodes}
    
    def _topological_sort(self) -> list[str]:
        """Return nodes in topological order."""
        in_degree = {n: len(self.parents(n)) for n in self.nodes}
        queue = [n for n, d in in_degree.items() if d == 0]
        result = []
        
        while queue:
            node = queue.pop(0)
            result.append(node)
            
            for child in self.children(node):
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)
        
        return result
    
    def p_given_do(self, outcome: str, intervention: str, value: float = 1.0) -> float:
        """Calculate P(outcome | do(intervention = value)).
        
        This is the interventional probability — what happens if we SET
        intervention to value, breaking its causal parents.
        """
        self.reset()
        self.intervene(intervention, value)
        self.propagate()
        
        return self.nodes[outcome].state
    
    def p_given_observe(self, outcome: str, observation: str, value: float = 1.0) -> float:
        """Calculate P(outcome | observation = value).
        
        This is the observational probability — what we learn about outcome
        by SEEING observation.
        """
        self.reset()
        self.observe(observation, value)
        self.propagate()
        
        return self.nodes[outcome].state
    
    def causal_effect(self, intervention: str, outcome: str) -> float:
        """Calculate Average Causal Effect (ACE).
        
        ACE = P(outcome | do(intervention=1)) - P(outcome | do(intervention=0))
        """
        p1 = self.p_given_do(outcome, intervention, 1.0)
        p0 = self.p_given_do(outcome, intervention, 0.0)
        
        return p1 - p0
    
    # =========================================================================
    # COUNTERFACTUAL REASONING
    # =========================================================================
    
    def counterfactual(
        self,
        outcome: str,
        intervention: str,
        intervention_value: float,
        factual_observations: dict[str, float],
    ) -> float:
        """Counterfactual query: If intervention had been different, what would outcome be?
        
        Steps (Pearl's 3-step procedure):
        1. Abduction: Update beliefs given factual observations
        2. Action: Intervene on the counterfactual variable
        3. Prediction: Propagate to get counterfactual outcome
        
        Args:
            outcome: Node we want to predict
            intervention: Node we're changing counterfactually
            intervention_value: What we set intervention to
            factual_observations: What we actually observed
        
        Returns:
            P(outcome | do(intervention=value), observations)
        """
        # Step 1: Abduction — set observations
        self.reset()
        for node_id, value in factual_observations.items():
            if node_id in self.nodes:
                self.observe(node_id, value)
        
        # Step 2: Action — intervene
        self.intervene(intervention, intervention_value)
        
        # Step 3: Prediction — propagate
        self.propagate()
        
        return self.nodes[outcome].state
    
    def but_for(self, cause: str, effect: str, factual: dict[str, float]) -> float:
        """But-for causation test.
        
        "But for X, would Y have occurred?"
        
        Returns difference: P(Y | X=actual) - P(Y | X=0)
        """
        # Actual outcome
        actual_x = factual.get(cause, self.nodes[cause].state)
        p_actual = self.counterfactual(effect, cause, actual_x, factual)
        
        # Counterfactual: what if cause hadn't occurred?
        p_counter = self.counterfactual(effect, cause, 0.0, factual)
        
        return p_actual - p_counter
    
    # =========================================================================
    # BAYESIAN UPDATING
    # =========================================================================
    
    def update_with_evidence(
        self,
        node_id: str,
        evidence_for: float,
        evidence_against: float = 0.0,
        source: str | None = None,
    ) -> float:
        """Update node's probability with new evidence.
        
        Uses log-odds for stable updating:
        log_odds_posterior = log_odds_prior + log(likelihood_ratio)
        
        Args:
            node_id: Node to update
            evidence_for: Strength of evidence supporting (0-1)
            evidence_against: Strength of evidence opposing (0-1)
            source: Description of evidence source
        
        Returns:
            New probability
        """
        if node_id not in self.nodes:
            raise ValueError(f"Node {node_id} not found")
        
        node = self.nodes[node_id]
        prior = node.state
        
        # Convert to log-odds
        prior_odds = prior / (1 - prior) if prior < 0.99 else 99
        log_prior = math.log(prior_odds)
        
        # Evidence as likelihood ratio
        # LR > 1 means evidence supports, LR < 1 means opposes
        lr = (1 + evidence_for) / (1 + evidence_against)
        log_lr = math.log(lr)
        
        # Update
        log_posterior = log_prior + log_lr
        posterior_odds = math.exp(log_posterior)
        posterior = posterior_odds / (1 + posterior_odds)
        
        # Clip
        posterior = max(0.01, min(0.99, posterior))
        
        node.state = posterior
        
        # Record evidence
        if source:
            if "evidence_history" not in node.properties:
                node.properties["evidence_history"] = []
            node.properties["evidence_history"].append({
                "source": source,
                "lr": lr,
                "prior": prior,
                "posterior": posterior,
            })
        
        return posterior
    
    # =========================================================================
    # PERSISTENCE
    # =========================================================================
    
    def _load(self) -> None:
        """Load from disk."""
        if not self.path:
            return
        
        nodes_file = self.path / "causal_nodes.json"
        edges_file = self.path / "causal_edges.json"
        
        if nodes_file.exists():
            data = json.loads(nodes_file.read_text())
            for item in data:
                node = CausalNode(
                    id=item["id"],
                    name=item["name"],
                    domain=item["domain"],
                    base_rate=item.get("base_rate", 0.5),
                    properties=item.get("properties", {}),
                )
                self.add_node(node)
        
        if edges_file.exists():
            data = json.loads(edges_file.read_text())
            for item in data:
                edge = CausalEdge(
                    source=item["source"],
                    target=item["target"],
                    causal_type=CausalType(item["causal_type"]),
                    strength=item.get("strength", 1.0),
                    confidence=item.get("confidence", 0.8),
                    lag_days=item.get("lag_days"),
                    evidence=item.get("evidence", []),
                )
                self.add_edge(edge)
    
    def save(self) -> None:
        """Save to disk."""
        if not self.path:
            return
        
        self.path.mkdir(parents=True, exist_ok=True)
        
        nodes_data = [
            {
                "id": n.id,
                "name": n.name,
                "domain": n.domain,
                "base_rate": n.base_rate,
                "properties": n.properties,
            }
            for n in self.nodes.values()
        ]
        
        edges_data = [
            {
                "source": e.source,
                "target": e.target,
                "causal_type": e.causal_type.value,
                "strength": e.strength,
                "confidence": e.confidence,
                "lag_days": e.lag_days,
                "evidence": e.evidence,
            }
            for e in self.edges
        ]
        
        (self.path / "causal_nodes.json").write_text(
            json.dumps(nodes_data, indent=2)
        )
        (self.path / "causal_edges.json").write_text(
            json.dumps(edges_data, indent=2)
        )
    
    # =========================================================================
    # ANALYSIS
    # =========================================================================
    
    def find_confounders(self, x: str, y: str) -> set[str]:
        """Find common causes of X and Y (confounders)."""
        x_ancestors = self.ancestors(x)
        y_ancestors = self.ancestors(y)
        
        return x_ancestors & y_ancestors
    
    def find_mediators(self, x: str, y: str) -> set[str]:
        """Find nodes on causal paths from X to Y (mediators)."""
        x_descendants = self.descendants(x)
        y_ancestors = self.ancestors(y)
        
        return x_descendants & y_ancestors
    
    def causal_paths(self, source: str, target: str) -> list[list[str]]:
        """Find all directed paths from source to target."""
        paths = []
        
        def dfs(current: str, path: list[str]):
            if current == target:
                paths.append(path.copy())
                return
            
            for child in self.children(current):
                if child not in path:  # Avoid cycles
                    path.append(child)
                    dfs(child, path)
                    path.pop()
        
        dfs(source, [source])
        return paths
    
    def print_structure(self) -> None:
        """Print DAG structure."""
        print("CAUSAL DAG")
        print("=" * 50)
        
        for node_id in self._topological_sort():
            node = self.nodes[node_id]
            parents = self.parents(node_id)
            
            if parents:
                parent_str = ", ".join(parents)
                print(f"  {parent_str} → {node.name}")
            else:
                print(f"  {node.name} (root)")
        
        print("=" * 50)


# =============================================================================
# EXAMPLE: EU AI Act Causal Model
# =============================================================================

def build_ai_act_causal_model() -> CausalDAG:
    """Build causal DAG for AI Act implementation."""
    
    dag = CausalDAG()
    
    # Nodes
    nodes = [
        CausalNode("complexity", "Implementation Complexity", "regulation", base_rate=0.7),
        CausalNode("resources", "Available Resources", "capacity", base_rate=0.5),
        CausalNode("experience", "Regulatory Experience", "capacity", base_rate=0.6),
        CausalNode("political_will", "Political Will", "politics", base_rate=0.5),
        CausalNode("delay", "Implementation Delay", "outcome", base_rate=0.5),
        CausalNode("quality", "Implementation Quality", "outcome", base_rate=0.5),
        CausalNode("enforcement", "Effective Enforcement", "outcome", base_rate=0.5),
    ]
    
    for node in nodes:
        dag.add_node(node)
    
    # Causal edges
    edges = [
        # Complexity causes delay
        CausalEdge("complexity", "delay", CausalType.CAUSES, strength=0.6, confidence=0.9),
        
        # Resources prevent delay, enable quality
        CausalEdge("resources", "delay", CausalType.PREVENTS, strength=0.4, confidence=0.8),
        CausalEdge("resources", "quality", CausalType.ENABLES, strength=0.5, confidence=0.8),
        
        # Experience prevents delay, causes quality
        CausalEdge("experience", "delay", CausalType.PREVENTS, strength=0.5, confidence=0.85),
        CausalEdge("experience", "quality", CausalType.CAUSES, strength=0.4, confidence=0.8),
        
        # Political will affects resources and enforcement
        CausalEdge("political_will", "resources", CausalType.CAUSES, strength=0.5, confidence=0.7),
        CausalEdge("political_will", "enforcement", CausalType.CAUSES, strength=0.6, confidence=0.8),
        
        # Quality enables enforcement
        CausalEdge("quality", "enforcement", CausalType.ENABLES, strength=0.7, confidence=0.9),
        
        # Delay hurts quality
        CausalEdge("delay", "quality", CausalType.PREVENTS, strength=0.3, confidence=0.6),
    ]
    
    for edge in edges:
        dag.add_edge(edge)
    
    return dag


# =============================================================================
# TEST
# =============================================================================

if __name__ == "__main__":
    dag = build_ai_act_causal_model()
    dag.print_structure()
    
    print("\n--- CAUSAL QUERIES ---\n")
    
    # Observational
    p_delay = dag.p_given_observe("delay", "complexity", 0.9)
    print(f"P(delay | observe complexity=high): {p_delay:.2%}")
    
    # Interventional
    p_delay_do = dag.p_given_do("delay", "resources", 1.0)
    print(f"P(delay | do(resources=high)): {p_delay_do:.2%}")
    
    # Causal effect
    ace = dag.causal_effect("experience", "delay")
    print(f"Causal effect of experience on delay: {ace:+.2%}")
    
    # Counterfactual
    factual = {"complexity": 0.9, "experience": 0.3, "delay": 0.8}
    p_counter = dag.counterfactual("delay", "experience", 0.9, factual)
    print(f"If experience had been high, P(delay) would be: {p_counter:.2%}")
    
    # But-for test
    but_for = dag.but_for("complexity", "delay", factual)
    print(f"But-for complexity, delay difference: {but_for:+.2%}")
    
    # Bayesian update
    print("\n--- BAYESIAN UPDATE ---\n")
    dag.reset()
    prior = dag.nodes["delay"].state
    print(f"Prior P(delay): {prior:.2%}")
    
    dag.update_with_evidence("delay", evidence_for=0.3, source="NIS2 was delayed")
    print(f"After NIS2 evidence: {dag.nodes['delay'].state:.2%}")
    
    dag.update_with_evidence("delay", evidence_for=0.4, source="MDR was delayed")
    print(f"After MDR evidence: {dag.nodes['delay'].state:.2%}")
