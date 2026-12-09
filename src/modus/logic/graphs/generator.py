"""Generate an unweighted Max-Cut problem."""

from typing import TypedDict

import networkx as nx


class MaxCutProblem(TypedDict):
    problem_size: int
    edges: list[tuple[int, int]]


def generate_max_cut(
    problem_size: int = 20, edge_probability: float = 0.5, seed: int | None = None
) -> MaxCutProblem:
    """Return a seeded Erdős–Rényi graph, including isolated vertices."""
    if problem_size < 1 or not 0 <= edge_probability <= 1:
        raise ValueError("problem_size must be positive and edge_probability must be in [0, 1]")
    graph = nx.erdos_renyi_graph(problem_size, edge_probability, seed=seed)
    return {"problem_size": problem_size, "edges": sorted(graph.edges())}
