from modus.logic.graphs.cpu_solver import (
    solve_brute_force,
    solve_cpu,
    solve_simulated_annealing,
)
from modus.logic.graphs.generator import generate_max_cut
from modus.logic.graphs.gpu_solver import solve_gpu

__all__ = [
    "generate_max_cut",
    "solve_brute_force",
    "solve_cpu",
    "solve_gpu",
    "solve_simulated_annealing",
]
