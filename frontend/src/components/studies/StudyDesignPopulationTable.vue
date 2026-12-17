<template>
  <div>
    <NNTable
      ref="table"
      :headers="headers"
      :items="items"
      item-value="uid"
      :items-length="total"
      :export-data-url="exportDataUrl"
      export-object-label="StudyDesignPopulations"
      :column-data-resource="exportDataUrl"
      :hide-default-body="sortMode && items.length > 0"
      :history-config="{
        dataFetcher: fetchAllHistory,
        externalHeaders: historyHeaders,
        identityKey: 'uid',
        title: $t('StudyDesignPopulationTable.global_history_title'),
      }"
      @filter="fetchItems"
    >
      <template #afterSwitches>
        <div :title="$t('NNTableTooltips.reorder_content')">
          <v-switch
            v-model="sortMode"
            :label="$t('NNTable.reorder_content')"
            hide-details
            class="mr-6"
            :disabled="!accessGuard.checkPermission($roles.STUDY_WRITE)"
          />
        </div>
      </template>
      <template #actions>
        <v-btn
          data-cy="add-study-design-population"
          class="ml-2"
          icon
          size="small"
          variant="outlined"
          color="nnBaseBlue"
          :disabled="
            !accessGuard.checkPermission($roles.STUDY_WRITE) ||
            studiesGeneralStore.selectedStudyVersion !== null
          "
          @click="openCreate"
        >
          <v-icon>mdi-plus</v-icon>
          <v-tooltip activator="parent" location="top">
            {{ $t('StudyDesignPopulationForm.add_title') }}
          </v-tooltip>
        </v-btn>
      </template>
      <template #tbody>
        <tbody v-show="sortMode" ref="parent">
          <tr v-for="item in items" :key="item.uid">
            <td>
              <v-icon size="small"> mdi-sort </v-icon>
            </td>
            <td>{{ item.group_id }}</td>
            <td>{{ item.name }}</td>
            <td>{{ populationTypeLabel(item.population_type) }}</td>
            <td>
              <ul v-if="linkedCohorts(item).length" class="criteria-list">
                <li v-for="cohort in linkedCohorts(item)" :key="cohort.uid">
                  <router-link
                    :to="{
                      name: 'StudyCohortOverview',
                      params: {
                        study_id: studiesGeneralStore.selectedStudy.uid,
                        id: cohort.uid,
                      },
                    }"
                  >
                    {{ cohort.name }}
                  </router-link>
                </li>
              </ul>
              <span
                v-if="!linkedCohorts(item).length"
                class="text-disabled text-caption"
                >—</span
              >
            </td>
            <td>
              <template v-if="item.activity_instance?.name ?? ''">
                {{ item.activity_instance?.name ?? '' }}
              </template>
              <span v-else class="text-disabled text-caption">—</span>
            </td>
            <td>{{ item.definition }}</td>
            <td>{{ item.notes }}</td>
            <td>
              <ul
                v-if="criteriaByPopulation[item.uid]?.inclusion?.length"
                class="criteria-list"
              >
                <li
                  v-for="c in criteriaByPopulation[item.uid].inclusion"
                  :key="c.uid"
                >
                  {{ c.shortLabel }}
                  <v-tooltip
                    v-if="c.truncated"
                    activator="parent"
                    location="top"
                    max-width="400"
                  >
                    {{ c.label }}
                  </v-tooltip>
                </li>
              </ul>
              <span v-else class="text-disabled text-caption">—</span>
            </td>
            <td>
              <ul
                v-if="criteriaByPopulation[item.uid]?.exclusion?.length"
                class="criteria-list"
              >
                <li
                  v-for="c in criteriaByPopulation[item.uid].exclusion"
                  :key="c.uid"
                >
                  {{ c.shortLabel }}
                  <v-tooltip
                    v-if="c.truncated"
                    activator="parent"
                    location="top"
                    max-width="400"
                  >
                    {{ c.label }}
                  </v-tooltip>
                </li>
              </ul>
              <span v-else class="text-disabled text-caption">—</span>
            </td>
            <td>{{ $filters.date(item.start_date) }}</td>
            <td>{{ item.author_username }}</td>
          </tr>
        </tbody>
      </template>
      <template #[`item.actions`]="{ item }">
        <ActionsMenu
          :actions="actions"
          :item="item"
          :badge="activityInstanceBadge(item, t)"
        />
      </template>
      <template #[`item.population_type`]="{ item }">
        {{ populationTypeLabel(item.population_type) }}
      </template>
      <template #[`item.study_cohorts`]="{ item }">
        <ul v-if="linkedCohorts(item).length" class="criteria-list">
          <li v-for="cohort in linkedCohorts(item)" :key="cohort.uid">
            <router-link
              :to="{
                name: 'StudyCohortOverview',
                params: {
                  study_id: studiesGeneralStore.selectedStudy.uid,
                  id: cohort.uid,
                },
              }"
            >
              {{ cohort.name }}
            </router-link>
          </li>
        </ul>
        <span
          v-if="!linkedCohorts(item).length"
          class="text-disabled text-caption"
          >—</span
        >
      </template>
      <template #[`item.activity_instance.name`]="{ item }">
        <template v-if="item.activity_instance?.name ?? ''">
          {{ item.activity_instance?.name ?? '' }}
        </template>
        <span v-else class="text-disabled text-caption">—</span>
      </template>
      <template #[`item.inclusion_criteria`]="{ item }">
        <ul
          v-if="criteriaByPopulation[item.uid]?.inclusion?.length"
          class="criteria-list"
        >
          <li
            v-for="c in criteriaByPopulation[item.uid].inclusion"
            :key="c.uid"
          >
            {{ c.shortLabel }}
            <v-tooltip
              v-if="c.truncated"
              activator="parent"
              location="top"
              max-width="400"
            >
              {{ c.label }}
            </v-tooltip>
          </li>
        </ul>
        <span v-else class="text-disabled text-caption">—</span>
      </template>
      <template #[`item.exclusion_criteria`]="{ item }">
        <ul
          v-if="criteriaByPopulation[item.uid]?.exclusion?.length"
          class="criteria-list"
        >
          <li
            v-for="c in criteriaByPopulation[item.uid].exclusion"
            :key="c.uid"
          >
            {{ c.shortLabel }}
            <v-tooltip
              v-if="c.truncated"
              activator="parent"
              location="top"
              max-width="400"
            >
              {{ c.label }}
            </v-tooltip>
          </li>
        </ul>
        <span v-else class="text-disabled text-caption">—</span>
      </template>
      <template #[`item.start_date`]="{ item }">
        <v-tooltip location="top">
          <template #activator="{ props }">
            <span v-bind="props">{{
              $filters.dateRelative(item.start_date)
            }}</span>
          </template>
          {{ $filters.date(item.start_date) }}
        </v-tooltip>
      </template>
    </NNTable>

    <StudyDesignPopulationForm
      :open="showForm"
      :sdp="selectedItem"
      :has-linked-criteria="hasLinkedCriteria(selectedItem)"
      @close="closeForm"
      @saved="onPopulationSaved"
    />

    <StudyDesignPopulationCriteriaForm
      :open="showCriteriaForm"
      :population="savedPopulation"
      :just-created="criteriaJustCreated"
      @close="closeCriteriaForm"
      @saved="table.filterTable()"
    />

    <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />

    <v-dialog
      v-model="showHistory"
      persistent
      :fullscreen="$globals.historyDialogFullscreen"
      @keydown.esc="showHistory = false"
    >
      <HistoryTable
        :title="historyTitle"
        :headers="historyHeaders"
        :items="historyItems"
        :items-total="historyItems.length"
        identity-key="uid"
        @close="showHistory = false"
      />
    </v-dialog>
  </div>
</template>

<script setup>
import { computed, inject, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDragAndDrop } from '@formkit/drag-and-drop/vue'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import { activityInstanceBadge } from '@/utils/activityInstanceBadge'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import HistoryTable from '@/components/tools/HistoryTable.vue'
import NNTable from '@/components/tools/NNTable.vue'
import StudyDesignPopulationCriteriaForm from './StudyDesignPopulationCriteriaForm.vue'
import StudyDesignPopulationForm from './StudyDesignPopulationForm.vue'
import filteringParameters from '@/utils/filteringParameters'
import study from '@/api/study'
import branchingTypes from '@/constants/studyBranchingTypes'
import { cohortWithValue } from '@/utils/studyCohorts'
import { useAccessGuard } from '@/composables/accessGuard'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const [parent, items] = useDragAndDrop([], {
  onDragend: (event) => {
    const newOrder =
      event.draggedNode.data.value.order -
      (event.state.initialIndex - event.state.targetIndex)
    changeOrder(event.draggedNode.data.value.uid, newOrder)
  },
})

const { t } = useI18n()
const notificationHub = inject('notificationHub')
const roles = inject('roles')
const studiesGeneralStore = useStudiesGeneralStore()
const accessGuard = useAccessGuard()

const table = ref()
const confirm = ref()
const total = ref(0)
const selectedItem = ref(null)
const showForm = ref(false)
const showCriteriaForm = ref(false)
const savedPopulation = ref(null)
const criteriaJustCreated = ref(false)
const showHistory = ref(false)
const historyItems = ref([])
const sortMode = ref(false)

function populationTypeLabel(value) {
  return value ? t(`StudyDesignPopulationForm.population_types.${value}`) : ''
}

function linkedCohorts(item) {
  return item.study_cohorts ?? []
}
const headers = [
  { title: '', key: 'actions', width: '1%' },
  { title: t('StudyDesignPopulationTable.group_id'), key: 'group_id' },
  { title: t('StudyDesignPopulationTable.name'), key: 'name' },
  {
    title: t('StudyDesignPopulationTable.population_type'),
    key: 'population_type',
  },
  {
    title: t('StudyDesignPopulationTable.study_cohorts'),
    key: 'study_cohorts',
    sortable: false,
  },
  {
    title: t('StudyDesignPopulationTable.data_collection_activity_instances'),
    key: 'activity_instance.name',
    sortable: false,
  },
  { title: t('StudyDesignPopulationTable.definition'), key: 'definition' },
  { title: t('StudyDesignPopulationTable.notes'), key: 'notes' },
  {
    title: t('StudyDesignPopulationTable.inclusion_criteria'),
    key: 'inclusion_criteria',
    sortable: false,
  },
  {
    title: t('StudyDesignPopulationTable.exclusion_criteria'),
    key: 'exclusion_criteria',
    sortable: false,
  },
  { title: t('_global.modified'), key: 'start_date' },
  { title: t('_global.modified_by'), key: 'author_username' },
]

// The criteria columns are derived from the criteria selections, which have
// their own audit trail, so they cannot be shown on a design population
// history record.
const historyHeaders = [
  { title: t('_global.uid'), key: 'uid' },
  { title: t('StudyDesignPopulationTable.group_id'), key: 'group_id' },
  { title: t('StudyDesignPopulationTable.name'), key: 'name' },
  {
    title: t('StudyDesignPopulationTable.population_type'),
    key: 'population_type',
  },
  { title: t('StudyDesignPopulationTable.definition'), key: 'definition' },
  { title: t('StudyDesignPopulationTable.notes'), key: 'notes' },
]

const actions = [
  {
    label: t('_global.update_activity_instance_version'),
    icon: 'mdi-bell-outline',
    iconColor: 'error',
    condition: (item) =>
      !studiesGeneralStore.selectedStudyVersion &&
      item.is_activity_instance_updated,
    click: updateActivityInstanceVersion,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    iconColor: 'primary',
    disabled: (item) =>
      !!studiesGeneralStore.selectedStudyVersion ||
      item.is_activity_instance_updated,
    click: editItem,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('StudyDesignPopulationTable.link_criteria'),
    icon: 'mdi-link-variant',
    iconColor: 'primary',
    condition: (item) =>
      !studiesGeneralStore.selectedStudyVersion &&
      item.population_type === branchingTypes.GENERAL,
    click: linkCriteria,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.delete'),
    icon: 'mdi-delete-outline',
    iconColor: 'error',
    condition: () => !studiesGeneralStore.selectedStudyVersion,
    click: deleteItem,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.history'),
    icon: 'mdi-history',
    click: openHistory,
  },
]

const exportDataUrl = computed(
  () =>
    `studies/${studiesGeneralStore.selectedStudy.uid}/study-design-populations`
)
const historyTitle = computed(() =>
  selectedItem.value
    ? t('StudyDesignPopulationTable.item_history_title', {
        uid: selectedItem.value.uid,
      })
    : ''
)

// Long criteria texts are shortened in the cell and shown in full on hover.
const CRITERIA_LABEL_MAX_LENGTH = 50

const criteriaByPopulation = computed(() => {
  const toEntry = (c) => {
    const label = `${c.order}. ${c.name_plain ?? ''}`
    const truncated = label.length > CRITERIA_LABEL_MAX_LENGTH
    return {
      uid: c.study_criteria_uid,
      label,
      truncated,
      shortLabel: truncated
        ? `${label.slice(0, CRITERIA_LABEL_MAX_LENGTH).trimEnd()}…`
        : label,
    }
  }
  const map = {}
  for (const item of items.value) {
    map[item.uid] = {
      inclusion: (item.inclusion_criteria ?? []).map(toEntry),
      exclusion: (item.exclusion_criteria ?? []).map(toEntry),
    }
  }
  return map
})

function fetchItems(filters, options, filtersUpdated) {
  const params = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  study
    .getStudyDesignPopulations(studiesGeneralStore.selectedStudy.uid, params)
    .then((resp) => {
      items.value = resp.data.items
      total.value = resp.data.total
    })
}

async function fetchAllHistory() {
  const resp = await study.getStudyDesignPopulationsAuditTrail(
    studiesGeneralStore.selectedStudy.uid
  )
  return resp.data
}

function hasLinkedCriteria(item) {
  const linked = item ? criteriaByPopulation.value[item.uid] : null
  return !!(linked?.inclusion.length || linked?.exclusion.length)
}

function openCreate() {
  selectedItem.value = null
  showForm.value = true
}

function editItem(item) {
  selectedItem.value = item
  showForm.value = true
}

// Re-submitting the linked instance pins the population to its latest version
async function updateActivityInstanceVersion(item) {
  const studyUid = studiesGeneralStore.selectedStudy.uid
  if (linkedCohorts(item).length) {
    const conflicts = (
      await study.getStudyDesignPopulationDataResponseValueConflicts(
        studyUid,
        item.uid,
        item.activity_instance.uid
      )
    ).data
    const msg = t(
      'StudyDesignPopulationForm.confirm_clear_data_response_values',
      { cohorts: conflicts.map(cohortWithValue).join(', ') }
    )
    if (
      conflicts.length &&
      !(await confirm.value.open(msg, { type: 'warning' }))
    )
      return
  }
  await study.updateStudyDesignPopulation(
    studiesGeneralStore.selectedStudy.uid,
    item.uid,
    { activity_instance_uid: item.activity_instance.uid }
  )
  notificationHub.add({ msg: t('_global.activity_instance_version_updated') })
  table.value.filterTable()
}

function closeForm() {
  showForm.value = false
}

// The population and its criteria assignments are saved via two
// independent API calls: once the population form closes on a successful
// save of a newly created population, automatically open the criteria dialog.
// Edits do not open it (criteria can still be linked from the row actions).
function onPopulationSaved(population) {
  table.value.filterTable()
  if (
    selectedItem.value ||
    population.population_type !== branchingTypes.GENERAL
  ) {
    return
  }
  savedPopulation.value = population
  criteriaJustCreated.value = true
  showCriteriaForm.value = true
}

function linkCriteria(item) {
  criteriaJustCreated.value = false
  savedPopulation.value = item
  showCriteriaForm.value = true
}

function closeCriteriaForm() {
  showCriteriaForm.value = false
  savedPopulation.value = null
}

async function deleteItem(item) {
  const options = { type: 'warning' }
  let msg = t('StudyDesignPopulationTable.confirm_delete', {
    name: item.name || item.uid,
  })
  const cohorts = linkedCohorts(item)
  if (cohorts.length) {
    msg += ` ${t('StudyDesignPopulationTable.confirm_delete_cohorts', {
      cohorts: cohorts.map((cohort) => cohort.name).join(', '),
    })}`
  }
  if (!(await confirm.value.open(msg, options))) return
  study
    .deleteStudyDesignPopulation(
      studiesGeneralStore.selectedStudy.uid,
      item.uid
    )
    .then(() => {
      notificationHub.add({
        msg: t('StudyDesignPopulationTable.delete_success'),
      })
      table.value.filterTable()
    })
}

async function openHistory(item) {
  selectedItem.value = item
  const resp = await study.getStudyDesignPopulationAuditTrail(
    studiesGeneralStore.selectedStudy.uid,
    item.uid
  )
  historyItems.value = resp.data
  showHistory.value = true
}

function changeOrder(populationUid, newOrder) {
  study
    .updateStudyDesignPopulationOrder(
      studiesGeneralStore.selectedStudy.uid,
      populationUid,
      newOrder
    )
    .then(() => {
      table.value.filterTable()
    })
    .catch(() => {
      table.value.filterTable()
    })
}
</script>

<style scoped>
.criteria-list {
  margin: 4px 0;
  padding-left: 18px;
  list-style-type: disc;
}

.criteria-list li {
  padding: 1px 0;
}
</style>
