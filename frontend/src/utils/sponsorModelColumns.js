// Which columns a Sponsor Model schema puts in the dataset / variable tables, and
// in which order. Shared by the Sponsor Models page and the import preview, so the
// preview shows exactly what the page will show.

// Humanize an api_field for display when no i18n title is available,
// e.g. 'map_domain_flag' -> 'Map domain flag'.
export function humanize(apiField) {
  if (!apiField) return ''
  return apiField
    .split('_')
    .map((word, index) =>
      index === 0 && word ? word.charAt(0).toUpperCase() + word.slice(1) : word
    )
    .join(' ')
}

// ui.column_title is an i18n key that may not exist in our locales. Resolve it
// when present, otherwise fall back to a humanized api_field.
export function resolveColumnTitle(field, { t, te }) {
  const key = field.ui?.column_title
  if (key && te(key)) {
    return t(key)
  }
  return humanize(field.api_field)
}

// Column sort: by ui.order ascending; fields without an order go last, tie-
// broken stably by api_field.
export function compareColumnOrder(a, b) {
  const aOrder = a.ui?.order
  const bOrder = b.ui?.order
  const aHas = aOrder !== undefined && aOrder !== null
  const bHas = bOrder !== undefined && bOrder !== null
  if (aHas && bHas) return aOrder - bOrder
  if (aHas) return -1
  if (bHas) return 1
  return a.api_field.localeCompare(b.api_field)
}

// Some schema fields are declared more than once under the same api_field with
// mutually-exclusive `condition`s (e.g. `is_cdisc_std` is derived from a
// different source column depending on the CSV layout - see
// how_to_customize_sponsor_model.md). Those are import-time alternatives for
// the SAME field, not separate columns, so collapse them to one entry per
// api_field. Prefer whichever entry carries a `ui` block, since that's the one
// with column metadata (title/order/visibility) when only one of them declares it.
export function dedupeByApiField(fields) {
  const byApiField = new Map()
  for (const field of fields) {
    const existing = byApiField.get(field.api_field)
    if (!existing || (!existing.ui && field.ui)) {
      byApiField.set(field.api_field, field)
    }
  }
  return [...byApiField.values()]
}

// The displayable schema fields of an entity, sorted by column order.
//
// Most structural fields are the injected relationship backbone and are not
// surfaced as columns, but some (e.g. `label`) are structural purely so they
// are filterable while still belonging in the table. A `ui` block is the
// schema's signal that a field is displayable, so structural fields that
// declare one are merged in with the extensible fields and ordered together.
export function schemaColumnFields(
  schema,
  entity,
  { defaultOnly = false } = {}
) {
  const entitySchema = schema?.entities?.[entity]
  const structural = entitySchema?.structural ?? []
  const extensible = entitySchema?.extensible ?? []

  let fields = dedupeByApiField([
    ...structural.filter((field) => field.ui),
    ...extensible,
  ])
  if (defaultOnly) {
    fields = fields.filter((field) => field.ui?.default_visible === true)
  }
  return fields.sort(compareColumnOrder)
}

// Step the API uses when a new field is given no display order: after the highest
// order the entity's schema declares, in steps of ten, one field after the other.
const ORDER_STEP = 10

// The table columns shown by default for an entity once `definitions` (the new
// fields the user is defining, in definition order) are added to its schema.
// Returns { columns, hidden }: `columns` is the default-visible list in table
// order, each { key, title, order, isNew }; `hidden` lists the new fields that are
// not shown by default.
export function previewDefaultColumns(schema, entity, definitions, i18n) {
  const entitySchema = schema?.entities?.[entity]
  const declaredOrders = [
    ...(entitySchema?.structural ?? []),
    ...(entitySchema?.extensible ?? []),
  ]
    .map((field) => field.ui?.order)
    .filter((order) => Number.isInteger(order))
  let nextOrder = declaredOrders.length ? Math.max(...declaredOrders) : 0

  const current = schemaColumnFields(schema, entity, { defaultOnly: true }).map(
    (field) => ({
      key: field.api_field,
      title: resolveColumnTitle(field, i18n),
      order: field.ui?.order ?? null,
      isNew: false,
      field,
    })
  )

  const added = []
  const hidden = []
  for (const definition of definitions) {
    // An ignored column is not imported, so it takes no part in the table.
    if (definition.ignore) continue
    const given = Number.parseInt(definition.order, 10)
    let order
    if (Number.isNaN(given)) {
      nextOrder += ORDER_STEP
      order = nextOrder
    } else {
      order = given
    }
    const apiField =
      (definition.api_field ?? '').trim() || definition.source_field
    const item = {
      key: `new:${definition.source_field}`,
      title: humanize(apiField),
      order,
      isNew: true,
      field: { api_field: apiField, ui: { order } },
    }
    if (definition.default_visible) {
      added.push(item)
    } else {
      hidden.push(item)
    }
  }

  const columns = [...current, ...added].sort((a, b) =>
    compareColumnOrder(a.field, b.field)
  )
  const toColumn = (item) => ({
    key: item.key,
    title: item.title,
    order: item.order,
    isNew: item.isNew,
  })
  return { columns: columns.map(toColumn), hidden: hidden.map(toColumn) }
}
