<script>
  import { onMount } from 'svelte';
  import { animateProgress } from './project-motion.js';

  const qubits = [0, 1, 2];
  const measuredBits = [0, 1, 0];
  const gates = [
    { label: 'H', column: 0, first: 0, last: 2 },
    { label: 'ZZ', column: 1, first: 0, last: 1, pair: true },
    { label: 'ZZ', column: 2, first: 1, last: 2, pair: true },
    { label: 'RX', column: 3, first: 0, last: 2 },
    { label: 'M', column: 4, first: 0, last: 2 },
  ];
  let figure;
  let progress = $state(0);
  const descriptions = ['Prepare qubits', 'Encode edge (0, 1)', 'Encode edge (1, 2)', 'Mix amplitudes', 'Measure a bitstring'];
  const step = $derived(Math.min(4, Math.floor(progress * 5)));

  onMount(() => animateProgress(value => { progress = value; }, figure));
</script>

<figure bind:this={figure}>
  <figcaption><span>QAOA circuit</span><span>3 qubits · 1 layer</span></figcaption>
  <div class="circuit-layout" role="img"
    aria-label="A three-qubit circuit prepares qubits with Hadamard gates, applies two RZZ interactions and RX mixers, then measures each qubit. An example result is 010.">
    <div class="qubit-wires" aria-hidden="true">
      {#each qubits as qubit (qubit)}
        <span class="wire-label" style:grid-row={qubit + 1}>q{qubit}</span>
        <span class="wire" style:grid-row={qubit + 1}></span>
        <span class="measured-bit" class:shown={progress >= 0.93} style:grid-row={qubit + 1}>{measuredBits[qubit]}</span>
      {/each}
      {#each gates as gate (gate.column)}
        {@const column = gate.column + 2}
        {@const played = progress * 5 >= gate.column + 0.2}
        {#if gate.pair}
          <span class="stem" class:played style:grid-column={column}
            style:grid-row={`${gate.first + 1} / ${gate.last + 2}`}></span>
          <span class="gate-box pair" class:played style:grid-column={column} style:grid-row={gate.first + 1}>ZZ</span>
          <span class="terminal" class:played style:grid-column={column} style:grid-row={gate.last + 1}></span>
        {:else}
          {#each qubits as qubit (qubit)}
            <span class="gate-box" class:played style:grid-column={column} style:grid-row={qubit + 1}>{gate.label}</span>
          {/each}
        {/if}
      {/each}
      <div class="scan" style:--walk={progress}></div>
    </div>
  </div>
  <div class="circuit-footer"><strong>{descriptions[step]}</strong><span>{progress >= 0.93 ? 'Example result 010' : 'H · RZZ · RX · M'}</span></div>
</figure>

<style>
  figure { min-width: 0; margin: 0; border: 1px solid var(--border); background: #0a0a08; }
  figcaption, .circuit-footer { display: flex; justify-content: space-between; gap: 12px; padding: 11px 13px; font: 0.8125rem/1.4 var(--mono); }
  figcaption > :last-child, .circuit-footer span { color: var(--muted); text-align: end; }
  .circuit-footer strong { color: var(--accent); font-weight: 500; }
  .circuit-layout { padding: 28px 15px; border-block: 1px solid var(--border); background: #050504; }
  .qubit-wires { position: relative; isolation: isolate; display: grid; grid-template-columns: 28px repeat(5, minmax(0, 1fr)) 26px; grid-template-rows: repeat(3, 51px); }
  .wire-label { grid-column: 1; align-self: center; color: var(--muted); font: 0.8125rem var(--mono); }
  .wire { grid-column: 2 / -2; height: 1px; align-self: center; background: #4a4128; }
  .gate-box, .terminal, .stem { z-index: 1; align-self: center; justify-self: center; }
  .gate-box { display: grid; width: 29px; height: 26px; place-content: center; border: 1px solid #62562f; background: #11100c; color: #ccb472; font: 600 0.75rem var(--mono); }
  .gate-box.played { border-color: var(--accent); background: #2a2308; color: var(--accent); }
  .stem { width: 1px; height: 51px; background: #62562f; }
  .terminal { width: 7px; height: 7px; background: #897541; }
  .stem.played, .terminal.played { background: var(--accent); }
  .measured-bit {
    grid-column: -2;
    place-self: center;
    display: grid;
    place-content: center;
    width: 21px;
    height: 23px;
    border: 1px solid var(--accent);
    background: var(--accent);
    color: #171300;
    font: 700 0.75rem var(--mono);
    visibility: hidden;
  }
  .measured-bit.shown { visibility: visible; }
  .scan {
    position: absolute;
    z-index: -1;
    inset-block: 0;
    left: calc(28px + (100% - 54px) * var(--walk));
    width: 1px;
    background: #ffe33480;
    box-shadow: 0 0 15px #ffe33470;
  }
</style>
