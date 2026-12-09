modus Max-Cut benchmark
=======================

modus generates an unweighted graph and compares selected methods on that
same graph. Each vertex is assigned to one of two groups. The cut size is the
number of edges whose endpoints lie in different groups.

Showcase quickstart
-------------------

Install uv and use Python 3.12. From the repository root, run:

.. code-block:: console

   uv sync --locked --group cpu --group api --group docs
   uv run --no-sync modus

Choose methods with Space and run with the **Run benchmark** button or
:kbd:`Ctrl+R`. The table shows the graph size, best cut, sampled mean (for
quantum methods), runtime and status. The TUI saves ``modus-settings.yaml``
and ``modus-results.json`` in the current directory using their respective
buttons.

For a scripted run with a table on stderr and JSON on stdout:

.. code-block:: console

   uv run --no-sync modus run --nodes 8 --seed 42 --method cpu --method qiskit_cpu --table --yaml-out demo.yaml --json-out results.json
   uv run --no-sync modus run --config demo.yaml

Methods
-------

.. list-table::
   :header-rows: 1
   :widths: 20 45 35

   * - ID
     - What runs
     - Requirements
   * - ``cpu``
     - NumPy exhaustive search or simulated annealing
     - Base installation
   * - ``gpu``
     - CuPy exhaustive search or simulated annealing
     - GPU group and a working NVIDIA CUDA installation
   * - ``qiskit_cpu``
     - QAOA fit and shot sampling on Aer CPU
     - CPU or GPU group
   * - ``qiskit_gpu``
     - QAOA fit and shot sampling on Aer GPU
     - GPU group and a working NVIDIA CUDA installation
   * - ``ibm_quantum``
     - QAOA fit locally and shot sampling on a physical IBM backend
     - IBM Quantum API key and an instance with hardware access

Use ``uv sync --locked --group gpu --group api --group docs`` on a Linux
x86-64 or WSL2 CUDA machine. The CPU and GPU groups install alternative
builds of Aer and are mutually exclusive. The GPU build also runs Aer on CPU.

Classical ``auto`` enumerates cuts up to 22 nodes and uses annealing above
that limit. Enumeration certifies an optimum and annealing reports the best cut
it found. QAOA fitting is limited to 18 nodes and maximizes the expected cut
over a statevector. Quantum results report the best sampled bitstring by
cut size, the shot-weighted mean, the fitted expectation, angles, logical
circuit gates and raw counts. Higher cut sizes are better. Measurement strings
use Qiskit's display order with node 0 at the right. Assignments in JSON are
indexed by node number. Elapsed time includes solver setup and, for IBM,
submission and waiting in the queue. Compare the best sampled quantum cut with
the exact classical cut and use the mean to see how often high cuts are sampled.

Settings and reproducibility
----------------------------

Generate a complete settings file and edit it before running:

.. code-block:: console

   uv run --no-sync modus settings --output demo.yaml

.. code-block:: yaml

   generator:
     problem_size: 8
     edge_probability: 0.45
     seed: 42
   methods: [cpu, qiskit_cpu]
   classical:
     algorithm: auto
     restarts: 32
     sweeps: 20
   qaoa:
     layers: 1
     shots: 1024
     max_iterations: 45
     depolarizing_strength: 0
   ibm:
     backend: null
     timeout_seconds: 120

An omitted or null seed is replaced with a generated seed. The resolved
settings are included in the JSON report and written by ``--yaml-out``.
Reusing the YAML fixes the graph, classical random choices, QAOA start
angles and simulator sampling seed. Hardware noise, queue time and elapsed
time vary. Keep hardware and package versions fixed when comparing seeded
simulation runs. YAML files hold settings only.

IBM Quantum
-----------

Provide ``IBM_QUANTUM_API_KEY`` and optionally ``IBM_QUANTUM_INSTANCE``
(the instance CRN) in the environment, or use a saved Qiskit Runtime
account. See the `IBM account initialization guide
<https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/initialize-account>`_.
With ``ibm.backend: null`` modus selects a least-busy operational physical
backend with enough qubits. Run one hardware comparison using:

.. code-block:: console

   uv run --no-sync modus run --nodes 6 --seed 42 --method cpu --method ibm_quantum --yaml-out ibm.yaml --table

This submits one measured, transpiled circuit and uses the configured shot
budget. Each submission can consume IBM QPU time. A queue timeout returns
``pending`` with the job ID. Use the original settings to score the
result once it becomes available:

.. code-block:: console

   uv run --no-sync modus ibm-result JOB_ID --config ibm.yaml --table

API
---

Start the server with ``uv run --no-sync modus serve``. Interactive OpenAPI
documentation is at ``http://127.0.0.1:8000/docs``. Requests to benchmark
routes use the same settings object as YAML, encoded as JSON.

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Route
     - Response
   * - ``GET /api/v1/health``
     - JSON health check
   * - ``GET /api/v1/methods``
     - JSON method catalog with Python dependency status and ``max_nodes`` per method
   * - ``GET /api/v1/settings``
     - Default settings as JSON, including a resolved seed
   * - ``POST /api/v1/settings/from-yaml``
     - Validated settings as JSON from an ``application/yaml`` request
   * - ``POST /api/v1/settings/to-yaml``
     - YAML settings file from a JSON settings request
   * - ``POST /api/v1/solve``
     - JSON graph and comparison ordered by selected method
   * - ``POST /api/v1/solve/stream``
     - NDJSON graph, progress, circuit and result events
   * - ``POST /api/v1/scaling``
     - JSON Qiskit size and noise study with trial data and summary
   * - ``POST /api/v1/scaling/stream``
     - NDJSON study progress and final research report
   * - ``POST /api/v1/ibm/jobs/{job_id}/result``
     - JSON result or pending status for an existing IBM job. Send the original resolved settings.

.. code-block:: console

   curl -s http://127.0.0.1:8000/api/v1/solve \
     -H 'Content-Type: application/json' \
     -d '{"generator":{"problem_size":8,"seed":42},"methods":["cpu","qiskit_cpu"]}'

Invalid settings return HTTP 422 with a JSON error. A solver failure appears
as an individual ``error`` row with its message. Other selected methods can
still return results.

Browser showcase
----------------

From the repository root, build the browser client using Node.js 22.12+
and npm, then serve it from FastAPI:

.. code-block:: console

   npm --prefix web ci
   npm --prefix web run build
   uv run --no-sync modus serve

Open ``http://127.0.0.1:8000``. The page starts with an eight-node comparison
using the classical CPU and Qiskit CPU methods. Use the slider or enter a node
count directly. The browser supports up to 100 nodes for classical methods
and up to 18 for QAOA. The graph and logical QAOA
circuit update from the live NDJSON stream. During QAOA fitting the graph shows
a candidate assignment and the circuit panel shows the fitted expectation.
The final table shows the best sampled cut and sampled mean. Select a completed
method to display its returned partition.

Drag the 3D graph or use the arrow keys with the graph focused to rotate
it. Use **Reset view** to restore the initial camera position.

The **Project** link opens ``http://127.0.0.1:8000/about/`` with an animated
graph partition and QAOA circuit, a guide to the libraries, and local setup
commands. The interactive Bloch sphere lets you prepare an example
single-qubit state, apply gates, and inspect the resulting vector and
computational-basis measurement probabilities.

For frontend development, keep FastAPI on port 8000 and run
``npm --prefix web run dev``. Vite proxies API requests to FastAPI.

Qiskit scaling study
--------------------

Set the maximum graph size, edge probability, seed, and **RZZ noise λ** slider.
Then choose the simulator, number of graphs per size, and shot budget in
**Scaling study**. The browser samples several sizes up to the selected
maximum of 18 and tests zero, half, and all of the selected noise strength.
A value of zero tests only the ideal simulator. The same slider also sets
``qaoa.depolarizing_strength`` for a regular simulated benchmark.

For each seeded graph, modus computes a classical exact reference and fits a
QAOA circuit using the ideal statevector. It compiles the fitted circuit once
in the H, RX, RZZ basis and reuses it at every noise level. Aer applies a
two-qubit depolarizing channel with parameter λ after every logical RZZ gate.
The channel mixes the local state with the maximally mixed two-qubit state
with weight λ. H, RX, and readout are ideal in this model. IBM Quantum runs
use their physical backend and its native noise. See the
`Qiskit Aer noise model guide
<https://qiskit.github.io/qiskit-aer/tutorials/3_building_noise_models.html>`_
for the channel definition.

The export includes graph edges, seeds, fitted angles, circuit depth, RZZ
counts, and raw measurement counts at every noise level. The reported mean
cut ratio first divides each graph's shot-weighted mean cut by its exact
optimum, then averages those ratios across graphs. Graphs with a zero optimum
have a null ratio and are excluded from this metric. Ratio SD is the sample
standard deviation across valid graph ratios, in percentage points in the
browser. Optimal-shot percentage measures how often the measured assignment
achieved the optimum.

Fitting, compilation, and sample collection use separate wall-clock timers
after a small warmup. Sampling time includes fetching the counts and excludes
scoring the assignments. The chart reports median sampling time on a log
scale. Statevector size is ``2**nodes`` complex amplitudes per state, and Aer
can use different execution paths for ideal and noisy shots. These
measurements describe this simulator, machine, graph distribution, and noise
model. Record the machine and package versions, hold the QAOA settings fixed,
and repeat across graph seeds when estimating uncertainty for a paper.

The API accepts explicit lists of node counts and noise levels for a
reproducible study:

.. code-block:: console

   curl -s http://127.0.0.1:8000/api/v1/scaling \
     -H 'Content-Type: application/json' \
     -d '{"node_counts":[4,8,12,16],"noise_levels":[0,0.02,0.05],"device":"CPU","trials":5,"edge_probability":0.45,"seed":42,"qaoa":{"layers":1,"shots":256,"max_iterations":45}}'

Build the docs
--------------

.. code-block:: console

   uv run --no-sync sphinx-build -W -b html docs docs/_build/html
