<script lang="ts">
  import type { SvelteHTMLElements } from 'svelte/elements'
  import type { IconClass } from './icon'

  type IconProps = {
    icon: IconClass
    src?: string | null
    // size?: 'xxs' | 'xs' | 'sm' | 'md' | 'lg'
  } & SvelteHTMLElements['span']

  let { icon, src, ...props }: IconProps = $props()

  // let src = $derived(src_ ? (src_.startsWith('/') ? api.getPublicUrl(src_) : src_) : src_)

  // The glyph comes from a CSS pseudo-element, so the span holds no text. Named
  // icons need role="img" or the name is dropped as prohibited on a generic
  // span; unnamed ones are decorative and stay out of the accessibility tree.
  const named = $derived(!!(props['aria-label'] || props['aria-labelledby']))
  const role = $derived(props.role ?? (named ? 'img' : undefined))
  const ariaHidden = $derived(props['aria-hidden'] ?? (named ? undefined : true))

  const classes = $derived(['inline-block', props.class])
</script>

{#if src}
  <img
    {src}
    {...props}
    loading="lazy"
    aria-hidden={ariaHidden}
    onerror={() => (src = null)}
    class={classes}
  />
{:else}
  <span {...props} {role} aria-hidden={ariaHidden} class={[icon, classes]}></span>
{/if}
