import type { SvelteHTMLElements } from 'svelte/elements'
import type { Prettify } from '../../../utils/object'
import type { IconClass } from '../../icon/icon'
import type { BaseFormFieldProps } from '../formItems'

export const TEXT_BASE_CLASS = 'ads-text'
export const TEXT_TYPES = ['text', 'textarea', 'email', 'search'] as const
export const TEXT_ICONS = {
  text: undefined,
  textarea: undefined,
  email: 'i-lu-mail',
  search: 'i-lu-search'
} as const satisfies Record<TextType, IconClass | undefined>

export type TextType = (typeof TEXT_TYPES)[number]

type TextComponentProps = BaseFormFieldProps & {
  value?: string
  type?: TextType
}

export type TextProps = Omit<SvelteHTMLElements['input'], 'size' | 'type'> &
  SvelteHTMLElements['textarea'] &
  Prettify<TextComponentProps>

export function textClass(options: Pick<TextComponentProps, 'size'> = {}) {
  const { size = 'md' } = options
  return {
    container: [TEXT_BASE_CLASS, { sm: 'text-sm', md: 'text-base' }[size]],
    elem: ['focus:outline-none placeholder:text-grey-700']
  }
}
