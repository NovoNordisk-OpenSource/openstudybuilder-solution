/**
 * Subtree drag-and-drop for the Protocol SoA table.
 *
 * WHY THIS IS HAND-ROLLED RATHER THAN @formkit/drag-and-drop
 *
 * The rest of this codebase reorders with `useDragAndDrop` (14 call sites, including
 * ScheduleOfActivities/ReorderingDetailedSoATbody.vue for the DETAILED SoA). That library is a good
 * fit for a flat list of siblings and a poor fit here, for three reasons that are worth writing
 * down so this file is not "simplified" back into it:
 *
 *   1. Multi-node moves are off by (N-1) downwards. Both the default sort and the `insert` plugin
 *      compute the insertion index against the PRE-removal array and splice it into the
 *      POST-removal array (node_modules/@formkit/drag-and-drop/dist/index.mjs:1402 and :617). With
 *      one dragged node those two indexes agree, which is why no existing call site has hit it;
 *      with an N-row subtree every downward move overshoots by N-1.
 *   2. Rows cannot be excluded from the container. `remapNodes` bails out whenever the container's
 *      child count differs from the value count (index.mjs:1723), so `draggable: () => false` is
 *      unusable for the header rows and for rows that have no sibling to trade with.
 *   3. Its only hierarchy story is nested containers — one per level, children nested in the DOM so
 *      they physically travel with the parent (see CrfTreeForms -> CrfTreeItemGroups ->
 *      CrfTreeItems). A <table> forbids both halves: a <tr> cannot contain a <tr>, and a <tbody>
 *      cannot nest.
 *
 * What we get instead: nothing moves until the drop, the whole moving block is visible as a block,
 * and an illegal hover snaps to the nearest legal slot. What we give up is TOUCH — native HTML5
 * drag-and-drop has no touch story. That is an accepted trade for a desktop authoring screen.
 *
 * All ordering logic lives in @/utils/protocolSoaDrag; this file is only the event plumbing.
 */

import { computed, ref, watch } from 'vue'
import {
  buildRowIndex,
  dropLineRowIn,
  isReorderableIn,
  resolveDropTargetIn,
  subtreeRangeIn,
} from '@/utils/protocolSoaDrag'

/**
 * @param {object} options
 * @param {import('vue').Ref<Array>} options.rows the RENDERED body rows, in display order
 * @param {import('vue').Ref<boolean>} options.enabled
 * @param {(move: {fromKey: string, toKey: string, position: 'before'|'after'}) => void}
 *        options.onMove called once per completed drop
 */
export function useSoaRowDrag({ rows, enabled, onMove }) {
  /**
   * Built once per row-set rather than per question. Every row asks isDraggable() on every render,
   * and a drag re-renders on every pointer move, so rebuilding this per call would be quadratic.
   */
  const index = computed(() => buildRowIndex(rows.value))

  /** { from, start, end } while a drag is in flight. */
  const dragging = ref(null)
  /** { toIndex, lineRow, position } — the slot the pointer currently resolves to. */
  const dropTarget = ref(null)

  function cancel() {
    dragging.value = null
    dropTarget.value = null
  }

  // A refetch or leaving reorder mode mid-drag would leave the indexes we captured pointing at
  // rows that no longer exist.
  watch(rows, cancel)
  watch(enabled, (value) => {
    if (!value) cancel()
  })

  function isDraggable(rowIndex) {
    return Boolean(enabled.value) && isReorderableIn(index.value, rowIndex)
  }

  function isMoving(rowIndex) {
    const drag = dragging.value
    return Boolean(drag) && rowIndex >= drag.start && rowIndex < drag.end
  }

  /** 'before' | 'after' | null — which edge of this row should show the insertion line. */
  function dropHint(rowIndex) {
    const target = dropTarget.value
    // 'after' means after the whole sibling block, so the line belongs on its last row shown,
    // 'before' on its first one: a hidden row paints nothing
    return target && rowIndex === target.lineRow ? target.position : null
  }

  function onDragstart(rowIndex, event) {
    // The <tr> is what carries `draggable`, so a drag started anywhere in the row would otherwise
    // count. Same guard, and the same reason, as CrfTreeItems.vue.
    const origin = document.elementFromPoint(event.clientX, event.clientY)
    if (!origin?.closest('.drag-handle') || !isDraggable(rowIndex)) {
      event.preventDefault()
      return
    }

    const [start, end] = subtreeRangeIn(index.value, rowIndex)
    dragging.value = { from: rowIndex, start, end }
    dropTarget.value = null

    if (event.dataTransfer) {
      event.dataTransfer.effectAllowed = 'move'
      // Firefox ignores a drag that carries no data.
      event.dataTransfer.setData('text/plain', '')
    }
  }

  function onDragover(rowIndex, event) {
    const drag = dragging.value
    if (!drag) return

    // Dragged down goes after the hovered row, dragged up before it, not by the half of the row
    const target = resolveDropTargetIn(index.value, drag.from, rowIndex)

    if (!target) {
      dropTarget.value = null
      return
    }

    // Only a preventDefault()ed dragover makes this a drop zone.
    event.preventDefault()
    if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'

    const current = dropTarget.value
    // dragover fires continuously: only a new slot re-renders the rows
    if (
      current?.toIndex === target.toIndex &&
      current.position === target.position
    )
      return
    const lineRow = dropLineRowIn(index.value, target.toIndex, target.position)
    dropTarget.value = { ...target, lineRow }
  }

  function onDrop(event) {
    event.preventDefault()
    const drag = dragging.value
    const target = dropTarget.value
    if (!drag || !target) {
      cancel()
      return
    }

    const { keys } = index.value
    const fromKey = keys[drag.from]
    const toKey = keys[target.toIndex]
    cancel()

    if (fromKey && toKey && fromKey !== toKey) {
      onMove({ fromKey, toKey, position: target.position })
    }
  }

  /** Everything a reorderable <tr> needs: its draggable flag, classes and event handlers. */
  function rowAttrs(rowIndex) {
    return {
      draggable: isDraggable(rowIndex),
      class: {
        'soa-row-moving': isMoving(rowIndex),
        'soa-drop-before': dropHint(rowIndex) === 'before',
        'soa-drop-after': dropHint(rowIndex) === 'after',
      },
      onDragstart: (event) => onDragstart(rowIndex, event),
      onDragover: (event) => onDragover(rowIndex, event),
      onDrop,
      onDragend: cancel,
    }
  }

  return { rowAttrs }
}

export default useSoaRowDrag
