<script lang="ts">
  import Icon from '../icon/Icon.svelte'
  import { buttonClass, iconSize, type ButtonProps } from './button'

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

  const iconSize_ = $derived(iconSize(size))
</script>

<button
  bind:this={elem}
  {...props}
  {type}
  class={[buttonClass({ variant, size, iconOnly }), props.class]}
>
  {#if icon && iconPos === 'start'}<Icon {icon} size={iconSize_} />{/if}
  <span class={['gap-1 inline-flex items-center justify-center', { 'sr-only': iconOnly }]}>
    {#if text}{text}{/if}
    {@render children?.()}
  </span>
  {#if icon && iconPos === 'end'}<Icon {icon} size={iconSize_} />{/if}
</button>
