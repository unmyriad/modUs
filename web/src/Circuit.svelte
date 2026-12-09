<script>
  import { animate } from 'animejs';

  let { circuit, running, emptyMessage = 'Run a QAOA method to see its circuit.' } = $props();
  let availableWidth = $state(0);
  const cell = $derived(circuit
    ? Math.max(28, Math.min(38, Math.floor((availableWidth - 60) / circuit.columns)))
    : 38);
  const row = 29;
  const label = { h: 'H', rzz: 'ZZ', rx: 'RX', measure: 'M' };
  let marker = $state();

  $effect(() => {
    if (!marker || !circuit || !running || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return;
    }
    const motion = animate(marker, {
      x: [0, Math.max(0, circuit.columns - 1) * cell],
      opacity: [0.65, 0.2],
      duration: Math.min(1700, 400 + circuit.columns * 42),
      ease: 'linear',
    });
    return () => motion.cancel();
  });
</script>

{#if circuit}
  <!-- svelte-ignore a11y_no_noninteractive_tabindex (Make the scrollable circuit keyboard accessible.) -->
  <div class="scroll" aria-label="Scrollable circuit diagram" tabindex="0" role="region" bind:clientWidth={availableWidth}>
    <div
      class="schematic"
      role="img"
      aria-label={`QAOA circuit with ${circuit.qubits} qubits and ${circuit.gates.length} gates`}
      style:width={`${54 + circuit.columns * cell}px`}
      style:height={`${(circuit.qubits + 1) * row}px`}
    >
      {#each Array(circuit.qubits) as _, index (index)}
        <div class="wire" style:top={`${(index + 1) * row}px`}>
          <span>q{index}</span>
        </div>
      {/each}
      {#each circuit.gates as gate, index (index)}
        {@const top = (Math.min(...gate.qubits) + 1) * row}
        {@const left = 54 + gate.column * cell}
        {#if gate.qubits.length > 1}
          <div class="connector" style:top={`${top}px`} style:left={`${left}px`}
            style:height={`${(Math.max(...gate.qubits) - Math.min(...gate.qubits)) * row}px`}>
            <i></i>
          </div>
        {/if}
        <div
          class="gate {gate.name}"
          style:top={`${top}px`}
          style:left={`${left}px`}
          title={`${label[gate.name]} on q${gate.qubits.join(', q')}${gate.parameters.length ? ` · ${gate.parameters[0].toFixed(3)} rad` : ''}`}
        >{label[gate.name]}</div>
      {/each}
      {#if running}
        <div class="marker" bind:this={marker} aria-hidden="true"></div>
      {/if}
    </div>
  </div>
{:else}
  <div class="empty"><span class="empty-wires" aria-hidden="true"></span>
    <p>{emptyMessage}</p>
  </div>
{/if}

<style>
  .scroll { overflow: auto; flex: 1; min-width: 0; min-height: 120px; max-height: 360px; scrollbar-color: #685812 transparent; }
  .schematic { position: relative; min-width: 100%; }
  .wire { height: 1px; left: 36px; right: 9px; background: #423d2c; position: absolute; }
  .wire span { position: absolute; right: calc(100% + 8px); top: -7px; color: var(--muted); font: 10px var(--mono); }
  .gate { position: absolute; transform: translate(-50%, -50%); width: 26px; height: 20px; display: grid; place-items: center; border: 1px solid #a28a36; color: #fff0a6; background: #201b0b; font: 600 10px var(--mono); }
  .gate.rzz { border-color: #d4ae2d; color: var(--accent); background: #2e2406; }
  .gate.rx { border-color: #e0d69e; color: #fcf1bb; background: #272413; }
  .gate.measure { border-color: #969284; color: var(--group-b); background: #1d1c17; }
  .connector { position: absolute; width: 1px; background: #bc992e; }
  .connector i { position: absolute; bottom: -3px; left: -3px; width: 7px; height: 7px; background: var(--accent); }
  .marker { width: 1px; position: absolute; left: 54px; top: 12px; bottom: 8px; background: #fff7b8; box-shadow: 0 0 12px 2px var(--accent); opacity: 0; pointer-events: none; }
  .empty { flex: 1; min-height: 230px; display: grid; align-content: center; justify-items: center; color: var(--muted); }
  .empty-wires { width: 86px; height: 41px; background: repeating-linear-gradient(to bottom, #6b5a24 0 1px, transparent 1px 12px); }
  .empty p { font-size: 0.875rem; }
</style>
