import { test } from 'node:test'
import assert from 'node:assert/strict'

import {
  previewDefaultColumns,
  schemaColumnFields,
} from '../../src/utils/sponsorModelColumns.js'

// A trimmed schema in the shape of GET .../schema/{version} (sponsor.v2.yaml).
const SCHEMA = {
  entities: {
    dataset: {
      structural: [
        { api_field: 'dataset_uid', source_field: 'Table' },
        {
          api_field: 'label',
          source_field: 'Label',
          ui: { default_visible: true, order: 10 },
        },
        // Declared twice under mutually-exclusive conditions: one column.
        { api_field: 'is_cdisc_std', condition: { header_present: 'x' } },
        {
          api_field: 'is_cdisc_std',
          ui: { default_visible: false, order: 25 },
        },
      ],
      extensible: [
        {
          api_field: 'comment',
          ui: { default_visible: true, order: 30 },
        },
        {
          api_field: 'structure',
          ui: { default_visible: true, order: 60 },
        },
        // Hidden by default, but its order still counts for "after the last".
        {
          api_field: 'source_ig',
          ui: { default_visible: false, order: 180 },
        },
        // No ui block at all: not a default column.
        { api_field: 'keys' },
      ],
    },
    dataset_variable: { structural: [], extensible: [] },
  },
}

const I18N = { t: (key) => `T(${key})`, te: () => false }

const NEW_FIELD = {
  entity: 'dataset',
  source_field: 'Date',
  api_field: 'date',
  default_visible: true,
  order: null,
}

test('default columns are the visible ones, by order, once per field', () => {
  const fields = schemaColumnFields(SCHEMA, 'dataset', { defaultOnly: true })

  assert.deepEqual(
    fields.map((field) => field.api_field),
    ['label', 'comment', 'structure']
  )
})

test('without new fields the preview is the current default columns', () => {
  const { columns, hidden } = previewDefaultColumns(SCHEMA, 'dataset', [], I18N)

  assert.deepEqual(
    columns.map((column) => [column.title, column.order, column.isNew]),
    [
      ['Label', 10, false],
      ['Comment', 30, false],
      ['Structure', 60, false],
    ]
  )
  assert.deepEqual(hidden, [])
})

test('a new column without an order goes after the highest declared order', () => {
  const { columns } = previewDefaultColumns(
    SCHEMA,
    'dataset',
    [NEW_FIELD],
    I18N
  )

  const last = columns.at(-1)
  assert.equal(last.isNew, true)
  assert.equal(last.title, 'Date')
  // The API assigns max declared order (180, a hidden field) + 10.
  assert.equal(last.order, 190)
})

test('several new columns without an order are numbered in definition order', () => {
  const second = { ...NEW_FIELD, source_field: 'Day', api_field: 'day' }
  const { columns } = previewDefaultColumns(
    SCHEMA,
    'dataset',
    [NEW_FIELD, second],
    I18N
  )

  assert.deepEqual(
    columns.filter((column) => column.isNew).map((column) => column.order),
    [190, 200]
  )
})

test('a chosen order places the column among the current ones', () => {
  const placed = { ...NEW_FIELD, order: '35' }

  const { columns } = previewDefaultColumns(SCHEMA, 'dataset', [placed], I18N)

  assert.deepEqual(
    columns.map((column) => column.title),
    ['Label', 'Comment', 'Date', 'Structure']
  )
})

test('an explicit order does not move the automatic numbering', () => {
  const placed = { ...NEW_FIELD, order: '5' }
  const automatic = { ...NEW_FIELD, source_field: 'Day', api_field: 'day' }

  const { columns } = previewDefaultColumns(
    SCHEMA,
    'dataset',
    [placed, automatic],
    I18N
  )

  assert.deepEqual(
    columns.filter((column) => column.isNew).map((column) => column.order),
    [5, 190]
  )
  assert.equal(columns[0].title, 'Date')
})

test('columns not displayed by default are listed apart', () => {
  const quiet = { ...NEW_FIELD, default_visible: false }

  const { columns, hidden } = previewDefaultColumns(
    SCHEMA,
    'dataset',
    [quiet],
    I18N
  )

  assert.equal(
    columns.some((column) => column.isNew),
    false
  )
  assert.deepEqual(
    hidden.map((column) => column.title),
    ['Date']
  )
})

test('an entity without a declared column starts numbering at ten', () => {
  const { columns } = previewDefaultColumns(
    SCHEMA,
    'dataset_variable',
    [{ ...NEW_FIELD, entity: 'dataset_variable' }],
    I18N
  )

  assert.deepEqual(
    columns.map((column) => column.order),
    [10]
  )
})

test('a title key with a translation is used for the current columns', () => {
  const schema = structuredClone(SCHEMA)
  schema.entities.dataset.extensible[0].ui.column_title = 'some.key'

  const { columns } = previewDefaultColumns(schema, 'dataset', [], {
    t: (key) => `T(${key})`,
    te: (key) => key === 'some.key',
  })

  assert.equal(
    columns.find((column) => column.key === 'comment').title,
    'T(some.key)'
  )
})

test('an ignored column takes no part in the preview or the numbering', () => {
  const ignored = { ...NEW_FIELD, ignore: true }
  const second = { ...NEW_FIELD, source_field: 'Day', api_field: 'day' }

  const { columns, hidden } = previewDefaultColumns(
    SCHEMA,
    'dataset',
    [ignored, second],
    I18N
  )

  assert.deepEqual(
    columns.filter((column) => column.isNew).map((column) => column.title),
    ['Day']
  )
  // The ignored column did not use a number: the API numbers only imported fields.
  assert.equal(columns.at(-1).order, 190)
  assert.deepEqual(hidden, [])
})
