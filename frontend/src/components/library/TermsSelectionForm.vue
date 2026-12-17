<template>
  <SimpleFormDialog
    content-class="h-100"
    :title="props.title"
    :open="props.open"
    @close="close"
    @submit="submit"
  >
    <template #body>
      <template v-if="props.open">
        <CodelistPicker
          v-if="!props.pairedCodelistMode"
          v-model="selectedCodelist"
          only-response-by-default
        />
        <div v-if="termsCodelistUid" class="mt-4">
          <div class="dialog-title mb-2">
            {{ $t('TermsSelectionForm.select_terms') }}
          </div>
          <NNTable
            :key="termsCodelistUid"
            ref="termsTable"
            table-id="terms-selection-terms"
            :headers="termHeaders"
            :items="terms"
            :items-length="totalTerms"
            item-value="term_uid"
            :show-select="props.multiple"
            hide-default-switches
            hide-export-button
            disable-filtering
            :modifiable-table="false"
            elevation="0"
            :table-height="props.pairedCodelistMode ? '55vh' : '35vh'"
            advanced-search
            :search-key="null"
            :search-fields="[sponsorNameLabel]"
            :table-schema="tableSchema"
            @filter="fetchTerms"
          >
            <template v-if="!props.multiple" #[`item.select`]="{ item }">
              <v-radio-group v-model="selectedTerm" hide-details>
                <v-radio :value="item.term_uid" />
              </v-radio-group>
            </template>
          </NNTable>
        </div>
      </template>
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import codelistApi from '@/api/controlledTerminology/codelists'
import pairedCodelistApi from '@/api/controlledTerminology/pairedCodelists'
import CodelistPicker from '@/components/library/CodelistPicker.vue'
import NNTable from '@/components/tools/NNTable.vue'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import filteringParameters from '@/utils/filteringParameters'
import { useTableSchema } from '@/composables/tableSchema'

const props = defineProps({
  open: Boolean,
  title: {
    type: String,
    default: null,
  },
  // The terms of the codelist and of its paired codelist, with the
  // submission values of both, instead of choosing a codelist
  pairedCodelistMode: {
    type: Boolean,
    default: false,
  },
  multiple: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['close', 'selected'])

const codelist = defineModel('codelist', { type: String })
const termSelection = defineModel('termSelection', { type: [String, Array] })

const { t } = useI18n()

// The columns of the terms of a codelist, as on the page of the codelist
const termHeaders = computed(() => {
  const submissionValues = props.pairedCodelistMode
    ? [
        {
          title: t('TermsSelectionForm.name_submission_value'),
          key: 'name_submission_value',
        },
        {
          title: t('TermsSelectionForm.code_submission_value'),
          key: 'code_submission_value',
        },
      ]
    : [
        {
          title: t('CodelistTermsView.submission_value'),
          key: 'submission_value',
        },
      ]
  const headers = [
    { title: t('_global.library'), key: 'library_name' },
    {
      title: t('CodelistTermsView.sponsor_name'),
      key: 'sponsor_preferred_name',
    },
    ...submissionValues,
    { title: t('CtCatalogueTable.concept_id'), key: 'concept_id' },
    {
      title: t('CtCatalogueTable.nci_pref_name'),
      key: 'nci_preferred_name',
    },
    { title: t('_global.definition'), key: 'definition' },
  ]
  if (!props.multiple) {
    headers.unshift({
      title: '',
      key: 'select',
      sortable: false,
      width: '50px',
    })
  }
  return headers
})
const sponsorNameLabel = t('CodelistTermsView.sponsor_name')

// Which fields can be searched is declared by the API
const { schema: tableSchema } = useTableSchema(() =>
  props.pairedCodelistMode
    ? pairedCodelistApi.getTermsTableSchema()
    : codelistApi.getTermsTableSchema()
)

const selectedCodelist = ref(null)
const selectedTerm = ref(null)
const terms = ref([])
const termsTable = ref()
const totalTerms = ref(0)

const termsCodelistUid = computed(() =>
  props.pairedCodelistMode
    ? codelist.value
    : selectedCodelist.value?.codelist_uid
)

function fetchTerms(filters, options, filtersUpdated) {
  const params = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  const searchTerm = (options?.search ?? termsTable.value?.search ?? '').trim()
  if (searchTerm) {
    params.search = searchTerm
    params.search_mode = termsTable.value?.searchMode
    if (termsTable.value?.searchFieldsParam) {
      params.search_fields = termsTable.value.searchFieldsParam
    }
  }
  const api = props.pairedCodelistMode ? pairedCodelistApi : codelistApi
  api
    .getCodelistTerms(termsCodelistUid.value, params)
    .then((resp) => {
      terms.value = resp.data.items
      totalTerms.value = resp.data.total
    })
    .catch(() => {
      terms.value = []
      totalTerms.value = 0
    })
}

function reset() {
  selectedCodelist.value = null
  selectedTerm.value = null
  terms.value = []
  totalTerms.value = 0
}

function close() {
  reset()
  emit('close')
}

function submit() {
  if (!props.pairedCodelistMode) {
    codelist.value = selectedCodelist.value?.codelist_uid ?? null
  }
  if (props.multiple) {
    const selected = termsTable.value?.selected || []
    termSelection.value = selected.map((item) => item.term_uid)
  } else {
    termSelection.value = selectedTerm.value
  }
  emit('selected')
  close()
}

// The terms and the selection of the previous codelist do not apply to another
watch(termsCodelistUid, () => {
  selectedTerm.value = null
  terms.value = []
  totalTerms.value = 0
})
</script>
