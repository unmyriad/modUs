from itertools import product
from types import SimpleNamespace

import pytest
from qiskit.providers.fake_provider import GenericBackendV2

from modus.benchmark import run_benchmark
from modus.config.config import BenchmarkSettings, load_settings, settings_yaml
from modus.logic.graphs.classical import cut_size
from modus.logic.graphs.cpu_solver import solve_brute_force, solve_simulated_annealing
from modus.logic.graphs.generator import generate_max_cut
from modus.logic.graphs.qaoa import decode_counts


def test_seeded_generation_accepts_disconnected_graphs():
    assert generate_max_cut(5, 0, 42) == {"problem_size": 5, "edges": []}
    assert generate_max_cut(8, 0.45, 42) == generate_max_cut(8, 0.45, 42)


def test_exact_matches_exhaustive_reference():
    problem = generate_max_cut(8, 0.45, 42)
    exact = solve_brute_force(problem)
    optimum = max(cut_size(problem, bits) for bits in product(range(2), repeat=8))
    assert exact.optimal
    assert exact.cut_size == optimum == cut_size(problem, exact.assignment)


def test_seeded_annealing_produces_valid_cut():
    problem = generate_max_cut(25, 0.3, 42)
    cut = solve_simulated_annealing(problem, 2, restarts=8, sweeps=4)
    assert cut == solve_simulated_annealing(problem, 2, restarts=8, sweeps=4)
    assert cut.cut_size == cut_size(problem, cut.assignment)
    assert cut.cut_size > 0


def test_qiskit_measurement_order():
    problem = {"problem_size": 3, "edges": [(0, 1)]}
    result = decode_counts(problem, {"100": 3, "001": 1})
    assert result.cut.cut_size == 1
    assert result.cut.assignment == [0, 1, 1]
    assert result.expected_cut == 0.25


def test_comparison_and_yaml_replay(tmp_path):
    pytest.importorskip("qiskit_aer")
    events = []
    settings = BenchmarkSettings(generator={"problem_size": 5}, qaoa={"shots": 40})
    first = run_benchmark(settings, events.append)
    config = tmp_path / "run.yaml"
    config.write_text(settings_yaml(first.settings), encoding="utf-8")
    second = run_benchmark(load_settings(config))
    assert first.edges == second.edges
    assert [result.status for result in first.results] == ["ok", "ok"]
    assert first.results[1].counts == second.results[1].counts
    assert sum(first.results[1].counts.values()) == 40
    assert first.results[1].cut_size <= first.results[0].cut_size
    assert any(event["type"] == "progress" and "circuit" in event for event in events)
    assert events[-1]["report"] == first.model_dump(mode="json")


@pytest.mark.parametrize("queued", [False, True])
def test_ibm_hardware_workflow(monkeypatch, queued):
    from qiskit_ibm_runtime.exceptions import RuntimeJobMaxTimeoutError

    from modus.logic.graphs import ibm_solver

    backend = GenericBackendV2(num_qubits=3)
    backend.configuration = lambda: SimpleNamespace(simulator=False)
    submitted = []

    class Job:
        def job_id(self):
            return "example-job"

        def result(self, timeout):
            assert timeout == 1
            if queued:
                raise RuntimeJobMaxTimeoutError("queued")
            measurement = SimpleNamespace(get_counts=lambda: {"001": 16})
            return [SimpleNamespace(data=SimpleNamespace(meas=measurement))]

    class Sampler:
        def __init__(self, mode):
            assert mode is backend

        def run(self, circuits, *, shots):
            (circuit,) = circuits
            assert circuit.num_qubits == backend.num_qubits
            assert circuit.count_ops()["measure"] == 3
            assert shots == 16
            submitted.append(circuit)
            return Job()

    def least_busy(**kwargs):
        assert kwargs == {"operational": True, "simulator": False, "min_num_qubits": 3}
        return backend

    monkeypatch.setattr(
        ibm_solver, "runtime_service", lambda: SimpleNamespace(least_busy=least_busy)
    )
    monkeypatch.setattr("qiskit_ibm_runtime.SamplerV2", Sampler)
    settings = BenchmarkSettings(
        generator={"problem_size": 3, "edge_probability": 1, "seed": 42},
        methods=["ibm_quantum"],
        qaoa={"shots": 16},
        ibm={"timeout_seconds": 1},
    )
    (result,) = run_benchmark(settings).results
    assert len(submitted) == 1
    assert result.job_id == "example-job"
    assert result.backend == backend.name
    if queued:
        assert result.status == "pending"
    else:
        assert result.status == "ok"
        assert result.cut_size == 2
        assert result.counts == {"001": 16}
