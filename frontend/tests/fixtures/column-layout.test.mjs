import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  applyColumnOrder,
  isReorderable,
  mergeLayoutForSave,
  normalizeLayoutEntry,
  resolveColumnOrder,
  resolveVisibleKeys,
} from '../../src/stores/column-layout.js'

const headers = ['name', 'status', 'note']

test('a table with no saved layout shows its defaults', () => {
  assert.deepEqual(resolveVisibleKeys(undefined, headers, ['name', 'status']), [
    'name',
    'status',
  ])
})

test('a column added after the last save is switched on', () => {
  const layout = {
    visible: ['name', 'status', 'note'],
    known: ['name', 'status', 'note'],
  }
  assert.deepEqual(resolveVisibleKeys(layout, [...headers, 'owner'], []), [
    'name',
    'status',
    'note',
    'owner',
  ])
})

test('a column the user switched off stays off when another column is added', () => {
  const layout = {
    visible: ['name'],
    known: ['name', 'status', 'note'],
  }
  assert.deepEqual(
    resolveVisibleKeys(layout, [...headers, 'owner'], [...headers, 'owner']),
    ['name', 'owner']
  )
})

test('a new column that is off by default stays off', () => {
  const layout = {
    visible: ['name', 'status'],
    known: ['name', 'status'],
  }
  assert.deepEqual(
    resolveVisibleKeys(layout, [...headers, 'internal'], ['name', 'status']),
    ['name', 'status']
  )
})

test('a legacy list with no known-set turns on columns it does not mention', () => {
  const layout = normalizeLayoutEntry(['name', 'status'])
  assert.equal(layout.known, null)
  assert.deepEqual(resolveVisibleKeys(layout, headers, headers), headers)
})

test('normalize keeps an already recorded known-set', () => {
  const layout = normalizeLayoutEntry({
    visible: ['name'],
    known: ['name', 'status'],
  })
  assert.deepEqual(layout, {
    visible: ['name'],
    known: ['name', 'status'],
  })
})

test('renamed header keys collapse to the defaults instead of an empty table', () => {
  const layout = { visible: ['a', 'b'], known: ['a', 'b'] }
  assert.deepEqual(resolveVisibleKeys(layout, ['c', 'd'], []), ['c', 'd'])
})

test('defaults that share no key with the headers show every header', () => {
  const layout = { visible: ['a'], known: ['a'] }
  assert.deepEqual(resolveVisibleKeys(layout, ['c', 'd'], ['x']), ['c', 'd'])
  assert.deepEqual(resolveVisibleKeys(undefined, ['c', 'd'], ['x']), ['c', 'd'])
})

test('a layout with nothing visible falls back to the defaults', () => {
  const layout = { visible: [], known: headers }
  assert.deepEqual(resolveVisibleKeys(layout, headers, ['name']), ['name'])
})

test('an empty known-set treats every default-on column as unseen', () => {
  const layout = { visible: ['name'], known: [] }
  assert.deepEqual(resolveVisibleKeys(layout, headers, headers), headers)
})

test('visible columns follow header order, not saved order', () => {
  const layout = { visible: ['note', 'name'], known: headers }
  assert.deepEqual(resolveVisibleKeys(layout, headers, headers), [
    'name',
    'note',
  ])
})

test('normalize converts a legacy array of header objects to keys', () => {
  assert.deepEqual(normalizeLayoutEntry([{ key: 'name' }, { key: 'status' }]), {
    visible: ['name', 'status'],
    known: null,
  })
})

test('normalize drops non-string entries in both formats', () => {
  assert.deepEqual(
    normalizeLayoutEntry(['a', null, 3, { foo: 1 }, { key: 'b' }]).visible,
    ['a', 'b']
  )
  assert.deepEqual(
    normalizeLayoutEntry({ visible: ['a', null, 3], known: ['a', {}, 'b'] }),
    { visible: ['a'], known: ['a', 'b'] }
  )
})

test('normalize turns unusable values into an empty layout', () => {
  const empty = { visible: [], known: null }
  for (const value of [undefined, null, 'x', 5, {}, { visible: 'a' }]) {
    assert.deepEqual(normalizeLayoutEntry(value), empty)
  }
})

test('save with no previous entry records the current headers as known', () => {
  assert.deepEqual(mergeLayoutForSave(undefined, ['name'], headers), {
    visible: ['name'],
    known: headers,
  })
})

test('save keeps what the previous entry knew about when headers shrink', () => {
  const previous = { visible: ['name', 'status'], known: headers }
  assert.deepEqual(mergeLayoutForSave(previous, ['name'], ['name']), {
    visible: ['name', 'status'],
    known: headers,
  })
})

test('save does not carry over a column the user hid among current headers', () => {
  const previous = { visible: ['name', 'status'], known: headers }
  assert.deepEqual(mergeLayoutForSave(previous, ['name'], headers), {
    visible: ['name'],
    known: headers,
  })
})

test('a hidden column stays hidden after an edit-mode header swap and reload', () => {
  const normal = ['name', 'status', 'note']
  const edit = ['name', 'action']
  let stored = mergeLayoutForSave(undefined, ['name', 'note'], normal)
  stored = mergeLayoutForSave(stored, ['name', 'action'], edit)
  assert.deepEqual(resolveVisibleKeys(stored, normal, normal), ['name', 'note'])
})

test('save upgrades a legacy array entry', () => {
  assert.deepEqual(
    mergeLayoutForSave(['name', 'gone'], ['name', 'status'], headers),
    {
      visible: ['name', 'status', 'gone'],
      known: ['name', 'gone', 'status', 'note'],
    }
  )
})

test('column order falls back to the header order when nothing was saved', () => {
  assert.deepEqual(resolveColumnOrder(undefined, headers), headers)
  assert.deepEqual(resolveColumnOrder([], headers), headers)
})

test('column order follows the saved order and drops keys the table lost', () => {
  assert.deepEqual(resolveColumnOrder(['note', 'gone', 'name'], headers), [
    'note',
    'name',
    'status',
  ])
})

test('a column added after the order was saved lands after its predecessor', () => {
  assert.deepEqual(
    resolveColumnOrder(
      ['note', 'name', 'status'],
      ['name', 'owner', 'status', 'note']
    ),
    ['note', 'name', 'owner', 'status']
  )
  assert.deepEqual(
    resolveColumnOrder(['note', 'name'], ['owner', 'name', 'note']),
    ['owner', 'note', 'name']
  )
})

test('applying an order moves reorderable headers and pins the others', () => {
  const pinned = [
    { key: 'actions', title: '' },
    { key: 'name', title: 'Name', fixed: true },
    { key: 'status', title: 'Status' },
    { key: 'note', title: 'Note' },
    { key: 'owner', title: 'Owner' },
  ]
  const result = applyColumnOrder(pinned, ['owner', 'name', 'note', 'status'])
  assert.deepEqual(
    result.map((header) => header.key),
    ['actions', 'name', 'owner', 'note', 'status']
  )
  assert.equal(result[0], pinned[0])
  assert.equal(result[2], pinned[4])
})

test('a titled actions column keeps its slot, as the table pins it', () => {
  const titled = [
    { key: 'name', title: 'Name' },
    { key: 'status', title: 'Status' },
    { key: 'actions', title: 'Actions' },
  ]
  assert.equal(isReorderable(titled[2]), false)
  const result = applyColumnOrder(titled, ['actions', 'status', 'name'])
  assert.deepEqual(
    result.map((header) => header.key),
    ['status', 'name', 'actions']
  )
})

test('applying no order leaves the headers untouched', () => {
  const list = [{ key: 'a', title: 'A' }]
  assert.equal(applyColumnOrder(list, null), list)
  assert.equal(applyColumnOrder(list, []), list)
})

test('normalize keeps a recorded order and drops invalid or repeated keys', () => {
  assert.deepEqual(
    normalizeLayoutEntry({
      visible: ['a'],
      known: ['a'],
      order: ['b', 'a', 'b', 3, null],
    }),
    { visible: ['a'], known: ['a'], order: ['b', 'a'] }
  )
})

test('save records the order the user chose', () => {
  assert.deepEqual(
    mergeLayoutForSave(undefined, ['note', 'name'], headers, [
      'note',
      'status',
      'name',
    ]),
    {
      visible: ['note', 'name'],
      known: headers,
      order: ['note', 'status', 'name'],
    }
  )
})

test('save without an order keeps the one saved earlier', () => {
  const previous = { visible: headers, known: headers, order: ['note', 'name'] }
  assert.deepEqual(mergeLayoutForSave(previous, headers, headers).order, [
    'note',
    'name',
  ])
})

test('save leaves the order out for a user who never reordered', () => {
  assert.equal(
    'order' in mergeLayoutForSave(undefined, headers, headers),
    false
  )
})

test('an order survives an edit-mode header swap and reload', () => {
  const normal = ['name', 'status', 'note']
  const edit = ['name', 'action']
  let stored = mergeLayoutForSave(undefined, normal, normal, [
    'note',
    'status',
    'name',
  ])
  stored = mergeLayoutForSave(
    stored,
    edit,
    edit,
    resolveColumnOrder(stored.order, edit)
  )
  assert.deepEqual(resolveColumnOrder(stored.order, normal), [
    'note',
    'status',
    'name',
  ])
})

test('reordering a header set with a new key leaves the other set as it was', () => {
  const first = ['a', 'b', 'c']
  const second = ['a', 'x']
  let stored = mergeLayoutForSave(undefined, first, first, first)

  stored = mergeLayoutForSave(stored, second, second, ['x', 'a'])
  assert.deepEqual(resolveColumnOrder(stored.order, first), ['a', 'b', 'c'])
  assert.deepEqual(resolveColumnOrder(stored.order, second), ['x', 'a'])

  stored = mergeLayoutForSave(stored, second, second, ['a', 'x'])
  assert.deepEqual(resolveColumnOrder(stored.order, first), ['a', 'b', 'c'])
  assert.deepEqual(resolveColumnOrder(stored.order, second), ['a', 'x'])
})

test('a reordered header set still moves the keys it shares with the other set', () => {
  const first = ['a', 'b', 'c']
  const second = ['a', 'c', 'x']
  let stored = mergeLayoutForSave(undefined, first, first, first)

  stored = mergeLayoutForSave(stored, second, second, ['x', 'c', 'a'])
  assert.deepEqual(resolveColumnOrder(stored.order, second), ['x', 'c', 'a'])
  assert.deepEqual(resolveColumnOrder(stored.order, first), ['c', 'b', 'a'])
})
