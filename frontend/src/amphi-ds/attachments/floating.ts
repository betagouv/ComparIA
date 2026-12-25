import type { Placement, Side } from '@floating-ui/dom'
import { arrow, autoUpdate, computePosition, flip, offset, shift } from '@floating-ui/dom'
import type { Attachment } from 'svelte/attachments'

export type FloatingOptions = {
  placement?: Placement
  offset?: number
  padding?: number
}

export function floating({
  placement = 'top',
  offset: distance = 0,
  padding = 8
}: FloatingOptions = {}): Attachment<HTMLDivElement> {
  return (elem) => {
    const originElem = elem.previousElementSibling!
    const arrowElem = elem.querySelector<HTMLSpanElement>('.floating-arrow')
    const cleanup = autoUpdate(originElem, elem, async () => {
      const middleware = [offset(distance), flip(), shift({ padding })]
      if (arrowElem) {
        middleware.push(arrow({ element: arrowElem }))
      }

      const pos = await computePosition(originElem, elem, {
        placement,
        middleware
      })

      Object.assign(elem.style, {
        left: `${pos.x}px`,
        top: `${pos.y}px`,
        '--padding-x': `${padding * 2}px`
      })
      elem.style.setProperty('--padding', `${padding * 2}px`)

      if (arrowElem) {
        const arrowPos = pos.middlewareData.arrow!
        const side = pos.placement.split('-')[0] as Side
        const arrowSides = { top: 'bottom', right: 'left', bottom: 'top', left: 'right' } as const
        const rotations = {
          // Arrow is initially pointing up.
          bottom: '0deg', // floating below origin; point up
          top: '180deg', // floating above origin; point down
          right: '-90deg', // floating right of origin; point left
          left: '90deg' // floating left of origin; point right
        }

        Object.assign(arrowElem.style, {
          left: arrowPos.x != null ? `${arrowPos.x}px` : '',
          top: arrowPos.y != null ? `${arrowPos.y}px` : '',
          right: '',
          bottom: '',
          [arrowSides[side]]: '-8px',
          transform: `rotate(${rotations[side]})`
        })
      }
    })

    return () => cleanup()
  }
}
