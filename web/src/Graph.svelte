<script>
  import { animate } from 'animejs';
  import { untrack } from 'svelte';
  import OrbitCanvas from './OrbitCanvas.svelte';
  import { projection } from './projection.js';

  let { problem, assignment, reveal } = $props();
  let from = $state.raw([]);
  let to = $state.raw([]);
  let transition = $state(1);
  const positions = $derived.by(() => {
    const t = reveal ?? transition;
    return to.map((point, i) => point.map((value, axis) => from[i][axis] * (1 - t) + value * t));
  });

  function spread(count) {
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    return Array.from({ length: count }, (_, i) => {
      const y = 1 - 2 * (i + 0.5) / count;
      const radius = count === 1 ? 0 : Math.sqrt(1 - y * y);
      const angle = i * goldenAngle + 0.65;
      return [radius * Math.cos(angle), y, radius * Math.sin(angle)];
    });
  }

  $effect(() => {
    const count = problem?.problem_size ?? 0;
    const groups = [[], []];
    assignment?.forEach((side, i) => groups[side].push(i));
    const initial = spread(count).map(point => point.map(value => value * 1.26));
    const layout = [...initial];
    if (groups.every(group => group.length)) {
      groups.forEach((nodes, side) => {
        spread(nodes.length).forEach(([x, y, z], index) => {
          layout[nodes[index]] = [(side === 0 ? -1.18 : 1.18) + x * 0.56, y * 1.02, z * 0.84];
        });
      });
    }

    const previous = untrack(() => positions);
    const controlled = untrack(() => reveal !== undefined);
    from = !controlled && previous.length === count ? previous : initial;
    to = layout;
    if (controlled || !count || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      transition = 1;
      return;
    }

    const motion = { value: 0 };
    transition = 0;
    const animation = animate(motion, {
      value: 1, duration: 430, ease: 'outCubic', onUpdate: () => { transition = motion.value; },
    });
    return () => animation.cancel();
  });

  function segment(ctx, start, end) {
    ctx.moveTo(start.x, start.y);
    ctx.lineTo(end.x, end.y);
  }

  function draw(ctx, width, height, view) {
    if (!problem || !positions.length || positions.length !== problem.problem_size) return;
    const project = projection(width, height, view, Math.min(width / 4.65, height / 3.5),
      true, height * 0.54);
    const points = positions.map(project);
    const count = points.length;
    const cutVisibility = reveal ?? 1;
    const dense = problem.edges.length > 200;

    ctx.beginPath();
    for (let i = -3; i <= 3; i++) {
      segment(ctx, project([i / 1.6, -1.28, -1.15]), project([i / 1.6, -1.28, 1.15]));
      segment(ctx, project([-1.875, -1.28, i * 1.15 / 3]), project([1.875, -1.28, i * 1.15 / 3]));
    }
    ctx.strokeStyle = '#39321a';
    ctx.lineWidth = 1;
    ctx.stroke();

    const same = [];
    const crossing = [];
    for (const [u, v] of problem.edges) {
      (assignment && assignment[u] !== assignment[v] ? crossing : same).push([u, v]);
    }
    function edges(pairs, color, opacity, lineWidth) {
      ctx.beginPath();
      for (const [u, v] of pairs) segment(ctx, points[u], points[v]);
      ctx.globalAlpha = opacity;
      ctx.strokeStyle = color;
      ctx.lineWidth = lineWidth;
      ctx.stroke();
    }
    edges(same, '#928a70', dense ? 0.18 : 0.53, 1);
    edges(crossing, '#928a70', (1 - cutVisibility) * 0.52, 1);
    edges(crossing, '#ffe334', cutVisibility * (dense ? 0.22 : 0.88), dense ? 0.7 : 1.55);

    const half = count > 18 ? Math.max(2.6, Math.min(7, Math.sqrt(width * height / count) / 8)) : count > 10 ? 9 : 12;
    const order = points.map((point, index) => ({ ...point, index })).sort((a, b) => a.depth - b.depth);
    for (const point of order) {
      const side = assignment?.[point.index];
      const diamond = side === 1 && cutVisibility > 0.15;
      const color = cutVisibility > 0.15 && side === 0 ? '#ffe334' : '#dedbd0';
      const size = half * point.zoom * (diamond ? 0.76 : 1);
      ctx.globalAlpha = point.depth < 0 ? 0.8 : 1;
      ctx.save();
      ctx.translate(point.x, point.y);
      if (diamond) ctx.rotate(Math.PI / 4);
      ctx.fillStyle = '#090908';
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.45;
      ctx.fillRect(-size, -size, size * 2, size * 2);
      ctx.strokeRect(-size, -size, size * 2, size * 2);
      ctx.restore();
      if (count <= 18) {
        ctx.fillStyle = color;
        ctx.font = '600 11px ui-monospace, monospace';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(String(point.index), point.x, point.y);
      }
    }
    ctx.globalAlpha = 1;
  }
</script>

<OrbitCanvas {draw}
  label={problem ? `3D Max-Cut graph with ${problem.problem_size} vertices and ${problem.edges.length} edges.` : 'Graph preview.'} />
