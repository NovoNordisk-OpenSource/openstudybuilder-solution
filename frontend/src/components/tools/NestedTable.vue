<template>
  <div class="nested-table">
    <div v-if="list.length" class="nested-table-box">
      <v-data-table
        :headers="headers"
        :items="list"
        hide-default-body
        hide-default-footer
        class="nested-table-grid"
      >
        <template #tbody>
          <tbody ref="parent">
            <tr
              v-for="(item, index) in list"
              :key="item[itemValue]"
              class="nested-row"
              :data-cy="rowDataCy"
              @dragstart="dragStartGuard"
            >
              <td v-for="header in headers" :key="header.key">
                <slot :name="`item.${header.key}`" :item="item" :index="index">
                  <div
                    v-if="header.key === 'actions'"
                    class="d-flex align-center"
                  >
                    <v-icon
                      v-if="canEdit && reorderable"
                      class="drag-handle"
                      size="small"
                    >
                      mdi-drag
                    </v-icon>
                    <ActionsMenu :actions="actions" :item="item" />
                  </div>
                  <template v-else>{{ item[header.key] }}</template>
                </slot>
              </td>
            </tr>
          </tbody>
        </template>
      </v-data-table>
    </div>
    <v-btn
      v-if="!reorderable"
      class="text-none"
      variant="outlined"
      rounded="xl"
      color="nnBaseBlue"
      size="small"
      prepend-icon="mdi-plus"
      :data-cy="addDataCy"
      :disabled="!canEdit"
      @click="emit('add')"
    >
      {{ list.length ? addLabel : emptyAddLabel || addLabel }}
    </v-btn>
  </div>
</template>

<script setup>
import { watch } from 'vue'
import { useDragAndDrop } from '@formkit/drag-and-drop/vue'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import { dragStartGuard, droppedOrder } from '@/utils/dragAndDrop'

const props = defineProps({
  headers: { type: Array, required: true },
  items: { type: Array, required: true },
  itemValue: { type: String, required: true },
  actions: { type: Array, default: () => [] },
  canEdit: { type: Boolean, default: false },
  reorderable: { type: Boolean, default: false },
  addLabel: { type: String, default: '' },
  emptyAddLabel: { type: String, default: '' },
  addDataCy: { type: String, default: undefined },
  rowDataCy: { type: String, default: undefined },
})
// `reorder` carries the dragged item and the order of the item it was dropped on
const emit = defineEmits(['reorder', 'add'])

const [parent, list] = useDragAndDrop([...props.items], {
  dragHandle: '.drag-handle',
  onDragend: (event) => {
    const order = droppedOrder(event, props.items)
    if (order !== null) emit('reorder', event.draggedNode.data.value, order)
  },
})
watch(
  () => props.items,
  (items) => (list.value = [...items])
)
</script>

<style scoped>
.nested-table {
  padding: 8px 16px 16px 56px;
  background: rgb(var(--v-theme-nnGray200), 0.3);
}

.nested-table-box {
  border: 1px solid rgba(var(--v-theme-nnBaseBlue), 0.15);
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 16px;
}

.nested-table-grid :deep(table) {
  table-layout: fixed;
}

/* Nested under .nested-table so these win over Vuetify without !important */
.nested-table
  .nested-table-grid.v-table
  :deep(.v-table__wrapper > table > thead > tr > th) {
  font-weight: 600;
  white-space: nowrap;
  color: rgb(var(--v-theme-nnBaseBlue));
  background: rgb(var(--v-theme-nnGray200), 0.4);
}
</style>
