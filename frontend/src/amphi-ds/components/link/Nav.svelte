<script lang="ts">
  import { page } from '$app/state'
  import Link from './Link.svelte'
  import type { NavLink, NavProps } from './nav'

  const { links, content, inline = false, iconOnly = false, ...props }: NavProps = $props()

  function isCurrent(link: NavLink) {
    return (link.isCurrent?.() ?? page.url.pathname === link.href) || undefined
  }

  const c = $derived({
    container: [inline ? 'inline-flex justify-between gap-1 w-full' : 'flex flex-col']
  })
</script>

<nav {...props}>
  <ul class={c.container}>
    {#each links as link, i (i)}
      <li class="inline-flex flex-col">
        <Link {...link} {iconOnly} aria-current={isCurrent(link)} nav>
          {#snippet text()}
            {#if content}
              {@render content(link)}
            {:else}
              {link.text}
            {/if}
          {/snippet}
        </Link>
      </li>
    {/each}
  </ul>
</nav>
