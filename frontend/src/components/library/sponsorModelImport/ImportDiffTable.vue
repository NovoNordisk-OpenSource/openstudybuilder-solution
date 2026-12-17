<template>
  <div class="sponsor-model-import-diff-table">
    <NNTable
      :headers="headers"
      :items="rows"
      :items-length="-1"
      :table-id="`sponsor-model-import-${tableId}`"
      :show-expand="showChanges"
      item-value="id"
      no-title
      hide-actions-menu
      disable-filtering
      no-padding
      @filter="onFilter"
    >
      <!-- NNTable fills every column's cell with its raw value, Vuetify's own expand
           column included, so the toggle has to be drawn here. -->
      <template
        #[`item.data-table-expand`]="{
          item,
          internalItem,
          isExpanded,
          toggleExpand,
        }"
      >
        <v-btn
          v-if="item.changes.length"
          :icon="
            isExpanded(internalItem) ? 'mdi-chevron-up' : 'mdi-chevron-down'
          "
          variant="text"
          size="small"
          data-cy="sponsor-model-import-diff-expand"
          @click="toggleExpand(internalItem)"
        />
      </template>
      <template #expanded-row="{ columns, item }">
        <tr>
          <td :colspan="columns.length" class="px-0">
            <v-table density="compact">
              <thead>
                <tr>
                  <th>{{ $t('SponsorModelImport.diff.field') }}</th>
                  <th>{{ $t('SponsorModelImport.diff.change') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="change in item.changes" :key="change.field">
                  <td class="font-weight-bold">{{ change.field }}</td>
                  <td>
                    <AttributeDiff
                      :old-value="change.old"
                      :new-value="change.new"
                      side="inline"
                    />
                  </td>
                </tr>
              </tbody>
            </v-table>
          </td>
        </tr>
      </template>
    </NNTable>
    <div
      v-if="items.length > PAGE_SIZE"
      class="d-flex align-center justify-end ga-4 mt-2"
    >
      <span class="text-body-small text-medium-emphasis">
        {{
          $t('SponsorModelImport.diff.showing', {
            shown: rows.length,
            total: items.length,
          })
        }}
      </span>
      <v-btn
        v-if="rows.length < items.length"
        variant="outlined"
        color="nnBaseBlue"
        size="small"
        data-cy="sponsor-model-import-diff-more"
        @click="visibleCount += PAGE_SIZE"
      >
        {{ $t('SponsorModelImport.diff.show_more') }}
      </v-btn>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AttributeDiff from '@/components/library/standardsImport/AttributeDiff.vue'
import NNTable from '@/components/tools/NNTable.vue'

const props = defineProps({
  // SponsorModelImportDiffItem: { key: string[], label, changes: [{ field, old, new }] }
  items: {
    type: Array,
    default: () => [],
  },
  // 'dataset' keys are [dataset_uid]; 'dataset_variable' keys are
  // [dataset_uid, dataset_variable_uid].
  entity: {
    type: String,
    default: 'dataset',
  },
  // Whether the items carry field changes worth expanding (changed, reordered).
  showChanges: {
    type: Boolean,
    default: false,
  },
  // Unique per table on a page: it keys the persisted column layout.
  tableId: {
    type: String,
    required: true,
  },
})

const { t } = useI18n()

// A first import can list thousands of new variables: draw them in chunks.
const PAGE_SIZE = 100
const visibleCount = ref(PAGE_SIZE)
const rows = ref([])

const isVariable = computed(() => props.entity === 'dataset_variable')

const headers = computed(() => {
  const columns = []
  if (props.showChanges) {
    columns.push({
      title: '',
      key: 'data-table-expand',
      sortable: false,
      noFilter: true,
    })
  }
  columns.push({
    title: t('SponsorModelImport.diff.dataset'),
    key: 'dataset',
    sortable: false,
    noFilter: true,
  })
  if (isVariable.value) {
    columns.push({
      title: t('SponsorModelImport.diff.variable'),
      key: 'variable',
      sortable: false,
      noFilter: true,
    })
  }
  columns.push({
    title: t('SponsorModelImport.diff.label'),
    key: 'label',
    sortable: false,
    noFilter: true,
  })
  if (props.showChanges) {
    columns.push({
      title: t('SponsorModelImport.diff.changed_fields'),
      key: 'changedFields',
      sortable: false,
      noFilter: true,
    })
  }
  return columns
})

function toRows() {
  return props.items.slice(0, visibleCount.value).map((item) => ({
    id: item.key.join('/'),
    dataset: item.key[0],
    variable: item.key[1],
    label: item.label,
    changes: item.changes ?? [],
    changedFields: (item.changes ?? [])
      .map((change) => change.field)
      .join(', '),
  }))
}

watch(
  () => [props.items, visibleCount.value],
  () => {
    rows.value = toRows()
  },
  { immediate: true }
)

// NNTable shows its loading skeleton after each options update until its items
// change; they never change on their own here, so hand it a fresh array.
function onFilter() {
  rows.value = toRows()
}
</script>

<style scoped>
/* All the rows of a chunk are listed at once, so NNTable's paging footer
   ("1-10 of many") would be misleading; "Show more" pages instead. */
.sponsor-model-import-diff-table :deep(.v-data-table-footer) {
  display: none;
}
</style>
