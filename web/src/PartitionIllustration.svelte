<script>
  import { onMount } from 'svelte';
  import Graph from './Graph.svelte';
  import { animateProgress } from './project-motion.js';

  let { hero = false } = $props();
  let figure;
  let progress = $state(0);

  const example = {
    groups: [0, 1, 0, 1, 0, 1],
    edges: [[0, 1], [0, 3], [0, 5], [1, 2], [1, 4], [2, 3], [3, 4], [0, 2], [3, 5]],
  };
  // This is the lab's initial graph: eight nodes, edge probability .45, seed 42.
  const showcase = {
    groups: [0, 0, 1, 1, 1, 0, 0, 1],
    edges: [[0, 2], [0, 3], [0, 4], [1, 2], [1, 3], [1, 4], [1, 5], [1, 7],
      [2, 3], [2, 6], [3, 5], [4, 5], [4, 6], [5, 6], [5, 7], [6, 7]],
  };
  const graph = $derived(hero ? showcase : example);
  const cut = $derived(graph.edges.filter(([u, v]) => graph.groups[u] !== graph.groups[v]).length);

  const problem = $derived({ problem_size: graph.groups.length, edges: graph.edges });

  onMount(() => animateProgress(value => { progress = value; }, hero ? null : figure));
</script>

<figure class="partition-board" class:hero-board={hero} bind:this={figure}>
  <figcaption>
    <span>{hero ? 'Seeded graph' : 'Example partition'}</span>
    <span>{graph.groups.length} nodes · {graph.edges.length} edges</span>
  </figcaption>
  <div class="partition-scene"><Graph {problem} assignment={graph.groups} reveal={progress} /></div>
  <div class="partition-footer">
    <span><i aria-hidden="true"></i> Cut edges</span>
    <strong>{cut} / {graph.edges.length}</strong>
  </div>
</figure>

<style>
  .partition-board {
    min-width: 0;
    margin: 0;
    border: 1px solid var(--border);
    background: #0a0a08;
    position: relative;
  }
  .hero-board { border-color: #695a21; }
  .hero-board::before, .hero-board::after {
    content: "";
    width: 17px;
    height: 17px;
    position: absolute;
    pointer-events: none;
    z-index: 1;
  }
  .hero-board::before { top: -1px; left: -1px; border: solid var(--accent); border-width: 1px 0 0 1px; }
  .hero-board::after { bottom: -1px; right: -1px; border: solid var(--accent); border-width: 0 1px 1px 0; }
  figcaption, .partition-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 11px 13px;
    color: #d6d1bc;
    font: 0.8125rem/1.4 var(--mono);
  }
  figcaption > :last-child { color: var(--muted); text-align: end; }
  .partition-footer { border-top: 1px solid var(--border); }
  .partition-footer span { display: flex; align-items: center; gap: 7px; }
  .partition-footer i { display: inline-block; width: 15px; height: 2px; background: var(--accent); }
  .partition-footer strong { color: var(--accent); font-size: 1rem; }
  .partition-scene {
    width: 100%;
    aspect-ratio: 2 / 1;
    border-top: 1px solid var(--border);
    background:
      linear-gradient(#222015 1px, transparent 1px) 0 0 / 24px 24px,
      linear-gradient(90deg, #222015 1px, transparent 1px) 0 0 / 24px 24px,
      #050504;
  }
  .hero-board .partition-scene { aspect-ratio: 1.55 / 1; }
</style>
