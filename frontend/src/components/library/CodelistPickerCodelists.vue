<template>
  <NNTable
    ref="table"
    table-id="codelist-picker-codelists"
    :headers="headers"
    :items="codelists"
    :items-length="total"
    item-value="codelist_uid"
    hide-default-switches
    hide-export-button
    disable-filtering
    :modifiable-table="false"
    elevation="0"
    table-height="30vh"
    advanced-search
    :search-key="null"
    :search-fields="defaultSearchLabels"
    :table-schema="tableSchema"
    @filter="fetchCodelists"
  >
    <template #[`item.select`]="{ item }">
      <div
        class="d-flex justify-center"
        :data-cy="`codelist-picker-row-${item.codelist_uid}`"
        @click.stop="select(item)"
      >
        <v-radio
          :model-value="selected?.codelist_uid"
          :value="item.codelist_uid"
          hide-details
          @update:model-value="select(item)"
        />
      </div>
    </template>
  </NNTable>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import controlledTerminology from '@/api/controlledTerminology'
import NNTable from '@/components/tools/NNTable.vue'
import filteringParameters from '@/utils/filteringParameters'
import { useTableSchema } from '@/composables/tableSchema'

const props = defineProps({
  onlyOrdinal: {
    type: Boolean,
    default: false,
  },
  onlyResponse: {
    type: Boolean,
    default: false,
  },
})

// The codelist picked: { codelist_uid, sponsor_preferred_name, submission_value, library_name }
const selected = defineModel({ type: Object, default: null })

const { t } = useI18n()

const headers = [
  { title: '', key: 'select', sortable: false, width: '50px' },
  { title: t('_global.library'), key: 'library_name' },
  { title: t('CtCatalogueTable.sponsor_pref_name'), key: 'name.name' },
  {
    title: t('CtCatalogueTable.submission_value'),
    key: 'attributes.submission_value',
  },
  { title: t('CtCatalogueTable.cd_name'), key: 'attributes.name' },
  {
    title: t('CtCatalogueTable.nci_pref_name'),
    key: 'attributes.nci_preferred_name',
  },
  { title: t('_global.definition'), key: 'attributes.definition' },
  { title: t('CtCatalogueTable.concept_id'), key: 'codelist_uid' },
]

// Which fields can be searched is declared by the API
const { schema: tableSchema } = useTableSchema(() =>
  controlledTerminology.getCodelistsTableSchema()
)
// Shown in the search hint until the schema is loaded
const defaultSearchLabels = ['name.name', 'attributes.nci_preferred_name'].map(
  (key) => headers.find((header) => header.key === key).title
)

const codelists = ref([])
const total = ref(0)
const table = ref()

function select(item) {
  selected.value = {
    codelist_uid: item.codelist_uid,
    sponsor_preferred_name: item.name.name,
    submission_value: item.attributes.submission_value,
    library_name: item.library_name,
  }
}

function fetchCodelists(filters, options, filtersUpdated) {
  const params = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  if (props.onlyOrdinal) {
    params.filters = JSON.stringify({
      ...JSON.parse(params.filters ?? '{}'),
      'name.is_ordinal': { v: [true] },
    })
  }
  if (props.onlyResponse) {
    params.only_response_codelists = true
  }
  const searchTerm = (options?.search ?? table.value?.search ?? '').trim()
  if (searchTerm) {
    params.search = searchTerm
    params.search_mode = table.value?.searchMode
    if (table.value?.searchFieldsParam) {
      params.search_fields = table.value.searchFieldsParam
    }
  }
  controlledTerminology
    .getCodelists(params)
    .then((resp) => {
      codelists.value = resp.data.items
      total.value = resp.data.total
    })
    .catch(() => {
      codelists.value = []
      total.value = 0
    })
}

watch(
  () => [props.onlyOrdinal, props.onlyResponse],
  () => table.value.filterTable({ page: 1 })
)
</script>
