<template>
  <div class="pa-4 bg-white">
    <div class="view-header mb-4">
      <v-btn-toggle
        v-model="viewMode"
        mandatory
        density="compact"
        color="nnBaseBlue"
        divided
        variant="outlined"
        class="layoutSelector text-body-medium"
        :data-cy="`${kind}-view-toggle`"
      >
        <v-btn value="cards" prepend-icon="mdi-view-agenda-outline">
          {{ $t('StudyFactorLevels.cards_view') }}
        </v-btn>
        <v-btn value="table" prepend-icon="mdi-table">
          {{ $t('StudyFactorLevels.table_view') }}
        </v-btn>
      </v-btn-toggle>
      <div v-if="viewMode === 'cards'" class="header-actions">
        <v-btn
          variant="outlined"
          color="nnBaseBlue"
          icon
          size="small"
          :aria-label="$t(`${ns}.add_factor`)"
          :data-cy="`add-study-${kind}-factor`"
          :disabled="!canEdit"
          @click="openFactorForm()"
        >
          <v-icon>mdi-plus</v-icon>
          <v-tooltip activator="parent" location="top">
            {{ $t(`${ns}.add_factor`) }}
          </v-tooltip>
        </v-btn>
        <v-btn
          class="ml-2"
          variant="outlined"
          color="nnBaseBlue"
          icon
          size="small"
          :aria-label="$t('NNTableTooltips.history')"
          :data-cy="`${kind}-factors-history`"
          @click="openFactorsHistory"
        >
          <v-icon>mdi-history</v-icon>
          <v-tooltip activator="parent" location="top">
            {{ $t('NNTableTooltips.history') }}
          </v-tooltip>
        </v-btn>
        <v-btn
          class="ml-2"
          variant="outlined"
          color="nnBaseBlue"
          icon
          size="small"
          :aria-label="$t(`${ns}.levels_history_title`)"
          :data-cy="`${kind}-levels-history`"
          @click="openLevelsHistory"
        >
          <v-icon>mdi-history</v-icon>
          <v-tooltip activator="parent" location="top">
            {{ $t(`${ns}.levels_history_title`) }}
          </v-tooltip>
        </v-btn>
      </div>
    </div>

    <StudyFactorLevelTable
      v-if="viewMode === 'table'"
      v-bind="viewProps"
      :loading="loading"
      :fetch-factors-history="fetchFactorsHistory"
      :factor-history-headers="factorHistoryHeaders"
      @levels-history="openLevelsHistory"
      @add-factor="openFactorForm()"
      @add-level="(factorUid) => openLevelForm(null, factorUid)"
      @reorder="reorder"
      @filter="onTableFilter"
    />
    <template v-else>
      <v-progress-linear v-if="loading" indeterminate class="mb-4" />
      <div v-else-if="!factors.length" class="text-medium-emphasis">
        {{ $t('StudyFactorLevelCards.no_factors') }}
      </div>
      <StudyFactorLevelCards
        v-else
        v-bind="viewProps"
        @add-level="(factorUid) => openLevelForm(null, factorUid)"
        @reorder="reorder"
      />
    </template>

    <component
      :is="factorForm"
      :open="showFactorForm"
      :edited-factor="factorToEdit"
      :activity-instances="formInstanceOptions"
      :activity-instances-loading="instancesLoading"
      @search-instances="searchActivityInstances"
      @close="closeFactorForm"
      @saved="refresh"
    />
    <component
      :is="levelForm"
      :open="showLevelForm"
      :edited-level="levelToEdit"
      :default-factor-uid="defaultFactorUid"
      :factors="allFactors"
      @close="closeLevelForm"
      @saved="refresh"
    />
    <v-dialog
      v-model="showHistory"
      persistent
      :fullscreen="$globals.historyDialogFullscreen"
      @keydown.esc="closeHistory"
    >
      <HistoryTable
        :title="historyTitle"
        :headers="historyHeaders"
        :items="historyItems"
        :items-total="historyItems.length"
        :identity-key="historyIdentityKey"
        @close="closeHistory"
      />
    </v-dialog>
    <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
  </div>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import activitiesApi from '@/api/activities'
import studySubgroupsApi from '@/api/studySubgroups'
import studyStratificationsApi from '@/api/studyStratifications'
import activityInstanceClasses from '@/constants/activityInstanceClasses'
import StudySubgroupFactorForm from '@/components/studies/StudySubgroupFactorForm.vue'
import StudySubgroupLevelForm from '@/components/studies/StudySubgroupLevelForm.vue'
import StudyStratificationFactorForm from '@/components/studies/StudyStratificationFactorForm.vue'
import StudyStratificationLevelForm from '@/components/studies/StudyStratificationLevelForm.vue'
import StudyFactorLevelCards from '@/components/studies/StudyFactorLevelCards.vue'
import StudyFactorLevelTable from '@/components/studies/StudyFactorLevelTable.vue'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import HistoryTable from '@/components/tools/HistoryTable.vue'
import filteringParameters from '@/utils/filteringParameters'
import { useAccessGuard } from '@/composables/accessGuard'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const props = defineProps({
  kind: {
    type: String,
    required: true,
    validator: (value) => ['subgroup', 'stratification'].includes(value),
  },
})

const kinds = {
  subgroup: {
    api: studySubgroupsApi,
    ns: 'StudySubgroups',
    factorForm: StudySubgroupFactorForm,
    levelForm: StudySubgroupLevelForm,
  },
  stratification: {
    api: studyStratificationsApi,
    ns: 'StudyStratifications',
    factorForm: StudyStratificationFactorForm,
    levelForm: StudyStratificationLevelForm,
  },
}
const { api, ns, factorForm, levelForm } = kinds[props.kind]
const factorUidKey = `${props.kind}_factor_uid`
const levelUidKey = `${props.kind}_level_uid`

const { t } = useI18n()
const notificationHub = inject('notificationHub')
const roles = inject('roles')
const studiesGeneralStore = useStudiesGeneralStore()
const accessGuard = useAccessGuard()
const confirm = ref()

const viewStorageKey = `study-${props.kind}-view-mode`
const viewMode = ref(
  localStorage.getItem(viewStorageKey) === 'table' ? 'table' : 'cards'
)
watch(viewMode, (value) => {
  localStorage.setItem(viewStorageKey, value)
  // The table loads its own page when it mounts
  if (value === 'cards') refresh()
})

const studyUid = computed(() => studiesGeneralStore.selectedStudy.uid)
const canEdit = computed(
  () =>
    accessGuard.checkPermission(roles.STUDY_WRITE) &&
    studiesGeneralStore.selectedStudyVersion === null
)

const loading = ref(false)
const factors = ref([])
const levels = ref([])
// Names of the instances in use, and the options matching the dropdown search
const activityInstances = ref([])
const activityInstanceOptions = ref([])
const instancesLoading = ref(false)
const formInstanceOptions = computed(() => {
  const known = new Set(activityInstanceOptions.value.map((i) => i.uid))
  return [
    ...activityInstances.value.filter((i) => !known.has(i.uid)),
    ...activityInstanceOptions.value,
  ]
})

const showFactorForm = ref(false)
const factorToEdit = ref({})
const showLevelForm = ref(false)
const levelToEdit = ref({})
const defaultFactorUid = ref(null)

const showHistory = ref(false)
const historyItems = ref([])
const historyTitle = ref('')
const historyIdentityKey = ref(factorUidKey)
const baseHistoryHeaders = [
  { title: '#', key: 'order' },
  { title: t(`${ns}.name`), key: 'name' },
  { title: t(`${ns}.short_name`), key: 'short_name' },
  { title: t(`${ns}.code`), key: 'code' },
  { title: t('_global.description'), key: 'description' },
]
const auditHistoryHeaders = [
  { title: t('_global.modified'), key: 'start_date' },
  { title: t('_global.modified_by'), key: 'author_username' },
]

const factorHistoryHeaders = [
  ...baseHistoryHeaders,
  { title: t(`${ns}.activity_instance`), key: 'activity_instance_name' },
  ...auditHistoryHeaders,
]
const levelHistoryHeaders = [
  ...baseHistoryHeaders,
  { title: t(`${ns}.data_response_value`), key: 'data_response_value_name' },
  ...auditHistoryHeaders,
]
const historyHeaders = ref(factorHistoryHeaders)

const editCondition = () => !studiesGeneralStore.selectedStudyVersion
const factorActions = [
  {
    label: t('_global.update_activity_instance_version'),
    icon: 'mdi-bell-outline',
    iconColor: 'error',
    condition: (factor) =>
      editCondition() && factor.is_activity_instance_updated,
    click: updateActivityInstanceVersion,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    iconColor: 'primary',
    disabled: (factor) =>
      !editCondition() || factor.is_activity_instance_updated,
    click: (factor) => openFactorForm(factor),
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.delete'),
    icon: 'mdi-delete-outline',
    iconColor: 'error',
    condition: editCondition,
    click: deleteFactor,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.history'),
    icon: 'mdi-history',
    click: openFactorHistory,
  },
]
const levelActions = [
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    iconColor: 'primary',
    disabled: (level) =>
      !editCondition() ||
      factors.value.find(
        (factor) => factor[factorUidKey] === level[factorUidKey]
      )?.is_activity_instance_updated,
    click: (level) => openLevelForm(level),
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.delete'),
    icon: 'mdi-delete-outline',
    iconColor: 'error',
    condition: editCondition,
    click: deleteLevel,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.history'),
    icon: 'mdi-history',
    click: openLevelHistory,
  },
]

onMounted(async () => {
  if (viewMode.value === 'cards') await refresh()
})

// Server-side paging, filtering and search parameters of the table view
const tableParams = ref({ page_size: 10, total_count: true })
const total = ref(0)
// Every factor, for the level form, loaded when it opens
const allFactors = ref([])

function onTableFilter(filters, options, filtersUpdated) {
  tableParams.value = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  if (options?.search) {
    const searchFilter = { '*': { v: [options.search] } }
    tableParams.value.filters = JSON.stringify({
      ...JSON.parse(tableParams.value.filters ?? '{}'),
      ...searchFilter,
    })
  }
  refresh()
}

async function refresh() {
  loading.value = true
  try {
    const paged = viewMode.value === 'table'
    const factorsResp = await api.getFactors(
      studyUid.value,
      paged ? tableParams.value : { page_size: 0 }
    )
    total.value = factorsResp.data.total ?? factorsResp.data.items.length
    factors.value = [...factorsResp.data.items].sort(
      (a, b) => a.order - b.order
    )
    // The levels of the factors shown only
    const factorUids = factors.value.map((factor) => factor[factorUidKey])
    const [, levelsResp] = await Promise.all([
      fetchUsedActivityInstances(),
      factorUids.length
        ? api.getLevels(studyUid.value, {
            page_size: 0,
            filters: JSON.stringify({ [factorUidKey]: { v: factorUids } }),
          })
        : { data: { items: [] } },
    ])
    levels.value = [...levelsResp.data.items].sort((a, b) => a.order - b.order)
  } finally {
    loading.value = false
  }
}

const INSTANCE_FILTERS = {
  'activity_instance_class.name': {
    v: [activityInstanceClasses.CATEGORIC_FINDINGS],
  },
  status: { v: ['Final'] },
}

function toOption(item) {
  return { uid: item.uid, title: item.name || item.uid }
}

async function searchActivityInstances(term) {
  instancesLoading.value = true
  try {
    const resp = await activitiesApi.get(
      {
        page_size: 20,
        // the API rejects an empty `search`
        ...(term ? { search: term } : {}),
        filters: JSON.stringify(INSTANCE_FILTERS),
      },
      'activity-instances'
    )
    activityInstanceOptions.value = resp.data.items.map(toOption)
  } finally {
    instancesLoading.value = false
  }
}

async function fetchUsedActivityInstances() {
  const uids = [
    ...new Set(
      factors.value
        .map((factor) => factor.activity_instance_uid)
        .filter(Boolean)
    ),
  ]
  if (!uids.length) {
    activityInstances.value = []
    return
  }
  const resp = await activitiesApi.get(
    { page_size: 0, filters: JSON.stringify({ uid: { v: uids } }) },
    'activity-instances'
  )
  activityInstances.value = resp.data.items.map(toOption)
}

function instanceName(factor) {
  // the name of the pinned version, not the latest one in the library
  return (
    factor.activity_instance_name ||
    activityInstances.value.find(
      (instance) => instance.uid === factor.activity_instance_uid
    )?.title ||
    ''
  )
}

const viewProps = computed(() => ({
  kind: props.kind,
  factors: factors.value,
  total: total.value,
  levels: levels.value,
  canEdit: canEdit.value,
  instanceName,
  factorActions,
  levelActions,
}))

function levelsOf(factor) {
  return levels.value.filter(
    (level) => level[factorUidKey] === factor[factorUidKey]
  )
}

function openFactorForm(factor = null) {
  factorToEdit.value = factor ?? {}
  showFactorForm.value = true
}

function closeFactorForm() {
  showFactorForm.value = false
  factorToEdit.value = {}
}

async function openLevelForm(level = null, factorUid = null) {
  // The table only holds one page of factors, the form needs all of them
  allFactors.value =
    viewMode.value === 'table'
      ? (await api.getFactors(studyUid.value, { page_size: 0 })).data.items
      : factors.value
  levelToEdit.value = level ?? {}
  defaultFactorUid.value = factorUid
  showLevelForm.value = true
}

function closeLevelForm() {
  showLevelForm.value = false
  levelToEdit.value = {}
  defaultFactorUid.value = null
}

// Re-submitting the linked instance pins the factor to its latest version
async function updateActivityInstanceVersion(factor) {
  const withValue = levelsOf(factor).filter(
    (level) => level.data_response_value_uid
  )
  if (withValue.length) {
    // The offered terms are those of the latest version being accepted
    const offered = (
      await api.getFactorDataResponseValues(
        studyUid.value,
        factor[factorUidKey]
      )
    ).data.map((term) => term.term_uid)
    const losing = withValue.filter(
      (level) => !offered.includes(level.data_response_value_uid)
    )
    const msg = t('StudyFactorLevels.confirm_clear_data_response_values', {
      levels: losing
        .map((level) => `${level.name} (${level.data_response_value_name})`)
        .join(', '),
    })
    if (losing.length && !(await confirm.value.open(msg, { type: 'warning' })))
      return
  }
  await api.editFactor(studyUid.value, factor[factorUidKey], {
    activity_instance_uid: factor.activity_instance_uid,
  })
  notificationHub.add({ msg: t('_global.activity_instance_version_updated') })
  await refresh()
}

async function deleteFactor(factor) {
  if (levelsOf(factor).length) {
    const options = {
      type: 'warning',
      cancelLabel: t('_global.cancel'),
      agreeLabel: t('_global.continue'),
    }
    const confirmed = await confirm.value.open(
      t('StudyFactorLevelCards.delete_factor_with_levels', {
        count: levelsOf(factor).length,
      }),
      options
    )
    if (!confirmed) return
  }
  await api.deleteFactor(studyUid.value, factor[factorUidKey])
  notificationHub.add({ msg: t(`${ns}.factor_deleted`) })
  await refresh()
}

async function deleteLevel(level) {
  await api.deleteLevel(studyUid.value, level[levelUidKey])
  notificationHub.add({ msg: t(`${ns}.level_deleted`) })
  await refresh()
}

async function reorder(type, uid, newOrder) {
  try {
    if (type === 'factor') {
      await api.updateFactorOrder(studyUid.value, uid, newOrder)
    } else {
      await api.updateLevelOrder(studyUid.value, uid, newOrder)
    }
  } finally {
    await refresh()
  }
}

async function fetchFactorsHistory() {
  const resp = await api.getFactorsVersions(studyUid.value)
  return resp.data
}

async function openFactorsHistory() {
  historyItems.value = await fetchFactorsHistory()
  historyHeaders.value = factorHistoryHeaders
  historyIdentityKey.value = factorUidKey
  historyTitle.value = t(`${ns}.factors_history_title`)
  showHistory.value = true
}

async function openLevelsHistory() {
  const resp = await api.getLevelsVersions(studyUid.value)
  historyItems.value = resp.data
  historyHeaders.value = levelHistoryHeaders
  historyIdentityKey.value = levelUidKey
  historyTitle.value = t(`${ns}.levels_history_title`)
  showHistory.value = true
}

async function openFactorHistory(factor) {
  const resp = await api.getFactorVersions(studyUid.value, factor[factorUidKey])
  historyItems.value = resp.data
  historyHeaders.value = factorHistoryHeaders
  historyIdentityKey.value = factorUidKey
  historyTitle.value = t(`${ns}.factor_history_title`, {
    uid: factor[factorUidKey],
  })
  showHistory.value = true
}

async function openLevelHistory(level) {
  const resp = await api.getLevelVersions(studyUid.value, level[levelUidKey])
  historyItems.value = resp.data
  historyHeaders.value = levelHistoryHeaders
  historyIdentityKey.value = levelUidKey
  historyTitle.value = t(`${ns}.level_history_title`, {
    uid: level[levelUidKey],
  })
  showHistory.value = true
}

function closeHistory() {
  showHistory.value = false
  historyItems.value = []
}
</script>

<style scoped>
.view-header {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
}

.view-header .layoutSelector {
  grid-column: 2;
}

.header-actions {
  grid-column: 3;
  justify-self: end;
}

.layoutSelector {
  border-color: rgb(var(--v-theme-nnBaseBlue));
}

.layoutSelector :deep(.v-btn) {
  text-transform: none;
}
</style>
