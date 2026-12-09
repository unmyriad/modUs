<script>
  import { onMount } from 'svelte';
  import { animateProgress } from './project-motion.js';

  let { hero = false } = $props();
  let figure;
  let canvas;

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

  onMount(() => {
    const ctx = canvas.getContext('2d');
    let width = 0;
    let height = 0;
    let progress = 0;
    const positions = [0, 0];
    const targets = graph.groups.map((side, index) => {
      const rank = positions[side]++;
      const y = 0.2 + rank * (hero ? 0.195 : 0.3);
      const x = (side ? 0.74 : 0.26) + (rank % 2 ? 0.055 : -0.055);
      const angle = index / graph.groups.length * 2 * Math.PI - Math.PI / 2;
      return { x, y, startX: 0.5 + Math.cos(angle) * 0.26, startY: 0.5 + Math.sin(angle) * 0.33 };
    });
    const theme = getComputedStyle(canvas);
    const accent = theme.getPropertyValue('--accent').trim();
    const neutral = theme.getPropertyValue('--group-b').trim();

    function draw() {
      if (!width || !height) return;
      ctx.clearRect(0, 0, width, height);
      const emphasis = Math.max(0, (progress - 0.12) / 0.88);
      const points = targets.map(({ x, y, startX, startY }) => [
        width * (startX + (x - startX) * progress),
        height * (startY + (y - startY) * progress),
      ]);

      ctx.beginPath();
      ctx.setLineDash([4, 7]);
      ctx.strokeStyle = '#a99138';
      ctx.globalAlpha = emphasis * 0.65;
      ctx.moveTo(width / 2, height * 0.08);
      ctx.lineTo(width / 2, height * 0.92);
      ctx.stroke();
      ctx.setLineDash([]);

      for (const [u, v] of graph.edges) {
        const crossed = graph.groups[u] !== graph.groups[v];
        ctx.beginPath();
        ctx.moveTo(...points[u]);
        ctx.lineTo(...points[v]);
        ctx.strokeStyle = '#777366';
        ctx.globalAlpha = crossed ? 0.52 * (1 - emphasis) : 0.38;
        ctx.lineWidth = 1;
        ctx.stroke();
        if (crossed) {
          ctx.strokeStyle = accent;
          ctx.lineWidth = hero ? 1.5 : 2;
          ctx.globalAlpha = emphasis * 0.85;
          ctx.stroke();
        }
      }

      const half = Math.min(hero ? 13 : 15, width * 0.038);
      points.forEach(([x, y], index) => {
        const side = graph.groups[index];
        const color = emphasis > 0.15 && side === 0 ? accent : neutral;
        ctx.save();
        ctx.translate(x, y);
        if (side === 1) ctx.rotate(emphasis * Math.PI / 4);
        ctx.fillStyle = color;
        ctx.globalAlpha = 0.12;
        ctx.fillRect(-half - 5, -half - 5, (half + 5) * 2, (half + 5) * 2);
        ctx.fillStyle = '#080807';
        ctx.globalAlpha = 1;
        ctx.fillRect(-half, -half, half * 2, half * 2);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = color;
        ctx.strokeRect(-half, -half, half * 2, half * 2);
        ctx.restore();
        ctx.fillStyle = color;
        ctx.font = '600 12px ui-monospace, monospace';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(String(index), x, y);
      });
    }

    const resize = new ResizeObserver(([entry]) => {
      width = entry.contentRect.width;
      height = entry.contentRect.height;
      const dpr = Math.min(devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();
    });
    resize.observe(canvas);
    const stop = animateProgress(value => {
      progress = value;
      draw();
    }, hero ? null : figure);

    return () => {
      stop?.();
      resize.disconnect();
    };
  });
</script>

<figure class="partition-board" class:hero-board={hero} bind:this={figure}>
  <figcaption>
    <span>{hero ? 'Seeded graph' : 'Example partition'}</span>
    <span>{graph.groups.length} nodes · {graph.edges.length} edges</span>
  </figcaption>
  <canvas bind:this={canvas} aria-label={`A ${graph.groups.length}-node graph splitting into two groups. The final partition cuts ${cut} of ${graph.edges.length} edges.`}></canvas>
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
  canvas {
    display: block;
    width: 100%;
    aspect-ratio: 2 / 1;
    border-top: 1px solid var(--border);
    background:
      linear-gradient(#222015 1px, transparent 1px) 0 0 / 24px 24px,
      linear-gradient(90deg, #222015 1px, transparent 1px) 0 0 / 24px 24px,
      #050504;
  }
  .hero-board canvas { aspect-ratio: 1.55 / 1; }
</style>
