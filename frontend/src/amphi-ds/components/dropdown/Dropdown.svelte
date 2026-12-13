<script lang="ts">
  import { tick } from 'svelte'
  import { teleport } from '../../attachments/attachments'
  import { floating } from '../../attachments/floating'
  import Button from '../button/Button.svelte'
  import type { DropdownComponentProps } from './dropdown'

  let {
    label,
    content,
    icon,
    disabled = false,
    closeOnSelect = false,
    disabledNavigation = false,
    placement = 'bottom-start',
    maxHeight = '100%',
    maxWidth = '100%',
    teleport: doTeleport = false,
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
        if (disabledNavigation) break
        e.preventDefault()
        items[(currentIndex + 1) % items.length].focus()
        break
      }
      case 'ArrowUp': {
        if (disabledNavigation) break
        e.preventDefault()
        items[(currentIndex - 1 + items.length) % items.length].focus()
        break
      }
      case 'Home':
        if (disabledNavigation) break
        e.preventDefault()
        items[0].focus()
        break
      case 'End':
        if (disabledNavigation) break
        e.preventDefault()
        items[items.length - 1].focus()
        break
      case 'Escape':
        e.preventDefault()
        close()
        break
      case 'Tab':
        if (
          !disabledNavigation &&
          // Close only when next focused item is out of content
          !(
            (e.shiftKey && document.activeElement === items[0]) ||
            (!e.shiftKey && document.activeElement === items[items.length - 1])
          )
        )
          break
        // Let time for focus not to be loosen
        setTimeout(() => close(false), 100)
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
    if (closeOnSelect && target.closest('button, a, [type="radio"]')) {
      close()
    }
  }
</script>

<svelte:window onpointerdown={handleWindowPointerDown} />

<Button
  bind:elem={buttonEl}
  variant="expandable"
  {icon}
  id={btnId}
  aria-expanded={open}
  aria-controls={id}
  {disabled}
  onclick={toggle}
  class={buttonClass}
>
  {#if typeof label === 'string'}{label}{:else}{@render label()}{/if}
</Button>

<div
  {...props}
  bind:this={contentEl}
  {@attach floating({ placement })}
  {id}
  aria-labelledby={btnId}
  hidden={!open}
  onkeydown={handleContentKeydown}
  onclick={handleContentClick}
  {@attach doTeleport && teleport('teleports')}
  class={[
    'absolute z-100 h-max w-max overflow-auto',
    'max-h-[min(calc(100%)_-_var(--padding),var(--max-h))] max-w-[min(calc(100%)_-_var(--padding),var(--max-w))]',
    props.class,
    'border-grey-400 bg-white rounded-xl border'
  ]}
  style={`--max-w: ${maxWidth}; --max-h: ${maxHeight}`}
>
  {#if typeof content === 'string'}{content}{:else}{@render content?.(close)}{/if}
  {@render children?.()}
</div>
