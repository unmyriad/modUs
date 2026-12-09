<h1>
    <img alt="Modus Logo" src="./assets/modus.png" width="1000">
</h1>

modus compares five ways to solve Max-Cut on the same graph. Run NumPy or
CuPy classical solvers, Qiskit QAOA on Aer CPU or GPU, and QAOA sampling on
physical IBM Quantum hardware.

## Showcase quickstart

From the repository root, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync --locked --group cpu --group api --group docs
uv run --no-sync modus
```

On Linux x86-64 or WSL2 with a working NVIDIA CUDA installation, use
`--group gpu` in place of `--group cpu`. The two groups ship different
builds of Aer and the GPU build also supports CPU simulation.

Select methods in the terminal and click **Run benchmark** or press
**Ctrl+R**. The comparison shows the node and edge counts, best cut, sampled
mean, runtime and status. **Save YAML** exports the reproducible settings and
**Save JSON** exports the graph and all method results.

## CLI and API

```bash
uv run --no-sync modus run --nodes 8 --seed 42 --method cpu --method qiskit_cpu \
  --table --yaml-out demo.yaml --json-out results.json
uv run --no-sync modus run --config demo.yaml
uv run --no-sync modus serve
```

The CLI writes JSON results to stdout and the optional comparison table to
stderr. See the OpenAPI UI at `http://127.0.0.1:8000/docs` for the JSON API,
NDJSON stream and YAML settings routes.

## YAML configuration

Use `uv run --no-sync modus settings --output demo.yaml` to generate settings
for a full benchmark, including the graph, selected methods, and solver options.
Replay them with `uv run --no-sync modus run --config demo.yaml`.

For graph generation in Python, copy the bundled [generator example](src/modus/config/config.yaml)
to `run.yaml` and use the generator configuration API:

```python
from modus.config import load_config, save_config
from modus.logic.graphs import generate_max_cut

config = load_config("run.yaml")
problem = generate_max_cut(**config.generator.model_dump())
save_config(config, "shared-run.yaml")
```

`load_config()` reads the bundled example regardless of the working directory.
Use `{}` to get generator defaults of 20 nodes, edge probability 0.5, and a
random seed. Explicit seeds make the graph reproducible. Invalid files raise
`ConfigError` with the source path. Saved files include all generator defaults.

## Browser showcase

Build the Svelte and Anime.js interface with Node.js 22.12+ and npm:

```bash
npm --prefix web ci
npm --prefix web run build
uv run --no-sync modus serve
```

Open `http://127.0.0.1:8000` from the showcase machine. The page starts
with an eight-node CPU and Qiskit CPU comparison, then lets you change the
graph and methods. Use the slider or enter an exact node count. The classical
methods support up to 100 nodes, and the QAOA methods support up to 18.
Select a finished method in the table to inspect its partition. The browser
can export JSON results and YAML settings. Drag the 3D graph or focus it
and use the arrow keys to rotate it.

Open `http://127.0.0.1:8000/about/` for the animated Max-Cut and QAOA
walkthrough, library guide, and local setup commands. The Bloch sphere
shows how gates change an isolated qubit and its measurement probabilities.

### Qiskit scaling study

Set the maximum graph size and the **RZZ noise λ** slider, then open
**Scaling study**. The sweep compares zero noise, half the slider value,
and the full value on repeated seeded graphs. It measures cut quality
against the exact optimum and separates fitting, compilation, and sampling
time. **Study JSON** exports the seeds, graph edges, shot counts, settings,
and software versions. The simulator supports up to 18 nodes.
See the [experiment protocol](docs/index.rst#qiskit-scaling-study) for the
noise definition and interpretation.

## Physical IBM Quantum

Set `IBM_QUANTUM_API_KEY` and optionally `IBM_QUANTUM_INSTANCE` in the
environment, or configure a saved Runtime account. Selecting `ibm_quantum`
submits a real job and can consume QPU time. If the queue exceeds the wait
limit, retrieve the job later with its original settings.

```bash
uv run --no-sync modus run --nodes 6 --seed 42 --method ibm_quantum --yaml-out ibm.yaml
uv run --no-sync modus ibm-result JOB_ID --config ibm.yaml --table
```

## Documentation and checks

```bash
uv run --no-sync sphinx-build -W -b html docs docs/_build/html
uv run --no-sync pytest
uv run --no-sync ruff check src tests
```

The [Sphinx source](docs/index.rst) explains limits, solver behavior, settings
and the API routes.
