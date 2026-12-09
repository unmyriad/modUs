"""Classical solvers using NumPy on the CPU."""

import numpy as np

from modus.config.config import ClassicalSettings
from modus.logic.graphs.classical import Cut, Progress, anneal, solve_classical, solve_exact
from modus.logic.graphs.generator import MaxCutProblem


def solve_brute_force(problem: MaxCutProblem) -> Cut:
    return solve_exact(problem, np)


def solve_simulated_annealing(
    problem: MaxCutProblem, seed: int | None = None, restarts: int = 32, sweeps: int = 20
) -> Cut:
    return anneal(problem, np, seed, restarts, sweeps)


def solve_cpu(
    problem: MaxCutProblem,
    settings: ClassicalSettings | None = None,
    seed: int | None = None,
    progress: Progress | None = None,
) -> Cut:
    return solve_classical(problem, settings or ClassicalSettings(), seed, np, progress)
