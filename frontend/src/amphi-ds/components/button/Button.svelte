<script lang="ts">
  import Icon from '../icon/Icon.svelte'
  import { buttonClass, type ButtonProps } from './button'

  let {
    text,
    size = 'md',
    variant = 'primary',
    icon,
    iconOnly = false,
    iconPos = 'start',
    type = 'button',
    elem = $bindable(),
    children,
    ...props
  }: ButtonProps = $props()
</script>

<button
  bind:this={elem}
  {...props}
  {type}
  class={[buttonClass({ variant, size, iconOnly }), props.class]}
>
  {#if icon && iconPos === 'start'}<Icon {icon} {size} />{/if}
  <span class={{ 'sr-only': iconOnly }}>
    {#if text}{text}{:else}{@render children?.()}{/if}
  </span>
  {#if icon && iconPos === 'end'}<Icon {icon} {size} />{/if}
</button>
