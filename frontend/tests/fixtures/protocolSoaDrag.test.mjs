import { test } from 'node:test'
import assert from 'node:assert/strict'

import {
  CUSTOM_ROW_REF_TYPE,
  activityUidOf,
  buildRowIndex,
  canMove,
  customRowUidOf,
  dropLineRowIn,
  flattenRowIndex,
  isReorderableIn,
  localRowKey,
  moveSubtree,
  ownRowUids,
  resolveDropTargetIn,
  rowDepth,
  rowOrderAfterMove,
  subtreeRangeIn,
  visibilityFlagOf,
} from '../../src/utils/protocolSoaDrag.js'

// The rules for one row set, as the drag plumbing asks them on an index built once
const subtreeRange = (rows, fromIndex) =>
  subtreeRangeIn(buildRowIndex(rows), fromIndex)
const isReorderable = (rows, fromIndex) =>
  isReorderableIn(buildRowIndex(rows), fromIndex)
const resolveDropTarget = (rows, fromIndex, overIndex, after) =>
  resolveDropTargetIn(buildRowIndex(rows), fromIndex, overIndex, after)

/* ----------------------------- fixtures ----------------------------- */

// Procedure | V1 | V2 | V3
const WIDTH = 4

const pad = () =>
  Array.from({ length: WIDTH - 1 }, () => ({ text: '', span: 1 }))

function headerRow(...texts) {
  return { cells: texts.map((text) => ({ text, span: 1, style: 'header2' })) }
}

function soaGroup(termUid, text) {
  return {
    level: 1,
    cells: [
      {
        text,
        span: 1,
        style: 'soaGroup',
        refs: [
          { type: 'StudySoAGroup', uid: `SSG_${termUid}` },
          { type: 'CTTerm', uid: termUid },
        ],
      },
      ...pad(),
    ],
  }
}

/**
 * An activity group row. `selectionUids` models the server merging several StudyActivityGroups into
 * one visual row via `refs.insert(-1, ...)` — the library ref always stays last.
 */
function group(libUid, text, selectionUids = [`SAG_${libUid}`]) {
  return {
    level: 2,
    cells: [
      {
        text,
        span: 1,
        style: 'group',
        refs: [
          ...selectionUids.map((uid) => ({ type: 'StudyActivityGroup', uid })),
          { type: 'ActivityGroup', uid: libUid },
        ],
      },
      ...pad(),
    ],
  }
}

function subGroup(libUid, text, selectionUids = [`SASG_${libUid}`]) {
  return {
    level: 3,
    cells: [
      {
        text,
        span: 1,
        style: 'subGroup',
        refs: [
          ...selectionUids.map((uid) => ({
            type: 'StudyActivitySubGroup',
            uid,
          })),
          { type: 'ActivitySubGroup', uid: libUid },
        ],
      },
      ...pad(),
    ],
  }
}

function activity(uid, text) {
  return {
    level: 4,
    cells: [
      {
        text,
        span: 1,
        style: 'activity',
        refs: [
          { type: 'StudyActivity', uid },
          { type: 'Activity', uid: `A_${uid}` },
        ],
      },
      ...pad(),
    ],
  }
}

/** The `no_study_group` / `no_study_subgroup` placeholders the server emits with `refs: []`. */
function placeholderGroup(text) {
  return {
    level: 2,
    cells: [{ text, span: 1, style: 'group', refs: [] }, ...pad()],
  }
}

const CUSTOM_STYLE = {
  soaGroup: 'soaGroup',
  activityGroup: 'group',
  activitySubgroup: 'subGroup',
}

/** A custom row, tagged with customRowUid, customRowType and customRowActivityUids. */
function customRow(uid, level, type, text, activityUids = []) {
  return {
    cells: [
      {
        text,
        span: 1,
        style: CUSTOM_STYLE[level],
        refs: [{ type: CUSTOM_ROW_REF_TYPE, uid }],
      },
      ...pad(),
    ],
    customRowUid: uid,
    customRowType: type,
    customRowActivityUids: activityUids,
  }
}

function tableOf(...bodyRows) {
  return {
    num_header_rows: 1,
    num_header_cols: 1,
    rows: [headerRow('Procedure', 'V1', 'V2', 'V3'), ...bodyRows],
  }
}

/**
 *  SAFETY
 *    AE Requiring Additional Data
 *      Renal
 *        Acute Kidney Injury
 *      Retina
 *        Diabetic Retinopathy
 *  GENETICS
 *    Physical Examination
 *      Abdomen
 */
function buildTable() {
  return tableOf(
    soaGroup('T_SAFETY', 'SAFETY'),
    group('G_AE', 'AE Requiring Additional Data'),
    subGroup('SG_RENAL', 'Renal'),
    activity('SA_AKI', 'Acute Kidney Injury'),
    subGroup('SG_RETINA', 'Retina'),
    activity('SA_DR', 'Diabetic Retinopathy'),
    soaGroup('T_GENETICS', 'GENETICS'),
    group('G_PE', 'Physical Examination'),
    activity('SA_ABD', 'Abdomen')
  )
}

/* ----------------------------- helpers ----------------------------- */

const bodyOf = (table) => table.rows.slice(table.num_header_rows)
const label = (row) => row.cells[0].text
const labels = (table) => bodyOf(table).map(label)

function indexOfLabel(table, text) {
  return bodyOf(table).findIndex((row) => label(row) === text)
}

function move(table, fromText, toText, position) {
  const body = bodyOf(table)
  return moveSubtree(
    body,
    indexOfLabel(table, fromText),
    indexOfLabel(table, toText),
    position
  ).map(label)
}

/* ------------------------------ depth ------------------------------ */

test('a custom row is recognised by the ref type of its first cell', () => {
  const withRefs = (refs) => ({ cells: [{ text: 'x', style: 'group', refs }] })
  assert.equal(
    customRowUidOf(
      withRefs([{ type: 'StudyProtocolSoaCustomRow', uid: 'CR' }])
    ),
    'CR'
  )
  assert.equal(
    customRowUidOf(withRefs([{ type: 'StudyActivityGroup', uid: 'SAG' }])),
    null
  )
  assert.equal(customRowUidOf(withRefs([])), null)
})

test('the study activity uid of activity rows', () => {
  assert.equal(activityUidOf(activity('SA_1', 'Weight')), 'SA_1')
  assert.equal(activityUidOf(subGroup('SG', 'Renal')), null)
})

test('depth comes from the server level when present', () => {
  assert.equal(rowDepth(soaGroup('T', 'SAFETY')), 1)
  assert.equal(rowDepth(group('G', 'Group')), 2)
  assert.equal(rowDepth(subGroup('SG', 'Subgroup')), 3)
  assert.equal(rowDepth(activity('SA', 'Activity')), 4)
})

test('depth falls back to the cell style for client-built rows', () => {
  const row = customRow('C1', 'activityGroup', 'rollup', 'Panel')
  assert.equal(row.level, undefined)
  assert.equal(rowDepth(row), 2)
})

test('depth is null for an unrecognised row', () => {
  assert.equal(rowDepth({ cells: [{ text: 'What', style: 'nonsense' }] }), null)
  assert.equal(rowDepth(undefined), null)
})

/* ------------------------------- keys ------------------------------- */

test('a custom row keys on its own uid', () => {
  assert.equal(
    localRowKey(customRow('C1', 'activityGroup', 'rollup', 'Panel')),
    'custom:C1'
  )
})

test('an activity keys on its study-selection uid', () => {
  assert.equal(localRowKey(activity('SA_1', 'Antibodies')), 'act:SA_1')
})

test('a soa group keys on its term uid alone, so a rename keeps its place', () => {
  assert.equal(localRowKey(soaGroup('T_SAFETY', 'SAFETY')), 'd1:T_SAFETY')
  assert.equal(
    localRowKey(soaGroup('T_SAFETY', 'SAFETY')),
    localRowKey(soaGroup('T_SAFETY', 'Safety'))
  )
})

test('a group keys on the library uid and name, matching the server grouping key', () => {
  assert.equal(localRowKey(group('G_AE', 'AE Data')), 'd2:G_AE|AE Data')
  assert.equal(localRowKey(subGroup('SG_R', 'Renal')), 'd3:SG_R|Renal')
})

// The regression this module exists to avoid: refs[0] is the first StudyActivityGroup, and the
// server reorders/merges those as activities come and go. Keying on it loses rows on refetch.
test('a merged group row keeps its key when refs[0] changes', () => {
  const before = group('G_AE', 'AE Data', ['SAG_a', 'SAG_b'])
  const after = group('G_AE', 'AE Data', ['SAG_b'])

  assert.notEqual(before.cells[0].refs[0].uid, after.cells[0].refs[0].uid)
  assert.equal(localRowKey(before), localRowKey(after))
})

test('a placeholder row with no refs keys on its label', () => {
  assert.equal(
    localRowKey(placeholderGroup('No study group')),
    'd2:txt:No study group'
  )
})

test('a row with neither refs nor text keys on its position', () => {
  const row = { level: 2, cells: [{ text: '', style: 'group', refs: [] }] }
  assert.equal(localRowKey(row, 3), 'd2:pos:3')
})

test('keys are paths, so the same library group under two soa groups differs', () => {
  const table = tableOf(
    soaGroup('T_A', 'A'),
    group('G_SHARED', 'Shared'),
    activity('SA_1', 'One'),
    soaGroup('T_B', 'B'),
    group('G_SHARED', 'Shared'),
    activity('SA_2', 'Two')
  )
  const keys = buildRowIndex(bodyOf(table)).keys
  assert.notEqual(keys[1], keys[4])
  assert.equal(new Set(keys).size, keys.length)
})

test('duplicate sibling keys are disambiguated rather than colliding', () => {
  const table = tableOf(
    soaGroup('T_A', 'A'),
    placeholderGroup('No study group'),
    placeholderGroup('No study group')
  )
  const keys = buildRowIndex(bodyOf(table)).keys
  assert.equal(new Set(keys).size, keys.length)
})

/* ------------------------------ forest ------------------------------ */

test('the forest nests all four levels', () => {
  const index = buildRowIndex(bodyOf(buildTable()))

  assert.deepEqual(index.roots, [0, 6])
  assert.deepEqual(index.children[0], [1]) // SAFETY -> AE
  assert.deepEqual(index.children[1], [2, 4]) // AE -> Renal, Retina
  assert.deepEqual(index.children[2], [3]) // Renal -> AKI
  assert.deepEqual(index.parents[3], 2)
})

test('the forest tolerates a skipped depth', () => {
  // No activity group: the server removed it as hidden, so the subgroup sits under the soa group.
  const table = tableOf(
    soaGroup('T_A', 'A'),
    subGroup('SG_1', 'Chemistry'),
    activity('SA_1', 'Antibodies')
  )
  const index = buildRowIndex(bodyOf(table))
  assert.deepEqual(index.roots, [0])
  assert.deepEqual(index.children[0], [1])
  assert.deepEqual(index.children[1], [2])
})

test('an activity directly under a soa group parents to it', () => {
  const table = tableOf(soaGroup('T_A', 'A'), activity('SA_1', 'Loose'))
  const index = buildRowIndex(bodyOf(table))
  assert.deepEqual(index.children[0], [1])
})

test('a hidden soa group heading keeps its activity groups and cannot be dragged', () => {
  const hiddenSafety = { ...soaGroup('T_SAFETY', 'SAFETY'), hide: true }
  const table = tableOf(
    soaGroup('T_GENERAL', 'GENERAL'),
    group('G_VITALS', 'Vitals'),
    hiddenSafety,
    group('G_AE', 'AE'),
    activity('SA_2', 'AKI'),
    soaGroup('T_PK', 'PK')
  )
  const body = bodyOf(table)
  const index = buildRowIndex(body)
  // AE stays beneath SAFETY, so it does not move when SAFETY is shown or hidden
  assert.deepEqual(index.parents, [-1, 0, -1, 2, 3, -1])
  assert.equal(isReorderable(body, 2), false)
})

test('merged soa group headings have nothing beneath them', () => {
  const merged = (termUid, text) => ({
    ...soaGroup(termUid, text),
    hide: true,
    merged: true,
  })
  const table = tableOf(
    merged('T_EFFICACY', 'EFFICACY'),
    merged('T_SAFETY', 'SAFETY'),
    group('G_VITALS', 'Vitals'),
    activity('SA_1', 'Pulse'),
    soaGroup('T_GENERAL', 'GENERAL'),
    group('G_AE', 'AE')
  )
  const index = buildRowIndex(bodyOf(table))
  // The merged rows are top-level, beneath none of the merged SoA groups
  assert.deepEqual(index.parents, [-1, -1, -1, 2, -1, 4])
})

test('the merged rows stay top-level after a soa group taken out of them', () => {
  const table = tableOf(
    { ...soaGroup('T_SAFETY', 'SAFETY'), hide: true, merged: true },
    soaGroup('T_EFFICACY', 'EFFICACY'),
    group('G_VITALS', 'Vitals'),
    activity('SA_1', 'Pulse'),
    { ...group('G_VITALS', 'Vitals', ['SAG_2']), mergedGroup: true },
    activity('SA_2', 'Blood Pressure')
  )
  const index = buildRowIndex(bodyOf(table))
  // The second Vitals, of the merged rows, is not beneath EFFICACY
  assert.deepEqual(index.parents, [-1, -1, 1, 2, -1, 4])
})

test('a hidden subgroup keeps the activities beneath it', () => {
  const hiddenRenal = { ...subGroup('SG_RENAL', 'Renal'), hide: true }
  const table = tableOf(
    group('G_AE', 'AE'),
    hiddenRenal,
    activity('SA_1', 'AKI')
  )
  const body = bodyOf(table)
  const index = buildRowIndex(body)
  assert.deepEqual(index.parents, [-1, 0, 1])
  // Hidden rows cannot be dragged, they move with their parent
  assert.equal(isReorderable(body, 1), false)
})

test('a rollup custom row is a leaf, so it cannot adopt the row after it', () => {
  const table = tableOf(
    customRow('C1', 'activityGroup', 'rollup', 'Group Rollup'),
    customRow('C2', 'activitySubgroup', 'rollup', 'Subgroup Rollup')
  )
  const index = buildRowIndex(bodyOf(table))
  assert.deepEqual(index.roots, [0, 1])
  assert.deepEqual(index.children[0], [])
})

test('a custom_group row keeps its listed activities as children', () => {
  const table = tableOf(
    customRow('C1', 'activityGroup', 'custom_group', 'My Interventions', [
      'SA_1',
      'SA_2',
    ]),
    activity('SA_1', 'Antibodies'),
    activity('SA_2', 'Drug Level')
  )
  const index = buildRowIndex(bodyOf(table))
  assert.deepEqual(index.roots, [0])
  assert.deepEqual(index.children[0], [1, 2])
})

test('custom rows stay top-level even next to deeper real rows', () => {
  const table = tableOf(
    customRow('C1', 'activityGroup', 'custom_group', 'Mine', ['SA_1']),
    activity('SA_1', 'One'),
    customRow('C2', 'activitySubgroup', 'rollup', 'Also Mine'),
    soaGroup('T_A', 'A')
  )
  const index = buildRowIndex(bodyOf(table))
  assert.deepEqual(index.roots, [0, 2, 3])
})

test('an unrecognised row is a leaf and does not swallow what follows', () => {
  const table = tableOf(
    soaGroup('T_A', 'A'),
    { cells: [{ text: 'Mystery', style: 'nonsense' }, ...pad()] },
    activity('SA_1', 'One')
  )
  const index = buildRowIndex(bodyOf(table))
  assert.deepEqual(index.children[1], [])
  assert.deepEqual(index.children[0], [1, 2])
})

test('flatten round-trips the same row objects by reference', () => {
  const body = bodyOf(buildTable())
  const flat = flattenRowIndex(buildRowIndex(body))
  assert.equal(flat.length, body.length)
  flat.forEach((row, i) => assert.equal(row, body[i]))
})

/* --------------------------- subtree range --------------------------- */

test('subtreeRange covers a whole soa group', () => {
  const table = buildTable()
  assert.deepEqual(
    subtreeRange(bodyOf(table), indexOfLabel(table, 'SAFETY')),
    [0, 6]
  )
})

test('subtreeRange of a leaf is just the row', () => {
  const table = buildTable()
  const i = indexOfLabel(table, 'Acute Kidney Injury')
  assert.deepEqual(subtreeRange(bodyOf(table), i), [i, i + 1])
})

test('subtreeRange of a rollup is just the row', () => {
  const table = tableOf(
    customRow('C1', 'activityGroup', 'rollup', 'Panel'),
    soaGroup('T_A', 'A')
  )
  assert.deepEqual(subtreeRange(bodyOf(table), 0), [0, 1])
})

test('subtreeRange handles the last row', () => {
  const table = buildTable()
  const body = bodyOf(table)
  assert.deepEqual(subtreeRange(body, body.length - 1), [
    body.length - 1,
    body.length,
  ])
})

/* ---------------------------- reorderability ---------------------------- */

test('an only child has nowhere to go', () => {
  const table = buildTable()
  const body = bodyOf(table)
  // AE Requiring Additional Data is SAFETY's only child.
  assert.equal(
    isReorderable(body, indexOfLabel(table, 'AE Requiring Additional Data')),
    false
  )
  // The two soa groups can trade places.
  assert.equal(isReorderable(body, indexOfLabel(table, 'SAFETY')), true)
  // Renal and Retina are siblings.
  assert.equal(isReorderable(body, indexOfLabel(table, 'Renal')), true)
})

/* ------------------------------- moving ------------------------------- */

test('moving a soa group carries its whole subtree', () => {
  const table = buildTable()
  assert.deepEqual(move(table, 'SAFETY', 'GENETICS', 'after'), [
    'GENETICS',
    'Physical Examination',
    'Abdomen',
    'SAFETY',
    'AE Requiring Additional Data',
    'Renal',
    'Acute Kidney Injury',
    'Retina',
    'Diabetic Retinopathy',
  ])
})

test('moving a subgroup up carries its activity', () => {
  const table = buildTable()
  assert.deepEqual(move(table, 'Retina', 'Renal', 'before'), [
    'SAFETY',
    'AE Requiring Additional Data',
    'Retina',
    'Diabetic Retinopathy',
    'Renal',
    'Acute Kidney Injury',
    'GENETICS',
    'Physical Examination',
    'Abdomen',
  ])
})

test('moving a block downwards lands it in the right place, not past the end', () => {
  // The classic off-by-(N-1): a naive splice against the pre-removal index overshoots by the block
  // size on every downward move.
  const table = tableOf(
    soaGroup('T_A', 'A'),
    activity('SA_1', 'A1'),
    activity('SA_2', 'A2'),
    soaGroup('T_B', 'B'),
    soaGroup('T_C', 'C')
  )
  assert.deepEqual(move(table, 'A', 'B', 'after'), ['B', 'A', 'A1', 'A2', 'C'])
})

test('moving to the same place is a no-op', () => {
  const table = buildTable()
  assert.deepEqual(move(table, 'Renal', 'Retina', 'before'), labels(table))
})

test('a move across parents is rejected', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const from = indexOfLabel(table, 'Acute Kidney Injury') // under Renal
  const to = indexOfLabel(table, 'Diabetic Retinopathy') // under Retina
  assert.equal(canMove(body, from, to), false)
  assert.deepEqual(
    moveSubtree(body, from, to, 'before').map(label),
    labels(table)
  )
})

test('moveSubtree does not mutate its input', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const before = body.map(label)
  moveSubtree(
    body,
    indexOfLabel(table, 'SAFETY'),
    indexOfLabel(table, 'GENETICS'),
    'after'
  )
  assert.deepEqual(body.map(label), before)
})

/* --------------------------- drop resolution --------------------------- */

test('hovering inside the dragged subtree is not a drop target', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const from = indexOfLabel(table, 'SAFETY')
  assert.equal(
    resolveDropTarget(body, from, indexOfLabel(table, 'Renal'), false),
    null
  )
})

test('hovering a sibling block resolves to that block', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const from = indexOfLabel(table, 'SAFETY')
  // Deep inside the GENETICS block, which is SAFETY's sibling.
  assert.deepEqual(
    resolveDropTarget(body, from, indexOfLabel(table, 'Abdomen'), true),
    { toIndex: indexOfLabel(table, 'GENETICS'), position: 'after' }
  )
})

test('without a side, a block dragged down goes after the sibling hovered, one dragged up before it', () => {
  const table = buildTable()
  const body = bodyOf(table)
  // Two siblings, so moving one past the other is the only move there is
  const [upper, lower] = ['SAFETY', 'GENETICS']
    .map((label) => indexOfLabel(table, label))
    .sort((a, b) => a - b)

  // Whichever row of the lower block is hovered, the line goes below the block, not above it
  for (const over of [lower, lower + 1]) {
    assert.deepEqual(resolveDropTarget(body, upper, over), {
      toIndex: lower,
      position: 'after',
    })
  }
  assert.deepEqual(resolveDropTarget(body, lower, upper), {
    toIndex: upper,
    position: 'before',
  })
})

test('a side given explicitly wins over the direction of the drag', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const [upper, lower] = ['SAFETY', 'GENETICS']
    .map((label) => indexOfLabel(table, label))
    .sort((a, b) => a - b)

  assert.deepEqual(resolveDropTarget(body, upper, lower, false), {
    toIndex: lower,
    position: 'before',
  })
  assert.deepEqual(resolveDropTarget(body, lower, upper, true), {
    toIndex: upper,
    position: 'after',
  })
})

test('the line after a block goes on its last row shown, not on a hidden one', () => {
  const rows = [
    group('G1', 'One'),
    activity('A1', 'a1'),
    group('G2', 'Two'),
    activity('A2', 'a2'),
    { ...activity('A3', 'a3'), hide: true },
  ]
  const index = buildRowIndex(rows)
  // Two ends with a hidden row, which paints nothing
  assert.equal(dropLineRowIn(index, 2, 'after'), 3)
  // Nothing hidden: the last row of the block
  assert.equal(dropLineRowIn(index, 0, 'after'), 1)
})

test('the line before a block goes on its first row shown', () => {
  const rows = [
    group('G1', 'One'),
    { ...group('G2', 'Two'), hide: true },
    activity('A2', 'a2'),
  ]
  const index = buildRowIndex(rows)
  assert.equal(dropLineRowIn(index, 1, 'before'), 2)
  assert.equal(dropLineRowIn(index, 0, 'before'), 0)
})

test('with every row of a block hidden, the line falls back to the edge row', () => {
  const rows = [
    group('G1', 'One'),
    { ...group('G2', 'Two'), hide: true },
    { ...activity('A2', 'a2'), hide: true },
  ]
  const index = buildRowIndex(rows)
  assert.equal(dropLineRowIn(index, 1, 'after'), 2)
  assert.equal(dropLineRowIn(index, 1, 'before'), 1)
})

test('hovering outside every sibling block snaps to the nearest end', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const from = indexOfLabel(table, 'Retina')
  // The parent's own heading row sits above both siblings.
  assert.deepEqual(
    resolveDropTarget(
      body,
      from,
      indexOfLabel(table, 'AE Requiring Additional Data'),
      false
    ),
    { toIndex: indexOfLabel(table, 'Renal'), position: 'before' }
  )
  // A row under an entirely different soa group, below both siblings.
  assert.deepEqual(
    resolveDropTarget(body, from, indexOfLabel(table, 'Abdomen'), false),
    { toIndex: indexOfLabel(table, 'Retina'), position: 'after' }
  )
})

test('an only child resolves to no target at all', () => {
  const table = buildTable()
  const body = bodyOf(table)
  const from = indexOfLabel(table, 'AE Requiring Additional Data')
  assert.equal(
    resolveDropTarget(body, from, indexOfLabel(table, 'GENETICS'), true),
    null
  )
})

/* ---------------------------- row order ---------------------------- */

/**
 *  SAFETY
 *    AE
 *      AKI
 *      Retinopathy
 *  [Custom]
 *    Linked 1
 *    Linked 2
 *  GENETICS
 *    Abdomen
 */
function buildOrderTable() {
  return [
    soaGroup('T_SAFETY', 'SAFETY'),
    group('G_AE', 'AE'),
    activity('SA_AKI', 'AKI'),
    activity('SA_DR', 'Retinopathy'),
    customRow('CR_1', 'soaGroup', 'custom_group', 'Custom', ['SA_X', 'SA_Y']),
    activity('SA_X', 'Linked 1'),
    activity('SA_Y', 'Linked 2'),
    soaGroup('T_GENETICS', 'GENETICS'),
    activity('SA_ABD', 'Abdomen'),
  ]
}

function orderAfter(fromText, toText, position) {
  const body = buildOrderTable()
  const keys = buildRowIndex(body).keys
  const at = (text) => keys[body.findIndex((row) => label(row) === text)]
  return rowOrderAfterMove(body, at(fromText), at(toText), position)
}

/** The row order of the rows with these labels, in this order. */
function orderOf(...labels) {
  const body = buildOrderTable()
  return labels.flatMap((text) =>
    ownRowUids(body.find((row) => label(row) === text))
  )
}

test('the row order lists every row, top to bottom, after the move', () => {
  assert.deepEqual(
    orderAfter('Retinopathy', 'AKI', 'before'),
    orderOf(
      'SAFETY',
      'AE',
      'Retinopathy',
      'AKI',
      'Custom',
      'Linked 1',
      'Linked 2',
      'GENETICS',
      'Abdomen'
    )
  )
})

test('a custom row moves among the top-level rows, with its activities', () => {
  assert.deepEqual(
    orderAfter('Custom', 'GENETICS', 'after'),
    orderOf(
      'SAFETY',
      'AE',
      'AKI',
      'Retinopathy',
      'GENETICS',
      'Abdomen',
      'Custom',
      'Linked 1',
      'Linked 2'
    )
  )
})

test('activities beneath a custom row are reordered too', () => {
  assert.deepEqual(
    orderAfter('Linked 2', 'Linked 1', 'before'),
    orderOf(
      'SAFETY',
      'AE',
      'AKI',
      'Retinopathy',
      'Custom',
      'Linked 2',
      'Linked 1',
      'GENETICS',
      'Abdomen'
    )
  )
})

test('a move that changes nothing, or crosses parents, saves no order', () => {
  assert.equal(orderAfter('AKI', 'Retinopathy', 'before'), null)
  assert.equal(orderAfter('AKI', 'Abdomen', 'before'), null)
})

/* --------------------------- visibility ---------------------------- */

test('a row is shown or hidden by the flag of its study selection type', () => {
  assert.deepEqual(visibilityFlagOf(soaGroup('T_SAFETY', 'SAFETY')), {
    type: 'StudySoAGroup',
    field: 'show_soa_group_in_protocol_flowchart',
    uids: ['SSG_T_SAFETY'],
  })
  assert.deepEqual(visibilityFlagOf(subGroup('SG_RENAL', 'Renal')), {
    type: 'StudyActivitySubGroup',
    field: 'show_activity_subgroup_in_protocol_flowchart',
    uids: ['SASG_SG_RENAL'],
  })
  assert.deepEqual(visibilityFlagOf(activity('SA_1', 'AKI')), {
    type: 'StudyActivity',
    field: 'show_activity_in_protocol_flowchart',
    uids: ['SA_1'],
  })
})

test('a merged row is shown or hidden by all its study selections', () => {
  assert.deepEqual(visibilityFlagOf(group('G_AE', 'AE', ['SAG_1', 'SAG_2'])), {
    type: 'StudyActivityGroup',
    field: 'show_activity_group_in_protocol_flowchart',
    uids: ['SAG_1', 'SAG_2'],
  })
  // A selection referenced twice by a merged row is updated once
  assert.deepEqual(
    visibilityFlagOf(group('G_AE', 'AE', ['SAG_1', 'SAG_2', 'SAG_2'])).uids,
    ['SAG_1', 'SAG_2']
  )
})

test('custom rows and placeholders cannot be hidden', () => {
  assert.equal(
    visibilityFlagOf(customRow('CR_1', 'soaGroup', 'rollup', 'Custom')),
    null
  )
  assert.equal(visibilityFlagOf(placeholderGroup('(not selected)')), null)
})

test('the row order lists the uids of all study selections of a merged row', () => {
  assert.deepEqual(ownRowUids(group('G_AE', 'AE', ['SAG_1', 'SAG_2'])), [
    'SAG_1',
    'SAG_2',
  ])
  assert.deepEqual(ownRowUids(activity('SA_1', 'AKI')), ['SA_1'])
  assert.deepEqual(ownRowUids(placeholderGroup('(not selected)')), [])
})

test('only the listed activities are beneath a custom group row', () => {
  const index = buildRowIndex([
    customRow('CR_1', 'soaGroup', 'custom_group', 'Custom', ['SA_X']),
    activity('SA_X', 'Linked'),
    group('G_PE', 'Physical Examination'),
    activity('SA_ABD', 'Abdomen'),
  ])
  assert.deepEqual(index.parents, [-1, 0, -1, 2])
})

test('an activity after a custom group is not beneath it unless it is one of its own', () => {
  // Abdomen's group and subgroup headings are not shown in the protocol
  const index = buildRowIndex([
    customRow('CR_1', 'soaGroup', 'custom_group', 'Custom', ['SA_X']),
    activity('SA_X', 'Linked'),
    activity('SA_ABD', 'Abdomen'),
  ])
  assert.deepEqual(index.parents, [-1, 0, -1])
})
