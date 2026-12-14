<script lang="ts">
  import { onDestroy } from 'svelte'
  import { m } from '../../utils/i18n'
  import Button from '../button/Button.svelte'
  import type { ModalProps } from './modal'
  import { getModalsContext } from './useModal.svelte'

  let {
    open = $bindable(false),
    choice = $bindable(undefined),
    // size = 'md', // FIXME ads handle sizes and styles
    register,
    onOpen,
    onClose,
    onBeforeClose,
    trigger,
    body,
    children,
    ...props
  }: ModalProps = $props()

  const _id = $props.id()
  const id = $derived(props.id || _id)
  const titleId = $derived(`${id}-title`)

  let dialog: HTMLDialogElement | undefined = $state()

  let previousId: string | undefined = undefined
  // Need to keep the context available even if no longer to register
  // svelte-ignore state_referenced_locally
  const modals = $state(register ? getModalsContext() : null)
  $effect(() => {
    if (!modals) return
    // In case id changes or no longer registered, clean the context
    if (previousId) delete modals[previousId]
    if (register) {
      modals[id] = { show, close, ask }
      previousId = id
    }
  })

  onDestroy(() => {
    if (modals && previousId) {
      // Clean context
      delete modals[previousId]
    }
  })

  /** 
    Open the modal and resolve a choice after user interaction.
    When used with onBeforeClose, make sure the resolved value is not undefined as a 
    keyboard event Escape may not be cancelable.
  */
  export async function ask(): Promise<string | undefined> {
    return new Promise((resolve, reject) => {
      const onClose = () => {
        handleClose()
        resolve(choice)
      }

      try {
        dialog!.addEventListener('close', onClose, { once: true })
        show()
      } catch (error) {
        dialog?.removeEventListener('close', onClose)
        reject(error)
      }
    })
  }

  export function show() {
    if (!dialog || dialog.open) return
    dialog.showModal()
    choice = undefined
    dialog.returnValue = ''
    open = true
    onOpen?.()
  }

  export function close() {
    if (!dialog?.open) return
    dialog.close()
  }

  function requestClose(value: string = '') {
    if (!dialog) return
    // returnValue is not set until close event but need it in onBeforeClose
    dialog.returnValue = value
    dialog.requestClose(value)
  }

  function handleClose() {
    open = false
    choice = dialog!.returnValue || undefined
    onClose?.(choice)
  }

  function handlerCancel(e: Event) {
    const prevent = onBeforeClose?.(dialog!.returnValue || undefined) ?? false
    if (prevent) e.preventDefault()
  }

  // The panel fills the dialog, so only clicks on the dialog itself come from the backdrop
  function handleBackdropClick(event: MouseEvent) {
    if (event.target === dialog) requestClose()
  }

  // Keeps the bound `open` prop in sync with external changes
  $effect(() => {
    if (!dialog) return
    if (open && !dialog.open) show()
    else if (!open && dialog.open) close()
  })
</script>

{#if trigger}
  {@render trigger({ 'aria-controls': id, onclick: show })}
{/if}

<dialog
  data-testid={id}
  {id}
  bind:this={dialog}
  class={['rounded-xl container m-auto', props.class]}
  aria-labelledby={titleId}
  onclose={handleClose}
  oncancel={handlerCancel}
  onclick={handleBackdropClick}
>
  <div class="">
    <div class="flex">
      <Button
        data-testid="{id}-btn-close"
        text={m['words.close']()}
        icon="i-lu-x"
        title={m['closeModal']()}
        aria-controls={id}
        onclick={() => requestClose()}
        class="ms-auto"
      />
    </div>

    {@render body(
      { id, titleId },
      { 'aria-controls': id, onclick: () => requestClose() },
      requestClose
    )}
  </div>
</dialog>
