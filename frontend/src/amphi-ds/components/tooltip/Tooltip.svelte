<script lang="ts">
  import { floating } from '../../attachments/floating'
  import { m } from '../../utils/i18n'
  import Icon from '../icon/Icon.svelte'
  import type { TooltipProps } from './tooltip'

  let {
    label,
    content,
    placement = 'bottom',
    maxWidth = '100%',
    maxHeight = '100%',
    children,
    ...props
  }: TooltipProps = $props()

  const _id = $props.id()
  const id = $derived(props.id || _id)
  let open = $state(false)

  const listeners = {
    onmouseenter: () => (open = true),
    onmouseleave: (e: MouseEvent) => {
      if (!(e.currentTarget === document.activeElement)) open = false
    },
    onfocus: () => (open = true),
    onblur: () => (open = false)
  }
</script>

<a
  {...props}
  id="tooltip-{id}"
  aria-describedby={id}
  href="#tooltip-{id}"
  {...listeners}
  class={[props.class]}
>
  <span class="sr-only">{label ?? m['words.tooltip']()}</span>
  <Icon icon="i-lu-circle-question-mark" />
</a>

{#if open}
  <div
    {id}
    role="tooltip"
    {@attach floating({ placement, offset: 8 })}
    class={[
      'absolute z-100 flex h-max w-max flex-col',
      'max-h-[min(calc(100%)_-_var(--padding),var(--max-h))] max-w-[min(calc(100%)_-_var(--padding),var(--max-w))]',
      'border-black bg-white border' // FIXME rm
    ]}
    style={`--max-w: ${maxWidth}; --max-h: ${maxHeight}`}
  >
    <div class="overflow-auto">
      {#if typeof content === 'string'}{content}{:else}{@render content?.(close)}{/if}
      {@render children?.()}
    </div>
    <div
      class={[
        'floating-arrow absolute',
        'size-2 bg-black [clip-path:polygon(50%_0%,_0%_100%,_100%_100%)]' // FIXME rm
      ]}
    ></div>
  </div>
{/if}
