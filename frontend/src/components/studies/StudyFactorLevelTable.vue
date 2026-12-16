<template>
  <NNTable
    v-model:expanded="expanded"
    :table-id="`studies-${kind}-factors-table`"
    :headers="headers"
    :items="list"
    :items-length="total"
    :item-value="factorUidKey"
    :loading="loading"
    show-expand
    class="factor-level-table"
    :extra-item-class="() => ' factor-row'"
    disable-filtering
    :hide-default-body="sortMode && factors.length > 0"
    :history-config="{
      dataFetcher: fetchFactorsHistory,
      title: $t(`${ns}.factors_history_title`),
      identityKey: factorUidKey,
      externalHeaders: factorHistoryHeaders,
    }"
    :export-config="{
      objectLabel: exportLabel,
      dataUrl: `studies/${studyUid}/${factorsPath}`,
    }"
    @filter="(...args) => emit('filter', ...args)"
  >
    <template #afterSwitches>
      <div :title="$t('NNTableTooltips.reorder_content')">
        <v-switch
          v-model="sortMode"
          :label="$t('NNTable.reorder_content')"
          hide-details
          class="mr-6"
          :disabled="!canEdit"
        />
      </div>
    </template>
    <template #[`header.data-table-expand`]>
      <v-btn
        variant="text"
        size="small"
        color="white"
        :disabled="!factors.length"
        :aria-label="
          allExpanded
            ? $t('StudyFactorLevels.collapse_all')
            : $t('StudyFactorLevels.expand_all')
        "
        :data-cy="`${kind}-toggle-expand-all`"
        @click="expanded = allExpanded ? [] : [...factors]"
      >
        <v-icon>{{
          allExpanded ? 'mdi-chevron-double-down' : 'mdi-chevron-double-right'
        }}</v-icon>
        <v-tooltip activator="parent" location="top">
          {{
            allExpanded
              ? $t('StudyFactorLevels.collapse_all')
              : $t('StudyFactorLevels.expand_all')
          }}
        </v-tooltip>
      </v-btn>
    </template>
    <template #actions>
      <v-btn
        class="ml-2"
        :aria-label="$t(`${ns}.add_factor`)"
        icon
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        :data-cy="`add-study-${kind}-factor`"
        :disabled="!canEdit"
        @click.stop="emit('add-factor')"
      >
        <v-icon>mdi-plus</v-icon>
        <v-tooltip activator="parent" location="top">
          {{ $t(`${ns}.add_factor`) }}
        </v-tooltip>
      </v-btn>
      <v-btn
        class="ml-2"
        :aria-label="$t(`${ns}.levels_history_title`)"
        :data-cy="`${kind}-levels-history`"
        icon
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        @click.stop="emit('levels-history')"
      >
        <v-icon>mdi-history</v-icon>
        <v-tooltip activator="parent" location="top">
          {{ $t(`${ns}.levels_history_title`) }}
        </v-tooltip>
      </v-btn>
    </template>
    <template #tbody>
      <tbody v-show="sortMode" ref="parent">
        <tr
          v-for="factor in list"
          :key="factor[factorUidKey]"
          @dragstart="dragStartGuard"
        >
          <td :colspan="headers.length" class="pa-0">
            <table class="factor-group">
              <colgroup>
                <col style="width: 56px" />
                <col style="width: 45px" />
                <col style="width: 5%" />
                <col v-for="n in headers.length - 3" :key="n" />
              </colgroup>
              <tbody>
                <tr class="factor-row">
                  <td>
                    <v-icon v-if="canEdit" class="drag-handle" size="small">
                      mdi-drag
                    </v-icon>
                  </td>
                  <td />
                  <td>{{ factor.order }}</td>
                  <td>{{ factor.name }}</td>
                  <td>{{ factor.short_name }}</td>
                  <td>{{ factor.code }}</td>
                  <td>{{ instanceName(factor) }}</td>
                  <td>{{ factor.description }}</td>
                  <td>{{ $filters.dateRelative(factor.start_date) }}</td>
                  <td>{{ factor.author_username }}</td>
                </tr>
              </tbody>
            </table>
            <StudyFactorLevelSubTable
              v-if="levelsOf(factor).length"
              :kind="kind"
              :levels="levelsOf(factor)"
              :factor-number="factor.order"
              :can-edit="canEdit"
              reorderable
              :actions="levelActions"
              @reorder="(uid, order) => emit('reorder', 'level', uid, order)"
            />
          </td>
        </tr>
      </tbody>
    </template>
    <template #[`item.name`]="{ item }">
      {{ item.name }}
      <v-chip
        size="x-small"
        class="ml-2"
        :color="levelsOf(item).length ? 'nnBaseBlue' : 'error'"
        variant="tonal"
      >
        {{ $t('StudyFactorLevels.levels_count', levelsOf(item).length) }}
      </v-chip>
    </template>
    <template #[`item.start_date`]="{ item }">
      <v-tooltip location="top">
        <template #activator="{ props: tooltipProps }">
          <span v-bind="tooltipProps">{{
            $filters.dateRelative(item.start_date)
          }}</span>
        </template>
        {{ $filters.date(item.start_date) }}
      </v-tooltip>
    </template>
    <template #[`item.activity_instance_uid`]="{ item }">
      <template v-if="instanceName(item)">
        {{ instanceName(item) }}
      </template>
      <span v-else class="text-disabled text-caption">—</span>
    </template>
    <!-- NNTable fills every cell with its raw value, Vuetify's expand column
         included, so the toggle has to be drawn here. -->
    <template
      #[`item.data-table-expand`]="{ internalItem, isExpanded, toggleExpand }"
    >
      <v-btn
        :icon="
          isExpanded(internalItem) ? 'mdi-chevron-down' : 'mdi-chevron-right'
        "
        variant="text"
        size="small"
        :aria-label="
          isExpanded(internalItem)
            ? $t('StudyFactorLevels.collapse_row')
            : $t('StudyFactorLevels.expand_row')
        "
        :data-cy="`${kind}-factor-expand`"
        @click="toggleExpand(internalItem)"
      />
    </template>
    <template #[`item.actions`]="{ item }">
      <ActionsMenu
        :actions="factorActions"
        :item="item"
        :badge="activityInstanceBadge(item, t)"
      />
    </template>
    <template #expanded-row="{ columns, item }">
      <tr>
        <td :colspan="columns.length" class="pa-0" style="height: auto">
          <StudyFactorLevelSubTable
            :kind="kind"
            :levels="levelsOf(item)"
            :factor-number="item.order"
            :can-edit="canEdit && !item.is_activity_instance_updated"
            :reorderable="sortMode"
            :actions="levelActions"
            @add-level="emit('add-level', item[factorUidKey])"
            @reorder="(uid, order) => emit('reorder', 'level', uid, order)"
          />
        </td>
      </tr>
    </template>
  </NNTable>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDragAndDrop } from '@formkit/drag-and-drop/vue'
import NNTable from '@/components/tools/NNTable.vue'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import { activityInstanceBadge } from '@/utils/activityInstanceBadge'
import StudyFactorLevelSubTable from '@/components/studies/StudyFactorLevelSubTable.vue'
import { useFactorLevelView } from '@/composables/factorLevelView'
import { dragStartGuard, droppedOrder } from '@/utils/dragAndDrop'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const props = defineProps({
  kind: { type: String, required: true },
  factors: { type: Array, required: true },
  total: { type: Number, default: 0 },
  levels: { type: Array, required: true },
  loading: { type: Boolean, default: false },
  canEdit: { type: Boolean, default: false },
  instanceName: { type: Function, required: true },
  factorActions: { type: Array, required: true },
  levelActions: { type: Array, required: true },
  fetchFactorsHistory: { type: Function, required: true },
  factorHistoryHeaders: { type: Array, required: true },
})
const emit = defineEmits([
  'add-factor',
  'add-level',
  'levels-history',
  'reorder',
  'filter',
])

const { t } = useI18n()
const studiesGeneralStore = useStudiesGeneralStore()
const { ns, factorUidKey, factorsPath, exportLabel, levelsOf } =
  useFactorLevelView(props)

const studyUid = computed(() => studiesGeneralStore.selectedStudy.uid)
const sortMode = ref(false)
const expanded = ref([])
const allExpanded = computed(
  () =>
    props.factors.length > 0 &&
    props.factors.every((factor) =>
      expanded.value.some((item) => item[factorUidKey] === factor[factorUidKey])
    )
)

const headers = [
  { title: '', key: 'data-table-expand', sortable: false, width: 56 },
  { title: '', key: 'actions', width: '1%' },
  { title: '#', key: 'order', width: '5%' },
  { title: t(`${ns}.name`), key: 'name' },
  { title: t(`${ns}.short_name`), key: 'short_name' },
  { title: t(`${ns}.code`), key: 'code' },
  {
    title: t(`${ns}.activity_instance`),
    key: 'activity_instance_uid',
    sortable: false,
  },
  { title: t('_global.description'), key: 'description' },
  { title: t('_global.modified'), key: 'start_date' },
  { title: t('_global.modified_by'), key: 'author_username' },
]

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
  (factors) => {
    list.value = [...factors]
    const expandedUids = new Set(
      expanded.value.map((factor) => factor[factorUidKey])
    )
    expanded.value = factors.filter((factor) =>
      expandedUids.has(factor[factorUidKey])
    )
  }
)
</script>

<style scoped>
.factor-level-table :deep(table) {
  table-layout: fixed;
}

.factor-group {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
}

.factor-group td {
  padding: 0 16px;
  height: 40px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.factor-level-table :deep(.factor-row td) {
  font-weight: 600;
}
</style>
