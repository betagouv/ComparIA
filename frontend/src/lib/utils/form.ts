import type {
  FormCheckboxGroupProps,
  FormCheckboxProps,
  FormFieldsetItemProps,
  FormFieldsetListProps,
  FormInputProps,
  FormRadioGroupProps,
  FormSelectProps,
  FormTagsInputProps,
  FormTextareaProps,
  FormToggleProps,
  FormTranslateProps
} from '$components/form'
import { getKeys, tryI18n } from '$lib/utils/commons'
import type { JSONSchema7 as BaseJSONSchema } from 'json-schema'

export type JSONSchema = BaseJSONSchema & {
  properties?: Record<string, JSONSchema>
  required?: string[]
  $defs?: Record<string, JSONSchema>
  items?: JSONSchema | JSONSchema[]
  // Extra custom keys that may be present in a field schema
  optional?: boolean
  disabled?: boolean
  hidden?: boolean
  // Shows an enum as radio buttons rather than a select
  radio?: boolean
}

export type AnyFormItemComponent =
  | 'input'
  | 'textarea'
  | 'select'
  | 'toggle'
  | 'checkbox'
  | 'checkbox-group'
  | 'radio'
  | 'fieldset'
  | 'fieldset-item'
  | 'fieldset-list'
  | 'tags'
  | 'translate'
  | 'upload' // FIXME To fully integrate

export type BaseFormFieldProps<C extends AnyFormItemComponent> = {
  id: string
  label: string
  required?: boolean
  disabled?: boolean
  hidden?: boolean
  component: C
  help?: string
  errors?: Record<string, string>
}

export type Option<T> = { value: T; label: string; help?: string }

export type AnyFormItemProps =
  | FormInputProps
  | FormTextareaProps
  | FormSelectProps
  | FormToggleProps
  | FormCheckboxProps
  | FormCheckboxGroupProps
  | FormRadioGroupProps
  | FormFieldsetItemProps
  | FormFieldsetListProps
  | FormTagsInputProps
  | FormTranslateProps

/**
 * A titled group of fields in a form. An item is a field id, or a row of ids
 * shown side by side on wider screens.
 */
export type FormSection = {
  id: string
  title: string
  intro?: string
  items: (string | string[])[]
}

export type FormItemSnippetProps = {
  'aria-describedby': string
  'aria-invalid'?: 'true'
  id: string
  required?: boolean
}

function isSchema(value: unknown): value is JSONSchema {
  return !!value && typeof value === 'object'
}

// Plain text values (tags, domains): typed one by one, no fixed choices.
function isFreeString(schema: JSONSchema): boolean {
  return schema.type === 'string' && !schema.enum && !schema.format && !schema.$ref
}

function parseSchema(
  schema: JSONSchema,
  id: string,
  i18nBaseKey?: string
): AnyFormItemProps | AnyFormItemProps[] {
  const { properties, $defs, type, $ref, enum: $enum, optional, disabled, hidden, radio } = schema
  const label = tryI18n(`${i18nBaseKey}.${id}.label`, schema.title)!
  const help = tryI18n(`${i18nBaseKey}.${id}.help`, schema.description)
  const baseProps = {
    id,
    label,
    help,
    required: !optional && !hidden && !disabled,
    disabled,
    hidden
  }

  if (type === 'object' && !properties && isSchema(schema.additionalProperties)) {
    // One value per language: a map keyed by locale.
    return {
      ...baseProps,
      component: 'translate',
      subProps: {
        ...(parseSchema({ ...schema.additionalProperties, $defs }, id) as AnyFormItemProps),
        label,
        help,
        // Each language is optional on its own; the server says what is missing.
        required: false
      }
    }
  } else if (type === 'object') {
    if (!properties) throw new Error('no properties')

    const subProps = getKeys(properties).map((k) => {
      if (typeof properties[k] === 'boolean') throw new Error('property err')

      return parseSchema({ ...properties[k], $defs }, k as string, i18nBaseKey)
    }) as AnyFormItemProps[]
    if (id) {
      return {
        ...baseProps,
        component: 'fieldset-item',
        subProps
      }
    } else {
      return subProps
    }
  } else if ($ref) {
    const ref = $ref.replace('#/$defs/', '')
    if (!$defs || !(ref in $defs) || typeof $defs[ref] === 'boolean') throw new Error('defs err')
    const innerSchema = { ...$defs[ref], $defs }
    const item = parseSchema(innerSchema, id, `${i18nBaseKey}.${ref}`) as AnyFormItemProps
    // The field's own label, when it has one, rather than its type's
    return { ...item, label: label ?? item.label, help: help ?? item.help }
  } else if ($enum) {
    const options = $enum.map((value) =>
      typeof value === 'string'
        ? { label: value as string, value: value as string }
        : (value as unknown as Option<string | null>)
    )
    if (radio) {
      return {
        ...baseProps,
        component: 'radio',
        options,
        // Options with a help line read better one under the other
        inline: !options.some((option) => option.help)
      } as FormRadioGroupProps
    }
    if (optional) {
      options.push({ value: null, label: 'None' })
    }
    return {
      ...baseProps,
      component: 'select',
      options
    }
  } else if (type === 'string') {
    const types = {
      date: 'date',
      'date-time': 'datetime-local',
      uri: 'url',
      default: 'text'
    }
    const format =
      schema.format && schema.format in types ? (schema.format as keyof typeof types) : 'default'
    return {
      ...baseProps,
      component: 'input',
      type: types[format],
      maxlength: schema.maxLength
    }
  } else if (type === 'boolean') {
    return { ...baseProps, component: 'toggle' }
  } else if (type === 'integer' || type === 'number') {
    return {
      ...baseProps,
      component: 'input',
      type: 'number',
      step: schema.type === 'integer' ? '1' : '0.0001'
    }
  } else if (type === 'array') {
    const inner = schema.items
    if (!inner || typeof inner === 'boolean' || Array.isArray(inner))
      throw new Error('not implemented')
    if (inner.enum) {
      return {
        ...parseSchema({ ...inner, $defs }, id, i18nBaseKey),
        ...baseProps,
        component: 'checkbox-group'
      } as FormCheckboxGroupProps
    } else if (isFreeString(inner)) {
      return { ...baseProps, component: 'tags' }
    } else {
      return {
        ...baseProps,
        component: 'fieldset-list',
        subProps: parseSchema({ ...inner, $defs }, id, i18nBaseKey) as AnyFormItemProps
      }
    }
  }
  throw new Error('could not parse schema')
}

// A new item starts from these, so a toggle whose default is true does not
// render, and then save, as false.
export function getSchemaDefaults(schema: JSONSchema): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(schema.properties ?? {})
      .filter(([, property]) => property.default !== undefined)
      .map(([key, property]) => [key, property.default])
  )
}

export function getFormFields(schema: JSONSchema, i18nBaseKey: string) {
  return parseSchema(schema, '', i18nBaseKey) as AnyFormItemProps[]
}

/**
 * The label of the field an error key points at. A nested field's key is its
 * path, 'pool_a-params_min', and gets its parents' labels too.
 */
export function getItemLabel(items: AnyFormItemProps[], id: string): string | undefined {
  const item = items.find((item) => item.id === id)
  if (item) return item.label
  const parent = items.find(
    (item) =>
      (item.component === 'fieldset-item' || item.component === 'fieldset-list') &&
      id.startsWith(`${item.id}-`)
  ) as FormFieldsetItemProps | FormFieldsetListProps | undefined
  if (!parent) return
  let rest = id.slice(parent.id.length + 1)
  let subProps: AnyFormItemProps[]
  if (parent.component === 'fieldset-list') {
    // 'criteria-0-key': the index of the list item comes first
    rest = rest.replace(/^\d+-/, '')
    const item = parent.subProps
    subProps = item.component === 'fieldset-item' ? item.subProps : [item]
  } else {
    subProps = parent.subProps
  }
  const label = getItemLabel(subProps, rest)
  return label && `${parent.label} › ${label}`
}
