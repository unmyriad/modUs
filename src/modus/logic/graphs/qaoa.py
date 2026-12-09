"""Qiskit QAOA circuit construction, parameter fitting and sampling."""

from typing import NamedTuple

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize

from modus.config.config import QAOA_LIMIT, QAOAFitSettings
from modus.logic.graphs.classical import Cut, Progress, cut_size
from modus.logic.graphs.generator import MaxCutProblem

AER_BASIS_GATES = ("h", "rx", "rzz")


class QuantumCut(NamedTuple):
    cut: Cut
    expected_cut: float
    counts: dict[str, int]
    cut_histogram: dict[int, int]


def aer_simulator(device: str):
    """Select an Aer device explicitly so GPU requests cannot fall back to CPU."""
    try:
        from qiskit_aer import AerSimulator
    except (ImportError, OSError) as exc:
        raise RuntimeError("Install the cpu or gpu dependency group to use Qiskit Aer.") from exc
    simulator = AerSimulator(method="statevector")
    if device not in simulator.available_devices():
        raise RuntimeError(
            f"Qiskit Aer {device} is unavailable. Check the installed build and driver."
        )
    simulator.set_options(device=device)
    if device == "CPU":
        simulator.set_options(max_parallel_threads=2)
    return simulator


def qaoa_circuit(problem: MaxCutProblem, angles, measured: bool = False) -> QuantumCircuit:
    """Build the cost RZZ and mixer RX layers for an unweighted graph."""
    n = problem["problem_size"]
    circuit = QuantumCircuit(n)
    circuit.h(range(n))
    for gamma, beta in np.asarray(angles).reshape(-1, 2):
        for u, v in problem["edges"]:
            circuit.rzz(-float(gamma), u, v)
        circuit.rx(2 * float(beta), range(n))
    if measured:
        circuit.measure_all()
    return circuit


def circuit_data(circuit: QuantumCircuit) -> dict:
    """Describe the logical circuit with columns for parallel gates."""
    next_column = [0] * circuit.num_qubits
    gates = []
    for instruction in circuit.data:
        name = instruction.operation.name
        if name == "barrier":
            next_column = [max(next_column)] * circuit.num_qubits
            continue
        qubits = [circuit.find_bit(qubit).index for qubit in instruction.qubits]
        column = max(next_column[qubit] for qubit in qubits)
        # Span the wires alongside an RZZ connector to keep the diagram legible.
        for wire in range(min(qubits), max(qubits) + 1):
            next_column[wire] = max(next_column[wire], column + 1)
        gates.append(
            {
                "name": name,
                "qubits": qubits,
                "column": column,
                "parameters": [round(float(value), 8) for value in instruction.operation.params],
            }
        )
    return {"qubits": circuit.num_qubits, "columns": max(next_column), "gates": gates}


def fit_qaoa(
    problem: MaxCutProblem,
    settings: QAOAFitSettings,
    seed: int,
    simulator=None,
    progress: Progress | None = None,
) -> tuple[QuantumCircuit, list[float], float]:
    """Fit one angle pair per layer by maximizing expected cut size."""
    size = problem["problem_size"]
    if size > QAOA_LIMIT:
        raise ValueError(f"QAOA fitting is limited to {QAOA_LIMIT} nodes in this prototype")

    states = np.arange(1 << size, dtype=np.int32)
    scores = np.zeros(len(states), dtype=np.int32)
    for u, v in problem["edges"]:
        scores += ((states >> u) ^ (states >> v)) & 1

    rng = np.random.default_rng(seed)
    start = np.tile([0.6, 0.35], settings.layers) + rng.uniform(-0.1, 0.1, 2 * settings.layers)
    best_angles = start
    best_expected = -1.0
    evaluation = 0

    def objective(angles) -> float:
        nonlocal best_angles, best_expected, evaluation
        circuit = qaoa_circuit(problem, angles)
        if simulator is None:
            state = Statevector.from_instruction(circuit)
        else:
            circuit.save_statevector()
            state = simulator.run(circuit).result().get_statevector()
        probabilities = state.probabilities()
        expected = float(np.dot(probabilities, scores))
        evaluation += 1
        if expected > best_expected:
            best_expected = expected
            best_angles = angles.copy()
            if progress:
                state_index = int(np.argmax(probabilities))
                update = {
                    "evaluation": evaluation,
                    "expected_cut": expected,
                    "cut_size": int(scores[state_index]),
                    "assignment": [(state_index >> node) & 1 for node in range(size)],
                    "angles": angles.tolist(),
                }
                if evaluation == 1:
                    update["circuit"] = circuit_data(qaoa_circuit(problem, angles, measured=True))
                progress(update)
        return -expected

    if problem["edges"]:
        minimize(objective, start, method="COBYLA", options={"maxiter": settings.max_iterations})
    else:
        objective(start)
    circuit = qaoa_circuit(problem, best_angles, measured=True)
    return circuit, best_angles.tolist(), best_expected


def decode_counts(problem: MaxCutProblem, counts: dict[str, int]) -> QuantumCut:
    """Score sampled Qiskit bitstrings, with bit zero at the right."""
    counts = {bits.replace(" ", ""): int(shots) for bits, shots in counts.items()}
    if not counts or any(len(bits) != problem["problem_size"] for bits in counts):
        raise ValueError("measurement results do not match the problem")
    scores = {bits: cut_size(problem, [int(bit) for bit in reversed(bits)]) for bits in counts}
    best = max(sorted(counts), key=lambda bits: (scores[bits], counts[bits]))
    assignment = [int(bit) for bit in reversed(best)]
    if assignment[0]:
        assignment = [1 - side for side in assignment]
    histogram: dict[int, int] = {}
    for bits, shots in counts.items():
        score = scores[bits]
        histogram[score] = histogram.get(score, 0) + shots
    expected = sum(score * shots for score, shots in histogram.items()) / sum(counts.values())
    return QuantumCut(Cut(assignment, scores[best]), expected, counts, histogram)


def compile_aer(circuit: QuantumCircuit, seed: int) -> QuantumCircuit:
    """Keep the same logical basis and RZZ locations at every noise level."""
    return transpile(
        circuit, basis_gates=list(AER_BASIS_GATES), optimization_level=0, seed_transpiler=seed
    )


def rzz_noise_model(strength: float):
    """Apply two-qubit depolarization after each RZZ in the logical circuit."""
    if strength == 0:
        return None
    from qiskit_aer.noise import NoiseModel, depolarizing_error

    noise = NoiseModel(basis_gates=list(AER_BASIS_GATES))
    noise.add_all_qubit_quantum_error(depolarizing_error(strength, 2), "rzz")
    return noise


def aer_counts(circuit, simulator, shots: int, seed: int, noise_model=None) -> dict[str, int]:
    result = simulator.run(
        circuit, shots=shots, seed_simulator=seed, noise_model=noise_model
    ).result()
    return result.get_counts()


def sample_aer(
    problem, circuit, simulator, shots: int, seed: int, strength: float = 0
) -> QuantumCut:
    compiled = compile_aer(circuit, seed)
    return decode_counts(
        problem, aer_counts(compiled, simulator, shots, seed, rzz_noise_model(strength))
    )
