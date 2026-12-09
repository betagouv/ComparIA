import type { HTMLButtonAttributes } from 'svelte/elements'
import type { IconClass, IconSize } from '../icon/icon'

export const BUTTON_BASE_CLASS = 'ads-btn'
export const BUTTON_VARIANTS = ['primary', 'secondary', 'tertiary', 'expandable'] as const
export const BUTTON_SIZES = ['sm', 'md', 'lg'] as const

export type ButtonVariant = (typeof BUTTON_VARIANTS)[number]
export type ButtonSize = (typeof BUTTON_SIZES)[number]

export function buttonClass(
  options: Pick<ButtonComponentProps, 'variant' | 'size' | 'iconOnly'> = {}
): string {
  const { variant = 'primary', size = 'md', iconOnly = false } = options
  return [
    BUTTON_BASE_CLASS,
    `${BUTTON_BASE_CLASS}-${variant}`,
    `${BUTTON_BASE_CLASS}-${size}${iconOnly ? '-icon-only' : ''}`
  ].join(' ')
}
export function iconSize(size: ButtonSize): IconSize {
  return size === 'lg' ? 'md' : 'sm'
}

export type ButtonComponentProps = {
  text?: string
  size?: ButtonSize
  variant?: ButtonVariant
  icon?: IconClass
  iconOnly?: boolean
  iconPos?: 'start' | 'end'
  elem?: HTMLButtonElement
}

export type ButtonProps = HTMLButtonAttributes & ButtonComponentProps
