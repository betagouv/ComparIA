<script module lang="ts">
  import Button from '../../button/Button.svelte'
  import type { ModalProps } from '../modal'
  import Modal from '../Modal.svelte'
  import { provideModalsContext, useModal } from '../useModal.svelte'
</script>

<script lang="ts">
  let {
    id = 'modal',
    okValue = 'accepted',
    provide = false,
    ...props
  }: Omit<ModalProps, 'body'> & { provide?: boolean; okValue?: string } = $props()

  let modal = $state<Modal>()

  if (provide) {
    provideModalsContext()
  }

  export const use = provide ? useModal(() => id!) : null

  export function show(): ReturnType<Modal['show']> {
    return modal!.show()
  }
  export function close(): ReturnType<Modal['close']> {
    return modal!.close()
  }
  export function ask(): ReturnType<Modal['ask']> {
    return modal!.ask()
  }
</script>

<Modal bind:this={modal} {id} {...props}>
  {#snippet trigger(triggerProps)}
    <Button data-testid="{id}-btn-open" {...triggerProps} text="Open" />
  {/snippet}
  {#snippet body({ titleId }, btnProps, close)}
    <h2 id={titleId}>Title</h2>
    Content
    <Button data-testid="{id}-btn-cancel" {...btnProps} text="Cancel" />
    <Button data-testid="{id}-btn-ok" {...btnProps} onclick={() => close(okValue)} text="OK" />
  {/snippet}
</Modal>
