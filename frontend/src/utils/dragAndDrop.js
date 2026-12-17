// The dragged item takes the order of the item it was dropped on.
// `siblings` is the list as it was before the drag.
export function droppedOrder(event, siblings) {
  const { initialIndex, targetIndex } = event.state
  if (initialIndex === targetIndex) return null
  return siblings[targetIndex].order
}

// Same guard as the CRF tree: only a drag started on a .drag-handle may move a
// node, otherwise dragging a nested item would also drag its parent.
export function dragStartGuard(event) {
  const el = document.elementFromPoint(event.clientX, event.clientY)
  if (!el || !el.closest('.drag-handle')) {
    event.preventDefault()
    event.stopPropagation()
  }
}
