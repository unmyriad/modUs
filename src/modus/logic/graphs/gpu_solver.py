"""Classical solvers using CuPy on an NVIDIA GPU."""

from modus.config.config import ClassicalSettings
from modus.logic.graphs.classical import Cut, Progress, solve_classical
from modus.logic.graphs.generator import MaxCutProblem


def cuda_array_module():
    try:
        import cupy

        if cupy.cuda.runtime.getDeviceCount() > 0:
            return cupy
    except (ImportError, OSError, RuntimeError) as exc:
        raise RuntimeError(
            f"CUDA is unavailable. Install the gpu group and check the driver. {exc}"
        ) from exc
    raise RuntimeError("CUDA is unavailable. No NVIDIA device was detected.")


def solve_gpu(
    problem: MaxCutProblem,
    settings: ClassicalSettings | None = None,
    seed: int | None = None,
    progress: Progress | None = None,
) -> Cut:
    return solve_classical(
        problem, settings or ClassicalSettings(), seed, cuda_array_module(), progress
    )
