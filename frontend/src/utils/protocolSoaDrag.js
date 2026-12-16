/**
 * Drag-and-drop reordering of the Protocol SoA table.
 *
 * The user drags a row — together with everything nested beneath it — to a new position among its
 * siblings. Nothing is stored client-side: rowOrderAfterMove turns a drop into the Protocol SoA
 * row order saved to the API, separate from the `order` the DETAILED SoA reads, and the table is
 * refetched. The API applies it (StudyFlowchartService.apply_row_order in
 * api/clinical_mdr_api/services/studies/study_flowchart.py).
 *
 * Two rules shape everything below:
 *
 *   SUBTREE      a row and its descendants move as one block, so the hierarchy is never rearranged,
 *                only resequenced.
 *   SIBLING-ONLY a block may only land between two of its own siblings, or at either end of its
 *                parent's child list. Re-parenting is not expressible, as the server only sorts
 *                rows among their siblings.
 *
 * soaRowDrag.js does the event plumbing on top of this module. It is free of Vue, DOM, axios and
 * `@/` alias imports, so it can be unit tested under `node --test`.
 */

/** Ref type of the first cell of a custom row, see PROTOCOL_SOA_CUSTOM_ROW_REF_TYPE in the API. */
export const CUSTOM_ROW_REF_TYPE = 'StudyProtocolSoaCustomRow'

/**
 * Cell style -> nesting depth, mirroring TableRow.level on the server.
 *
 * `subGroupLabTable` is styled as a subgroup but the server reports level 4; `activityInstance`
 * only appears in the operational layout. Both are listed so a caller that widens its layout gate
 * cannot silently mis-nest them.
 */
const DEPTH_BY_STYLE = {
  soaGroup: 1,
  group: 2,
  subGroup: 3,
  activity: 4,
  activityPlaceholder: 4,
  activityPlaceholderSubmitted: 4,
  subGroupLabTable: 4,
  activityInstance: 5,
}

function rowStyle(row) {
  return row?.cells?.[0]?.style
}

/**
 * Nesting depth of a body row, or null when it cannot be determined.
 *
 * The server sets TableRow.level on every row it builds, and `response_model_exclude_none` keeps
 * it, so prefer it and fall back to the style.
 */
export function rowDepth(row) {
  if (Number.isInteger(row?.level)) return row.level
  return DEPTH_BY_STYLE[rowStyle(row)] ?? null
}

/** The StudyActivity uid a body row represents, or null for headings. */
export function activityUidOf(row) {
  const ref = row?.cells?.[0]?.refs?.find((r) => r.type === 'StudyActivity')
  return ref ? ref.uid : null
}

/** The custom row uid a body row represents, or null for library rows. */
export function customRowUidOf(row) {
  const ref = row?.cells?.[0]?.refs?.[0]
  return ref?.type === CUSTOM_ROW_REF_TYPE ? ref.uid : null
}

/** Parent key standing in for "no parent", i.e. the top level of the table body. */
export const ROOT_KEY = '#root'

/**
 * The library-level ref type identifying a heading row, per depth.
 *
 * NOT the Study* ref, and this matters. When several study-selections collapse into one visual
 * group or subgroup row the server merges their uids into the same cell with `refs.insert(-1, ...)`
 * (see _get_activity_rows in api/clinical_mdr_api/services/studies/study_flowchart.py), so
 * `refs[0]` is whichever selection happened to come first in the activity iteration order — it
 * changes when an activity inside the group is added, removed or reordered, for a row the user sees
 * as unchanged. The library uid is stable, and it is what the server itself groups by.
 */
const LIBRARY_REF_TYPE_BY_DEPTH = {
  1: 'CTTerm',
  2: 'ActivityGroup',
  3: 'ActivitySubGroup',
}

/** Leaf rows carry exactly one study-selection, so its uid is both stable and unique. */
const SELECTION_REF_TYPES = ['StudyActivity', 'StudyActivityInstance']

function firstCell(row) {
  return row?.cells?.[0]
}

function refUidOfType(cell, type) {
  const ref = cell?.refs?.find((candidate) => candidate.type === type)
  return ref ? ref.uid : null
}

/**
 * A row's key within its parent. Must be stable across a refetch and unique among siblings.
 *
 * Resolution order:
 *   1. a custom row -> its own uid
 *   2. depth >= 4 -> the study-selection uid
 *   3. depth 1..3 -> the library uid, plus the row text for depths 2 and 3 because the server's
 *      grouping key is the (uid, name) tuple there
 *   4. no usable ref — the `no_study_group` / `no_study_subgroup` placeholders, whose cells carry
 *      `refs: []` -> the row text, which the server dedups so it is unique among siblings. The
 *      text is localized, so switching UI language forgets these rows' position; positional keys
 *      would be worse.
 *   5. nothing at all -> the position among siblings. Deliberately unstable, so a bug reads as
 *      "order forgotten" rather than "order scrambled".
 *
 * @param {object} row a body row
 * @param {number} positionAmongSiblings only used by rule 5
 */
export function localRowKey(row, positionAmongSiblings = 0) {
  if (row?.customRowUid) return `custom:${row.customRowUid}`

  const cell = firstCell(row)
  const depth = rowDepth(row)
  const text = String(cell?.text ?? '')

  if (depth !== null && depth >= 4) {
    for (const type of SELECTION_REF_TYPES) {
      const uid = refUidOfType(cell, type)
      if (uid) return `act:${uid}`
    }
  } else if (depth !== null) {
    const uid = refUidOfType(cell, LIBRARY_REF_TYPE_BY_DEPTH[depth])
    // The soa group's term uid is the whole grouping key; deeper levels key on (uid, name).
    if (uid) return depth === 1 ? `d1:${uid}` : `d${depth}:${uid}|${text}`
  }

  if (text) return `d${depth ?? 0}:txt:${text}`
  return `d${depth ?? 0}:pos:${positionAmongSiblings}`
}

/**
 * Structure of a flat body-row array.
 *
 * The parent of a row is the nearest preceding row of smaller depth, which tolerates skipped
 * depths — and depths ARE skipped here, because the server strips hidden rows from the protocol
 * layout, so an activity can sit directly under a soa group. A row of unknown depth is a leaf, so
 * it does not swallow the rows that follow it.
 *
 * A custom row (tagged with customRowUid) is a top-level row. Beneath a `custom_group` one are
 * the rows of its activities (customRowActivityUids) that follow it, and nothing beneath a
 * `rollup` one, which has folded its activities into itself. The heading of a merged SoA group is a
 * top-level row with nothing beneath it, the activity groups of the merged rows (mergedGroup) are
 * top-level rows, and hidden rows keep the rows beneath them. This is how the API reads the table
 * (StudyFlowchartService._parent_indexes).
 *
 * @returns {{rows: Array, depths: Array<number|null>, parents: number[],
 *            children: number[][], roots: number[], keys: string[],
 *            keyToIndex: Map<string, number>}}
 *          `parents[i]` is -1 for a top-level row. All indexes are into `rows`.
 */
export function buildRowIndex(bodyRows) {
  const rows = Array.isArray(bodyRows) ? bodyRows : []
  const depths = rows.map(rowDepth)
  const parents = new Array(rows.length).fill(-1)
  const children = rows.map(() => [])
  const roots = []
  const open = [] // indexes of the containers currently open, deepest last
  let members = null // activities of the custom group the rows that follow may belong to

  rows.forEach((row, i) => {
    const depth = depths[i]
    let parent = -1

    if (row?.merged) {
      // The hidden heading of a merged SoA group: nothing is beneath it, the rows that follow
      // are merged across the merged SoA groups
    } else if (row?.customRowUid) {
      open.length = 0
      members =
        row.customRowType === 'custom_group'
          ? new Set(row.customRowActivityUids ?? [])
          : null
      if (members?.size) open.push(i)
      else members = null
    } else if (members?.has(activityUidOf(row))) {
      parent = open[0]
    } else {
      // An activity group of the merged rows is top-level, even after a SoA group taken out
      if (members || row?.mergedGroup) {
        members = null
        open.length = 0
      }
      if (depth !== null) {
        while (open.length && depths[open[open.length - 1]] >= depth) open.pop()
      }
      parent = open.length ? open[open.length - 1] : -1
      if (depth !== null) open.push(i)
    }

    parents[i] = parent
    if (parent === -1) roots.push(i)
    else children[parent].push(i)
  })

  // Keys are paths, so they have to be assigned parent-first.
  const keys = new Array(rows.length)
  const keyToIndex = new Map()

  const assign = (index, parentKey, positionAmongSiblings) => {
    const local = localRowKey(rows[index], positionAmongSiblings)
    let key = `${parentKey}>${local}`
    // A duplicate key would silently collapse two rows into one slot of the stored order.
    for (let attempt = 2; keyToIndex.has(key); attempt += 1) {
      key = `${parentKey}>${local}#${attempt}`
    }
    keys[index] = key
    keyToIndex.set(key, index)
    children[index].forEach((child, position) => assign(child, key, position))
  }

  roots.forEach((root, position) => assign(root, ROOT_KEY, position))

  return { rows, depths, parents, children, roots, keys, keyToIndex }
}

/** Depth-first flatten, optionally with a reordered child/root structure. */
export function flattenRowIndex(index, overrides = {}) {
  const roots = overrides.roots || index.roots
  const children = overrides.children || index.children
  const out = []
  const walk = (i) => {
    out.push(index.rows[i])
    for (const child of children[i]) walk(child)
  }
  roots.forEach(walk)
  return out
}

/** The parent key of a row, as used in the stored document. */
export function parentKeyOf(index, i) {
  const parent = index.parents[i]
  return parent === -1 ? ROOT_KEY : index.keys[parent]
}

/** The sibling set a row belongs to, as body-row indexes in display order. */
export function siblingsOf(index, i) {
  const parent = index.parents[i]
  return parent === -1 ? index.roots : index.children[parent]
}

/**
 * The half-open range of body-row indexes a row's subtree occupies. Valid because the input array
 * is itself in depth-first order.
 *
 * The *In variants below take a prebuilt index. Building one is O(rows), which is nothing on its
 * own, but the drag hot path asks these questions once per row per pointer move — so the composable
 * builds the index once and passes it in, rather than paying O(rows^2) per frame.
 */
export function subtreeRangeIn(index, fromIndex) {
  if (fromIndex < 0 || fromIndex >= index.rows.length)
    return [fromIndex, fromIndex]
  let end = fromIndex + 1
  const walk = (j) => {
    for (const child of index.children[j]) {
      if (child + 1 > end) end = child + 1
      walk(child)
    }
  }
  walk(fromIndex)
  return [fromIndex, end]
}

/** Whether a row has anywhere legal to go, i.e. at least one sibling to trade places with. */
export function isReorderableIn(index, fromIndex) {
  if (fromIndex < 0 || fromIndex >= index.rows.length) return false
  // Only the rows shown in the Protocol SoA are reordered, the hidden ones move with their parent
  if (index.rows[fromIndex].hide) return false
  return siblingsOf(index, fromIndex).length > 1
}

/**
 * Turn a hovered row into a legal drop target for the subtree at `fromIndex`.
 *
 * Rather than refusing an illegal hover, this SNAPS to the nearest legal slot: with sibling-only
 * rules the legal set is small and enumerable, and over a long table a forbidden cursor is far more
 * frustrating than a slot that quietly moves to where it is allowed to be.
 *
 * @param {boolean} [after] true to drop after the hovered sibling block, false to drop before it.
 *        Defaults to the direction of the drag: a block dragged down goes after the sibling
 *        hovered, one dragged up goes before it. So every hovered sibling is a real move. By the
 *        half of the row the pointer is in, hovering the next row of a block dragged down would
 *        mark the slot it already is in (the only slot of two rows), and the line would be drawn
 *        above the row it has to go below.
 * @returns {{toIndex: number, position: 'before'|'after'}|null} null when there is nowhere to go,
 *          or when the pointer is inside the dragged subtree itself
 */
export function resolveDropTargetIn(index, fromIndex, overIndex, after) {
  if (fromIndex < 0 || fromIndex >= index.rows.length) return null

  const siblings = siblingsOf(index, fromIndex)
  if (siblings.length < 2) return null

  const [start, end] = subtreeRangeIn(index, fromIndex)
  if (overIndex >= start && overIndex < end) return null

  const placeAfter = after ?? overIndex >= end

  // The hovered row is somewhere inside one of the sibling blocks.
  for (const sibling of siblings) {
    if (overIndex >= sibling && overIndex < subtreeRangeIn(index, sibling)[1]) {
      return { toIndex: sibling, position: placeAfter ? 'after' : 'before' }
    }
  }

  // Outside every sibling block — the parent's own heading row, or a row under another parent.
  // Sibling blocks tile the parent's range contiguously, so only the two ends are reachable.
  const first = siblings[0]
  if (overIndex < first) return { toIndex: first, position: 'before' }
  const last = siblings[siblings.length - 1]
  return { toIndex: last, position: 'after' }
}

/**
 * The row of a sibling block that carries the insertion line: its first row shown for a drop
 * `before` it, its last row shown for a drop `after` it. The table has the rows hidden by their
 * flag in it too, which paint nothing, so a line on the last row of a block that ends in one
 * would not show.
 *
 * @returns {number} an index into the rows of `index`
 */
export function dropLineRowIn(index, toIndex, position) {
  const [start, end] = subtreeRangeIn(index, toIndex)
  const shown = (i) => !index.rows[i]?.hide
  if (position === 'after') {
    for (let i = end - 1; i >= start; i -= 1) if (shown(i)) return i
    return end - 1
  }
  for (let i = start; i < end; i += 1) if (shown(i)) return i
  return start
}

export function canMove(bodyRows, fromIndex, toIndex) {
  const index = buildRowIndex(bodyRows)
  if (fromIndex === toIndex) return false
  if (fromIndex < 0 || fromIndex >= index.rows.length) return false
  if (toIndex < 0 || toIndex >= index.rows.length) return false
  return parentKeyOf(index, fromIndex) === parentKeyOf(index, toIndex)
}

/** The sibling key sequence that results from one move. */
function movedSiblingKeys(index, fromIndex, toIndex, position) {
  const siblings = siblingsOf(index, fromIndex)
  const keys = siblings.map((i) => index.keys[i])
  const fromKey = index.keys[fromIndex]
  const toKey = index.keys[toIndex]

  const without = keys.filter((key) => key !== fromKey)
  const at = without.indexOf(toKey)
  if (at === -1) return keys
  without.splice(position === 'after' ? at + 1 : at, 0, fromKey)
  return without
}

/**
 * Move a subtree among its siblings.
 *
 * @returns {Array} a new body-row array; the input is not mutated. Returned unchanged when the
 *          move is not legal.
 */
export function moveSubtree(bodyRows, fromIndex, toIndex, position) {
  const index = buildRowIndex(bodyRows)
  if (!canMove(bodyRows, fromIndex, toIndex)) return index.rows

  const order = movedSiblingKeys(index, fromIndex, toIndex, position)
  const byKey = new Map(order.map((key, i) => [key, i]))
  const siblings = siblingsOf(index, fromIndex)
  const resequenced = [...siblings].sort(
    (a, b) => byKey.get(index.keys[a]) - byKey.get(index.keys[b])
  )

  const parent = index.parents[fromIndex]
  const overrides =
    parent === -1
      ? { roots: resequenced }
      : {
          children: index.children.map((kids, i) =>
            i === parent ? resequenced : kids
          ),
        }

  return flattenRowIndex(index, overrides)
}

/**
 * The uids of a row's study selections: its Study* refs, several when study selections are merged
 * into one row, or its custom row uid. Empty for the `no_study_group` / `no_study_subgroup`
 * placeholders.
 */
export function ownRowUids(row) {
  return (row?.cells?.[0]?.refs || [])
    .filter((ref) => ref.type?.startsWith('Study'))
    .map((ref) => ref.uid)
}

/** The flag of each study selection type that shows or hides its row in the Protocol SoA. */
const VISIBILITY_FLAGS = {
  StudySoAGroup: 'show_soa_group_in_protocol_flowchart',
  StudyActivityGroup: 'show_activity_group_in_protocol_flowchart',
  StudyActivitySubGroup: 'show_activity_subgroup_in_protocol_flowchart',
  StudyActivity: 'show_activity_in_protocol_flowchart',
}

/**
 * What shows or hides a row in the Protocol SoA: the flag of its study selection type and the uids
 * of all its selections of that type, as a merged row is shown if any of them is. Null for rows
 * that cannot be hidden: custom rows and the placeholders.
 */
export function visibilityFlagOf(row) {
  const refs = row?.cells?.[0]?.refs || []
  const type = refs.find((ref) => ref.type in VISIBILITY_FLAGS)?.type
  if (!type) return null
  return {
    type,
    field: VISIBILITY_FLAGS[type],
    uids: [
      ...new Set(refs.filter((ref) => ref.type === type).map((ref) => ref.uid)),
    ],
  }
}

/**
 * The Protocol SoA row order after one move, as saved to protocol-soa-row-order: the uids of all
 * body rows, top to bottom. The API sorts the rows among their siblings by it.
 *
 * @param {Array} bodyRows the body rows on screen, including the hidden ones
 * @returns {string[]|null} null when the move is not legal or changes nothing
 */
export function rowOrderAfterMove(bodyRows, fromKey, toKey, position) {
  const index = buildRowIndex(bodyRows)
  const fromIndex = index.keyToIndex.get(fromKey)
  const toIndex = index.keyToIndex.get(toKey)
  if (fromIndex === undefined || toIndex === undefined) return null
  const moved = moveSubtree(bodyRows, fromIndex, toIndex, position)
  if (moved.every((row, i) => row === index.rows[i])) return null
  return [...new Set(moved.flatMap(ownRowUids))]
}
