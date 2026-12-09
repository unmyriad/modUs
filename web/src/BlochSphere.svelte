<script>
  import { animate } from 'animejs';
  import { onDestroy } from 'svelte';
  import OrbitCanvas from './OrbitCanvas.svelte';
  import { projection } from './projection.js';

  const presets = [
    { label: '|0⟩', vector: [0, 0, 1] },
    { label: '|1⟩', vector: [0, 0, -1] },
    { label: '|+⟩', vector: [1, 0, 0] },
    { label: '|+i⟩', vector: [0, 1, 0] },
  ];
  const diagonal = Math.SQRT1_2;
  const gates = [
    { label: 'H', name: 'Hadamard', axis: [diagonal, 0, diagonal], angle: Math.PI },
    { label: 'X', name: 'Pauli X', axis: [1, 0, 0], angle: Math.PI },
    { label: 'Rₓ(π/2)', name: 'RX by pi over two', axis: [1, 0, 0], angle: Math.PI / 2 },
    { label: 'Z', name: 'Pauli Z', axis: [0, 0, 1], angle: Math.PI },
  ];
  let state = $state.raw(presets[0].vector);
  let animation;
  const p0 = $derived(Math.round(50 * (1 + state[2])));
  const components = $derived(state.map(value => (Math.abs(value) < 0.005 ? 0 : value).toFixed(2)));

  const toWorld = ([x, y, z]) => [x, z, -y];
  const path = point => Array.from({ length: 73 }, (_, i) => toWorld(point(i * Math.PI / 36)));
  const latitudes = [-0.66, -0.33, 0, 0.33, 0.66].map(z => {
    const radius = Math.sqrt(1 - z * z);
    return path(angle => [radius * Math.cos(angle), radius * Math.sin(angle), z]);
  });
  const meridians = Array.from({ length: 6 }, (_, i) => {
    const longitude = i * Math.PI / 6;
    return path(angle => [Math.sin(angle) * Math.cos(longitude), Math.sin(angle) * Math.sin(longitude), Math.cos(angle)]);
  });
  const mesh = [...latitudes, ...meridians];

  function prepare(preset) {
    animation?.cancel();
    state = preset.vector;
  }

  function rotate([x, y, z], [u, v, w], angle) {
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const dot = (u * x + v * y + w * z) * (1 - cos);
    return [
      x * cos + (v * z - w * y) * sin + u * dot,
      y * cos + (w * x - u * z) * sin + v * dot,
      z * cos + (u * y - v * x) * sin + w * dot,
    ];
  }

  function apply(gate) {
    animation?.cancel();
    const initial = state;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      state = rotate(initial, gate.axis, gate.angle);
      return;
    }
    const motion = { angle: 0 };
    animation = animate(motion, {
      angle: gate.angle, duration: 650, ease: 'inOutSine',
      onUpdate: () => { state = rotate(initial, gate.axis, motion.angle); },
    });
  }

  onDestroy(() => animation?.cancel());

  function draw(ctx, width, height, view) {
    const radius = Math.min(width * 0.30, height * 0.338);
    const project = projection(width, height, view, radius, false, height * 0.54);
    const origin = project([0, 0, 0]);
    ctx.beginPath();
    ctx.arc(origin.x, origin.y, radius, 0, Math.PI * 2);
    ctx.fillStyle = '#100e06';
    ctx.fill();
    ctx.strokeStyle = '#8a722d';
    ctx.lineWidth = 1;
    ctx.stroke();

    function drawMesh(front) {
      ctx.beginPath();
      for (const curve of mesh) {
        const points = curve.map(project);
        for (let i = 1; i < points.length; i++) {
          const a = points[i - 1];
          const b = points[i];
          if ((a.depth + b.depth >= 0) === front) {
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
          }
        }
      }
      ctx.strokeStyle = front ? '#6c5927' : '#3b331a';
      if (!front) ctx.setLineDash([2, 4]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    drawMesh(false);
    drawMesh(true);

    ctx.font = '600 11px ui-monospace, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const axes = [
      ['X', [1, 0, 0]], ['Y', [0, 1, 0]], ['Z · |0⟩', [0, 0, 1]],
    ];
    for (const [label, axis] of axes) {
      const negative = project(toWorld(axis.map(value => -1.06 * value)));
      const positive = project(toWorld(axis.map(value => 1.13 * value)));
      const text = project(toWorld(axis.map(value => 1.27 * value)));
      ctx.beginPath();
      ctx.moveTo(negative.x, negative.y);
      ctx.lineTo(positive.x, positive.y);
      ctx.strokeStyle = '#a69050';
      ctx.stroke();
      ctx.fillStyle = '#ddd1a7';
      ctx.fillText(label, text.x, text.y);
    }
    const south = project(toWorld([0, 0, -1.23]));
    ctx.fillText('|1⟩', south.x, south.y);

    const tip = project(toWorld(state));
    const angle = Math.atan2(tip.y - origin.y, tip.x - origin.x);
    ctx.strokeStyle = '#ffe334';
    ctx.fillStyle = '#ffe334';
    ctx.lineWidth = 2.5;
    if (tip.depth < 0) ctx.setLineDash([5, 3]);
    ctx.beginPath();
    ctx.moveTo(origin.x, origin.y);
    ctx.lineTo(tip.x, tip.y);
    ctx.stroke();
    ctx.setLineDash([]);
    if (Math.hypot(tip.x - origin.x, tip.y - origin.y) >= 12) {
      ctx.beginPath();
      ctx.moveTo(tip.x, tip.y);
      ctx.lineTo(tip.x - 11 * Math.cos(angle - 0.45), tip.y - 11 * Math.sin(angle - 0.45));
      ctx.lineTo(tip.x - 11 * Math.cos(angle + 0.45), tip.y - 11 * Math.sin(angle + 0.45));
      ctx.closePath();
      ctx.fill();
    } else {
      ctx.fillRect(tip.x - 3, tip.y - 3, 6, 6);
    }
    ctx.fillRect(origin.x - 2, origin.y - 2, 4, 4);
  }
</script>

<figure class="bloch-board">
  <figcaption><span>Bloch sphere</span><span>Ideal single-qubit example</span></figcaption>
  <div class="sphere"><OrbitCanvas {draw} label="Single-qubit Bloch sphere with X, Y and Z axes." initialYaw={0.86} initialPitch={0.32} /></div>
  <div class="readout">
    <div class="coordinates" aria-label="Bloch vector coordinates">
      {#each components as value, index (index)}
        <span>{'XYZ'[index]} <strong>{value}</strong></span>
      {/each}
    </div>
    <div class="probabilities" aria-label="Computational-basis measurement probabilities">
      <span>P(0) <strong>{p0}%</strong></span>
      <span>P(1) <strong>{100 - p0}%</strong></span>
      <div class="bar" style:--p0={`${p0}%`} aria-hidden="true"></div>
    </div>
  </div>
  <div class="operations">
    <div role="group" aria-label="Prepare a qubit">
      <span>Prepare</span>
      {#each presets as preset (preset.label)}
        <button type="button" onclick={() => prepare(preset)}>{preset.label}</button>
      {/each}
    </div>
    <div role="group" aria-label="Apply a gate">
      <span>Apply gate</span>
      {#each gates as gate (gate.label)}
        <button type="button" aria-label={`Apply ${gate.name}`} onclick={() => apply(gate)}>{gate.label}</button>
      {/each}
    </div>
  </div>
</figure>

<style>
  .bloch-board { margin: 0; min-width: 0; border: 1px solid #5d4e27; background: #090908; }
  figcaption, .readout, .operations { border-bottom: 1px solid var(--border); padding: 11px 13px; }
  figcaption { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px 12px; font: 0.8125rem/1.4 var(--mono); color: var(--accent); }
  figcaption span:last-child { color: var(--muted); }
  .sphere { height: clamp(270px, 31vw, 360px); background: #050504; border-bottom: 1px solid var(--border); }
  .readout { display: grid; gap: 8px; font: 0.8125rem/1.4 var(--mono); color: var(--muted); }
  .coordinates { display: flex; flex-wrap: wrap; gap: 5px 16px; }
  .coordinates strong { color: #f0ebd5; }
  .probabilities { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 5px 12px; }
  .probabilities span:first-child strong { color: var(--accent); }
  .probabilities span:nth-child(2) strong { color: var(--group-b); }
  .bar { width: 100%; height: 4px; background: linear-gradient(to right, var(--accent) var(--p0), var(--group-b) var(--p0)); }
  .operations { display: grid; gap: 8px; border-bottom: 0; }
  .operations > div { display: flex; align-items: center; flex-wrap: wrap; gap: 5px; }
  .operations span { min-width: 5.4rem; color: var(--muted); font-size: 0.875rem; }
  button { min-width: 33px; min-height: 32px; padding: 3px 6px; color: var(--accent); border: 1px solid #574820; background: #161204; font: 0.8125rem var(--mono); }
  button:hover { border-color: var(--accent); background: #2c2306; }
</style>
