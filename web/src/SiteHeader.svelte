<script>
  let { page = 'lab' } = $props();
</script>

<header class="top">
  <div class="top-inner">
    <a class="wordmark" href="/about/" aria-label="Modus project">
      <span class="mark" aria-hidden="true"><i></i><i></i><i></i></span> modus
    </a>
    <nav aria-label="Main navigation">
      <a href="/about/" aria-current={page === 'project' ? 'page' : undefined}>Project</a>
      {#if page === 'lab'}
        <a href="#scaling">Scaling study</a>
      {:else}
        <a href="/">Max-Cut Lab</a>
      {/if}
      <a href="/docs">API docs</a>
    </nav>
  </div>
</header>
