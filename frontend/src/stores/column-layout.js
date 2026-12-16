// Saved column layouts remember which keys were visible, not which keys
// existed. A column added after that save is absent from the list, and the
// table treats "absent" as switched off. `known` is the set of keys the user
// has already been shown, so a key that is not in it is new and follows the
// default (on, unless the table's default headers leave it off).

// `order` is the user's column order, kept only once they have reordered
// columns; without it the table follows the order its headers are declared in.
export function normalizeLayoutEntry(value) {
  if (Array.isArray(value)) {
    return {
      visible: value
        .map((entry) =>
          entry && typeof entry === 'object' ? entry.key : entry
        )
        .filter((key) => typeof key === 'string'),
      known: null,
    }
  }
  if (value && typeof value === 'object' && Array.isArray(value.visible)) {
    const entry = {
      visible: value.visible.filter((key) => typeof key === 'string'),
      known: Array.isArray(value.known)
        ? value.known.filter((key) => typeof key === 'string')
        : null,
    }
    if (Array.isArray(value.order)) {
      entry.order = [
        ...new Set(value.order.filter((key) => typeof key === 'string')),
      ]
    }
    return entry
  }
  return { visible: [], known: null }
}

// Untitled headers (row selection), `fixed` ones and the `actions` column (which
// the table pins whatever its title) stay at the left of the table, so they keep
// their slot instead of taking part in ordering.
export function isReorderable(header) {
  return header.title !== '' && !header.fixed && header.key !== 'actions'
}

// Keys the table no longer has are dropped from the saved order. A key the
// saved order has not seen is placed right after the key that precedes it in
// `headerKeys`, so a column added later lands where the table declares it.
export function resolveColumnOrder(order, headerKeys) {
  const resolved = [...new Set(order ?? [])].filter((key) =>
    headerKeys.includes(key)
  )
  headerKeys.forEach((key, index) => {
    if (!resolved.includes(key)) {
      const at = index === 0 ? 0 : resolved.indexOf(headerKeys[index - 1]) + 1
      resolved.splice(at, 0, key)
    }
  })
  return resolved
}

// Returns `headers` with the reorderable ones sorted by `order`; pinned
// headers stay where they are. The header objects themselves are not copied.
export function applyColumnOrder(headers, order) {
  if (!order?.length) {
    return headers
  }
  const reorderable = headers.filter(isReorderable)
  const rank = new Map(
    resolveColumnOrder(
      order,
      reorderable.map((header) => header.key)
    ).map((key, index) => [key, index])
  )
  const sorted = [...reorderable].sort(
    (a, b) => rank.get(a.key) - rank.get(b.key)
  )
  let next = 0
  return headers.map((header) =>
    isReorderable(header) ? sorted[next++] : header
  )
}

// The header set a table is given can change under one storage key, so only
// the slots the current headers occupy in the previous order are rewritten;
// keys of the other header set keep their place. Keys the previous order has
// not seen do not take part in that: they are inserted after the key that
// precedes them in the new order, so they cannot push a known key out of its slot.
function mergeColumnOrder(previous, order, headerKeys) {
  const current = new Set(headerKeys)
  const seen = new Set(previous)
  const queue = resolveColumnOrder(order, headerKeys)
  const known = queue.filter((key) => seen.has(key))
  const merged = (previous ?? []).map((key) =>
    current.has(key) ? known.shift() : key
  )
  queue.forEach((key, index) => {
    if (!seen.has(key)) {
      merged.splice(
        index === 0 ? 0 : merged.indexOf(queue[index - 1]) + 1,
        0,
        key
      )
    }
  })
  return merged
}

// `defaultKeys` empty means every header is on by default. If none of the
// defaults exist in `headerKeys`, every header is on, so the table is never
// left showing only its untitled (action/select) columns.
// A saved layout with nothing visible (the user hid every column, or the saved
// keys no longer exist) is treated as "no layout" and falls back to the defaults.
// A legacy entry (`known: null`) has no record of columns the user switched
// off, so those come back on once, together with columns that are genuinely new.
// The next save records `known`, and switches made after that stay put.
export function resolveVisibleKeys(layout, headerKeys, defaultKeys) {
  const defaults = defaultKeys?.length ? defaultKeys : headerKeys
  const matchingDefaults = defaults.filter((key) => headerKeys.includes(key))
  const defaultsInHeaders = matchingDefaults.length
    ? matchingDefaults
    : headerKeys
  if (!layout?.visible?.length) {
    return defaultsInHeaders
  }
  const savedVisible = layout.visible.filter((key) => headerKeys.includes(key))
  const seen = new Set(layout.known == null ? savedVisible : layout.known)
  const defaultOn = new Set(defaultsInHeaders)
  const show = new Set(savedVisible)
  for (const key of headerKeys) {
    if (!seen.has(key) && defaultOn.has(key)) {
      show.add(key)
    }
  }
  if (![...show].some((key) => headerKeys.includes(key))) {
    return defaultsInHeaders
  }
  return headerKeys.filter((key) => show.has(key))
}

// Builds the entry to store. The header set a table is given can change under
// one storage key (e.g. an edit mode with fewer columns), so the previous entry
// is merged in rather than replaced: `known` only grows, and visible keys that
// the current headers do not mention are carried over untouched.
// `orderKeys` is the user's column order; null means they have not reordered,
// in which case an order saved earlier is kept as it is.
export function mergeLayoutForSave(
  previous,
  visibleKeys,
  headerKeys,
  orderKeys = null
) {
  const prev = previous ? normalizeLayoutEntry(previous) : null
  const known = new Set([
    ...(prev?.known ?? prev?.visible ?? []),
    ...headerKeys,
  ])
  const carriedOver = (prev?.visible ?? []).filter(
    (key) => !headerKeys.includes(key)
  )
  const entry = {
    visible: [...new Set([...visibleKeys, ...carriedOver])],
    known: [...known],
  }
  const order = orderKeys
    ? mergeColumnOrder(prev?.order, orderKeys, headerKeys)
    : prev?.order
  if (order) {
    entry.order = order
  }
  return entry
}
