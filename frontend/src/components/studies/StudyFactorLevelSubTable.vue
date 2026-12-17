<template>
  <NestedTable
    :headers="headers"
    :items="levels"
    :item-value="levelUidKey"
    :actions="actions"
    :can-edit="canEdit"
    :reorderable="reorderable"
    :add-label="$t(`${ns}.add_level`)"
    :empty-add-label="$t('StudyFactorLevels.no_levels_add_first')"
    :add-data-cy="`add-study-${kind}-level`"
    :row-data-cy="`${kind}-level-row`"
    @add="emit('add-level')"
    @reorder="(level, order) => emit('reorder', level[levelUidKey], order)"
  >
    <template #[`item.order`]="{ index }">
      {{ factorNumber }}.{{ index + 1 }}
    </template>
    <template #[`item.start_date`]="{ item }">
      {{ $filters.dateRelative(item.start_date) }}
    </template>
  </NestedTable>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import NestedTable from '@/components/tools/NestedTable.vue'
import { useFactorLevelView } from '@/composables/factorLevelView'

const props = defineProps({
  kind: { type: String, required: true },
  levels: { type: Array, required: true },
  factorNumber: { type: [Number, String], default: '' },
  canEdit: { type: Boolean, default: false },
  reorderable: { type: Boolean, default: false },
  actions: { type: Array, required: true },
})
const emit = defineEmits(['reorder', 'add-level'])

const { t } = useI18n()
const { ns, levelUidKey } = useFactorLevelView(props)

// Same columns and widths as the factor table, so the levels line up under
// their factor, under headers of their own.
const headers = [
  { title: '', key: 'actions', width: 45, sortable: false },
  { title: '#', key: 'order', width: '5%', sortable: false },
  { title: t(`${ns}.name`), key: 'name', sortable: false },
  { title: t(`${ns}.short_name`), key: 'short_name', sortable: false },
  { title: t(`${ns}.code`), key: 'code', sortable: false },
  {
    title: t(`${ns}.data_response_value`),
    key: 'data_response_value_name',
    sortable: false,
  },
  { title: t('_global.description'), key: 'description', sortable: false },
  { title: t('_global.modified'), key: 'start_date', sortable: false },
  { title: t('_global.modified_by'), key: 'author_username', sortable: false },
]
</script>
