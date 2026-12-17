// Helpers on the table schema of a listing, as returned by the API
// (e.g. GET /ct/codelists/table-schema): which fields can be searched and
// filtered, and how.

// Filter kinds a column can be filtered by in the filter bar: a pick-list
// (facet) or a from-to interval (range).
const FILTERABLE_KINDS = ['facet', 'range']

export function filterKind(schema, key) {
  return schema.fields.find((field) => field.key === key)?.filter ?? 'none'
}

export function fieldType(schema, key) {
  return schema?.fields.find((field) => field.key === key)?.type
}

// Nothing is restricted without a schema. A column the schema does not describe (for
// instance one of the items of a list) keeps the filter its table declares.
export function isFilterable(schema, key) {
  const field = schema?.fields.find((field) => field.key === key)
  return !field || FILTERABLE_KINDS.includes(field.filter)
}

export function findSearchMode(schema, mode) {
  return schema?.search.modes.find((searchMode) => searchMode.mode === mode)
}

// Keys of the fields a user can search, in the order of the schema: the
// default ones first, then the opt-in ones.
export function searchableKeys(schema) {
  return [...schema.search.default_fields, ...schema.search.opt_in_fields]
}

export function sameKeys(first, second) {
  return (
    first.length === second.length && first.every((key) => second.includes(key))
  )
}

export default {
  fieldType,
  filterKind,
  isFilterable,
  findSearchMode,
  searchableKeys,
  sameKeys,
}
