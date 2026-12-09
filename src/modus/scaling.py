"""Paired size/noise experiments on Qiskit Aer."""

import platform
from collections.abc import Callable
from importlib.metadata import version
from secrets import randbits
from statistics import mean, median, stdev
from time import perf_counter
from typing import Annotated, Literal

import numpy as np
from pydantic import BaseModel, Field, field_validator

from modus.config.config import QAOA_LIMIT, DepolarizingStrength, QAOAFitSettings, SettingsModel
from modus.logic.graphs.cpu_solver import solve_brute_force
from modus.logic.graphs.generator import generate_max_cut
from modus.logic.graphs.qaoa import (
    AER_BASIS_GATES,
    aer_counts,
    aer_simulator,
    compile_aer,
    decode_counts,
    fit_qaoa,
    qaoa_circuit,
    rzz_noise_model,
)


class ScalingSettings(SettingsModel):
    node_counts: list[Annotated[int, Field(ge=1, le=QAOA_LIMIT)]] = Field(
        default_factory=lambda: [4, 6, 8], min_length=1, max_length=6
    )
    noise_levels: list[DepolarizingStrength] = Field(
        default_factory=lambda: [0, 0.025, 0.05], min_length=1, max_length=6
    )
    device: Literal["CPU", "GPU"] = "CPU"
    trials: int = Field(default=3, ge=1, le=10)
    edge_probability: float = Field(default=0.45, ge=0, le=1)
    seed: int | None = Field(default=None, ge=0, le=2**32 - 1)
    qaoa: QAOAFitSettings = Field(default_factory=lambda: QAOAFitSettings(shots=256))

    @field_validator("node_counts", "noise_levels")
    @classmethod
    def unique_sorted(cls, values: list) -> list:
        return sorted(set(values))


class StudySample(BaseModel):
    depolarizing_strength: float
    sampling_seed: int
    sampling_ms: float
    mean_cut: float
    best_cut: int
    mean_cut_ratio: float | None
    optimal_shot_fraction: float
    counts: dict[str, int]


class StudyTrial(BaseModel):
    nodes: int
    trial: int
    graph_seed: int
    edges: list[tuple[int, int]]
    exact_cut: int
    statevector_amplitudes: int
    angles: list[float]
    fitted_expected_cut: float
    fitting_ms: float
    compilation_ms: float
    circuit_depth: int
    rzz_gates: int
    samples: list[StudySample] = Field(default_factory=list)


class StudySummary(BaseModel):
    nodes: int
    depolarizing_strength: float
    trials: int
    ratio_trials: int
    mean_cut_ratio: float | None
    cut_ratio_sd: float | None
    mean_optimal_shot_fraction: float
    median_fitting_ms: float
    median_compilation_ms: float
    median_sampling_ms: float


class ScalingReport(BaseModel):
    settings: ScalingSettings
    environment: dict[str, str]
    protocol: dict[str, str | list[str]]
    trials: list[StudyTrial]
    summary: list[StudySummary]


def summarize(trials: list[StudyTrial], noise_levels: list[float]) -> list[StudySummary]:
    summary = []
    for nodes in sorted({trial.nodes for trial in trials}):
        size_trials = [trial for trial in trials if trial.nodes == nodes]
        for noise in noise_levels:
            samples = [
                sample
                for trial in size_trials
                for sample in trial.samples
                if sample.depolarizing_strength == noise
            ]
            ratios = [
                sample.mean_cut_ratio for sample in samples if sample.mean_cut_ratio is not None
            ]
            summary.append(
                StudySummary(
                    nodes=nodes,
                    depolarizing_strength=noise,
                    trials=len(size_trials),
                    ratio_trials=len(ratios),
                    mean_cut_ratio=mean(ratios) if ratios else None,
                    cut_ratio_sd=stdev(ratios) if len(ratios) > 1 else None,
                    mean_optimal_shot_fraction=mean(
                        sample.optimal_shot_fraction for sample in samples
                    ),
                    median_fitting_ms=median(trial.fitting_ms for trial in size_trials),
                    median_compilation_ms=median(trial.compilation_ms for trial in size_trials),
                    median_sampling_ms=median(sample.sampling_ms for sample in samples),
                )
            )
    return summary


def run_scaling_study(
    settings: ScalingSettings, emit: Callable[[dict], None] | None = None
) -> ScalingReport:
    """Fit one ideal circuit per graph and sample it unchanged at each noise level."""
    seed = settings.seed if settings.seed is not None else randbits(32)
    settings = settings.model_copy(update={"seed": seed})
    total = len(settings.node_counts) * len(settings.noise_levels) * settings.trials
    if emit:
        emit(
            {"type": "study_started", "total": total, "settings": settings.model_dump(mode="json")}
        )
    simulator = aer_simulator(settings.device)
    models = {level: rzz_noise_model(level) for level in settings.noise_levels}
    warm = compile_aer(qaoa_circuit(generate_max_cut(2, 1, seed), [0.6, 0.35], True), seed)
    for model in models.values():
        aer_counts(warm, simulator, 1, seed, model)

    trials = []
    completed = 0
    for nodes in settings.node_counts:
        for trial_number in range(1, settings.trials + 1):
            rng = np.random.default_rng(np.random.SeedSequence([seed, nodes, trial_number]))
            graph_seed = int(rng.integers(0, 2**32))
            problem = generate_max_cut(nodes, settings.edge_probability, graph_seed)
            optimum = solve_brute_force(problem).cut_size
            if emit:
                emit({"type": "fitting", "nodes": nodes, "trial": trial_number})
            started = perf_counter()
            circuit, angles, fitted_mean = fit_qaoa(problem, settings.qaoa, graph_seed, simulator)
            fitting_ms = (perf_counter() - started) * 1000
            started = perf_counter()
            compiled = compile_aer(circuit, graph_seed)
            compilation_ms = (perf_counter() - started) * 1000
            observation = StudyTrial(
                nodes=nodes,
                trial=trial_number,
                graph_seed=graph_seed,
                edges=problem["edges"],
                exact_cut=optimum,
                statevector_amplitudes=2**nodes,
                angles=angles,
                fitted_expected_cut=fitted_mean,
                fitting_ms=fitting_ms,
                compilation_ms=compilation_ms,
                circuit_depth=compiled.depth(),
                rzz_gates=compiled.count_ops().get("rzz", 0),
            )
            sample_seeds = rng.integers(0, 2**32, size=len(settings.noise_levels))
            for index in rng.permutation(len(settings.noise_levels)):
                noise = settings.noise_levels[index]
                sample_seed = int(sample_seeds[index])
                if emit:
                    emit(
                        {
                            "type": "sampling",
                            "nodes": nodes,
                            "trial": trial_number,
                            "depolarizing_strength": noise,
                        }
                    )
                started = perf_counter()
                counts = aer_counts(
                    compiled, simulator, settings.qaoa.shots, sample_seed, models[noise]
                )
                sampling_ms = (perf_counter() - started) * 1000
                quantum = decode_counts(problem, counts)
                observation.samples.append(
                    StudySample(
                        depolarizing_strength=noise,
                        sampling_seed=sample_seed,
                        sampling_ms=sampling_ms,
                        mean_cut=quantum.expected_cut,
                        best_cut=quantum.cut.cut_size,
                        mean_cut_ratio=quantum.expected_cut / optimum if optimum else None,
                        optimal_shot_fraction=quantum.cut_histogram.get(optimum, 0)
                        / sum(counts.values()),
                        counts=counts,
                    )
                )
                completed += 1
                if emit:
                    emit({"type": "sample_finished", "completed": completed, "total": total})
            trials.append(observation)

    report = ScalingReport(
        settings=settings,
        environment={
            "python": platform.python_version(),
            "platform": platform.platform(),
            "qiskit": version("qiskit"),
            "numpy": np.__version__,
            "scipy": version("scipy"),
            "qiskit_aer": aer_version(),
            "simulator_method": "statevector",
        },
        protocol={
            "noise": "After each logical RZZ, mix the two-qubit subsystem with I/4 at strength λ.",
            "fitting": "Optimize noiselessly with COBYLA once per graph and reuse its circuit.",
            "basis_gates": list(AER_BASIS_GATES),
            "sampling": "Seeded shots on Aer. Noise order is shuffled within each graph trial.",
            "timing": "Wall time after warmup. Sampling includes counts retrieval and excludes scoring.",
        },
        trials=trials,
        summary=summarize(trials, settings.noise_levels),
    )
    if emit:
        emit({"type": "complete", "report": report.model_dump(mode="json")})
    return report


def aer_version() -> str:
    from qiskit_aer import __version__

    return __version__
