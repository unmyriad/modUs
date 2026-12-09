"""Shared NumPy and CuPy implementations of classical Max-Cut."""

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from modus.config.config import ClassicalSettings
from modus.logic.graphs.generator import MaxCutProblem

EXACT_LIMIT = 22
Progress = Callable[[dict], None]


class Cut(NamedTuple):
    assignment: list[int]
    cut_size: int
    optimal: bool = False


def cut_size(problem: MaxCutProblem, assignment: list[int]) -> int:
    """Count edges that cross the partition, in node-index order."""
    return sum(assignment[u] != assignment[v] for u, v in problem["edges"])


def solve_exact(problem: MaxCutProblem, xp, progress: Progress | None = None) -> Cut:
    """Enumerate non-equivalent cuts in bounded vectorized batches."""
    size = problem["problem_size"]
    if size > EXACT_LIMIT:
        raise ValueError(f"classical exact solving is limited to {EXACT_LIMIT} nodes")
    if not problem["edges"]:
        return Cut([0] * size, 0, True)

    best = Cut([0] * size, 0, True)
    stop = 1 << size
    batch = 1 << 15
    left, right = zip(*problem["edges"], strict=True)
    left, right = xp.asarray(left, dtype=xp.int32), xp.asarray(right, dtype=xp.int32)
    for start in range(0, stop, batch * 2):
        # Bit 0 stays zero because swapping both sides gives an equivalent cut.
        masks = xp.arange(start, min(start + batch * 2, stop), 2, dtype=xp.int32)
        scores = xp.count_nonzero(
            ((masks[:, None] >> left) ^ (masks[:, None] >> right)) & 1, axis=1
        )
        index = int(xp.argmax(scores))
        score = int(scores[index])
        if score > best.cut_size:
            mask = int(masks[index])
            best = Cut([(mask >> node) & 1 for node in range(size)], score, True)
            if progress:
                progress({"assignment": best.assignment, "cut_size": score})
        if score == len(problem["edges"]):
            break
    return best


def anneal(
    problem: MaxCutProblem,
    xp,
    seed: int | None,
    restarts: int,
    sweeps: int,
    progress: Progress | None = None,
) -> Cut:
    """Explore seeded, parallel annealing chains with single-vertex flips."""
    size = problem["problem_size"]
    if not problem["edges"]:
        return Cut([0] * size, 0, True)

    rng = np.random.default_rng(seed)
    spins = xp.asarray(rng.choice([-1, 1], size=(restarts, size)).astype(np.int32))
    u, v = xp.asarray(problem["edges"]).T
    adjacency = xp.zeros((size, size), dtype=xp.int32)
    adjacency[u, v] = adjacency[v, u] = 1
    scores = xp.count_nonzero(spins[:, u] != spins[:, v], axis=1)
    best_scores = scores.copy()
    best_spins = spins.copy()
    chains = xp.arange(restarts)
    temperature_start = max(1.0, 2 * len(problem["edges"]) / size)
    reported_score = -1

    for temperature in np.geomspace(temperature_start, 0.1, sweeps):
        vertices = xp.asarray(rng.permuted(np.tile(np.arange(size), (restarts, 1)), axis=1).T)
        thresholds = xp.asarray(rng.random((size, restarts)))
        for nodes, threshold in zip(vertices, thresholds, strict=True):
            gain = spins[chains, nodes] * xp.sum(spins * adjacency[nodes], axis=1)
            accepted = (gain >= 0) | (threshold < xp.exp(xp.minimum(gain, 0) / temperature))
            spins[chains, nodes] *= xp.where(accepted, -1, 1)
            scores += xp.where(accepted, gain, 0)
            improved = scores > best_scores
            best_spins = xp.where(improved[:, None], spins, best_spins)
            best_scores = xp.maximum(scores, best_scores)
        if progress:
            score = int(xp.max(best_scores))
            if score > reported_score:
                reported_score = score
                current = best_spins[int(xp.argmax(best_scores))]
                progress({"assignment": ((current + 1) // 2).tolist(), "cut_size": score})

    index = int(xp.argmax(best_scores))
    assignment = ((best_spins[index] + 1) // 2).tolist()
    if assignment[0]:
        assignment = [1 - side for side in assignment]
    return Cut(assignment, int(best_scores[index]))


def solve_classical(
    problem: MaxCutProblem,
    settings: ClassicalSettings,
    seed: int | None,
    xp,
    progress: Progress | None = None,
) -> Cut:
    if settings.algorithm == "exact" or (
        settings.algorithm == "auto" and problem["problem_size"] <= EXACT_LIMIT
    ):
        return solve_exact(problem, xp, progress)
    return anneal(problem, xp, seed, settings.restarts, settings.sweeps, progress)
