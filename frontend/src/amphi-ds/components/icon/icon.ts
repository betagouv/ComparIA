import type { SvelteHTMLElements } from 'svelte/elements'

export const ICON_SIZES = ['xs', 'sm', 'md', 'lg', 'xl'] as const
export type IconClass = `i-lu-${string}`
export type IconSize = (typeof ICON_SIZES)[number]

export function iconClass({ size }: Pick<IconComponentProps, 'size'>) {
  return size
    ? {
        xs: 'size-3',
        sm: 'size-4',
        md: 'size-5',
        lg: 'size-6',
        xl: 'size-8'
      }[size]
    : undefined
}

type IconComponentProps = {
  icon: IconClass
  src?: string | null
  size?: IconSize
}

export type IconProps = IconComponentProps & SvelteHTMLElements['span']
