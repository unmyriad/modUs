<script>
  import { animate } from 'animejs';
  import { onMount } from 'svelte';

  let { problem, assignment } = $props();
  let canvas = $state();
  let width = $state(0);
  let height = $state(0);
  let positions = [];
  let animation;

  function placeNodes(count, centerX, centerY, radiusX, radiusY) {
    const crowded = count > 10;
    const angleStep = crowded ? Math.PI * (3 - Math.sqrt(5)) : 2 * Math.PI / count;
    return Array.from({ length: count }, (_, index) => {
      const distance = crowded ? Math.sqrt((index + 0.5) / count) : Number(count > 1);
      const angle = index * angleStep - Math.PI / 2;
      return [
        centerX + Math.cos(angle) * radiusX * distance,
        centerY + Math.sin(angle) * radiusY * distance,
      ];
    });
  }

  onMount(() => {
    const observer = new ResizeObserver(([entry]) => {
      width = entry.contentRect.width;
      height = entry.contentRect.height;
    });
    observer.observe(canvas);
    return () => {
      observer.disconnect();
      animation?.cancel();
    };
  });

  $effect(() => {
    const graph = problem;
    const partition = assignment ? [...assignment] : null;
    const target = canvas;
    const w = width;
    const h = height;
    if (!target || !w || !h) return;

    const ratio = window.devicePixelRatio || 1;
    target.width = Math.round(w * ratio);
    target.height = Math.round(h * ratio);
    const ctx = target.getContext('2d');
    const total = graph?.problem_size ?? 0;
    ctx.scale(ratio, ratio);
    animation?.cancel();
    const palette = getComputedStyle(target);
    const color = name => palette.getPropertyValue(name).trim();
    const cutColor = color('--accent');
    const groupBColor = color('--group-b');
    const neutralColor = color('--muted');
    const edgeColor = color('--graph-edge');
    const nodeFill = color('--surface');
    const dense = total > 18;

    const ring = placeNodes(total, w / 2, h / 2, w * (dense ? 0.43 : 0.28), h * 0.38);
    if (positions.length !== total) {
      positions = ring.map(([x, y]) => ({ x, y }));
    }

    const groups = [[], []];
    partition?.forEach((side, i) => groups[side].push(i));
    const layout = [...ring];
    if (groups.every(group => group.length)) {
      groups.forEach((group, side) => {
        const center = w * (side === 0 ? 0.25 : 0.75);
        const radiusX = dense ? w * 0.20 : Math.min(w * 0.12, h * 0.32);
        const radiusY = dense ? h * 0.40 : radiusX;
        const points = placeNodes(group.length, center, h / 2, radiusX, radiusY);
        group.forEach((node, i) => { layout[node] = points[i]; });
      });
    }

    const edgeGroups = [[], []];
    for (const edge of graph?.edges ?? []) {
      const [u, v] = edge;
      edgeGroups[partition && partition[u] !== partition[v] ? 1 : 0].push(edge);
    }
    const crowdedEdges = (graph?.edges.length ?? 0) > 200;
    const radius = dense ? Math.max(3, Math.min(8, Math.sqrt(w * h / total) / 7)) : total > 14 ? 12 : 16;

    function drawEdges(edges, stroke, opacity, lineWidth) {
      ctx.beginPath();
      for (const [u, v] of edges) {
        ctx.moveTo(positions[u].x, positions[u].y);
        ctx.lineTo(positions[v].x, positions[v].y);
      }
      ctx.lineWidth = lineWidth;
      ctx.strokeStyle = stroke;
      ctx.globalAlpha = opacity;
      ctx.stroke();
    }

    function draw() {
      ctx.clearRect(0, 0, w, h);
      if (!graph) return;
      drawEdges(edgeGroups[0], edgeColor, crowdedEdges ? 0.20 : 0.5, 1);
      drawEdges(edgeGroups[1], cutColor, crowdedEdges ? 0.24 : 0.73, crowdedEdges ? 0.7 : 1.45);
      ctx.globalAlpha = 1;
      positions.forEach(({ x, y }, node) => {
        const nodeColor = partition ? (partition[node] ? groupBColor : cutColor) : neutralColor;
        const diamond = partition?.[node];
        const half = diamond ? radius * 0.76 : radius;
        ctx.save();
        ctx.translate(x, y);
        if (diamond) ctx.rotate(Math.PI / 4);
        if (!dense) {
          ctx.fillStyle = nodeColor;
          ctx.globalAlpha = 0.12;
          ctx.fillRect(-half - 4, -half - 4, half * 2 + 8, half * 2 + 8);
          ctx.globalAlpha = 1;
        }
        ctx.fillStyle = nodeFill;
        ctx.fillRect(-half, -half, half * 2, half * 2);
        ctx.strokeStyle = nodeColor;
        ctx.lineWidth = 1.4;
        ctx.strokeRect(-half, -half, half * 2, half * 2);
        ctx.restore();
        if (!dense) {
          ctx.font = '600 12px ui-monospace, monospace';
          ctx.fillStyle = nodeColor;
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(String(node), x, y);
        }
      });
    }

    if (!total || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      positions = layout.map(([x, y]) => ({ x, y }));
      draw();
    } else {
      draw();
      animation = animate(positions, {
        x: (_, index) => layout[index][0],
        y: (_, index) => layout[index][1],
        duration: 430,
        ease: 'outCubic',
        onUpdate: draw,
      });
    }
  });
</script>

<canvas
  bind:this={canvas}
  aria-label={problem ? `Max-Cut graph with ${problem.problem_size} vertices and ${problem.edges.length} edges` : 'Graph preview'}
></canvas>

<style>
  canvas { display: block; width: 100%; height: 100%; }
</style>
