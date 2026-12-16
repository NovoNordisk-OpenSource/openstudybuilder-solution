<template>
  <div ref="parent">
    <div
      v-for="level in list"
      :key="level[levelUidKey]"
      class="level-card factor-grid mx-4 mb-4 pa-4 rounded-lg"
      @dragstart="dragStartGuard"
    >
      <div class="d-flex align-center controls">
        <v-icon v-if="canEdit" class="drag-handle mr-2">mdi-drag</v-icon>
        <ActionsMenu :actions="actions" :item="level" />
      </div>
      <div>
        <div class="text-body-medium">{{ $t(`${ns}.level_label`) }}</div>
        <div class="text-title-medium font-weight-bold">
          {{ level.name }}
          <span v-if="level.short_name">({{ level.short_name }})</span>
        </div>
      </div>
      <div>
        <div class="text-body-medium">{{ $t(`${ns}.code`) }}</div>
        <div class="text-title-medium font-weight-bold">
          {{ level.code || '-' }}
        </div>
      </div>
      <div>
        <div class="text-body-medium">
          {{ $t(`${ns}.data_response_value`) }}
        </div>
        <div class="text-title-medium font-weight-bold">
          {{ level.data_response_value_name || '-' }}
        </div>
      </div>
      <div>
        <div class="text-body-medium">{{ $t('_global.description') }}</div>
        <div class="text-title-medium font-weight-bold">
          {{ level.description || '-' }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { watch } from 'vue'
import { useDragAndDrop } from '@formkit/drag-and-drop/vue'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import { useFactorLevelView } from '@/composables/factorLevelView'
import { dragStartGuard, droppedOrder } from '@/utils/dragAndDrop'

const props = defineProps({
  kind: { type: String, required: true },
  levels: { type: Array, required: true },
  canEdit: { type: Boolean, default: false },
  actions: { type: Array, required: true },
})
const emit = defineEmits(['reorder'])

const { ns, levelUidKey } = useFactorLevelView(props)

const [parent, list] = useDragAndDrop([...props.levels], {
  dragHandle: '.drag-handle',
  onDragend: (event) => {
    const order = droppedOrder(event, props.levels)
    if (order !== null) {
      emit('reorder', event.draggedNode.data.value[levelUidKey], order)
    }
  },
})
watch(
  () => props.levels,
  (levels) => (list.value = [...levels])
)
</script>

<style scoped>
.factor-grid {
  display: grid;
  grid-template-columns: 72px repeat(4, 1fr);
  gap: 16px;
  align-items: start;
}

.level-card {
  background: rgb(var(--v-theme-nnFadedBlue200), 0.6);
  border: 1px solid rgba(var(--v-theme-darkGrey), 0.15);
}

.controls {
  min-height: 40px;
}
</style>
