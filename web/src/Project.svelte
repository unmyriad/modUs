<script>
  import SiteHeader from './SiteHeader.svelte';
  import BlochSphere from './BlochSphere.svelte';
  import PartitionIllustration from './PartitionIllustration.svelte';
  import QubitIllustration from './QubitIllustration.svelte';

  const stack = [
    {
      purpose: 'Graphs and optimization',
      libraries: 'NetworkX · NumPy · SciPy',
      detail: 'Generate seeded graphs, solve cuts on CPU, and fit QAOA angles with COBYLA.',
    },
    {
      purpose: 'Quantum simulation',
      libraries: 'Qiskit · Qiskit Aer',
      detail: 'Build circuits and sample ideal or depolarizing-noise models on the CPU or GPU.',
    },
    {
      purpose: 'NVIDIA GPU',
      libraries: 'CuPy · CUDA · cuQuantum',
      detail: 'Use the GPU dependency group for classical CuPy and the CUDA build of Aer.',
    },
    {
      purpose: 'IBM Quantum hardware',
      libraries: 'Qiskit IBM Runtime',
      detail: 'Transpile and submit the fitted circuit to a physical QPU using an IBM Quantum account.',
    },
    {
      purpose: 'API and settings',
      libraries: 'FastAPI · Uvicorn · Pydantic · PyYAML',
      detail: 'Serve JSON and live progress, validate experiment inputs, and read and write YAML settings.',
    },
    {
      purpose: 'Browser, terminal and docs',
      libraries: 'Svelte · Anime.js · Vite · Textual · Typer · Sphinx',
      detail: 'Build the website, animate the diagrams, run the command-line interfaces, and generate the documentation.',
    },
  ];
</script>

<SiteHeader page="project" />

<main class="project">
  <section class="hero" aria-labelledby="project-title">
    <div class="hero-copy">
      <h1 id="project-title">modus</h1>
      <p class="hero-subtitle">A research lab for Max-Cut using Qiskit</p>
      <p>Compare classical solvers, Qiskit simulations, and IBM Quantum hardware on the same graph.</p>
      <div class="hero-actions">
        <a class="primary-link" href="/">Open Max-Cut Lab</a>
        <a class="secondary-link" href="#how-it-works">How it works</a>
      </div>
    </div>
    <PartitionIllustration hero />
  </section>

  <dl class="capabilities">
    <div><dt>100</dt><dd>Nodes in classical runs</dd></div>
    <div><dt>18</dt><dd>Nodes in QAOA simulations</dd></div>
    <div><dt>5</dt><dd>Solver methods to compare</dd></div>
  </dl>

  <section class="story partition-story" id="how-it-works" aria-labelledby="partition-title">
    <div class="story-copy">
      <h2 id="partition-title">Find the maximum cut</h2>
      <p>Split the vertices into two groups. Every edge that crosses the divide adds one to the cut. The goal is to make that count as large as possible.</p>
      <p>Modus runs the classical solver on CPU or NVIDIA GPU. It can enumerate cuts to certify an optimum for graphs up to 22 nodes and use simulated annealing for larger graphs.</p>
    </div>
    <PartitionIllustration />
  </section>

  <section class="story quantum-story" aria-labelledby="qubits-title">
    <div class="story-copy">
      <h2 id="qubits-title">Turn vertices into qubits</h2>
      <p>QAOA uses one qubit per vertex. Hadamard gates prepare the qubits, RZZ gates encode graph edges, and RX rotations mix their amplitudes. Measuring the qubits produces candidate partitions as bitstrings.</p>
      <p>Fit the gate angles locally, then sample with Qiskit Aer or submit the fitted circuit to an IBM Quantum processor.</p>
    </div>
    <QubitIllustration />
  </section>

  <section class="story" id="bloch" aria-labelledby="bloch-title">
    <div class="story-copy">
      <h2 id="bloch-title">Explore a single qubit</h2>
      <p>Prepare |0⟩ and apply H. The Bloch vector moves from the Z pole to +X, and measuring in the Z basis gives 0 and 1 with equal probability.</p>
      <p>From |+⟩, try Z. The vector moves from +X to −X while those probabilities stay at 50%. The direction shows the change in phase.</p>
    </div>
    <BlochSphere />
  </section>

  <section class="study-panel" aria-labelledby="research-title">
    <div>
      <h2 id="research-title">Measure size and noise</h2>
      <p>The scaling study reuses a fitted circuit at several RZZ depolarization levels. It compares sampled cuts against the exact optimum and times fitting, compilation, and sampling separately.</p>
      <a class="secondary-link" href="/#scaling">Open the scaling study</a>
    </div>
    <dl>
      <div><dt>Controlled inputs</dt><dd>Graph size, density, seed, noise, and shot count</dd></div>
      <div><dt>Measured results</dt><dd>Cut quality, optimal-shot rate, and runtime</dd></div>
      <div><dt>Reproducibility</dt><dd>YAML benchmark settings and JSON results with seeds and counts</dd></div>
    </dl>
  </section>

  <section class="libraries" id="libraries" aria-labelledby="libraries-title">
    <div class="section-heading">
      <h2 id="libraries-title">Libraries and setup</h2>
      <p>Use Python 3.12+ with uv for the backend and Node.js 22.12+ with npm to build the website.</p>
    </div>
    <dl class="library-grid">
      {#each stack as item (item.purpose)}
        <div>
          <dt>{item.purpose}</dt>
          <dd><strong>{item.libraries}</strong><p>{item.detail}</p></dd>
        </div>
      {/each}
    </dl>
    <div class="setup">
      <div>
        <h3>Run locally</h3>
        <p>Use <code>--group gpu</code> in place of <code>--group cpu</code> on a compatible NVIDIA CUDA machine.</p>
      </div>
      <pre aria-label="Local setup commands"><code>uv sync --locked --group cpu --group api
npm --prefix web ci
npm --prefix web run build
uv run --no-sync modus serve</code></pre>
    </div>
  </section>
</main>
<footer class="project-footer">
  <span>modus</span>
  <div><a href="/">Max-Cut Lab</a><a href="/docs">API docs</a></div>
</footer>

<style>
  .project { padding-top: 0; padding-bottom: 76px; }
  .hero {
    position: relative;
    isolation: isolate;
    display: grid;
    grid-template-columns: 1.1fr 1fr;
    align-items: center;
    gap: clamp(30px, 5vw, 82px);
    padding: clamp(56px, 7vw, 102px) 0 clamp(45px, 6vw, 83px);
  }
  .hero::before {
    content: "";
    z-index: -1;
    position: absolute;
    width: 45%;
    height: 52%;
    top: 10%;
    right: 0;
    background: repeating-linear-gradient(135deg, transparent 0 14px, #ffe33425 14px 15px, transparent 15px 22px);
    mask-image: linear-gradient(to left, #000, transparent);
    pointer-events: none;
  }
  .hero h1 {
    color: var(--accent);
    font-size: clamp(5rem, 11.1vw, 10.5rem);
    font-weight: 780;
    letter-spacing: -0.101em;
    line-height: 0.83;
    margin-left: -0.065em;
  }
  .hero .hero-subtitle {
    margin-top: 24px;
    font-size: clamp(1.5rem, 3.3vw, 2.55rem);
    color: #f3f2ee;
    font-weight: 650;
    letter-spacing: -0.049em;
    line-height: 1.1;
  }
  .hero p { max-width: 39ch; margin: 15px 0 0; color: var(--muted); font-size: 1.0625rem; line-height: 1.6; }
  .hero-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 25px; }
  .primary-link, .secondary-link {
    display: inline-flex;
    width: fit-content;
    justify-content: center;
    align-items: center;
    min-height: 43px;
    padding: 9px 14px;
    text-decoration: none;
    font-size: 0.9375rem;
    font-weight: 690;
  }
  .primary-link { border: 1px solid var(--accent); background: var(--accent); color: #151201; }
  .primary-link:hover { background: #fff19a; }
  .secondary-link { border: 1px solid #554b27; background: #100e07; color: #f5e4a0; }
  .secondary-link:hover { border-color: var(--accent); color: var(--accent); }
  .capabilities {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    border: 1px solid var(--border);
    background: #080807;
    margin: 0;
  }
  .capabilities div { min-width: 0; display: flex; align-items: baseline; gap: 11px; padding: 16px 19px; }
  .capabilities div + div { border-left: 1px solid var(--border); }
  .capabilities dt { color: var(--accent); font: 650 clamp(1.4rem, 3vw, 2.2rem)/1 var(--mono); }
  .capabilities dd { margin: 0; color: #d5d0c0; font-size: 0.875rem; }
  .story {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr);
    align-items: center;
    gap: clamp(24px, 6vw, 95px);
    padding: clamp(40px, 6vw, 83px) 0;
    border-bottom: 1px solid var(--border);
    scroll-margin-top: 22px;
  }
  .quantum-story { grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); }
  .quantum-story .story-copy { grid-column: 2; grid-row: 1; }
  .story h2, .study-panel h2, .section-heading h2 {
    font-size: clamp(1.9rem, 4vw, 3.55rem);
    font-weight: 660;
    line-height: 1;
    letter-spacing: -0.059em;
  }
  .story-copy p, .study-panel p, .section-heading p, .setup p {
    max-width: 60ch;
    color: var(--muted);
    font-size: 1rem;
    line-height: 1.65;
    margin: 14px 0 0;
  }
  .study-panel {
    background: #0c0b07;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px 45px;
    border: 1px solid #3c3318;
    border-left: 3px solid var(--accent);
    padding: clamp(19px, 3vw, 34px);
    margin: clamp(31px, 5vw, 64px) 0 0;
  }
  .study-panel h2 { font-size: clamp(1.85rem, 3.3vw, 3rem); }
  .study-panel a { margin-top: 16px; }
  .study-panel dl { margin: 0; align-self: center; }
  .study-panel dl div { padding: 12px 0; border-bottom: 1px solid var(--border); }
  .study-panel dl div:last-child { border-bottom: 0; }
  .study-panel dt { color: var(--accent); font-size: 0.875rem; font-weight: 620; margin-bottom: 3px; }
  .study-panel dd { margin: 0; font-size: 0.9375rem; color: #d8d3c4; line-height: 1.5; }
  .libraries { padding-top: clamp(45px, 6vw, 83px); scroll-margin-top: 6px; }
  .section-heading { margin-bottom: 24px; }
  .library-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
    margin: 0;
    border: 1px solid var(--border);
  }
  .library-grid > div { padding: 19px; background: #0a0a08; }
  .library-grid dt { color: var(--accent); font: 0.875rem/1.4 var(--mono); }
  .library-grid dd { margin: 9px 0 0; }
  .library-grid strong { display: block; font-weight: 650; line-height: 1.5; }
  .library-grid p { color: var(--muted); font-size: 0.9375rem; line-height: 1.55; margin-top: 5px; }
  .setup { margin-top: 18px; padding: 18px 19px; display: grid; grid-template-columns: 1fr 1.25fr; gap: 15px 32px; border: 1px solid var(--border); }
  .setup h3 { margin: 0; font-size: 1.22rem; }
  .setup p { margin-top: 5px; }
  .setup pre { margin: 0; padding: 12px 14px; min-width: 0; overflow: auto; background: #0c0b08; color: #f5e4a0; border-left: 2px solid var(--accent); font: 0.875rem/1.65 var(--mono); }
  .setup code { font-family: var(--mono); }
  .project-footer { display: flex; justify-content: space-between; gap: 10px; width: min(1320px, calc(100% - 64px)); margin: 0 auto; padding: 18px 0 30px; border-top: 1px solid var(--border); }
  .project-footer span { color: var(--accent); font-weight: 700; }
  .project-footer div { display: flex; gap: 15px; }
  .project-footer a { color: var(--muted); font-size: 0.875rem; text-decoration: none; }
  .project-footer a:hover { color: var(--accent); }
  @media (max-width: 800px) {
    .hero, .story, .quantum-story, .study-panel { grid-template-columns: minmax(0, 1fr); }
    .quantum-story .story-copy { grid-area: auto; }
    .hero h1 { font-size: clamp(5rem, 17vw, 8rem); }
    .hero::before { top: 30%; width: 65%; height: 30%; }
    .capabilities div { flex-direction: column; gap: 5px; padding: 13px; }
    .library-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .setup { grid-template-columns: minmax(0, 1fr); }
  }
  @media (max-width: 590px) {
    .capabilities dd { font-size: 0.8125rem; line-height: 1.4; }
    .library-grid { grid-template-columns: 1fr; }
    .project-footer { width: calc(100% - 28px); }
  }
</style>
