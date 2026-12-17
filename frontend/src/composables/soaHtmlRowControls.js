/**
 * The Protocol SoA row controls on the HTML flowchart, fetched with `include_uids` (and
 * `include_hidden` in a row mode): drag handles, eye toggles and custom row menus.
 *
 * The body rows of the first table are read from the DOM after every load and given their controls
 * as plain elements, since Vue components cannot live inside v-html. The rules are those of
 * @/utils/protocolSoaDrag and the drag plumbing is useSoaRowDrag. With a split SoA every table has
 * the same rows, so only the first one gets the controls.
 */

import { shallowRef, watch, watchEffect } from 'vue'
import { useSoaRowDrag } from '@/composables/soaRowDrag'
import { customRowUidOf, visibilityFlagOf } from '@/utils/protocolSoaDrag'

const CONTROL_CLASS = 'soa-row-control'
const OBJECT_UID_ATTR_RE = /^object-uid(-\d+)?$/
const OBJECT_PROPAGATED_ATTR = 'object-propagated'

/**
 * The refs of a flowchart cell rendered with `include_uids`: each `object-uid-N` attribute with
 * its `object-type-N`, flagged if the cell's crosses were propagated from hidden rows.
 */
export function extractRefs(cell) {
  const viaPropagatedCell = cell.hasAttribute(OBJECT_PROPAGATED_ATTR)
  return Array.from(cell.attributes)
    .filter((attr) => OBJECT_UID_ATTR_RE.test(attr.name))
    .map((attr) => ({
      uid: attr.value,
      type: cell.getAttribute(
        `object-type${attr.name.slice('object-uid'.length)}`
      ),
      viaPropagatedCell,
    }))
}

/** A body <tr> as the row shape protocolSoaDrag reads: first cell text, style and refs, level, hide. */
function rowOf(tr) {
  const cell = tr.cells[0]
  const refs = cell ? extractRefs(cell) : []
  const label = cell?.cloneNode(true)
  label?.querySelectorAll(`sup, .${CONTROL_CLASS}`).forEach((el) => el.remove())
  const level = Number.parseInt(tr.getAttribute('object-level'), 10)
  return {
    level: Number.isNaN(level) ? undefined : level,
    hide: tr.classList.contains('soa-row-hidden'),
    merged: tr.getAttribute('soa-merged') === 'heading',
    mergedGroup: tr.getAttribute('soa-merged') === 'group',
    cells: [
      {
        text: label?.textContent.trim() ?? '',
        style: cell?.classList[0],
        refs,
      },
    ],
  }
}

/** A control button, its clicks kept from the cell beneath it */
function controlButton(className, icon, label, cy, onClick, signal) {
  const button = control('button', className, icon, {
    title: label,
    'aria-label': label,
    'data-cy': cy,
  })
  button.addEventListener(
    'click',
    (event) => {
      event.stopPropagation()
      onClick(button)
    },
    { signal }
  )
  return button
}

function control(tag, className, icon, attrs = {}) {
  const el = document.createElement(tag)
  el.className = `${CONTROL_CLASS} ${className}`
  if (tag === 'button') el.type = 'button'
  for (const [name, value] of Object.entries(attrs))
    el.setAttribute(name, value)
  const i = document.createElement('i')
  i.className = `mdi ${icon}`
  i.setAttribute('aria-hidden', 'true')
  el.append(i)
  return el
}

/**
 * @param {object} options
 * @param {() => Element|null} options.container the element holding the flowchart HTML
 * @param {import('vue').Ref<boolean>} options.reorderMode
 * @param {import('vue').Ref<boolean>} options.visibilityMode
 * @param {import('vue').Ref<boolean>} options.customRowsEnabled
 * @param {import('vue').Ref<Array>} options.customRows the study's custom rows, as the API returns
 * @param {(move: object) => void} options.onMove a completed drag, see useSoaRowDrag
 * @param {(row: object) => void} options.onToggleVisibility an eye click, with the row clicked
 * @param {(uid: string, target: Element) => void} options.onCustomRowMenu
 * @param {(row: object) => string} options.visibilityLabel tooltip of the eye toggle of a row
 * @param {string} options.customRowMenuLabel
 */
export function useSoaHtmlRowControls({
  container,
  reorderMode,
  visibilityMode,
  customRowsEnabled,
  customRows,
  onMove,
  onToggleVisibility,
  onCustomRowMenu,
  visibilityLabel,
  customRowMenuLabel,
}) {
  const rowElements = shallowRef([])
  /** The body rows of the first table, index-aligned with rowElements. */
  const rows = shallowRef([])
  const dnd = useSoaRowDrag({ rows, enabled: reorderMode, onMove })
  let listeners = new AbortController()

  // The custom rows can load after the HTML
  watch(customRows, () => {
    if (rowElements.value.length) decorate()
  })

  // The moving block and the insertion line of a drag in flight
  watchEffect(() => {
    rowElements.value.forEach((tr, i) => {
      for (const [name, on] of Object.entries(dnd.rowAttrs(i).class)) {
        tr.classList.toggle(name, on)
      }
    })
  })

  /** Removes the controls, and the hidden rows when leaving a mode, until the next load. */
  function clear({ hiddenRows = false } = {}) {
    const root = container()
    root?.querySelectorAll(`.${CONTROL_CLASS}`).forEach((el) => el.remove())
    if (hiddenRows) {
      root?.querySelectorAll('tr.soa-row-hidden').forEach((tr) => tr.remove())
    }
    rowElements.value.forEach((tr) => tr.removeAttribute('draggable'))
    listeners.abort()
    listeners = new AbortController()
    rowElements.value = []
    rows.value = []
  }

  /** A custom row is tagged with what buildRowIndex needs to tell which rows are beneath it. */
  function tagged(row) {
    const uid = customRowUidOf(row)
    if (!uid) return row
    const customRow = customRows.value.find(
      (candidate) => candidate.uid === uid
    )
    return {
      ...row,
      customRowUid: uid,
      customRowType: customRow?.type,
      customRowActivityUids: customRow?.activity_uids ?? [],
    }
  }

  /**
   * Adds the controls to the HTML after a load. Clears first: Vue keeps the DOM when the HTML
   * fetched is the same as before.
   */
  function decorate() {
    clear()
    // Nothing to add for a read-only user or another layout
    if (!customRowsEnabled.value) return
    const { signal } = listeners
    const tbody = container()?.querySelector('table tbody')
    const elements = tbody ? Array.from(tbody.rows) : []
    rows.value = elements.map((tr) => tagged(rowOf(tr)))
    rowElements.value = elements

    elements.forEach((tr, i) => {
      const cell = tr.cells[0]
      const row = rows.value[i]
      if (!cell) return

      if (reorderMode.value) {
        const attrs = dnd.rowAttrs(i)
        tr.draggable = attrs.draggable
        tr.addEventListener('dragstart', attrs.onDragstart, { signal })
        tr.addEventListener('dragover', attrs.onDragover, { signal })
        tr.addEventListener('drop', attrs.onDrop, { signal })
        tr.addEventListener('dragend', attrs.onDragend, { signal })
        if (attrs.draggable)
          cell.prepend(control('span', 'drag-handle', 'mdi-drag'))
      }

      if (visibilityMode.value && visibilityFlagOf(row)) {
        cell.prepend(
          controlButton(
            'soa-hide-toggle',
            row.hide ? 'mdi-eye-off-outline' : 'mdi-eye-outline',
            visibilityLabel(row),
            'soa-row-visibility',
            () => onToggleVisibility({ row }),
            signal
          )
        )
      }

      const customRowUid = customRowUidOf(row)
      if (customRowUid) {
        cell.append(
          controlButton(
            'soa-custom-row-menu',
            'mdi-dots-vertical',
            customRowMenuLabel,
            'custom-soa-row-menu',
            (button) => onCustomRowMenu(customRowUid, button),
            signal
          )
        )
      }
    })
  }

  return { rows, decorate, clear }
}

export default useSoaHtmlRowControls
