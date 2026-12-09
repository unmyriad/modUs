import pytest
from qiskit import QuantumCircuit

from modus.config.config import QAOA_LIMIT, BenchmarkSettings
from modus.logic.graphs.generator import generate_max_cut
from modus.logic.graphs.qaoa import aer_simulator, sample_aer
from modus.scaling import ScalingSettings, run_scaling_study


def test_rzz_depolarization_changes_measurements():
    pytest.importorskip("qiskit_aer")
    problem = generate_max_cut(2, 1, 2)
    circuit = QuantumCircuit(2)
    circuit.rx(3.141592653589793, 0)
    circuit.rzz(0.5, 0, 1)
    circuit.measure_all()

    simulator = aer_simulator("CPU")
    ideal = sample_aer(problem, circuit, simulator, 512, 42)
    noisy = sample_aer(problem, circuit, simulator, 512, 42, strength=1)

    assert ideal.cut_histogram == {1: 512}
    assert 0.35 < noisy.expected_cut < 0.65
    assert sum(noisy.cut_histogram.values()) == 512


def test_scaling_pairs_same_graph_and_replays_counts():
    pytest.importorskip("qiskit_aer")
    settings = ScalingSettings(
        node_counts=[3, 4],
        noise_levels=[0.1, 0],
        trials=2,
        seed=42,
        edge_probability=1,
        qaoa={"shots": 32, "max_iterations": 8},
    )
    events = []
    report = run_scaling_study(settings, events.append)
    replay = run_scaling_study(report.settings)

    assert events[0]["total"] == 8
    assert events[-1]["type"] == "complete"
    assert len(report.trials) == len(report.summary) == 4
    for observation, repeated in zip(report.trials, replay.trials, strict=True):
        assert observation.edges == repeated.edges
        assert observation.rzz_gates == len(observation.edges)
        assert observation.exact_cut == observation.nodes**2 // 4
        assert observation.statevector_amplitudes == 2**observation.nodes
        assert {sample.depolarizing_strength for sample in observation.samples} == {0, 0.1}
        for sample, duplicate in zip(observation.samples, repeated.samples, strict=True):
            assert sample.sampling_seed == duplicate.sampling_seed
            assert sample.counts == duplicate.counts
            assert sum(sample.counts.values()) == 32
            assert sample.mean_cut_ratio == pytest.approx(sample.mean_cut / observation.exact_cut)

    assert all(row.trials == row.ratio_trials == 2 for row in report.summary)
    assert all(row.cut_ratio_sd is not None for row in report.summary)


def test_noise_and_scaling_limits_are_validated():
    with pytest.raises(ValueError, match="depolarizing_strength"):
        BenchmarkSettings(qaoa={"depolarizing_strength": 1.1})
    with pytest.raises(ValueError, match="node_counts"):
        ScalingSettings(node_counts=[QAOA_LIMIT + 1])
