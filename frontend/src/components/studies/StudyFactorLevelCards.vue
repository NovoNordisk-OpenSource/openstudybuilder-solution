<template>
  <div ref="parent">
    <v-card
      v-for="factor in list"
      :key="factor[factorUidKey]"
      variant="outlined"
      rounded="lg"
      class="factor-card py-4 mb-6"
      :data-cy="`${kind}-factor-card`"
      @dragstart="dragStartGuard"
    >
      <div class="factor-grid px-8 mb-3">
        <div class="d-flex align-center controls">
          <v-icon v-if="canEdit" class="drag-handle mr-2">mdi-drag</v-icon>
          <ActionsMenu
            :actions="factorActions"
            :item="factor"
            :badge="activityInstanceBadge(factor, $t)"
          />
        </div>
        <div>
          <div class="text-body-medium">{{ $t(`${ns}.factor_label`) }}</div>
          <div class="text-title-medium font-weight-bold">
            {{ factor.name }}
            <span v-if="factor.short_name">({{ factor.short_name }})</span>
          </div>
        </div>
        <div>
          <div class="text-body-medium">{{ $t(`${ns}.code`) }}</div>
          <div class="text-title-medium font-weight-bold">
            {{ factor.code || '-' }}
          </div>
        </div>
        <div>
          <div class="text-body-medium">
            {{ $t(`${ns}.activity_instance`) }}
          </div>
          <div class="text-title-medium font-weight-bold">
            {{ instanceName(factor) || '-' }}
          </div>
        </div>
        <div>
          <div class="text-body-medium">{{ $t('_global.description') }}</div>
          <div class="text-title-medium font-weight-bold">
            {{ factor.description || '-' }}
          </div>
        </div>
      </div>

      <div
        v-if="!levelsOf(factor).length"
        class="no-levels mx-4 mb-4 pa-4 rounded-lg d-flex align-center text-body-medium"
      >
        <v-icon class="mr-3" size="small">mdi-information-outline</v-icon>
        {{ $t('StudyFactorLevelCards.no_levels') }}
      </div>
      <StudyFactorLevelCardList
        :kind="kind"
        :levels="levelsOf(factor)"
        :can-edit="canEdit"
        :actions="levelActions"
        @reorder="(uid, order) => emit('reorder', 'level', uid, order)"
      />
      <v-btn
        class="text-none ml-4"
        variant="outlined"
        color="nnBaseBlue"
        rounded="pill"
        prepend-icon="mdi-plus"
        :data-cy="`add-study-${kind}-level`"
        :disabled="!canEdit || factor.is_activity_instance_updated"
        @click="emit('add-level', factor[factorUidKey])"
      >
        {{ $t(`${ns}.add_level`) }}
      </v-btn>
    </v-card>
  </div>
</template>

<script setup>
import { watch } from 'vue'
import { useDragAndDrop } from '@formkit/drag-and-drop/vue'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import { activityInstanceBadge } from '@/utils/activityInstanceBadge'
import StudyFactorLevelCardList from '@/components/studies/StudyFactorLevelCardList.vue'
import { useFactorLevelView } from '@/composables/factorLevelView'
import { dragStartGuard, droppedOrder } from '@/utils/dragAndDrop'

const props = defineProps({
  kind: { type: String, required: true },
  factors: { type: Array, required: true },
  levels: { type: Array, required: true },
  canEdit: { type: Boolean, default: false },
  instanceName: { type: Function, required: true },
  factorActions: { type: Array, required: true },
  levelActions: { type: Array, required: true },
})
const emit = defineEmits(['add-level', 'reorder'])

const { ns, factorUidKey, levelsOf } = useFactorLevelView(props)

const [parent, list] = useDragAndDrop([...props.factors], {
  dragHandle: '.drag-handle',
  onDragend: (event) => {
    const order = droppedOrder(event, props.factors)
    if (order !== null) {
      emit(
        'reorder',
        'factor',
        event.draggedNode.data.value[factorUidKey],
        order
      )
    }
  },
})
watch(
  () => props.factors,
  (factors) => (list.value = [...factors])
)
</script>

<style scoped>
.no-levels {
  background: rgb(var(--v-theme-nnLightBlue200), 0.6);
  color: rgb(var(--v-theme-nnBaseBlue));
}

.factor-card {
  border-color: rgba(var(--v-theme-darkGrey), 0.2);
}

.factor-grid {
  display: grid;
  grid-template-columns: 72px repeat(4, 1fr);
  gap: 16px;
  align-items: start;
}

.controls {
  min-height: 40px;
}
</style>
