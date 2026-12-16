<template>
  <NNTable
    ref="table"
    table-id="codelist-picker-terms"
    :headers="headers"
    :items="terms"
    :items-length="total"
    item-value="term_uid"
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
    @filter="fetchTerms"
  >
    <template #[`item.attributes.synonyms`]="{ item }">
      <div v-for="synonym in item.attributes.synonyms" :key="synonym">
        &#9679; {{ synonym }}
      </div>
    </template>
    <template #[`item.codelists.codelist_submission_value`]="{ item }">
      <div class="d-flex flex-column align-start ga-1 my-1">
        <v-chip
          v-for="codelist in item.codelists"
          :key="codelist.codelist_uid"
          size="small"
          color="nnBaseBlue"
          :variant="
            selected?.codelist_uid === codelist.codelist_uid
              ? 'flat'
              : 'outlined'
          "
          class="text-wrap h-auto py-1"
          :data-cy="`codelist-picker-row-${codelist.codelist_uid}`"
          @click.stop="select(codelist)"
        >
          {{ codelist.codelist_submission_value }}
        </v-chip>
      </div>
    </template>
  </NNTable>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import termsApi from '@/api/controlledTerminology/terms'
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

// The columns of the Terms page that matter to find the codelist of a term
const headers = [
  { title: t('_global.library'), key: 'library_name' },
  {
    title: t('TermsView.sponsor_name'),
    key: 'name.sponsor_preferred_name',
  },
  {
    title: t('TermsView.codelist_submvals'),
    key: 'codelists.codelist_submission_value',
    sortable: false,
  },
  { title: t('CtCatalogueTable.concept_id'), key: 'attributes.concept_id' },
  {
    title: t('CtCatalogueTable.nci_pref_name'),
    key: 'attributes.nci_preferred_name',
  },
  {
    title: t('TermsView.synonyms'),
    key: 'attributes.synonyms',
    sortable: false,
  },
  { title: t('_global.definition'), key: 'attributes.definition' },
]

// Which fields can be searched is declared by the API
const { schema: tableSchema } = useTableSchema(() => termsApi.getTableSchema())
// Shown in the search hint until the schema is loaded
const defaultSearchLabels = [
  'name.sponsor_preferred_name',
  'attributes.nci_preferred_name',
  'attributes.synonyms',
].map((key) => headers.find((header) => header.key === key).title)

const terms = ref([])
const total = ref(0)
const table = ref()

function select(codelist) {
  selected.value = {
    codelist_uid: codelist.codelist_uid,
    sponsor_preferred_name: codelist.codelist_name,
    submission_value: codelist.codelist_submission_value,
    library_name: codelist.library_name,
  }
}

function fetchTerms(filters, options, filtersUpdated) {
  const params = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  if (props.onlyOrdinal) {
    params.only_ordinal_codelists = true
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
  termsApi
    .getAll(params)
    .then((resp) => {
      terms.value = resp.data.items
      total.value = resp.data.total
    })
    .catch(() => {
      terms.value = []
      total.value = 0
    })
}

watch(
  () => [props.onlyOrdinal, props.onlyResponse],
  () => table.value.filterTable({ page: 1 })
)
</script>
