<script lang="ts">
  import { tick } from 'svelte'
  import { floating } from '../../attachments/floating'
  import Button from '../button/Button.svelte'
  import type { DropdownComponentProps } from './dropdown'

  let {
    label,
    content,
    role = null,
    disabled = false,
    closeOnSelect = false,
    placement = 'bottom-start',
    maxHeight = '100%',
    maxWidth = '100%',
    buttonClass,
    onClose,
    children,
    ...props
  }: DropdownComponentProps = $props()

  const _id = $props.id()
  const id = $derived(props.id || _id)
  const btnId = $derived(`dropdown-${id}`)

  let open = $state(false)
  let buttonEl = $state<HTMLButtonElement>()
  let contentEl = $state<HTMLDivElement>()

  function getFocusableItems(): HTMLElement[] {
    if (!contentEl) return []
    return Array.from(
      contentEl.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    )
  }

  async function toggle(): Promise<void> {
    open = !open
    if (open) {
      await tick()
      await tick()
      getFocusableItems()[0]?.focus()
    }
  }

  function close(focusButton = true): void {
    open = false
    if (focusButton) buttonEl?.focus()
    onClose?.()
  }

  function handleContentKeydown(e: KeyboardEvent): void {
    const items = getFocusableItems()
    if (items.length === 0) return

    const currentIndex = items.indexOf(document.activeElement as HTMLElement)

    switch (e.key) {
      case 'ArrowDown': {
        e.preventDefault()
        items[(currentIndex + 1) % items.length].focus()
        break
      }
      case 'ArrowUp': {
        e.preventDefault()
        items[(currentIndex - 1 + items.length) % items.length].focus()
        break
      }
      case 'Home':
        e.preventDefault()
        items[0].focus()
        break
      case 'End':
        e.preventDefault()
        items[items.length - 1].focus()
        break
      case 'Escape':
        e.preventDefault()
        close()
        break
      case 'Tab':
        close(false)
        break
    }
  }

  function handleWindowPointerDown(e: PointerEvent): void {
    if (!open) return
    const target = e.target as Node
    if (!contentEl?.contains(target) && !buttonEl?.contains(target)) {
      close(false)
    }
  }

  function handleContentClick(e: MouseEvent): void {
    const target = e.target as HTMLElement
    if (closeOnSelect && target.closest('[role="menuitem"], button, a')) {
      close()
    }
  }
</script>

<svelte:window onpointerdown={handleWindowPointerDown} />

<Button
  bind:elem={buttonEl}
  variant="tertiary"
  icon="i-lu-chevron-down"
  iconPos="end"
  id={btnId}
  aria-haspopup={role ?? true}
  aria-expanded={open}
  aria-controls={id}
  {disabled}
  onclick={toggle}
  class={buttonClass}
>
  {#if typeof label === 'string'}{label}{:else}{@render label()}{/if}
</Button>

<!-- FIXME menu aria-activedescendant="dropdown-item-{id}"? -->
{#if open}
  <div
    {...props}
    bind:this={contentEl}
    {@attach floating({ placement })}
    {id}
    {role}
    aria-labelledby={btnId}
    onkeydown={handleContentKeydown}
    onclick={handleContentClick}
    class={[
      'absolute z-100 h-max w-max overflow-auto',
      'max-h-[min(calc(100%)_-_var(--padding),var(--max-h))] max-w-[min(calc(100%)_-_var(--padding),var(--max-w))]',
      props.class,
      'border-black bg-white border' // FIXME rm
    ]}
    style={`--max-w: ${maxWidth}; --max-h: ${maxHeight}`}
  >
    {#if typeof content === 'string'}{content}{:else}{@render content?.(close)}{/if}
    {@render children?.()}
  </div>
{/if}
