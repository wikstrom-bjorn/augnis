"""Extended domain knowledge graphs for Augnis.

Domains:
- Geopolitics (elections, conflicts, sanctions)
- Economics (rates, inflation, recession)
- Tech (product launches, acquisitions)
- Science (breakthroughs, publications)
"""

from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from augnis import (
    KnowledgeGraph, Concept, Relation, RelationType,
    CausalDAG, CausalNode, CausalEdge, CausalType,
)


# =============================================================================
# GEOPOLITICS DOMAIN
# =============================================================================

def build_geopolitics_graph(path: str = "domains/geopolitics") -> KnowledgeGraph:
    """Build knowledge graph for geopolitics domain."""
    
    g = KnowledgeGraph(path)
    
    # --- Elections ---
    elections = [
        Concept("us_election_2024", "US Presidential Election 2024", "elections", "election",
                properties={"date": "2024-11-05", "outcome": "trump", "predicted_winner": "biden"}),
        Concept("us_election_2020", "US Presidential Election 2020", "elections", "election",
                properties={"date": "2020-11-03", "outcome": "biden", "contested": True}),
        Concept("uk_election_2024", "UK General Election 2024", "elections", "election",
                properties={"date": "2024-07-04", "outcome": "labour", "landslide": True}),
        Concept("france_election_2027", "French Presidential Election 2027", "elections", "election",
                properties={"date": "2027-04", "outcome": None}),
        Concept("eu_election_2024", "EU Parliament Election 2024", "elections", "election",
                properties={"date": "2024-06", "shift": "right", "turnout": 0.51}),
    ]
    
    # --- Conflicts ---
    conflicts = [
        Concept("ukraine_war", "Ukraine War", "conflicts", "war",
                properties={"start": "2022-02-24", "ongoing": True, "type": "conventional"}),
        Concept("gaza_war", "Gaza War", "conflicts", "war",
                properties={"start": "2023-10-07", "ongoing": True}),
        Concept("taiwan_tension", "Taiwan Strait Tensions", "conflicts", "tension",
                properties={"risk_level": "high", "military_exercises": True}),
    ]
    
    # --- Sanctions ---
    sanctions = [
        Concept("russia_sanctions", "Russia Sanctions 2022", "sanctions", "sanctions",
                properties={"target": "russia", "scope": "comprehensive", "effectiveness": 0.4}),
        Concept("china_tech_sanctions", "China Tech Sanctions", "sanctions", "sanctions",
                properties={"target": "china", "sector": "semiconductors", "escalating": True}),
        Concept("iran_sanctions", "Iran Sanctions", "sanctions", "sanctions",
                properties={"target": "iran", "type": "nuclear", "duration_years": 40}),
    ]
    
    # --- Institutions ---
    institutions = [
        Concept("nato", "NATO", "institutions", "alliance",
                properties={"members": 32, "expansion": "finland_sweden"}),
        Concept("un", "United Nations", "institutions", "organization",
                properties={"veto_powers": 5, "effectiveness": 0.3}),
        Concept("eu", "European Union", "institutions", "union",
                properties={"members": 27, "challenges": ["migration", "economy"]}),
    ]
    
    for c in elections + conflicts + sanctions + institutions:
        g.add_concept(c)
    
    # --- Relations ---
    relations = [
        # Election patterns
        Relation("us_election_2020", "us_election_2024", RelationType.PRECEDES),
        Relation("us_election_2020", "us_election_2024", RelationType.ANALOGOUS_TO, weight=0.8),
        Relation("uk_election_2024", "france_election_2027", RelationType.ANALOGOUS_TO, weight=0.6),
        
        # Conflict-sanction links
        Relation("ukraine_war", "russia_sanctions", RelationType.TRIGGERS),
        Relation("russia_sanctions", "ukraine_war", RelationType.MODULATES),
        
        # Institution responses
        Relation("ukraine_war", "nato", RelationType.TRIGGERS),  # Expansion
        
        # Cross-domain analogy
        Relation("russia_sanctions", "iran_sanctions", RelationType.ANALOGOUS_TO, weight=0.7),
        Relation("china_tech_sanctions", "russia_sanctions", RelationType.ANALOGOUS_TO, weight=0.5),
    ]
    
    for r in relations:
        g.add_relation(r)
    
    return g


def build_geopolitics_causal(path: str = "domains/geopolitics_causal") -> CausalDAG:
    """Build causal DAG for geopolitics domain."""
    
    dag = CausalDAG()
    
    # Nodes
    nodes = [
        CausalNode("incumbent_approval", "Incumbent Approval", "elections", base_rate=0.45),
        CausalNode("economy", "Economic Conditions", "economics", base_rate=0.5),
        CausalNode("incumbent_win", "Incumbent Wins", "elections", base_rate=0.55),
        CausalNode("polarization", "Political Polarization", "society", base_rate=0.7),
        CausalNode("turnout", "Voter Turnout", "elections", base_rate=0.5),
        CausalNode("conflict_risk", "Conflict Risk", "security", base_rate=0.3),
        CausalNode("sanctions_intensity", "Sanctions Intensity", "policy", base_rate=0.5),
        CausalNode("diplomatic_resolution", "Diplomatic Resolution", "outcome", base_rate=0.3),
    ]
    
    for node in nodes:
        dag.add_node(node)
    
    # Causal edges
    edges = [
        # Economy affects elections
        CausalEdge("economy", "incumbent_approval", CausalType.CAUSES, strength=0.6, confidence=0.9),
        CausalEdge("incumbent_approval", "incumbent_win", CausalType.CAUSES, strength=0.7, confidence=0.85),
        
        # Polarization effects
        CausalEdge("polarization", "turnout", CausalType.MODULATES, strength=0.3, confidence=0.7),
        CausalEdge("polarization", "conflict_risk", CausalType.CAUSES, strength=0.4, confidence=0.6),
        
        # Sanctions and diplomacy
        CausalEdge("conflict_risk", "sanctions_intensity", CausalType.TRIGGERS, strength=0.7, confidence=0.8),
        CausalEdge("sanctions_intensity", "diplomatic_resolution", CausalType.PREVENTS, strength=0.4, confidence=0.6),
        # Note: removed sanctions→conflict edge to avoid cycle; real world has feedback but DAG can't
    ]
    
    for edge in edges:
        dag.add_edge(edge)
    
    return dag


# =============================================================================
# ECONOMICS DOMAIN
# =============================================================================

def build_economics_graph(path: str = "domains/economics") -> KnowledgeGraph:
    """Build knowledge graph for economics domain."""
    
    g = KnowledgeGraph(path)
    
    # --- Central Banks ---
    banks = [
        Concept("fed", "Federal Reserve", "central_banks", "institution",
                properties={"currency": "USD", "mandate": "dual"}),
        Concept("ecb", "European Central Bank", "central_banks", "institution",
                properties={"currency": "EUR", "mandate": "price_stability"}),
        Concept("boj", "Bank of Japan", "central_banks", "institution",
                properties={"currency": "JPY", "policy": "ycc"}),
    ]
    
    # --- Rate Decisions ---
    rates = [
        Concept("fed_hike_2022", "Fed Rate Hikes 2022", "monetary_policy", "rate_cycle",
                properties={"direction": "up", "magnitude_bps": 425, "speed": "fast"}),
        Concept("fed_pivot_2024", "Fed Pivot 2024", "monetary_policy", "rate_decision",
                properties={"direction": "down", "first_cut": "2024-09-18"}),
        Concept("ecb_hike_2022", "ECB Rate Hikes 2022", "monetary_policy", "rate_cycle",
                properties={"direction": "up", "lag_vs_fed_months": 4}),
    ]
    
    # --- Recessions ---
    recessions = [
        Concept("gfc_2008", "Global Financial Crisis 2008", "recessions", "crisis",
                properties={"trigger": "subprime", "duration_months": 18, "gdp_drop": -4.3}),
        Concept("covid_recession", "COVID Recession 2020", "recessions", "crisis",
                properties={"trigger": "pandemic", "duration_months": 2, "recovery": "v_shaped"}),
        Concept("us_recession_2025", "US Recession 2025?", "recessions", "forecast",
                properties={"probability": None, "indicators": ["yield_curve", "unemployment"]}),
    ]
    
    # --- Inflation ---
    inflation = [
        Concept("inflation_2022", "Inflation Surge 2022", "inflation", "event",
                properties={"peak_us": 9.1, "peak_eu": 10.6, "cause": "supply_demand"}),
        Concept("inflation_1970s", "1970s Stagflation", "inflation", "event",
                properties={"peak_us": 14.8, "cause": "oil_shock", "duration_years": 10}),
    ]
    
    for c in banks + rates + recessions + inflation:
        g.add_concept(c)
    
    # --- Relations ---
    relations = [
        # Rate cycle patterns
        Relation("fed_hike_2022", "ecb_hike_2022", RelationType.PRECEDES),
        Relation("fed_hike_2022", "fed_pivot_2024", RelationType.PRECEDES),
        
        # Inflation-rates link
        Relation("inflation_2022", "fed_hike_2022", RelationType.TRIGGERS),
        Relation("inflation_2022", "inflation_1970s", RelationType.ANALOGOUS_TO, weight=0.5),
        
        # Recession patterns
        Relation("gfc_2008", "covid_recession", RelationType.ANALOGOUS_TO, weight=0.4),
        Relation("fed_hike_2022", "us_recession_2025", RelationType.TRIGGERS),
        
        # Cross-domain
        Relation("gfc_2008", "us_recession_2025", RelationType.ANALOGOUS_TO, weight=0.6),
    ]
    
    for r in relations:
        g.add_relation(r)
    
    return g


def build_economics_causal() -> CausalDAG:
    """Build causal DAG for economics domain."""
    
    dag = CausalDAG()
    
    nodes = [
        CausalNode("inflation", "Inflation Rate", "prices", base_rate=0.5),
        CausalNode("fed_rate", "Fed Funds Rate", "policy", base_rate=0.5),
        CausalNode("unemployment", "Unemployment", "labor", base_rate=0.4),
        CausalNode("gdp_growth", "GDP Growth", "output", base_rate=0.5),
        CausalNode("recession", "Recession", "output", base_rate=0.15),
        CausalNode("yield_curve", "Yield Curve Inversion", "markets", base_rate=0.2),
        CausalNode("consumer_confidence", "Consumer Confidence", "sentiment", base_rate=0.5),
        CausalNode("housing_prices", "Housing Prices", "assets", base_rate=0.5),
    ]
    
    for node in nodes:
        dag.add_node(node)
    
    edges = [
        # Fed reaction function
        CausalEdge("inflation", "fed_rate", CausalType.CAUSES, strength=0.8, confidence=0.9),
        
        # Rate effects (downstream only)
        CausalEdge("fed_rate", "gdp_growth", CausalType.MODULATES, strength=0.6, confidence=0.8),
        CausalEdge("fed_rate", "housing_prices", CausalType.MODULATES, strength=0.7, confidence=0.85),
        
        # Recession indicators
        CausalEdge("yield_curve", "recession", CausalType.CAUSES, strength=0.6, confidence=0.75),
        CausalEdge("gdp_growth", "recession", CausalType.MODULATES, strength=0.8, confidence=0.9),
        CausalEdge("consumer_confidence", "gdp_growth", CausalType.CAUSES, strength=0.4, confidence=0.7),
        
        # Unemployment path (no cycles)
        CausalEdge("recession", "unemployment", CausalType.CAUSES, strength=0.7, confidence=0.9),
    ]
    
    for edge in edges:
        dag.add_edge(edge)
    
    return dag


# =============================================================================
# TECH DOMAIN
# =============================================================================

def build_tech_graph(path: str = "domains/tech") -> KnowledgeGraph:
    """Build knowledge graph for tech domain."""
    
    g = KnowledgeGraph(path)
    
    # --- AI Models ---
    models = [
        Concept("gpt4", "GPT-4", "ai_models", "llm",
                properties={"release": "2023-03-14", "org": "openai", "params": "1.7T"}),
        Concept("gpt5", "GPT-5", "ai_models", "llm",
                properties={"release": None, "org": "openai", "announced": False}),
        Concept("claude3", "Claude 3", "ai_models", "llm",
                properties={"release": "2024-03-04", "org": "anthropic"}),
        Concept("gemini", "Gemini", "ai_models", "llm",
                properties={"release": "2023-12-06", "org": "google"}),
    ]
    
    # --- Companies ---
    companies = [
        Concept("openai", "OpenAI", "companies", "ai_company",
                properties={"valuation_b": 150, "employees": 1500}),
        Concept("anthropic", "Anthropic", "companies", "ai_company",
                properties={"valuation_b": 18, "employees": 500}),
        Concept("nvidia", "NVIDIA", "companies", "semiconductor",
                properties={"market_cap_t": 3.0, "gpu_monopoly": True}),
    ]
    
    # --- Acquisitions ---
    acquisitions = [
        Concept("ms_activision", "Microsoft-Activision", "acquisitions", "acquisition",
                properties={"value_b": 69, "approved": True, "duration_months": 21}),
        Concept("adobe_figma", "Adobe-Figma", "acquisitions", "acquisition",
                properties={"value_b": 20, "approved": False, "blocked_by": "regulators"}),
    ]
    
    for c in models + companies + acquisitions:
        g.add_concept(c)
    
    # --- Relations ---
    relations = [
        # Model release patterns
        Relation("gpt4", "gpt5", RelationType.PRECEDES),
        Relation("gpt4", "claude3", RelationType.ANALOGOUS_TO, weight=0.8),
        
        # Company-model
        Relation("openai", "gpt4", RelationType.CONTAINS),
        Relation("anthropic", "claude3", RelationType.CONTAINS),
        
        # Acquisition patterns
        Relation("ms_activision", "adobe_figma", RelationType.ANALOGOUS_TO, weight=0.6),
    ]
    
    for r in relations:
        g.add_relation(r)
    
    return g


# =============================================================================
# UNIFIED WORLD MODEL
# =============================================================================

class WorldModel:
    """Unified world model combining all domains."""
    
    def __init__(self, path: str = "worldmodel"):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        
        # Knowledge graphs by domain
        self.graphs: dict[str, KnowledgeGraph] = {}
        
        # Causal DAGs by domain
        self.causals: dict[str, CausalDAG] = {}
        
        # Cross-domain links
        self.cross_domain: list[Relation] = []
    
    def add_domain(self, name: str, graph: KnowledgeGraph, causal: CausalDAG | None = None):
        """Add a domain to the world model."""
        self.graphs[name] = graph
        if causal:
            self.causals[name] = causal
    
    def link_domains(self, source_domain: str, source_concept: str,
                     target_domain: str, target_concept: str,
                     relation_type: RelationType, weight: float = 0.5):
        """Create cross-domain link."""
        rel = Relation(
            source_id=f"{source_domain}:{source_concept}",
            target_id=f"{target_domain}:{target_concept}",
            relation_type=relation_type,
            weight=weight,
            properties={"cross_domain": True}
        )
        self.cross_domain.append(rel)
    
    def find_analogs(self, concept_id: str, domain: str | None = None) -> list[tuple[str, str, float]]:
        """Find structural analogs across all domains."""
        analogs = []
        
        # Search in specified domain or all
        domains_to_search = [domain] if domain else list(self.graphs.keys())
        
        for d in domains_to_search:
            g = self.graphs.get(d)
            if not g:
                continue
            
            # Get analogs from this domain
            for concept in g.concepts():
                if concept.id == concept_id:
                    continue
                
                # Check for explicit ANALOGOUS_TO relations
                relations = g.relations_from(concept_id)
                for rel in relations:
                    if rel.relation_type == RelationType.ANALOGOUS_TO:
                        analogs.append((d, rel.target_id, rel.weight))
        
        return sorted(analogs, key=lambda x: -x[2])
    
    def predict_with_causality(self, outcome: str, observations: dict[str, float],
                                domain: str) -> dict:
        """Make prediction using causal model."""
        
        causal = self.causals.get(domain)
        if not causal:
            return {"error": f"No causal model for domain {domain}"}
        
        # Set observations
        causal.reset()
        for node_id, value in observations.items():
            if node_id in causal.nodes:
                causal.observe(node_id, value)
        
        # Propagate
        causal.propagate()
        
        # Get outcome
        if outcome not in causal.nodes:
            return {"error": f"Outcome {outcome} not in causal model"}
        
        prob = causal.nodes[outcome].state
        
        return {
            "outcome": outcome,
            "probability": prob,
            "observations": observations,
            "domain": domain,
        }


def build_world_model() -> WorldModel:
    """Build unified world model with all domains."""
    
    wm = WorldModel()
    
    # Add domains
    wm.add_domain("geopolitics", build_geopolitics_graph(), build_geopolitics_causal())
    wm.add_domain("economics", build_economics_graph(), build_economics_causal())
    wm.add_domain("tech", build_tech_graph())
    
    # Cross-domain links
    wm.link_domains("economics", "fed_rate", "geopolitics", "incumbent_win",
                    RelationType.MODULATES, weight=0.4)
    wm.link_domains("economics", "recession", "geopolitics", "incumbent_win",
                    RelationType.MODULATES, weight=0.6)
    wm.link_domains("geopolitics", "conflict_risk", "economics", "inflation",
                    RelationType.TRIGGERS, weight=0.5)
    
    return wm


# =============================================================================
# TEST
# =============================================================================

if __name__ == "__main__":
    print("Building World Model...")
    wm = build_world_model()
    
    print(f"\nDomains: {list(wm.graphs.keys())}")
    print(f"Causal DAGs: {list(wm.causals.keys())}")
    
    # Test geopolitics causal
    print("\n=== GEOPOLITICS CAUSAL ===")
    result = wm.predict_with_causality(
        "incumbent_win",
        {"economy": 0.3, "incumbent_approval": 0.42},
        "geopolitics"
    )
    print(f"P(incumbent wins | weak economy, low approval) = {result['probability']:.1%}")
    
    result = wm.predict_with_causality(
        "incumbent_win",
        {"economy": 0.8, "incumbent_approval": 0.55},
        "geopolitics"
    )
    print(f"P(incumbent wins | strong economy, high approval) = {result['probability']:.1%}")
    
    # Test economics causal
    print("\n=== ECONOMICS CAUSAL ===")
    result = wm.predict_with_causality(
        "recession",
        {"yield_curve": 0.9, "consumer_confidence": 0.3},
        "economics"
    )
    print(f"P(recession | inverted yield curve, low confidence) = {result['probability']:.1%}")
    
    result = wm.predict_with_causality(
        "recession",
        {"gdp_growth": 0.7, "unemployment": 0.2},
        "economics"
    )
    print(f"P(recession | strong GDP, low unemployment) = {result['probability']:.1%}")
    
    # Test intervention
    print("\n=== INTERVENTION (do-calculus) ===")
    econ = wm.causals["economics"]
    
    # What if Fed raises rates?
    p_recession_raise = econ.p_given_do("recession", "fed_rate", 0.9)
    p_recession_cut = econ.p_given_do("recession", "fed_rate", 0.1)
    print(f"P(recession | do(fed_rate=high)) = {p_recession_raise:.1%}")
    print(f"P(recession | do(fed_rate=low)) = {p_recession_cut:.1%}")
    print(f"Causal effect of high rates: {p_recession_raise - p_recession_cut:+.1%}")
