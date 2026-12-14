// FIXME ads: update paths

export type Prettify<T> = { [K in keyof T]: T[K] } & {}

type Key = PropertyKey
type Entry = readonly [Key, unknown]
type FromEntries<E extends readonly Entry[]> = {
  [P in E[number] as P[0]]: Extract<E[number], readonly [P[0], unknown]>[1]
}

export function getKeys<T extends object, K extends (keyof T)[]>(obj: T): K {
  return Object.keys(obj) as K
}

export function toEntries<T extends object>(obj: T): { [K in keyof T]: [K, T[K]] }[keyof T][] {
  return Object.entries(obj) as { [K in keyof T]: [K, T[K]] }[keyof T][]
}

export function fromEntries<const E extends readonly Entry[]>(entries: E): FromEntries<E> {
  return Object.fromEntries(entries as Iterable<readonly [Key, unknown]>) as FromEntries<E>
}

export function pick<T extends object, K extends keyof T>(obj: T, keys: readonly K[]): Pick<T, K> {
  const out = {} as Pick<T, K>
  for (const k of keys) {
    out[k] = obj[k]
  }
  return out
}

export function omit<T extends object, K extends keyof T>(obj: T, keys: readonly K[]): Omit<T, K> {
  const keySet = new Set<Key>(keys as readonly Key[])
  const out: Partial<T> = {}

  for (const [k, v] of Object.entries(obj) as Array<[keyof T, T[keyof T]]>) {
    if (!keySet.has(k as Key)) out[k] = v
  }

  return out as Omit<T, K>
}

type PickKnown<T, K extends keyof T> = Pick<
  T,
  {
    [P in K]: unknown extends T[P] ? never : P
  }[K]
>

export function split<T extends object, K extends keyof T>(
  obj: T,
  keys: readonly K[]
): [Prettify<PickKnown<T, K>>, Prettify<Omit<T, K>>] {
  const keySet = new Set<Key>(keys as readonly Key[])
  const picked: Partial<T> = {}
  const omitted: Partial<T> = {}
  for (const [k, v] of Object.entries(obj) as Array<[keyof T, T[keyof T]]>) {
    if (keySet.has(k as Key)) picked[k] = v
    else omitted[k] = v
  }
  return [picked, omitted] as [Pick<T, K>, Omit<T, K>]
}
