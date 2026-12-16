<template>
  <v-card class="rounded-0">
    <v-card-title class="d-flex">
      <v-spacer />
      <v-btn
        size="small"
        color="primary"
        :title="$t('DictionarySelectionsForm.add_title')"
        icon="mdi-plus"
        data-cy="add-dictionary-selection"
        :disabled="
          !accessGuard.checkPermission(roles.STUDY_WRITE) ||
          selectedStudyVersion !== null
        "
        @click.stop="showForm = true"
      />
      <v-btn
        class="ml-2"
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        :title="$t('NNTableTooltips.history')"
        icon="mdi-history"
        data-cy="show-dictionary-selection-history"
        @click="openGlobalHistory"
      />
    </v-card-title>
    <v-card-text>
      <v-data-table
        :headers="headers"
        :items="items"
        :loading="loading"
        data-cy="data-table"
      >
        <template #[`item.actions`]="{ item }">
          <ActionsMenu :actions="actions" :item="item" />
        </template>
        <template #[`item.start_date`]="{ item }">
          {{ $filters.date(item.start_date) }}
        </template>
        <template #bottom />
      </v-data-table>
    </v-card-text>
  </v-card>
  <DictionarySelectionsForm
    :open="showForm"
    :dictionary-selection="selectedDictionarySelection"
    @close="closeForm"
    @save="fetchItems"
  />
  <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
  <v-dialog
    v-model="showHistory"
    persistent
    :fullscreen="$globals.historyDialogFullscreen"
    @keydown.esc="closeHistory"
  >
    <HistoryTable
      :title="historyTitle"
      :headers="headers"
      :items="historyItems"
      @close="closeHistory"
    />
  </v-dialog>
</template>

<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import DictionarySelectionsForm from '@/components/studies/dataStandardVersions/DictionarySelectionsForm.vue'
import HistoryTable from '@/components/tools/HistoryTable.vue'
import api from '@/api/study.js'
import { useAccessGuard } from '@/composables/accessGuard'

const { t } = useI18n()
const studiesGeneralStore = useStudiesGeneralStore()
const accessGuard = useAccessGuard()
const notificationHub = inject('notificationHub')
const roles = inject('roles')

const confirm = ref()
const items = ref([])
const historyItems = ref([])
const loading = ref(true)
const showForm = ref(false)
const showHistory = ref(false)
const selectedDictionarySelection = ref(null)

const historyTitle = computed(() => {
  return selectedDictionarySelection.value
    ? t('DictionarySelectionsTable.item_history_title', {
        item: selectedDictionarySelection.value.uid,
      })
    : t('DictionarySelectionsTable.history_title', {
        study: studiesGeneralStore.selectedStudy.uid,
      })
})

const selectedStudyVersion = computed(
  () => studiesGeneralStore.selectedStudyVersion
)

const actions = [
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    iconColor: 'primary',
    accessRole: roles.STUDY_WRITE,
    condition: () => !selectedStudyVersion.value,
    click: editItem,
  },
  {
    label: t('_global.delete'),
    icon: 'mdi-delete-outline',
    iconColor: 'error',
    accessRole: roles.STUDY_WRITE,
    condition: () => !selectedStudyVersion.value,
    click: deleteItem,
  },
  {
    label: t('_global.history'),
    icon: 'mdi-history',
    click: openItemHistory,
  },
]

const headers = [
  { title: '', key: 'actions', width: '1%' },
  {
    title: t('DictionarySelectionsTable.dictionary'),
    key: 'dictionary_term.codelist_name',
  },
  {
    title: t('DictionarySelectionsTable.term'),
    key: 'dictionary_term.name',
  },
  {
    title: t('_global.description'),
    key: 'description',
  },
  {
    title: t('_global.modified'),
    key: 'start_date',
  },
  {
    title: t('_global.modified_by'),
    key: 'author_username',
  },
]

function openGlobalHistory() {
  api
    .getStudyDictionarySelectionsAuditTrail(
      studiesGeneralStore.selectedStudy.uid
    )
    .then((resp) => {
      historyItems.value = resp.data
      showHistory.value = true
    })
}

function openItemHistory(item) {
  selectedDictionarySelection.value = item
  api
    .getStudyDictionarySelectionAuditTrail(
      studiesGeneralStore.selectedStudy.uid,
      item.uid
    )
    .then((resp) => {
      historyItems.value = resp.data
      showHistory.value = true
    })
}

function closeHistory() {
  showHistory.value = false
  selectedDictionarySelection.value = null
}

function editItem(item) {
  selectedDictionarySelection.value = item
  showForm.value = true
}

function closeForm() {
  showForm.value = false
  selectedDictionarySelection.value = null
}

async function deleteItem(item) {
  const options = { type: 'warning' }
  if (
    await confirm.value.open(
      t('DictionarySelectionsTable.confirm_delete', {
        dictionary: item.dictionary_term.codelist_name,
        term: item.dictionary_term.name,
      }),
      options
    )
  ) {
    await api.deleteStudyDictionarySelection(
      studiesGeneralStore.selectedStudy.uid,
      item.uid
    )
    fetchItems()
    notificationHub.add({
      msg: t('DictionarySelectionsTable.delete_success'),
    })
  }
}

function fetchItems() {
  loading.value = true
  api
    .getStudyDictionarySelections(studiesGeneralStore.selectedStudy.uid)
    .then((resp) => {
      items.value = resp.data
    })
    .finally(() => {
      loading.value = false
    })
}

onMounted(() => {
  fetchItems()
})
</script>
