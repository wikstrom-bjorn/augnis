"""AI Act Implementation Case — the actual knowledge graph.

50 real concepts. Typed relations. Measured durations where known.
This is what we predict FROM.
"""

from datetime import datetime, timezone
from pathlib import Path

from graph import KnowledgeGraph, Concept, Relation, RelationType


def build_ai_act_graph(path: str | Path) -> KnowledgeGraph:
    """Build the knowledge graph for AI Act implementation prediction."""
    
    g = KnowledgeGraph(path)
    
    # =========================================================================
    # DOMAIN: eu_regulation — EU directives and regulations
    # =========================================================================
    
    concepts_eu = [
        Concept(
            id="eu_ai_act",
            name="EU AI Act",
            domain="eu_regulation",
            concept_type="regulation",
            description="Regulation (EU) 2024/1689 on artificial intelligence",
            properties={"entry_into_force": "2024-08-01", "full_application": "2027-08-02"},
        ),
        Concept(
            id="gdpr",
            name="GDPR",
            domain="eu_regulation",
            concept_type="regulation",
            description="General Data Protection Regulation (EU) 2016/679",
            properties={"entry_into_force": "2016-05-24", "full_application": "2018-05-25"},
        ),
        Concept(
            id="nis2",
            name="NIS2 Directive",
            domain="eu_regulation",
            concept_type="directive",
            description="Network and Information Security Directive 2",
            properties={"entry_into_force": "2023-01-16", "transposition_deadline": "2024-10-17"},
        ),
        Concept(
            id="mifid2",
            name="MiFID II",
            domain="eu_regulation",
            concept_type="directive",
            description="Markets in Financial Instruments Directive II",
            properties={"entry_into_force": "2014-06-12", "full_application": "2018-01-03"},
        ),
        Concept(
            id="dora",
            name="DORA",
            domain="eu_regulation",
            concept_type="regulation",
            description="Digital Operational Resilience Act",
            properties={"entry_into_force": "2023-01-16", "full_application": "2025-01-17"},
        ),
        Concept(
            id="eu_mdr",
            name="EU MDR",
            domain="eu_regulation",
            concept_type="regulation",
            description="Medical Device Regulation",
            properties={"entry_into_force": "2017-05-25", "full_application": "2021-05-26"},
        ),
        Concept(
            id="eu_commission",
            name="European Commission",
            domain="eu_regulation",
            concept_type="institution",
            description="Executive branch of the EU",
        ),
        Concept(
            id="ai_office",
            name="AI Office",
            domain="eu_regulation",
            concept_type="institution",
            description="Commission body for AI Act enforcement",
        ),
        Concept(
            id="high_risk_ai",
            name="High-Risk AI Systems",
            domain="eu_regulation",
            concept_type="category",
            description="AI systems requiring conformity assessment (Annex III)",
        ),
        Concept(
            id="gpai",
            name="General Purpose AI",
            domain="eu_regulation",
            concept_type="category",
            description="Foundation models with broad capabilities",
        ),
        Concept(
            id="art27_database",
            name="Article 27 Database",
            domain="eu_regulation",
            concept_type="mechanism",
            description="EU database for high-risk AI registration",
        ),
    ]
    
    # =========================================================================
    # DOMAIN: sweden — Swedish authorities and processes
    # =========================================================================
    
    concepts_sweden = [
        Concept(
            id="imy",
            name="IMY",
            domain="sweden",
            concept_type="authority",
            description="Integritetsskyddsmyndigheten — data protection authority",
        ),
        Concept(
            id="finansinspektionen",
            name="Finansinspektionen",
            domain="sweden",
            concept_type="authority",
            description="Swedish Financial Supervisory Authority",
        ),
        Concept(
            id="lakemedelsverket",
            name="Läkemedelsverket",
            domain="sweden",
            concept_type="authority",
            description="Swedish Medical Products Agency",
        ),
        Concept(
            id="pts",
            name="PTS",
            domain="sweden",
            concept_type="authority",
            description="Post- och telestyrelsen — telecom authority",
        ),
        Concept(
            id="msb",
            name="MSB",
            domain="sweden",
            concept_type="authority",
            description="Myndigheten för samhällsskydd och beredskap",
        ),
        Concept(
            id="digg",
            name="DIGG",
            domain="sweden",
            concept_type="authority",
            description="Myndigheten för digital förvaltning",
        ),
        Concept(
            id="ai_commission",
            name="AI-kommissionen",
            domain="sweden",
            concept_type="body",
            description="Swedish government AI commission",
            properties={"final_report": "2025-07-01"},
        ),
        Concept(
            id="swedish_ai_act_impl",
            name="Swedish AI Act Implementation",
            domain="sweden",
            concept_type="process",
            description="The process of implementing AI Act in Sweden",
            properties={"status": "ongoing"},
        ),
        Concept(
            id="swedish_gdpr_impl",
            name="Swedish GDPR Implementation",
            domain="sweden",
            concept_type="process",
            description="How Sweden implemented GDPR",
            properties={"duration_days": 730, "completed": "2018-05-25"},
        ),
        Concept(
            id="swedish_nis2_impl",
            name="Swedish NIS2 Implementation",
            domain="sweden",
            concept_type="process",
            description="Ongoing NIS2 transposition",
            properties={"status": "delayed", "original_deadline": "2024-10-17"},
        ),
        Concept(
            id="regeringskansliet",
            name="Regeringskansliet",
            domain="sweden",
            concept_type="institution",
            description="Swedish Government Offices",
        ),
        Concept(
            id="riksdagen",
            name="Riksdagen",
            domain="sweden",
            concept_type="institution",
            description="Swedish Parliament",
        ),
        Concept(
            id="sou",
            name="SOU (Statens offentliga utredningar)",
            domain="sweden",
            concept_type="mechanism",
            description="Official government investigations",
        ),
    ]
    
    # =========================================================================
    # DOMAIN: implementation_patterns — abstract process patterns
    # =========================================================================
    
    concepts_patterns = [
        Concept(
            id="directive_transposition",
            name="Directive Transposition",
            domain="implementation_patterns",
            concept_type="process_type",
            description="Process of converting EU directive to national law",
            properties={"typical_duration_days": 730},
        ),
        Concept(
            id="regulation_application",
            name="Regulation Application",
            domain="implementation_patterns",
            concept_type="process_type",
            description="Direct application of EU regulation (no transposition)",
        ),
        Concept(
            id="authority_designation",
            name="Authority Designation",
            domain="implementation_patterns",
            concept_type="process_type",
            description="Designating national competent authorities",
        ),
        Concept(
            id="market_surveillance",
            name="Market Surveillance",
            domain="implementation_patterns",
            concept_type="mechanism",
            description="Enforcement through market surveillance",
        ),
        Concept(
            id="conformity_assessment",
            name="Conformity Assessment",
            domain="implementation_patterns",
            concept_type="mechanism",
            description="Third-party assessment of compliance",
        ),
        Concept(
            id="phased_rollout",
            name="Phased Rollout",
            domain="implementation_patterns",
            concept_type="pattern",
            description="Implementation in phases over time",
        ),
        Concept(
            id="transition_period",
            name="Transition Period",
            domain="implementation_patterns",
            concept_type="pattern",
            description="Grace period between entry and full application",
        ),
    ]
    
    # =========================================================================
    # DOMAIN: obstacles — things that slow implementation
    # =========================================================================
    
    concepts_obstacles = [
        Concept(
            id="resource_constraints",
            name="Resource Constraints",
            domain="obstacles",
            concept_type="obstacle",
            description="Lack of budget, staff, expertise",
        ),
        Concept(
            id="coordination_complexity",
            name="Coordination Complexity",
            domain="obstacles",
            concept_type="obstacle",
            description="Multiple authorities need to coordinate",
        ),
        Concept(
            id="legal_uncertainty",
            name="Legal Uncertainty",
            domain="obstacles",
            concept_type="obstacle",
            description="Unclear how to interpret requirements",
        ),
        Concept(
            id="technical_complexity",
            name="Technical Complexity",
            domain="obstacles",
            concept_type="obstacle",
            description="Subject matter requires specialized expertise",
        ),
        Concept(
            id="political_priority",
            name="Political Priority",
            domain="obstacles",
            concept_type="factor",
            description="Level of political attention/priority",
        ),
        Concept(
            id="industry_readiness",
            name="Industry Readiness",
            domain="obstacles",
            concept_type="factor",
            description="How prepared is the regulated industry",
        ),
    ]
    
    # =========================================================================
    # DOMAIN: outcomes — measurable outcomes
    # =========================================================================
    
    concepts_outcomes = [
        Concept(
            id="on_time",
            name="On Time Implementation",
            domain="outcomes",
            concept_type="outcome",
            description="Implementation completed by deadline",
        ),
        Concept(
            id="delayed",
            name="Delayed Implementation",
            domain="outcomes",
            concept_type="outcome",
            description="Implementation completed after deadline",
        ),
        Concept(
            id="partial",
            name="Partial Implementation",
            domain="outcomes",
            concept_type="outcome",
            description="Some parts implemented, others delayed",
        ),
        Concept(
            id="effective_enforcement",
            name="Effective Enforcement",
            domain="outcomes",
            concept_type="outcome",
            description="Regulation is actually enforced",
        ),
    ]
    
    # Add all concepts
    for concept in (
        concepts_eu + concepts_sweden + concepts_patterns + 
        concepts_obstacles + concepts_outcomes
    ):
        g.add_concept(concept)
    
    # =========================================================================
    # RELATIONS — the actual edges
    # =========================================================================
    
    relations = [
        # --- GDPR precedent (the main analog) ---
        Relation("gdpr", "swedish_gdpr_impl", RelationType.TRIGGERS),
        Relation("swedish_gdpr_impl", "imy", RelationType.INSTANCE_OF, 
                 properties={"role": "competent_authority"}),
        Relation("swedish_gdpr_impl", "on_time", RelationType.INSTANCE_OF,
                 duration_days=730,
                 source_url="https://www.imy.se/"),
        Relation("gdpr", "eu_ai_act", RelationType.PRECEDES),
        Relation("gdpr", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.8),
        
        # --- NIS2 precedent (more recent, also delayed) ---
        Relation("nis2", "swedish_nis2_impl", RelationType.TRIGGERS),
        Relation("swedish_nis2_impl", "msb", RelationType.INSTANCE_OF),
        Relation("swedish_nis2_impl", "pts", RelationType.INSTANCE_OF),
        Relation("swedish_nis2_impl", "delayed", RelationType.INSTANCE_OF,
                 source_url="https://www.msb.se/"),
        Relation("nis2", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.7),
        Relation("nis2", "coordination_complexity", RelationType.MODULATES, weight=0.9),
        
        # --- MiFID II precedent ---
        Relation("mifid2", "finansinspektionen", RelationType.TRIGGERS),
        Relation("mifid2", "directive_transposition", RelationType.INSTANCE_OF,
                 duration_days=1300),  # 2014 to 2018
        Relation("mifid2", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.5),
        
        # --- EU MDR precedent ---
        Relation("eu_mdr", "lakemedelsverket", RelationType.TRIGGERS),
        Relation("eu_mdr", "conformity_assessment", RelationType.CONTAINS),
        Relation("eu_mdr", "delayed", RelationType.INSTANCE_OF),
        Relation("eu_mdr", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.6),
        Relation("eu_mdr", "technical_complexity", RelationType.MODULATES, weight=0.8),
        
        # --- AI Act structure ---
        Relation("eu_ai_act", "swedish_ai_act_impl", RelationType.TRIGGERS),
        Relation("eu_ai_act", "high_risk_ai", RelationType.REGULATES),
        Relation("eu_ai_act", "gpai", RelationType.REGULATES),
        Relation("eu_ai_act", "art27_database", RelationType.CONTAINS),
        Relation("eu_ai_act", "phased_rollout", RelationType.INSTANCE_OF),
        Relation("eu_ai_act", "transition_period", RelationType.CONTAINS,
                 duration_days=1096),  # 3 years
        
        Relation("ai_office", "eu_ai_act", RelationType.ENFORCES),
        Relation("eu_commission", "ai_office", RelationType.CONTAINS),
        
        # --- Swedish AI Act implementation (what we're predicting) ---
        Relation("swedish_ai_act_impl", "imy", RelationType.INSTANCE_OF,
                 properties={"role": "likely_competent_authority"}),
        Relation("swedish_ai_act_impl", "digg", RelationType.INSTANCE_OF,
                 properties={"role": "possible_coordination"}),
        Relation("swedish_ai_act_impl", "ai_commission", RelationType.SUPPORTS),
        Relation("swedish_ai_act_impl", "authority_designation", RelationType.CONTAINS),
        Relation("swedish_ai_act_impl", "market_surveillance", RelationType.CONTAINS),
        
        Relation("ai_commission", "regeringskansliet", RelationType.SUPPORTS),
        Relation("regeringskansliet", "sou", RelationType.TRIGGERS),
        Relation("sou", "riksdagen", RelationType.TRIGGERS),
        
        # --- Obstacles affecting AI Act ---
        Relation("coordination_complexity", "swedish_ai_act_impl", RelationType.MODULATES,
                 weight=0.8),
        Relation("technical_complexity", "swedish_ai_act_impl", RelationType.MODULATES,
                 weight=0.9),
        Relation("resource_constraints", "swedish_ai_act_impl", RelationType.MODULATES,
                 weight=0.7),
        Relation("legal_uncertainty", "swedish_ai_act_impl", RelationType.MODULATES,
                 weight=0.6),
        
        # --- Cross-domain analogies (the bisociation edges) ---
        Relation("high_risk_ai", "eu_mdr", RelationType.ANALOGOUS_TO, 
                 weight=0.7,
                 properties={"reason": "both use conformity assessment for high-risk products"}),
        Relation("gpai", "mifid2", RelationType.ANALOGOUS_TO,
                 weight=0.4,
                 properties={"reason": "both regulate complex financial/technical systems"}),
        Relation("art27_database", "gdpr", RelationType.ANALOGOUS_TO,
                 weight=0.5,
                 properties={"reason": "both require registration of processing activities"}),
        
        # --- DORA parallel (happening now) ---
        Relation("dora", "finansinspektionen", RelationType.TRIGGERS),
        Relation("dora", "eu_ai_act", RelationType.ANALOGOUS_TO, weight=0.6),
        Relation("dora", "phased_rollout", RelationType.INSTANCE_OF),
    ]
    
    for rel in relations:
        g.add_relation(rel)
    
    return g


def print_graph_summary(g: KnowledgeGraph) -> None:
    """Print a summary of the graph."""
    stats = g.stats()
    
    print("=" * 70)
    print("KNOWLEDGE GRAPH: AI Act Implementation")
    print("=" * 70)
    print(f"\nConcepts: {stats['concepts']}")
    print(f"Relations: {stats['relations']}")
    print(f"Domains: {', '.join(stats['domains'])}")
    
    print("\n--- Concepts by domain ---")
    for domain in stats["domains"]:
        concepts = list(g.concepts(domain))
        print(f"\n{domain} ({len(concepts)}):")
        for c in concepts[:5]:
            print(f"  • {c.name}")
        if len(concepts) > 5:
            print(f"  ... and {len(concepts) - 5} more")
    
    print("\n--- Cross-domain analogies ---")
    for rel in g.relations_of_type(RelationType.ANALOGOUS_TO):
        source = g.get_concept(rel.source_id)
        target = g.get_concept(rel.target_id)
        if source and target and source.domain != target.domain:
            print(f"  {source.name} ↔ {target.name} (τ={rel.weight:.2f})")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    
    g = build_ai_act_graph("test_graph")
    print_graph_summary(g)
    
    print("\n--- Structural analogies for 'Swedish AI Act Implementation' ---")
    analogies = g.analogous_structures("swedish_ai_act_impl")
    for concept_id, similarity in analogies[:5]:
        c = g.get_concept(concept_id)
        if c:
            print(f"  {c.name} ({c.domain}): τ={similarity:.3f}")
