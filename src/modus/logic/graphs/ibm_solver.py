"""Submit a locally fitted QAOA circuit to IBM Quantum physical hardware."""

import os
from collections.abc import Callable
from pathlib import Path

from modus.config.config import IBMSettings
from modus.logic.graphs.generator import MaxCutProblem
from modus.logic.graphs.qaoa import QuantumCut, decode_counts


def runtime_service():
    from qiskit_ibm_runtime import QiskitRuntimeService

    options = {}
    if token := os.getenv("IBM_QUANTUM_API_KEY") or os.getenv("QISKIT_IBM_TOKEN"):
        options["token"] = token
    elif not (Path.home() / ".qiskit" / "qiskit-ibm.json").is_file():
        raise RuntimeError(
            "Set IBM_QUANTUM_API_KEY or configure a saved IBM Quantum Runtime account."
        )
    if instance := os.getenv("IBM_QUANTUM_INSTANCE") or os.getenv("QISKIT_IBM_INSTANCE"):
        options["instance"] = instance
    return QiskitRuntimeService(channel="ibm_quantum_platform", **options)


class IBMJobPending(Exception):
    """The physical job was submitted and can be retrieved by ID."""

    def __init__(self, job_id: str, backend: str | None):
        self.job_id = job_id
        self.backend = backend
        super().__init__("The IBM job is still queued or running.")


def job_cut(problem: MaxCutProblem, job, timeout: int, backend: str | None) -> QuantumCut:
    from qiskit_ibm_runtime.exceptions import RuntimeJobMaxTimeoutError

    try:
        result = job.result(timeout=timeout)
    except (RuntimeJobMaxTimeoutError, TimeoutError) as exc:
        raise IBMJobPending(job.job_id(), backend) from exc
    return decode_counts(problem, result[0].data.meas.get_counts())


def sample_ibm(
    problem: MaxCutProblem,
    circuit,
    settings: IBMSettings,
    shots: int,
    seed: int,
    submitted: Callable[[str, str], None],
) -> QuantumCut:
    from qiskit.transpiler import generate_preset_pass_manager
    from qiskit_ibm_runtime import SamplerV2

    service = runtime_service()
    if settings.backend:
        backend = service.backend(settings.backend)
    else:
        backend = service.least_busy(
            operational=True, simulator=False, min_num_qubits=problem["problem_size"]
        )
    if backend.configuration().simulator:
        raise ValueError("IBM Quantum requires a physical backend")
    if backend.num_qubits < problem["problem_size"]:
        raise ValueError(f"{backend.name} has too few qubits for this problem")
    manager = generate_preset_pass_manager(
        backend=backend, optimization_level=1, seed_transpiler=seed
    )
    compiled = manager.run(circuit)
    job = SamplerV2(mode=backend).run([compiled], shots=shots)
    submitted(job.job_id(), backend.name)
    return job_cut(problem, job, settings.timeout_seconds, backend.name)
