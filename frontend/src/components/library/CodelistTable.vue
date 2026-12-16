<template>
  <NNTable
    ref="table"
    table-id="library-codelists-table"
    :headers="tableHeaders"
    :items="codelists"
    :items-length="total"
    item-value="codelist_uid"
    density="compact"
    :column-data-resource="columnDataResource"
    :column-data-parameters="getPackageObject()"
    :library="library"
    :disable-filtering="!displayTableToolbar"
    advanced-search
    :search-key="null"
    :search-fields="defaultSearchLabels"
    :table-schema="tableSchema"
    allow-semantic-search
    :export-config="{
      dataUrlParams: exportUrlParams,
      objectLabel: 'Codelists',
      dataUrl: columnDataResource,
    }"
    @filter="fetchCodelists"
  >
    <template #actions="">
      <slot name="extraActions" />
      <v-btn
        v-if="!readOnly"
        data-cy="add-sponsor-codelist"
        class="ml-2"
        icon
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        :disabled="!accessGuard.checkPermission($roles.LIBRARY_WRITE)"
        @click.stop="showCreationForm = true"
      >
        <v-icon>mdi-plus</v-icon>
        <v-tooltip activator="parent" location="top">
          {{ $t('CodelistCreationForm.title') }}
        </v-tooltip>
      </v-btn>
    </template>
    <template #beforeToolbar>
      <slot name="beforeToolbar" />
    </template>
    <template #[`item.actions`]="{ item }">
      <ActionsMenu :actions="actions" :item="item" />
    </template>
    <template #[`item.score`]="{ item }">
      <SimilarityScore :score="item.score" />
    </template>
    <template #[`item.name.template_parameter`]="{ item }">
      {{ $filters.yesno(item.name.template_parameter) }}
    </template>
    <template #[`item.name.is_ordinal`]="{ item }">
      {{ $filters.yesno(item.name.is_ordinal) }}
    </template>
    <template #[`item.name.status`]="{ item }">
      <StatusChip :status="item.name.status" />
    </template>
    <template #[`item.name.start_date`]="{ item }">
      {{ $filters.date(item.name.start_date) }}
    </template>
    <template #[`item.attributes.extensible`]="{ item }">
      {{ $filters.yesno(item.attributes.extensible) }}
    </template>
    <template #[`item.attributes.status`]="{ item }">
      <StatusChip :status="item.attributes.status" />
    </template>
    <template #[`item.attributes.start_date`]="{ item }">
      {{ $filters.date(item.attributes.start_date) }}
    </template>
  </NNTable>
  <v-dialog
    v-if="!readOnly"
    v-model="showCreationForm"
    persistent
    max-width="1200px"
  >
    <CodelistCreationForm
      :default-library-name="library"
      @close="showCreationForm = false"
      @created="goToCodelist"
    />
  </v-dialog>
  <v-dialog
    v-model="showSponsorValuesHistory"
    persistent
    :fullscreen="$globals.historyDialogFullscreen"
    @keydown.esc="closeHistory"
  >
    <HistoryTable
      :title="historyTitle"
      :headers="historyHeaders"
      :items="historyItems"
      :items-total="historyItems.length"
      @close="closeHistory"
    />
  </v-dialog>
</template>

<script setup>
import { computed, inject, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import controlledTerminology from '@/api/controlledTerminology'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import CodelistCreationForm from '@/components/library/CodelistCreationForm.vue'
import SimilarityScore from '@/components/library/SimilarityScore.vue'
import dataFormating from '@/utils/dataFormating'
import HistoryTable from '@/components/tools/HistoryTable.vue'
import NNTable from '@/components/tools/NNTable.vue'
import StatusChip from '@/components/tools/StatusChip.vue'
import filteringParameters from '@/utils/filteringParameters'
import { useAccessGuard } from '@/composables/accessGuard'
import { useTableSchema } from '@/composables/tableSchema'

const notificationHub = inject('notificationHub')
const roles = inject('roles')
const props = defineProps({
  catalogue: {
    type: String,
    default: null,
    required: false,
  },
  package: {
    type: Object,
    default: null,
    required: false,
  },
  readOnly: {
    type: Boolean,
    default: false,
  },
  columnDataResource: {
    type: String,
    default: null,
  },
  library: {
    type: String,
    default: null,
  },
  displayRowActions: {
    type: Boolean,
    default: true,
  },
  displayTableToolbar: {
    type: Boolean,
    default: true,
  },
  sponsor: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['openCodelistTerms'])
const accessGuard = useAccessGuard()
const { t } = useI18n()
const router = useRouter()

const codelists = ref([])
const headers = ref([
  { title: '', key: 'actions', width: '1%' },
  { title: t('_global.library'), key: 'library_name' },
  {
    title: t('CtCatalogueTable.sponsor_pref_name'),
    key: 'name.name',
    width: '15%',
  },
  {
    title: t('CodelistAttributesForm.codelist_type'),
    key: 'name.codelist_type',
  },
  {
    title: t('CtCatalogueTable.template_parameter'),
    key: 'name.template_parameter',
  },
  { title: t('CodeListDetail.is_ordinal'), key: 'name.is_ordinal' },
  { title: t('CtCatalogueTable.cd_status'), key: 'name.status' },
  { title: t('CtCatalogueTable.modified_name'), key: 'name.start_date' },
  { title: t('CtCatalogueTable.concept_id'), key: 'codelist_uid' },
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
  {
    title: t('CtCatalogueTable.paired_with'),
    key: 'paired_codelist.name',
  },
  { title: t('CtCatalogueTable.extensible'), key: 'attributes.extensible' },
  { title: t('CtCatalogueTable.attr_status'), key: 'attributes.status' },
  {
    title: t('CtCatalogueTable.modified_attributes'),
    key: 'attributes.start_date',
  },
])

// The ranked search types return the same items as the standard listing plus a
// score, ordered best first. Only the similarity of a semantic search (0 to 1)
// means something to a user, so it is the only one displayed.
const RANKED_SEARCH_MODES = ['semantic', 'fulltext']
const semanticResultsShown = ref(false)
const semanticHeaders = computed(() => [
  {
    title: t('CodelistTable.similarity'),
    key: 'score',
    sortable: false,
    icon: 'mdi-creation',
    help: t('CodelistTable.similarity_help'),
    noMenu: true,
    width: '1%',
  },
  ...headers.value,
])
const tableHeaders = computed(() =>
  semanticResultsShown.value ? semanticHeaders.value : headers.value
)
// Which fields can be searched and filtered is declared by the API
const { schema: tableSchema } = useTableSchema(() =>
  controlledTerminology.getCodelistsTableSchema()
)
// Shown in the search hint until the schema is loaded
const defaultSearchLabels = computed(() =>
  ['name.name', 'attributes.nci_preferred_name'].map(
    (key) => headers.value.find((header) => header.key === key).title
  )
)

const historyHeaders = [
  { title: t('_global.library'), key: 'library_name' },
  { title: t('_global.name'), key: 'name' },
  {
    title: t('CtCatalogueTable.template_parameter'),
    key: 'template_parameter',
  },
  { title: t('HistoryTable.change_description'), key: 'change_description' },
  { title: t('_global.status'), key: 'status' },
  { title: t('_global.version'), key: 'version' },
]

const historyItems = ref([])
const showCreationForm = ref(false)
const showSponsorValuesHistory = ref(false)
const selectedCodelist = ref(null)
const total = ref(0)
const savedFilters = ref('')
const table = ref()

const historyTitle = computed(() => {
  if (selectedCodelist.value) {
    return t('CodelistTable.history_title', {
      codelist: selectedCodelist.value.codelist_uid,
    })
  }
  return ''
})

const exportUrlParams = computed(() => {
  const params = {}
  if (props.library) {
    params.library_name = props.library
  }
  if (props.package) {
    params.package = props.package.name
  }
  if (props.catalogue && props.catalogue !== 'All') {
    params.catalogue_name = props.catalogue
  }
  return params
})

function getPackageObject() {
  const result = {}
  if (props.catalogue && props.catalogue !== 'All') {
    result.catalogue_name = props.catalogue
  }
  if (props.package) {
    result.package = props.package.name
  }
  return result
}

// Parameters restricting the codelists to the library and catalogue/package.
function getScopeParameters() {
  const params = { library_name: props.library }
  if (props.package) {
    params.package = props.package.name
    if (props.sponsor) {
      params.is_sponsor = true
    }
  } else if (props.catalogue && props.catalogue !== 'All') {
    params.catalogue_name = props.catalogue
  }
  return params
}

function fetchCodelists(filters, options, filtersUpdated) {
  if (!filters && savedFilters.value) {
    filters = savedFilters.value
  }
  const params = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  savedFilters.value = filters
  const searchTerm = (options?.search ?? table.value?.search ?? '').trim()
  if (searchTerm) {
    params.search = searchTerm
    params.search_mode = table.value?.searchMode
    if (table.value?.searchFieldsParam) {
      params.search_fields = table.value.searchFieldsParam
    }
  }
  Object.assign(params, getScopeParameters())
  controlledTerminology
    .getCodelists(params)
    .then((resp) => {
      semanticResultsShown.value = params.search_mode === 'semantic'
      codelists.value = resp.data.items
      total.value = resp.data.total
    })
    .catch(() => {
      if (RANKED_SEARCH_MODES.includes(params.search_mode)) {
        codelists.value = []
        total.value = 0
      }
    })
}

function goToCodelist(codelist) {
  router.push({
    name: 'CodeListDetail',
    params: {
      catalogue_name: codelist.catalogue_name,
      codelist_id: codelist.codelist_uid,
    },
  })
  notificationHub.add({ msg: t('CodelistCreationForm.add_success') })
}

function openCodelistDetail(codelist) {
  router.push({
    name: 'CodeListDetail',
    params: {
      catalogue_name: props.catalogue,
      codelist_id: codelist.codelist_uid,
    },
  })
}

function openCodelistTerms(codelist) {
  const params = { codelist }
  if (props.catalogue) {
    params.catalogueName = props.catalogue
  }
  if (props.package) {
    params.packageName = props.package.name
  }
  emit('openCodelistTerms', params)
}

async function openCodelistHistory(codelist) {
  selectedCodelist.value = codelist
  const resp = await controlledTerminology.getCodelistNamesVersions(
    codelist.codelist_uid
  )
  historyItems.value = resp.data
  for (const item of historyItems.value) {
    if (item.template_parameter !== undefined) {
      item.template_parameter = dataFormating.yesno(item.template_parameter)
    }
  }
  showSponsorValuesHistory.value = true
}

function closeHistory() {
  showSponsorValuesHistory.value = false
}

function refresh() {
  table.value.filterTable()
}

const actions = [
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    iconColor: 'primary',
    condition: () => !props.readOnly,
    accessRole: roles.LIBRARY_WRITE,
    click: openCodelistDetail,
  },
  {
    label: t('CodelistTable.show_terms'),
    icon: 'mdi-dots-horizontal-circle-outline',
    click: openCodelistTerms,
  },
  {
    label: t('_global.history'),
    icon: 'mdi-history',
    click: openCodelistHistory,
  },
]

if (!props.displayRowActions) {
  headers.value.splice(0, 1)
}

defineExpose({
  refresh,
})
</script>
