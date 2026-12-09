<script>
  import { onMount } from 'svelte';
  import { download, jsonHeaders, percent, stream } from './benchmark-client.js';
  import Graph from './Graph.svelte';
  import Circuit from './Circuit.svelte';
  import ScalingStudy from './ScalingStudy.svelte';
  import SiteHeader from './SiteHeader.svelte';

  const methods = [
    ['cpu', 'Classical CPU'],
    ['gpu', 'Classical GPU'],
    ['qiskit_cpu', 'Qiskit CPU'],
    ['qiskit_gpu', 'Qiskit GPU'],
    ['ibm_quantum', 'IBM Quantum QPU'],
  ];
  const labels = Object.fromEntries(methods);
  let nodes = $state(8);
  let probability = $state(0.45);
  let noise = $state(0);
  let seed = $state(42);
  let selected = $state(['cpu', 'qiskit_cpu']);
  let methodLimits = $state(null);
  let problem = $state(null);
  let assignment = $state(null);
  let circuit = $state(null);
  let angles = $state([]);
  let expected = $state(null);
  let cut = $state(null);
  let evaluation = $state(null);
  let results = $state([]);
  let report = $state(null);
  let running = $state(false);
  let studying = $state(false);
  let active = $state('');
  let message = $state('Choose your methods and run a benchmark.');
  let error = $state('');
  let viewLabel = $state('');
  let job = $state(null);

  const maxNodes = $derived(methodLimits ? Math.max(...Object.values(methodLimits)) : nodes);
  const activeMethods = $derived(methods
    .filter(([id]) => selected.includes(id) && nodes <= methodLimits?.[id])
    .map(([id]) => id));
  const qaoaLimit = $derived(methodLimits?.qiskit_cpu);
  const controlsLocked = $derived(running || studying);

  const pause = (ms) => new Promise(resolve => setTimeout(resolve, ms));
  const asSettings = () => ({
    generator: { problem_size: nodes, edge_probability: probability, seed: seed ?? null },
    methods: activeMethods,
    qaoa: { depolarizing_strength: noise },
  });

  function setNodeCount(event) {
    const input = event.currentTarget;
    if (Number.isFinite(input.valueAsNumber)) {
      nodes = Math.max(3, Math.min(maxNodes, Math.round(input.valueAsNumber)));
    }
    input.value = nodes;
  }

  function toggleMethod(id, checked) {
    selected = checked ? [...selected, id] : selected.filter(method => method !== id);
  }

  function chooseResult(result) {
    if (!result.assignment) return;
    active = result.method;
    assignment = result.assignment;
    cut = result.cut_size;
    viewLabel = labels[result.method];
    if (result.circuit) {
      circuit = result.circuit;
      angles = result.angles;
      expected = result.fitted_expected_cut;
      evaluation = null;
    }
  }

  async function handle(event) {
    switch (event.type) {
      case 'problem':
        problem = event;
        seed = event.settings.generator.seed;
        break;
      case 'method_started':
        active = event.method;
        message = `Running ${labels[active]}`;
        break;
      case 'progress':
        assignment = event.assignment;
        cut = event.cut_size;
        viewLabel = labels[event.method] + (event.evaluation ? ' · candidate' : '');
        if (event.circuit) circuit = event.circuit;
        if (event.evaluation) {
          angles = event.angles;
          evaluation = event.evaluation;
          expected = event.expected_cut;
        }
        if (!matchMedia('(prefers-reduced-motion: reduce)').matches) await pause(100);
        break;
      case 'circuit':
        circuit = event.circuit;
        break;
      case 'ibm_submitted':
        job = { id: event.job_id, backend: event.backend };
        message = `Waiting for ${event.backend}`;
        break;
      case 'method_finished':
        results = [...results, event.result];
        chooseResult(event.result);
        break;
      case 'complete':
        report = event.report;
        message = results.every(result => result.status === 'ok') ? 'Benchmark complete' : 'Benchmark finished with method updates';
        break;
      case 'error':
        throw new Error(event.message);
      default:
        break;
    }
  }

  async function run() {
    if (!activeMethods.length || controlsLocked) return;
    const settings = asSettings();
    running = true;
    error = '';
    report = null;
    results = [];
    problem = null;
    assignment = null;
    cut = null;
    circuit = null;
    angles = [];
    evaluation = null;
    expected = null;
    viewLabel = '';
    job = null;
    message = 'Generating graph';

    try {
      await stream('/api/v1/solve/stream', settings, handle);
      if (!report) throw new Error('The benchmark stream ended before results arrived.');
    } catch (failure) {
      error = failure.message;
      message = 'Run interrupted';
    } finally {
      running = false;
    }
  }

  async function saveYaml() {
    error = '';
    try {
      const response = await fetch('/api/v1/settings/to-yaml', {
        method: 'POST', headers: jsonHeaders, body: JSON.stringify(asSettings()),
      });
      if (!response.ok) throw new Error('Could not export YAML settings.');
      download(await response.text(), 'modus-settings.yaml', 'application/yaml');
    } catch (failure) {
      error = failure.message;
    }
  }

  async function start() {
    try {
      const response = await fetch('/api/v1/methods');
      if (!response.ok) throw new Error('Could not load the solution methods.');
      const catalog = await response.json();
      methodLimits = Object.fromEntries(catalog.map(method => [method.id, method.max_nodes]));
      await run();
    } catch (failure) {
      error = failure.message;
      message = 'Setup interrupted';
    }
  }

  onMount(() => { void start(); });
</script>

<SiteHeader />

<main>
  <div class="intro">
    <div>
      <h1>5 way Quantum Solution</h1>
      <p>Split the graph into two groups. Make as many edges cross the divide as possible.</p>
    </div>
    <div class="run-state" role="status"><span class:live={running}></span>{message}</div>
  </div>

  <form class="controls pane" onsubmit={(event) => { event.preventDefault(); void run(); }}>
    <div class="parameters">
      <div class="node-control">
        <label for="nodes">Nodes</label>
        <input aria-label="Exact node count" class="node-value" type="number" min="3" max={maxNodes}
          value={nodes} onchange={setNodeCount} disabled={controlsLocked || !methodLimits} />
        <input id="nodes" type="range" min="3" max={maxNodes} bind:value={nodes} disabled={controlsLocked || !methodLimits}
          style:--range-fill={`${100 * (nodes - 3) / (maxNodes - 3)}%`} />
      </div>
      <label>
        Edge probability <strong>{probability.toFixed(2)}</strong>
        <input aria-label="Edge probability" type="range" min="0" max="1" step=".05" bind:value={probability}
          disabled={controlsLocked} style:--range-fill={`${probability * 100}%`} />
      </label>
      <label title="Two-qubit depolarizing strength after each RZZ during Aer sampling">
        RZZ noise λ <strong>{percent.format(noise)}</strong>
        <input id="noise" aria-label="RZZ noise" type="range" min="0" max=".20" step=".005"
          bind:value={noise} disabled={controlsLocked} style:--range-fill={`${noise * 500}%`} />
      </label>
      <label class="seed">Seed<input type="number" min="0" max="4294967295" placeholder="Random" bind:value={seed} disabled={controlsLocked} /></label>
    </div>
    <div class="method-row">
      <fieldset aria-describedby={nodes > qaoaLimit ? 'method-size-note' : undefined}>
        <legend class="sr-only">Solution methods</legend>
        {#each methods as [id, label] (id)}
          {@const supported = nodes <= methodLimits?.[id]}
          <label class="method-option" class:unavailable={!supported}>
            <input type="checkbox" value={id} checked={activeMethods.includes(id)} disabled={controlsLocked || !supported}
              onchange={(event) => toggleMethod(id, event.currentTarget.checked)} />
            <span>{label}</span>
          </label>
        {/each}
      </fieldset>
      <button type="submit" class="run" disabled={controlsLocked || !activeMethods.length}>
        <span aria-hidden="true">▶</span> {running ? 'Running' : 'Run benchmark'}
      </button>
    </div>
    {#if nodes > qaoaLimit}
      <p class="limit-note" id="method-size-note">Use classical methods above {qaoaLimit} nodes.</p>
    {/if}
  </form>

  {#if error}<p class="alert" role="alert">{error}</p>{/if}

  <div class="visuals">
    <section class="pane view graph-pane" aria-labelledby="graph-heading">
      <div class="pane-head">
        <div><h2 id="graph-heading">Graph partition</h2><p>{viewLabel || 'Max-Cut problem'}</p></div>
        <div class="score"><strong>{cut ?? '—'}</strong><span>{problem ? `/ ${problem.edges.length} edges cut` : 'edges cut'}</span></div>
      </div>
      <div class="graph-stage"><Graph {problem} {assignment} /></div>
      <div class="legend">
        <span><i class="legend-a"></i> Group A</span>
        <span><i class="legend-b"></i> Group B</span>
        <span><i class="legend-cut"></i> Cut edge</span>
        {#if problem}<span class="seed-readout">SEED {problem.settings.generator.seed}</span>{/if}
      </div>
    </section>

    <section class="pane view circuit-pane" aria-labelledby="circuit-heading">
      <div class="pane-head">
        <div><h2 id="circuit-heading">QAOA circuit</h2><p>{circuit ? `${circuit.qubits} qubits · ${circuit.gates.length} logical gates` : 'Hadamard · Cost · Mixer · Measure'}</p></div>
        {#if expected !== null}
          <div class="score quantum-score"><strong>{expected.toFixed(2)}</strong><span>Expected cut</span></div>
        {/if}
      </div>
      <Circuit {circuit} {running}
        emptyMessage={problem?.problem_size > qaoaLimit ? `QAOA supports up to ${qaoaLimit} nodes.` : undefined} />
      <div class="legend">
        {#if angles.length}
          <span>γ <strong>{angles[0].toFixed(3)}</strong></span>
          <span>β <strong>{angles[1].toFixed(3)}</strong></span>
        {/if}
        {#if evaluation}<span class="seed-readout">Evaluation {evaluation}</span>{/if}
        {#if job}<span>Job <strong>{job.id}</strong></span>{/if}
      </div>
    </section>
  </div>

  <section class="pane comparison" aria-labelledby="results-heading">
    <div class="pane-head">
      <div><h2 id="results-heading">Method comparison</h2><p>{problem ? `${problem.problem_size} nodes · ${problem.edges.length} edges` : 'One graph, shared by all selected methods.'}</p></div>
      <div class="downloads">
        <button type="button" onclick={saveYaml} disabled={running || !activeMethods.length}>Settings YAML</button>
        <button type="button" onclick={() => download(JSON.stringify(report, null, 2) + '\n', 'modus-results.json', 'application/json')} disabled={!report}>Results JSON</button>
      </div>
    </div>
    <div class="table-scroll">
      <table>
        <thead><tr><th scope="col">Problem</th><th scope="col">Method</th><th scope="col">Best cut</th><th scope="col">Mean cut</th><th scope="col">Time</th><th scope="col">Status</th></tr></thead>
        <tbody>
          {#each results as result (result.method)}
            <tr class:active-row={active === result.method}>
              <td>{problem.problem_size} nodes · {problem.edges.length} edges</td>
              <th scope="row">
                {#if result.assignment && !running}
                  <button class="method-result" type="button" aria-pressed={active === result.method} onclick={() => chooseResult(result)}>{labels[result.method]}</button>
                {:else}
                  {labels[result.method]}
                {/if}
              </th>
              <td class="best">{result.cut_size ?? '—'}</td>
              <td>{result.expected_cut?.toFixed(2) ?? '—'}</td>
              <td>{result.elapsed_ms.toFixed(1)} ms</td>
              <td class:error-text={result.status === 'error'}>
                {result.optimal ? 'Optimal' : {ok: 'Complete', error: 'Unavailable', pending: 'Pending'}[result.status]}
                {#if result.depolarizing_strength > 0}
                  <small>RZZ noise λ {percent.format(result.depolarizing_strength)}</small>
                {/if}
                {#if result.job_id}<small>{result.job_id}</small>{/if}
                {#if result.message}<small>{result.message}</small>{/if}
              </td>
            </tr>
          {:else}
            <tr><td colspan="6" class="empty-table">{running ? 'Waiting for the first result…' : 'Run a benchmark to compare methods.'}</td></tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
  <ScalingStudy {nodes} limit={qaoaLimit} {noise} {probability} {seed}
    locked={running || !methodLimits} bind:busy={studying} />
</main>
