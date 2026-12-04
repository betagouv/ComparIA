<script lang="ts" generics="AsButton extends boolean = false">
  import type { ResolvedPathname } from '$app/types'
  import { m } from '../../utils/i18n'
  import { buttonClass, iconSize } from '../button/button'
  import Icon from '../icon/Icon.svelte'
  import { type LinkProps } from './link'

  let {
    text,
    href,
    hideExternalIcon = false,
    button = false as AsButton,
    size = 'md',
    variant,
    icon,
    iconOnly,
    iconPos,
    children,
    ...props
  }: LinkProps<AsButton> = $props()

  const external = $derived(!['/', '#'].some((c) => href.startsWith(c)))
  const externalProps = $derived(
    // FIXME ads: a11y (check mailto?)
    external
      ? {
          rel: 'noopener external',
          target: '_blank',
          title: m['a11y.externalLink']({ text: text || '' })
        }
      : {}
  )
  const iconSize_ = $derived(iconSize(size))
</script>

<a
  {...externalProps}
  {...props}
  href={href as ResolvedPathname}
  class={[
    button
      ? buttonClass({ variant, size, iconOnly })
      : 'gap-1 inline-flex cursor-pointer items-center underline decoration-1 hover:decoration-2',
    props.class
  ]}
>
  {#if icon && iconPos !== 'end'}<Icon {icon} size={iconSize_} />{/if}
  <span class={{ 'sr-only': iconOnly }}>
    {#if text}{text}{:else}{@render children?.()}{/if}
  </span>
  {#if icon && iconPos === 'end'}<Icon {icon} size={iconSize_} />{/if}
  {#if external && !hideExternalIcon}
    <span class="i-lu-external-link"></span>
  {/if}
</a>
