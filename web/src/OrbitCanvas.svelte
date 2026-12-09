<script>
  import { onMount } from 'svelte';

  let { draw, label, initialYaw = -0.34, initialPitch = 0.28 } = $props();
  let canvas = $state();
  let width = $state(0);
  let height = $state(0);
  let yaw = $state();
  let pitch = $state();
  let activePointer = $state(null);
  let lastX;
  let lastY;

  onMount(() => {
    const resize = new ResizeObserver(([entry]) => {
      const ratio = Math.min(devicePixelRatio || 1, 2);
      const rect = entry.contentRect;
      canvas.width = Math.round(rect.width * ratio);
      canvas.height = Math.round(rect.height * ratio);
      canvas.getContext('2d').setTransform(ratio, 0, 0, ratio, 0, 0);
      width = rect.width;
      height = rect.height;
    });
    resize.observe(canvas);
    return () => resize.disconnect();
  });

  $effect(() => {
    if (!canvas || !width || !height) return;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, width, height);
    draw(ctx, width, height, { yaw: yaw ?? initialYaw, pitch: pitch ?? initialPitch });
  });

  function rotate(horizontal, vertical) {
    yaw = ((yaw ?? initialYaw) + horizontal) % (2 * Math.PI);
    pitch = Math.max(-1.35, Math.min(1.35, (pitch ?? initialPitch) + vertical));
  }

  function reset() {
    yaw = initialYaw;
    pitch = initialPitch;
  }

  function begin(event) {
    if (event.button !== 0 || activePointer !== null) return;
    activePointer = event.pointerId;
    lastX = event.clientX;
    lastY = event.clientY;
    canvas.setPointerCapture(event.pointerId);
  }

  function move(event) {
    if (event.pointerId !== activePointer) return;
    rotate((event.clientX - lastX) * 0.011, (event.clientY - lastY) * 0.011);
    lastX = event.clientX;
    lastY = event.clientY;
  }

  function end(event) {
    if (event.pointerId === activePointer) activePointer = null;
  }

  function keydown(event) {
    const axes = {
      ArrowLeft: [-0.15, 0], ArrowRight: [0.15, 0],
      ArrowUp: [0, -0.15], ArrowDown: [0, 0.15],
    };
    if (axes[event.key]) {
      event.preventDefault();
      rotate(...axes[event.key]);
    } else if (event.key === 'Home') {
      event.preventDefault();
      reset();
    }
  }
</script>

<div class="orbit">
  <canvas
    bind:this={canvas} tabindex="0" aria-label={`${label} Drag or use arrow keys to rotate. Press Home to reset the view.`}
    class:dragging={activePointer !== null}
    onpointerdown={begin} onpointermove={move} onpointerup={end} onpointercancel={end}
    onlostpointercapture={end} onkeydown={keydown}
  ></canvas>
  <span class="hint" aria-hidden="true">Drag to rotate</span>
  <button class="reset" type="button" onclick={reset}>Reset view</button>
</div>

<style>
  .orbit { position: relative; width: 100%; height: 100%; min-height: 0; }
  canvas { display: block; width: 100%; height: 100%; cursor: grab; touch-action: pan-y; }
  canvas.dragging { cursor: grabbing; }
  canvas:focus-visible { outline-offset: -3px; }
  .hint, .reset {
    position: absolute;
    top: 9px;
    padding: 4px 7px;
    color: #d5cda9;
    background: #0b0a05;
    font: 0.75rem/1.35 var(--mono);
  }
  .hint { left: 9px; pointer-events: none; }
  .reset { right: 9px; min-height: 27px; border: 1px solid #514522; }
  .reset:hover { border-color: var(--accent); color: var(--accent); }
</style>
