"""Run selected methods on the same graph and collect JSON-ready results."""

from collections.abc import Callable
from importlib.util import find_spec
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, Field

from modus.config.config import MAX_PROBLEM_SIZE, QAOA_LIMIT, BenchmarkSettings, Method
from modus.logic.graphs.classical import Cut
from modus.logic.graphs.cpu_solver import solve_cpu
from modus.logic.graphs.generator import MaxCutProblem, generate_max_cut
from modus.logic.graphs.gpu_solver import solve_gpu
from modus.logic.graphs.ibm_solver import IBMJobPending, job_cut, runtime_service, sample_ibm
from modus.logic.graphs.qaoa import aer_simulator, circuit_data, fit_qaoa, sample_aer

METHOD_LABELS: dict[Method, str] = {
    "cpu": "Classical CPU",
    "gpu": "Classical GPU",
    "qiskit_cpu": "Qiskit QAOA · CPU",
    "qiskit_gpu": "Qiskit QAOA · GPU",
    "ibm_quantum": "IBM Quantum · QPU",
}
EventSink = Callable[[dict], None]


class MethodResult(BaseModel):
    method: Method
    status: Literal["ok", "error", "pending"] = "ok"
    elapsed_ms: float = 0
    cut_size: int | None = None
    assignment: list[int] | None = None
    optimal: bool | None = None
    expected_cut: float | None = None
    fitted_expected_cut: float | None = None
    angles: list[float] | None = None
    counts: dict[str, int] | None = None
    depolarizing_strength: float | None = None
    circuit: dict | None = None
    backend: str | None = None
    job_id: str | None = None
    message: str | None = None


class BenchmarkResult(BaseModel):
    settings: BenchmarkSettings
    problem_size: int
    edges: list[tuple[int, int]]
    results: list[MethodResult] = Field(default_factory=list)


def _problem(settings: BenchmarkSettings) -> MaxCutProblem:
    return generate_max_cut(**settings.generator.model_dump())


def _record_cut(result: MethodResult, cut: Cut) -> None:
    result.assignment, result.cut_size, result.optimal = cut


def _run_method(
    problem: MaxCutProblem,
    settings: BenchmarkSettings,
    method: Method,
    event: EventSink,
) -> MethodResult:
    result = MethodResult(method=method)
    start = perf_counter()
    seed = settings.generator.seed
    assert seed is not None

    def progress(payload: dict) -> None:
        event({"type": "progress", "method": method, **payload})

    def submitted(job_id: str, backend: str) -> None:
        result.job_id, result.backend = job_id, backend
        event({"type": "ibm_submitted", "method": method, "job_id": job_id, "backend": backend})

    try:
        if method in ("cpu", "gpu"):
            solver = solve_cpu if method == "cpu" else solve_gpu
            result.backend = "numpy" if method == "cpu" else "cupy"
            _record_cut(result, solver(problem, settings.classical, seed, progress))
        else:
            device = "GPU" if method == "qiskit_gpu" else "CPU"
            simulator = None if method == "ibm_quantum" else aer_simulator(device)
            if simulator is not None:
                result.backend = f"AerSimulator:{device}"
            circuit, result.angles, result.fitted_expected_cut = fit_qaoa(
                problem, settings.qaoa, seed, simulator, progress
            )
            result.circuit = circuit_data(circuit)
            event({"type": "circuit", "method": method, "circuit": result.circuit})
            if method == "ibm_quantum":
                quantum = sample_ibm(
                    problem, circuit, settings.ibm, settings.qaoa.shots, seed, submitted
                )
            else:
                result.depolarizing_strength = settings.qaoa.depolarizing_strength
                quantum = sample_aer(
                    problem,
                    circuit,
                    simulator,
                    settings.qaoa.shots,
                    seed,
                    result.depolarizing_strength,
                )
            _record_cut(result, quantum.cut)
            result.counts, result.expected_cut = quantum.counts, quantum.expected_cut
    except IBMJobPending as exc:
        result.status, result.message, result.backend = "pending", str(exc), exc.backend
    except Exception as exc:  # noqa: BLE001 - isolate backend errors to the selected method.
        result.status, result.message = "error", str(exc)
    result.elapsed_ms = round((perf_counter() - start) * 1000, 3)
    return result


def run_benchmark(settings: BenchmarkSettings, emit: EventSink | None = None) -> BenchmarkResult:
    """Resolve settings once, then stream activities and return the comparison."""
    settings = settings.resolved()
    problem = _problem(settings)

    def event(payload: dict) -> None:
        if emit:
            emit(payload)

    report = BenchmarkResult(settings=settings, **problem)
    event({"type": "problem", **report.model_dump(mode="json", exclude={"results"})})
    for method in settings.methods:
        event({"type": "method_started", "method": method})
        result = _run_method(problem, settings, method, event)
        report.results.append(result)
        event({"type": "method_finished", "result": result.model_dump(mode="json")})
    event({"type": "complete", "report": report.model_dump(mode="json")})
    return report


def retrieve_ibm_result(settings: BenchmarkSettings, job_id: str) -> BenchmarkResult:
    """Retrieve an existing job using the exact settings from its original run."""
    if settings.generator.seed is None:
        raise ValueError("the original resolved generator.seed is required")
    problem = _problem(settings)
    result = MethodResult(method="ibm_quantum", job_id=job_id)
    start = perf_counter()
    try:
        job = runtime_service().job(job_id)
        quantum = job_cut(problem, job, settings.ibm.timeout_seconds, settings.ibm.backend)
        backend = job.backend()
        result.backend = backend.name if backend is not None else settings.ibm.backend
        _record_cut(result, quantum.cut)
        result.counts, result.expected_cut = quantum.counts, quantum.expected_cut
    except IBMJobPending as exc:
        result.status, result.message, result.backend = "pending", str(exc), exc.backend
    except Exception as exc:  # noqa: BLE001 - return backend errors in the report.
        result.status, result.message = "error", str(exc)
    result.elapsed_ms = round((perf_counter() - start) * 1000, 3)
    return BenchmarkResult(settings=settings, results=[result], **problem)


def method_catalog() -> list[dict]:
    """List method size limits and any missing optional Python packages."""
    return [
        {
            "id": method,
            "label": label,
            "max_nodes": MAX_PROBLEM_SIZE if method in ("cpu", "gpu") else QAOA_LIMIT,
            "installed": package is None or find_spec(package) is not None,
        }
        for (method, label), package in zip(
            METHOD_LABELS.items(),
            [None, "cupy", "qiskit_aer", "qiskit_aer", "qiskit_ibm_runtime"],
            strict=True,
        )
    ]
