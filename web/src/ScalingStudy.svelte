<script>
  import { download, percent, stream } from './benchmark-client.js';
  import StudyChart from './StudyChart.svelte';

  let { nodes, limit, noise, probability, seed, locked, busy = $bindable(false) } = $props();
  let device = $state('CPU');
  let trials = $state(3);
  let shots = $state(256);
  let report = $state(null);
  let status = $state('');
  let error = $state('');
  let completed = $state(0);
  let total = $state(0);
  let controller;
  const upper = $derived(Math.min(nodes, limit ?? nodes));
  const sizes = $derived([...new Set([Math.min(4, upper), ...[6, 8, 12, 16].filter(n => n < upper), upper])]);
  const levels = $derived(noise > 0 ? [0, noise / 2, noise] : [0]);
  const colors = ['#f8f2d6', '#ba982c', '#ffe334'];
  const dashes = [[5, 4], [2, 3], []];
  const series = $derived(report?.settings.noise_levels.map((level, index) => ({
    level, color: colors[index], dash: dashes[index],
  })) ?? []);
  const milliseconds = value => value.toFixed(value < 10 ? 2 : 1);
  const formatRatio = value => value === null ? '—' : percent.format(value);

  function handle(event) {
    switch (event.type) {
      case 'study_started':
        total = event.total;
        break;
      case 'fitting':
        status = `Fitting ${event.nodes} nodes · trial ${event.trial}`;
        break;
      case 'sampling':
        status = `Sampling ${event.nodes} nodes · trial ${event.trial} · λ ${percent.format(event.depolarizing_strength)}`;
        break;
      case 'sample_finished':
        completed = event.completed;
        break;
      case 'complete':
        report = event.report;
        status = 'Scaling study complete';
        break;
      case 'error':
        throw new Error(event.message);
      default:
        break;
    }
  }

  async function run() {
    if (locked || busy) return;
    busy = true;
    error = '';
    report = null;
    completed = 0;
    total = 0;
    status = 'Preparing Qiskit Aer';
    controller = new AbortController();
    try {
      await stream('/api/v1/scaling/stream', {
        node_counts: sizes,
        noise_levels: levels,
        device,
        trials,
        edge_probability: probability,
        seed: seed ?? null,
        qaoa: { shots },
      }, handle, controller.signal);
      if (!report) throw new Error('The study ended before results arrived.');
    } catch (failure) {
      if (controller.signal.aborted) {
        status = 'Study stopped';
      } else {
        error = failure.message;
        status = 'Study interrupted';
      }
    } finally {
      busy = false;
    }
  }
</script>

<section class="pane study" id="scaling" aria-labelledby="scaling-heading">
  <div class="pane-head">
    <div>
      <h2 id="scaling-heading">Qiskit scaling study</h2>
      <p>Fit one ideal circuit per graph. Sample it at each noise level and compare with the exact Max-Cut.</p>
    </div>
    <div class="downloads">
      <button type="button" disabled={!report}
        onclick={() => download(JSON.stringify(report, null, 2) + '\n', 'modus-scaling.json', 'application/json')}>
        Study JSON
      </button>
    </div>
  </div>

  <div class="study-controls">
    <label>Simulator
      <select bind:value={device} disabled={busy || locked}>
        <option value="CPU">Aer CPU</option>
        <option value="GPU">Aer GPU</option>
      </select>
    </label>
    <label>Graphs per size
      <select bind:value={trials} disabled={busy || locked}>
        <option value={1}>1</option>
        <option value={3}>3</option>
        <option value={5}>5</option>
      </select>
    </label>
    <label>Shots per circuit
      <select bind:value={shots} disabled={busy || locked}>
        <option value={128}>128</option>
        <option value={256}>256</option>
        <option value={512}>512</option>
        <option value={1024}>1024</option>
      </select>
    </label>
    <div class="study-actions">
      {#if busy}
        <button class="run" type="button" onclick={() => controller.abort()}>Stop study</button>
      {:else}
        <button class="run" type="button" disabled={locked} onclick={run}>Run scaling study</button>
      {/if}
    </div>
  </div>

  <p class="study-note">
    <strong>Nodes</strong> {sizes.join(', ')}
    <span><strong>RZZ noise λ</strong> {levels.map(level => percent.format(level)).join(', ')}</span>
    <a href="#noise">Adjust noise</a>
  </p>
  {#if status}
    <div class="study-progress" role="status">
      <span>{status}</span>
      {#if total}<span>{completed} / {total} circuits sampled</span>{/if}
    </div>
    {#if busy && total}<progress aria-label="Study progress" value={completed} max={total}></progress>{/if}
  {/if}
  {#if error}<p class="error-text study-note" role="alert">{error}</p>{/if}

  {#if report}
    <div class="study-results">
      <p class="study-note">
        Aer {report.settings.device} · {report.settings.qaoa.shots} shots per circuit · seed {report.settings.seed}
      </p>
      <div class="study-key" aria-label="Noise levels">
        {#each series as item (item.level)}
          <span><i style:background={item.color}></i>λ {percent.format(item.level)}</span>
        {/each}
      </div>
      <div class="study-charts">
        <StudyChart rows={report.summary} {series} metric="mean_cut_ratio" title="Mean cut / exact optimum" />
        <StudyChart rows={report.summary} {series} metric="median_sampling_ms" title="Median sampling time (ms, log scale)" />
      </div>
      <p class="study-note">Ratios average across graphs with a nonzero optimum. SD describes variation across graphs. Timings are medians.</p>
      <div class="table-scroll">
        <table>
          <thead><tr>
            <th scope="col">Nodes</th><th scope="col">RZZ noise λ</th><th scope="col">Mean / exact</th>
            <th scope="col">Ratio SD</th><th scope="col">Optimal shots</th><th scope="col">Fit (ms)</th>
            <th scope="col">Compile (ms)</th><th scope="col">Sample (ms)</th>
          </tr></thead>
          <tbody>
            {#each report.summary as row (`${row.nodes}-${row.depolarizing_strength}`)}
              <tr>
                <th scope="row">{row.nodes}</th>
                <td>{percent.format(row.depolarizing_strength)}</td>
                <td class="best">{formatRatio(row.mean_cut_ratio)}</td>
                <td>{row.cut_ratio_sd === null ? '—' : `${(row.cut_ratio_sd * 100).toFixed(2)} pp`}</td>
                <td>{percent.format(row.mean_optimal_shot_fraction)}</td>
                <td>{milliseconds(row.median_fitting_ms)}</td>
                <td>{milliseconds(row.median_compilation_ms)}</td>
                <td>{milliseconds(row.median_sampling_ms)}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>
  {/if}
</section>

<style>
  .study { margin-top: 16px; scroll-margin-top: 20px; }
  .study-controls { display: flex; flex-wrap: wrap; align-items: end; gap: 12px 18px; padding: 0 17px; }
  .study-controls label { display: grid; gap: 5px; color: var(--muted); font-size: 0.875rem; }
  .study-controls select {
    appearance: none;
    padding: 7px 28px 7px 9px;
    border: 1px solid var(--border);
    background:
      linear-gradient(45deg, transparent 50%, var(--accent) 50%) right 15px center / 5px 5px no-repeat,
      linear-gradient(135deg, var(--accent) 50%, transparent 50%) right 10px center / 5px 5px no-repeat,
      #050505;
    color: #f3f2ee;
  }
  .study-actions { margin-left: auto; }
  .study-note, .study-progress { padding: 10px 17px; color: var(--muted); font-size: 0.875rem; line-height: 1.5; }
  .study-note span, .study-note a { margin-left: 14px; }
  .study-note strong { color: #eae8df; font-weight: 600; margin-right: 3px; }
  .study-note a { color: var(--accent); text-underline-offset: 3px; }
  .study-note.error-text { color: #ffc0ba; }
  .study-progress { display: flex; justify-content: space-between; gap: 8px; color: var(--accent); border-top: 1px solid var(--border); }
  progress { appearance: none; display: block; width: calc(100% - 34px); height: 5px; margin: 0 17px 12px; border: 0; background: var(--border); }
  progress::-webkit-progress-bar { background: var(--border); }
  progress::-webkit-progress-value { background: var(--accent); }
  progress::-moz-progress-bar { background: var(--accent); }
  .study-results { border-top: 1px solid var(--border); }
  .study-key { display: flex; gap: 15px; flex-wrap: wrap; padding: 0 17px 9px; color: var(--muted); font: 0.8125rem var(--mono); }
  .study-key span { display: inline-flex; gap: 6px; align-items: center; }
  .study-key i { width: 16px; height: 2px; }
  .study-charts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; padding: 0 17px; }
  @media (max-width: 670px) {
    .study-charts { grid-template-columns: 1fr; }
    .study-note span { display: block; margin-left: 0; }
    .study-note a { margin-left: 0; }
  }
</style>
