<script>
  import { onMount } from 'svelte';

  let { rows, series, metric, title } = $props();
  let canvas = $state();
  let width = $state(0);
  const height = 208;
  const milliseconds = new Intl.NumberFormat('en', { maximumFractionDigits: 2 });

  onMount(() => {
    const observer = new ResizeObserver(([entry]) => { width = entry.contentRect.width; });
    observer.observe(canvas);
    return () => observer.disconnect();
  });

  $effect(() => {
    if (!canvas || !width || !rows.length) return;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const ctx = canvas.getContext('2d');
    ctx.scale(ratio, ratio);

    const isTiming = metric === 'median_sampling_ms';
    const sizes = [...new Set(rows.map(row => row.nodes))];
    const observed = rows.map(row => row[metric]).filter(value => value !== null);
    const logs = isTiming ? observed.map(value => Math.log10(Math.max(0.001, value))) : [];
    const low = isTiming ? Math.floor(Math.min(...logs)) : 0;
    const high = isTiming ? Math.max(low + 1, Math.ceil(Math.max(...logs))) : 1;
    const ticks = isTiming
      ? Array.from({ length: high - low + 1 }, (_, i) => low + i)
      : [0, 0.25, 0.5, 0.75, 1];
    const left = 54;
    const right = width - 14;
    const top = 15;
    const bottom = height - 40;
    const x = node => sizes.length === 1 ? (left + right) / 2
      : left + (node - sizes[0]) * (right - left) / (sizes.at(-1) - sizes[0]);
    const y = value => bottom - (value - low) * (bottom - top) / (high - low);

    ctx.font = '11px ui-monospace, monospace';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#aaa89e';
    ctx.textAlign = 'right';
    ctx.strokeStyle = '#2c2a20';
    for (const tick of ticks) {
      ctx.beginPath();
      ctx.moveTo(left, y(tick));
      ctx.lineTo(right, y(tick));
      ctx.stroke();
      ctx.fillText(isTiming ? milliseconds.format(10 ** tick) : `${Math.round(tick * 100)}%`, left - 8, y(tick));
    }
    ctx.textAlign = 'center';
    for (const size of sizes) ctx.fillText(String(size), x(size), bottom + 14);
    ctx.fillText('Nodes', (left + right) / 2, height - 8);

    for (const item of series) {
      const subset = rows.filter(row => row.depolarizing_strength === item.level);
      let started = false;
      const points = [];
      ctx.strokeStyle = item.color;
      ctx.fillStyle = item.color;
      ctx.lineWidth = 2;
      ctx.setLineDash(item.dash);
      ctx.beginPath();
      for (const row of subset) {
        const value = row[metric];
        if (value === null) {
          started = false;
          continue;
        }
        const px = x(row.nodes);
        const py = y(isTiming ? Math.log10(Math.max(0.001, value)) : value);
        if (started) ctx.lineTo(px, py);
        else ctx.moveTo(px, py);
        points.push([px, py]);
        started = true;
      }
      ctx.stroke();
      ctx.setLineDash([]);
      for (const [px, py] of points) {
        ctx.fillRect(px - 2.5, py - 2.5, 5, 5);
      }
    }
    if (!observed.length) {
      ctx.fillStyle = '#aaa89e';
      ctx.fillText('Cut ratios require at least one edge.', (left + right) / 2, (top + bottom) / 2);
    }
  });
</script>

<div class="chart">
  <h3>{title}</h3>
  <canvas bind:this={canvas} aria-label={title + ' by node count. Values are listed in the study table.'}></canvas>
</div>

<style>
  .chart { min-width: 0; border: 1px solid var(--border); background: #050505; padding: 12px 8px 8px; }
  h3 { margin: 0 0 6px 8px; font-size: 0.9rem; font-weight: 650; }
  canvas { display: block; width: 100%; height: 208px; }
</style>
