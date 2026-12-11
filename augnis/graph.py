"""Minimal knowledge graph with typed relations.

This is the substrate — build this FIRST, metakognition comes later.
No LLM embeddings. Graph-structural vectors only.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterator


# =============================================================================
# RELATION TYPES — the actual edges that carry meaning
# =============================================================================

class RelationType(Enum):
    """Typed relations — not "related to", but HOW related."""
    
    # Temporal
    PRECEDES = "precedes"           # A kom före B
    TRIGGERS = "triggers"           # A orsakade att B startade
    
    # Structural
    REGULATES = "regulates"         # A reglerar B
    IMPLEMENTS = "implements"       # A implementerar B
    ENFORCES = "enforces"           # A verkställer B
    SUPERVISES = "supervises"       # A övervakar B
    
    # Analogical (the bisociation edges)
    ANALOGOUS_TO = "analogous_to"   # A är strukturellt lik B
    MODULATES = "modulates"         # A påverkar intensiteten av B
    
    # Compositional
    CONTAINS = "contains"           # A innehåller B
    INSTANCE_OF = "instance_of"     # A är en instans av B
    
    # Evidential
    SUPPORTS = "supports"           # A stödjer påståendet B
    CONTRADICTS = "contradicts"     # A motsäger B


# =============================================================================
# CONCEPT — an atomic node
# =============================================================================

@dataclass
class Concept:
    """An atomic concept in the knowledge graph."""
    
    id: str
    name: str
    domain: str                     # e.g. "eu_regulation", "sweden", "tech"
    concept_type: str               # e.g. "directive", "institution", "process"
    
    # Optional metadata
    description: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Measured properties (filled in later)
    properties: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        d = asdict(self)
        d["created_at"] = self.created_at.isoformat()
        return d
    
    @classmethod
    def from_dict(cls, data: dict) -> Concept:
        data = data.copy()
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        return cls(**data)


# =============================================================================
# RELATION — a typed edge with optional measurement
# =============================================================================

@dataclass
class Relation:
    """A typed relation between two concepts."""
    
    source_id: str
    target_id: str
    relation_type: RelationType
    
    # Optional: measured properties
    weight: float = 1.0             # strength/confidence
    duration_days: int | None = None  # for temporal relations
    source_url: str | None = None   # evidence
    properties: dict = field(default_factory=dict)  # additional metadata
    
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    @property
    def id(self) -> str:
        return f"{self.source_id}--{self.relation_type.value}-->{self.target_id}"
    
    def to_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation_type": self.relation_type.value,
            "weight": self.weight,
            "duration_days": self.duration_days,
            "source_url": self.source_url,
            "properties": self.properties,
            "created_at": self.created_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> Relation:
        data = data.copy()
        data["relation_type"] = RelationType(data["relation_type"])
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        if "properties" not in data:
            data["properties"] = {}
        return cls(**data)


# =============================================================================
# GRAPH-STRUCTURAL VECTOR — topology, not semantics
# =============================================================================

@dataclass
class StructuralVector:
    """29-dimensional vector based on graph structure, not embeddings.
    
    This is what enables bisociation: concepts with similar structural
    positions in different domains can be productively collided.
    """
    
    concept_id: str
    
    # Degree per relation type (12 types × 2 directions = 24 dims)
    out_degree: dict[str, int] = field(default_factory=dict)
    in_degree: dict[str, int] = field(default_factory=dict)
    
    # Cross-domain metrics (3 dims)
    cross_domain_edges: int = 0     # edges to other domains
    domain_bridging_score: float = 0.0  # centrality in cross-domain paths
    
    # Topological metrics (2 dims)
    cycle_participation: int = 0    # number of cycles this node is in
    clustering_coefficient: float = 0.0
    
    def to_vector(self) -> list[float]:
        """Flatten to 29-dim vector for TDA."""
        vec = []
        
        # Out-degree per type (12)
        for rt in RelationType:
            vec.append(float(self.out_degree.get(rt.value, 0)))
        
        # In-degree per type (12)
        for rt in RelationType:
            vec.append(float(self.in_degree.get(rt.value, 0)))
        
        # Cross-domain (3)
        vec.append(float(self.cross_domain_edges))
        vec.append(self.domain_bridging_score)
        vec.append(float(self.cycle_participation))
        
        # Topological (2)
        vec.append(self.clustering_coefficient)
        vec.append(0.0)  # reserved
        
        return vec  # 29 dims


# =============================================================================
# KNOWLEDGE GRAPH — the substrate
# =============================================================================

class KnowledgeGraph:
    """Minimal knowledge graph with typed relations.
    
    No LLM. No embeddings. Pure structure.
    """
    
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.db_path = self.path / "graph.db"
        self._init_db()
    
    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS concepts (
                    id TEXT PRIMARY KEY,
                    domain TEXT NOT NULL,
                    concept_type TEXT NOT NULL,
                    data TEXT NOT NULL
                );
                
                CREATE TABLE IF NOT EXISTS relations (
                    id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    relation_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    FOREIGN KEY (source_id) REFERENCES concepts(id),
                    FOREIGN KEY (target_id) REFERENCES concepts(id)
                );
                
                CREATE INDEX IF NOT EXISTS idx_concepts_domain 
                    ON concepts(domain);
                CREATE INDEX IF NOT EXISTS idx_relations_source 
                    ON relations(source_id);
                CREATE INDEX IF NOT EXISTS idx_relations_target 
                    ON relations(target_id);
                CREATE INDEX IF NOT EXISTS idx_relations_type 
                    ON relations(relation_type);
            """)
    
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    # --- Concepts ---
    
    def add_concept(self, concept: Concept) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO concepts (id, domain, concept_type, data) "
                "VALUES (?, ?, ?, ?)",
                (concept.id, concept.domain, concept.concept_type, 
                 json.dumps(concept.to_dict())),
            )
    
    def get_concept(self, concept_id: str) -> Concept | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data FROM concepts WHERE id = ?", (concept_id,)
            ).fetchone()
            if row:
                return Concept.from_dict(json.loads(row["data"]))
            return None
    
    def concepts(self, domain: str | None = None) -> Iterator[Concept]:
        with self._connect() as conn:
            if domain:
                rows = conn.execute(
                    "SELECT data FROM concepts WHERE domain = ?", (domain,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT data FROM concepts").fetchall()
            for row in rows:
                yield Concept.from_dict(json.loads(row["data"]))
    
    # --- Relations ---
    
    def add_relation(self, relation: Relation) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO relations "
                "(id, source_id, target_id, relation_type, data) "
                "VALUES (?, ?, ?, ?, ?)",
                (relation.id, relation.source_id, relation.target_id,
                 relation.relation_type.value, json.dumps(relation.to_dict())),
            )
    
    def relations_from(self, concept_id: str) -> list[Relation]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT data FROM relations WHERE source_id = ?", (concept_id,)
            ).fetchall()
            return [Relation.from_dict(json.loads(r["data"])) for r in rows]
    
    def relations_to(self, concept_id: str) -> list[Relation]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT data FROM relations WHERE target_id = ?", (concept_id,)
            ).fetchall()
            return [Relation.from_dict(json.loads(r["data"])) for r in rows]
    
    def relations_of_type(self, relation_type: RelationType) -> list[Relation]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT data FROM relations WHERE relation_type = ?",
                (relation_type.value,)
            ).fetchall()
            return [Relation.from_dict(json.loads(r["data"])) for r in rows]
    
    # --- Structural vectors ---
    
    def compute_structural_vector(self, concept_id: str) -> StructuralVector:
        """Compute the 29-dim structural vector for a concept."""
        concept = self.get_concept(concept_id)
        if not concept:
            raise ValueError(f"Concept {concept_id} not found")
        
        vec = StructuralVector(concept_id=concept_id)
        
        # Out-degree per type
        for rel in self.relations_from(concept_id):
            rt = rel.relation_type.value
            vec.out_degree[rt] = vec.out_degree.get(rt, 0) + 1
            
            # Cross-domain?
            target = self.get_concept(rel.target_id)
            if target and target.domain != concept.domain:
                vec.cross_domain_edges += 1
        
        # In-degree per type
        for rel in self.relations_to(concept_id):
            rt = rel.relation_type.value
            vec.in_degree[rt] = vec.in_degree.get(rt, 0) + 1
            
            source = self.get_concept(rel.source_id)
            if source and source.domain != concept.domain:
                vec.cross_domain_edges += 1
        
        # TODO: cycle detection, clustering coefficient
        # (keeping simple for now)
        
        return vec
    
    # --- Queries ---
    
    def path_between(
        self, 
        source_id: str, 
        target_id: str, 
        max_hops: int = 4
    ) -> list[list[Relation]] | None:
        """Find paths between two concepts (BFS)."""
        from collections import deque
        
        if source_id == target_id:
            return [[]]
        
        # BFS
        queue: deque[tuple[str, list[Relation]]] = deque([(source_id, [])])
        visited = {source_id}
        paths = []
        
        while queue:
            current, path = queue.popleft()
            
            if len(path) >= max_hops:
                continue
            
            for rel in self.relations_from(current):
                if rel.target_id == target_id:
                    paths.append(path + [rel])
                elif rel.target_id not in visited:
                    visited.add(rel.target_id)
                    queue.append((rel.target_id, path + [rel]))
        
        return paths if paths else None
    
    def analogous_structures(
        self, 
        concept_id: str, 
        exclude_domain: str | None = None
    ) -> list[tuple[str, float]]:
        """Find concepts with similar structural position in other domains.
        
        This is the core of bisociation: structural similarity across domains.
        """
        target_vec = self.compute_structural_vector(concept_id)
        target_arr = target_vec.to_vector()
        concept = self.get_concept(concept_id)
        
        similarities = []
        
        for other in self.concepts():
            # Skip same concept
            if other.id == concept_id:
                continue
            
            # Skip same domain (we want CROSS-domain analogies)
            if exclude_domain and other.domain == exclude_domain:
                continue
            if concept and other.domain == concept.domain:
                continue
            
            other_vec = self.compute_structural_vector(other.id)
            other_arr = other_vec.to_vector()
            
            # Cosine similarity on structural vectors
            dot = sum(a * b for a, b in zip(target_arr, other_arr))
            mag_t = sum(a * a for a in target_arr) ** 0.5
            mag_o = sum(a * a for a in other_arr) ** 0.5
            
            if mag_t > 0 and mag_o > 0:
                sim = dot / (mag_t * mag_o)
                if sim > 0.3:  # threshold
                    similarities.append((other.id, sim))
        
        return sorted(similarities, key=lambda x: -x[1])
    
    # --- Stats ---
    
    def stats(self) -> dict:
        with self._connect() as conn:
            concepts = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
            relations = conn.execute("SELECT COUNT(*) FROM relations").fetchone()[0]
            domains = conn.execute(
                "SELECT DISTINCT domain FROM concepts"
            ).fetchall()
            
            return {
                "concepts": concepts,
                "relations": relations,
                "domains": [d[0] for d in domains],
            }
    
    def close(self) -> None:
        pass  # SQLite connections are per-operation
