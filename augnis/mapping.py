"""Bounded exact matching for small directed, relation-typed knowledge graphs."""

from itertools import permutations
from typing import Iterable

from .graph import KnowledgeGraph


def typed_bindings(graph: KnowledgeGraph, source_roles: tuple[str, ...],
                   target_nodes: tuple[str, ...]) -> Iterable[tuple[str, ...]]:
    """Yield role assignments preserving the entire induced typed edge set.

    This is exhaustive (factorial); intended only for tiny graphs, not retrieval
    across the full world model. No names or node properties participate.
    """
    if len(source_roles) != len(target_nodes) or not 1 <= len(source_roles) <= 6:
        raise ValueError('matching requires equal graph sizes between 1 and 6')
    if len(set(source_roles + target_nodes)) != len(source_roles + target_nodes):
        raise ValueError('role and target IDs must be unique and disjoint')
    if any(graph.get_concept(node) is None for node in source_roles + target_nodes):
        raise ValueError('unknown concept ID')

    def edges(nodes):
        domain = set(nodes)
        return {(edge.source_id, edge.target_id, edge.relation_type)
                for node in nodes for edge in graph.relations_from(node) if edge.target_id in domain}

    source_edges, target_edges = edges(source_roles), edges(target_nodes)
    if len(source_edges) != len(target_edges):
        return
    for nodes in permutations(target_nodes):
        mapped = dict(zip(source_roles, nodes))
        if {(mapped[a], mapped[b], rel) for a, b, rel in source_edges} == target_edges:
            yield nodes
