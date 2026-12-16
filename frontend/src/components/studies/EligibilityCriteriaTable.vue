<template>
  <NNTable
    ref="tableRef"
    table-id="studies-eligibility-criteria-table"
    :headers="headers"
    :items="criteria"
    item-value="study_criteria_uid"
    hide-fixed-headers-switch
    :column-data-resource="
      !sortMode
        ? `studies/${studiesGeneralStore.selectedStudy.uid}/study-criteria`
        : undefined
    "
    :items-length="total"
    :disable-filtering="sortMode"
    :hide-default-body="sortMode && criteria.length > 0"
    :filters-modify-function="addTypeFilterToHeader"
    :history-config="{
      dataFetcher: fetchAllCriteriaHistory,
      htmlFields: historyHtmlFields,
      externalHeaders: historyHeaders,
      identityKey: 'study_criteria_uid',
      title: $t('EligibilityCriteriaTable.global_history_title'),
    }"
    :export-config="{
      dataUrlParams: exportDataUrlParams,
      objectLabel: 'StudyCriteria',
      dataUrl: exportDataUrl,
    }"
    @filter="getStudyCriteria"
  >
    <template #headerCenter>
      <v-btn
        v-if="editMode"
        variant="outlined"
        color="nnBaseBlue"
        rounded
        data-cy="close-edit-mode"
        @click.stop="editMode = false"
      >
        {{ $t('_global.close_edit_mode') }}
      </v-btn>
    </template>
    <template #afterSwitches>
      <div :title="$t('NNTableTooltips.reorder_content')">
        <v-switch
          v-model="sortMode"
          :label="$t('NNTable.reorder_content')"
          hide-details
          class="mr-6"
          :disabled="
            editMode || !accessGuard.checkPermission($roles.STUDY_WRITE)
          "
        />
      </div>
    </template>
    <template #tbody>
      <tbody v-show="sortMode" ref="parent">
        <tr v-for="crit in criteria" :key="crit.study_criteria_uid">
          <td>
            <v-icon size="small"> mdi-sort </v-icon>
          </td>
          <td>{{ crit.order }}</td>
          <td>
            <NNParameterHighlighter
              :name="
                crit.template ? crit.template.name_plain : crit.criteria.name
              "
              :parameter-names="
                crit.template
                  ? crit.template.parameters?.map((p) => p.name)
                  : undefined
              "
              :default-color="crit.template ? 'orange' : 'green'"
            />
          </td>
          <td>
            {{ crit.guidance_text }}
          </td>
          <td>{{ crit.identifier }}</td>
          <td>{{ $filters.yesno(crit.key_criteria) }}</td>
          <td>
            {{ populationLabels(crit.study_design_population_uids) }}
          </td>
          <td>{{ $filters.date(crit.start_date) }}</td>
          <td>{{ crit.author_username }}</td>
        </tr>
      </tbody>
    </template>
    <template #actions>
      <v-btn
        data-cy="add-study-criteria"
        class="ml-2"
        icon
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        :disabled="
          !accessGuard.checkPermission($roles.STUDY_WRITE) ||
          studiesGeneralStore.selectedStudyVersion !== null
        "
        @click.stop="addCriteria"
      >
        <v-icon>mdi-plus</v-icon>
        <v-tooltip activator="parent" location="top">
          {{ $t('EligibilityCriteriaTable.add_criteria') }}
        </v-tooltip>
      </v-btn>
      <v-btn
        v-if="!editMode && !sortMode"
        data-cy="edit-study-criteria-in-table"
        class="ml-2"
        icon
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        :disabled="
          !accessGuard.checkPermission($roles.STUDY_WRITE) ||
          studiesGeneralStore.selectedStudyVersion !== null
        "
        @click.stop="editMode = true"
      >
        <v-icon>mdi-pencil-outline</v-icon>
        <v-tooltip activator="parent" location="top">
          {{ $t('_global.edit_in_table') }}
        </v-tooltip>
      </v-btn>
    </template>
    <template #[`item.order`]="{ item }">
      {{ item.order }}
      <template v-if="item.criteria">
        <v-tooltip
          v-if="item.criteria.name_plain.length > 200"
          location="bottom"
        >
          <template #activator="{ props }">
            <v-badge
              v-bind="props"
              color="warning"
              icon="mdi-exclamation"
              bordered
              inline
            />
          </template>
          <span>{{
            $t('EligibilityCriteriaTable.criteria_length_warning')
          }}</span>
        </v-tooltip>
      </template>
    </template>
    <template #[`item.criteria.name`]="{ item }">
      <template v-if="item.template">
        <NNParameterHighlighter
          :name="item.template.name"
          :parameter-names="item.template.parameters?.map((p) => p.name)"
          default-color="orange"
        />
      </template>
      <template v-else>
        <NNParameterHighlighter
          :name="item.criteria.name"
          :show-prefix-and-postfix="false"
        />
      </template>
    </template>
    <template #[`item.criteria.criteria_template.guidance_text`]="{ item }">
      <template v-if="item.template">
        <span v-html="sanitizeHTML(item.template.guidance_text)" />
      </template>
      <template v-else>
        <span v-html="sanitizeHTML(item.criteria.template.guidance_text)" />
      </template>
    </template>
    <template #[`item.identifier`]="{ item }">
      <v-text-field
        v-if="editMode"
        v-model="item.identifier"
        data-cy="criteria-id"
        hide-details
        density="compact"
        clearable
        :placeholder="$t('EligibilityCriteriaTable.criteria_id_placeholder')"
        :disabled="
          !accessGuard.checkPermission($roles.STUDY_WRITE) ||
          studiesGeneralStore.selectedStudyVersion !== null
        "
        @blur="updateIdentifier(item.identifier, item.study_criteria_uid)"
      />
      <span v-else>{{ item.identifier }}</span>
    </template>
    <template #[`item.key_criteria`]="{ item }">
      <v-checkbox
        v-if="editMode"
        v-model="item.key_criteria"
        hide-details
        density="compact"
        @update:model-value="updateKeyCriteria($event, item.study_criteria_uid)"
      />
      <span v-else>{{ $filters.yesno(item.key_criteria) }}</span>
    </template>
    <template #[`item.study_design_population_uids`]="{ item }">
      <v-autocomplete
        v-if="editMode"
        data-cy="criteria-population-select"
        :model-value="item.study_design_population_uids ?? []"
        :items="selectablePopulations(item.study_design_population_uids)"
        item-title="group_id"
        item-value="uid"
        multiple
        chips
        closable-chips
        density="compact"
        hide-details
        :placeholder="$t('EligibilityCriteriaTable.assign_population')"
        :disabled="
          !accessGuard.checkPermission($roles.STUDY_WRITE) ||
          studiesGeneralStore.selectedStudyVersion !== null
        "
        @update:model-value="
          updateStudyDesignPopulation($event, item.study_criteria_uid)
        "
      >
        <template #item="{ props: itemProps, item: popItem }">
          <v-list-item v-bind="itemProps">
            <template #prepend="{ isSelected }">
              <v-checkbox-btn :model-value="isSelected" density="compact" />
            </template>
            <v-list-item-subtitle>{{ popItem.raw.name }}</v-list-item-subtitle>
          </v-list-item>
        </template>
      </v-autocomplete>
      <span v-else>
        <template
          v-if="resolvePopulations(item.study_design_population_uids).length"
        >
          <template
            v-for="(population, index) in resolvePopulations(
              item.study_design_population_uids
            )"
            :key="population.uid"
          >
            <span v-if="index > 0">, </span>
            <RouterLink :to="populationRoute()" :title="population.name">
              {{ populationLabel(population) }}
            </RouterLink>
          </template>
        </template>
        <span v-else>—</span>
      </span>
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
    <template #[`item.actions`]="{ item }">
      <ActionsMenu
        :key="item.study_criteria_uid"
        :actions="filterEditAction(item)"
        :item="item"
        :badge="actionsMenuBadge(item)"
      />
    </template>
  </NNTable>
  <v-dialog
    v-model="showForm"
    persistent
    fullscreen
    content-class="fullscreen-dialog"
  >
    <EligibilityCriteriaForm
      :criteria-type="criteriaType"
      class="fullscreen-dialog"
      @close="closeForm"
      @added="tableRef.filterTable()"
    />
  </v-dialog>
  <EligibilityCriteriaEditForm
    :open="showEditForm"
    :study-criteria="selectedStudyCriteria"
    @close="closeEditForm"
    @updated="tableRef.filterTable()"
  />
  <v-dialog
    v-model="showHistory"
    persistent
    :fullscreen="$globals.historyDialogFullscreen"
    @keydown.esc="closeHistory"
  >
    <HistoryTable
      :title="studyCriteriaHistoryTitle"
      :headers="historyHeaders"
      :items="criteriaHistoryItems"
      :items-total="criteriaHistoryItems.length"
      :html-fields="historyHtmlFields"
      identity-key="study_criteria_uid"
      @close="closeHistory"
    />
  </v-dialog>
  <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
</template>

<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import EligibilityCriteriaEditForm from './EligibilityCriteriaEditForm.vue'
import EligibilityCriteriaForm from './EligibilityCriteriaForm.vue'
import HistoryTable from '@/components/tools/HistoryTable.vue'
import NNParameterHighlighter from '@/components/tools/NNParameterHighlighter.vue'
import NNTable from '@/components/tools/NNTable.vue'
import study from '@/api/study'
import filteringParameters from '@/utils/filteringParameters'
import templateParameters from '@/utils/templateParameters'
import statuses from '@/constants/statuses'
import { useAccessGuard } from '@/composables/accessGuard'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import { useDragAndDrop } from '@formkit/drag-and-drop/vue'
import { sanitizeHTML } from '@/utils/sanitize'
import { RouterLink } from 'vue-router'
import branchingTypes from '@/constants/studyBranchingTypes'

const notificationHub = inject('notificationHub')
const roles = inject('roles')
const props = defineProps({
  criteriaType: {
    type: Object,
    default: undefined,
  },
})
const accessGuard = useAccessGuard()
const studiesGeneralStore = useStudiesGeneralStore()
const { t } = useI18n()
const tableRef = ref()

const [parent, criteria] = useDragAndDrop([], {
  onDragend: (event) => {
    const newOrder =
      event.draggedNode.data.value.order -
      (event.state.initialIndex - event.state.targetIndex)
    changeOrder(event.draggedNode.data.value.study_criteria_uid, newOrder)
  },
})

const criteriaHistoryItems = ref([])
const headers = ref([
  { title: '', key: 'actions', width: '1%' },
  { title: '#', key: 'order', width: '5%' },
  {
    title: props.criteriaType.sponsor_preferred_name,
    key: 'criteria.name',
    width: '30%',
  },
  {
    title: t('EligibilityCriteriaTable.guidance_text'),
    key: 'criteria.criteria_template.guidance_text',
    width: '20%',
  },
  {
    title: t('EligibilityCriteriaTable.criteria_id'),
    key: 'identifier',
    width: '10%',
  },
  { title: t('EligibilityCriteriaTable.key_criteria'), key: 'key_criteria' },
  {
    title: t('EligibilityCriteriaTable.study_design_population'),
    key: 'study_design_population_uids',
    width: '15%',
  },
  { title: t('_global.modified'), key: 'start_date' },
  { title: t('_global.modified_by'), key: 'author_username' },
])
const actions = ref([
  {
    label: t('EligibilityCriteriaTable.update_version_retired_tooltip'),
    icon: 'mdi-alert-outline',
    iconColor: 'orange',
    condition: (item) => isLatestRetired(item),
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('EligibilityCriteriaTable.update_version_tooltip'),
    icon: 'mdi-bell-ring-outline',
    iconColorFunc: criteriaUpdateAborted,
    condition: (item) =>
      needUpdate(item) && !studiesGeneralStore.selectedStudyVersion,
    click: updateVersion,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    iconColor: 'primary',
    condition: () => !studiesGeneralStore.selectedStudyVersion,
    click: editStudyCriteria,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.delete'),
    icon: 'mdi-delete-outline',
    iconColor: 'error',
    condition: () => !studiesGeneralStore.selectedStudyVersion,
    click: deleteStudyCriteria,
    accessRole: roles.STUDY_WRITE,
  },
  {
    label: t('_global.history'),
    icon: 'mdi-history',
    click: openHistory,
  },
])
const selectedStudyCriteria = ref(null)
const showEditForm = ref(false)
const showForm = ref(false)
const showHistory = ref(false)
const total = ref(0)
const confirm = ref()
const sortMode = ref(false)
const editMode = ref(false)
const studyDesignPopulations = ref([])

const historyHtmlFields = ['name', 'guidance_text']

// The live headers cannot be reused for history: they carry UI only columns and
// keys that exist on a table row but not on an audit trail record.
const historyHeaders = computed(() => [
  { title: t('_global.uid'), key: 'study_criteria_uid' },
  { title: '#', key: 'order' },
  { title: props.criteriaType.sponsor_preferred_name, key: 'name' },
  { title: t('EligibilityCriteriaTable.guidance_text'), key: 'guidance_text' },
  { title: t('EligibilityCriteriaTable.criteria_id'), key: 'identifier' },
  {
    title: t('EligibilityCriteriaTable.key_criteria'),
    key: 'key_criteria',
    historyFilter: (value) => (value ? t('_global.yes') : t('_global.no')),
  },
  {
    title: t('EligibilityCriteriaTable.study_design_population'),
    key: 'study_design_population_uids',
    historyFilter: (value) => populationDescriptions(value),
  },
])

const exportDataUrl = computed(() => {
  return `studies/${studiesGeneralStore.selectedStudy.uid}/study-criteria`
})
const exportDataUrlParams = computed(() => {
  return {
    filters: JSON.stringify({
      'criteria_type.sponsor_preferred_name_sentence_case': {
        v: [props.criteriaType.sponsor_preferred_name_sentence_case],
      },
    }),
  }
})
const studyCriteriaHistoryTitle = computed(() => {
  if (selectedStudyCriteria.value) {
    return t('EligibilityCriteriaTable.study_criteria_history_title', {
      studyCriteriaUid: selectedStudyCriteria.value.study_criteria_uid,
    })
  }
  return ''
})

onMounted(() => {
  studiesGeneralStore.fetchTrialPhases()
  study
    .getStudyDesignPopulations(studiesGeneralStore.selectedStudy.uid, {
      page_size: 0,
    })
    .then((resp) => {
      studyDesignPopulations.value = resp.data.items ?? []
    })
})

async function fetchAllCriteriaHistory() {
  const resp = await study.getStudyCriteriaAllAuditTrail(
    studiesGeneralStore.selectedStudy.uid,
    props.criteriaType.term_uid
  )
  return transformItems(resp.data)
}

function actionsMenuBadge(item) {
  if (needUpdate(item)) {
    return {
      color: item.accepted_version ? 'lightgray' : 'error',
      icon: 'mdi-bell-outline',
    }
  }
  if (!item.criteria && item.template.parameters.length > 0) {
    return {
      color: 'error',
      icon: 'mdi-exclamation',
    }
  }
  return undefined
}

function filterEditAction(item) {
  if (
    (item.criteria && item.criteria.parameter_terms.length > 0) ||
    (item.template && item.template.parameters.length > 0)
  ) {
    return actions.value
  } else {
    return actions.value.slice(1)
  }
}

function addCriteria() {
  showForm.value = true
}

function closeEditForm() {
  showEditForm.value = false
  selectedStudyCriteria.value = null
}

function closeForm() {
  showForm.value = false
}

function closeHistory() {
  selectedStudyCriteria.value = null
  showHistory.value = false
}

async function openHistory(studyCriteria) {
  selectedStudyCriteria.value = studyCriteria
  const resp = await study.getStudyCriteriaAuditTrail(
    studiesGeneralStore.selectedStudy.uid,
    studyCriteria.study_criteria_uid
  )
  criteriaHistoryItems.value = transformItems(resp.data)
  showHistory.value = true
}

function editStudyCriteria(studyCriteria) {
  showEditForm.value = true
  selectedStudyCriteria.value = studyCriteria
}

async function deleteStudyCriteria(studyCriteria) {
  const options = { type: 'warning' }
  // Only strip placeholder brackets: literal ones of a template are raw text,
  // those of an instance are HTML entities and survive the replacement
  const criterion = studyCriteria.template
    ? templateParameters
        .splitTemplate(
          studyCriteria.template.name,
          studyCriteria.template.parameters?.map((p) => p.name)
        )
        .map((part) => part.value)
        .join('')
    : studyCriteria.criteria.name.replaceAll(/\[|\]/g, '')
  if (
    await confirm.value.open(
      t('EligibilityCriteriaTable.confirm_delete', { criterion }),
      options
    )
  ) {
    await study.deleteStudyCriteria(
      studiesGeneralStore.selectedStudy.uid,
      studyCriteria.study_criteria_uid
    )
    tableRef.value.filterTable()
    notificationHub.add({
      msg: t('EligibilityCriteriaTable.delete_success'),
    })
  }
}

function getStudyCriteria(filters, options, filtersUpdated) {
  try {
    filters = JSON.parse(filters)
    filters['criteria_type.sponsor_preferred_name_sentence_case'] = {
      v: [props.criteriaType.sponsor_preferred_name_sentence_case],
    }
  } catch (error) {
    console.error(error)
  }
  filters = JSON.stringify(filters)
  const params = filteringParameters.prepareParameters(
    options,
    filters,
    filtersUpdated
  )
  study
    .getStudyCriteriaWithType(
      studiesGeneralStore.selectedStudy.uid,
      props.criteriaType,
      params
    )
    .then((resp) => {
      criteria.value = transformItems(resp.data.items)
      total.value = resp.data.total
    })
}

function changeOrder(criteriaUid, newOrder) {
  study
    .updateStudyCriteriaOrder(
      studiesGeneralStore.selectedStudy.uid,
      criteriaUid,
      newOrder
    )
    .then(() => {
      tableRef.value.filterTable()
    })
    .catch(() => {
      tableRef.value.filterTable()
    })
}

function updateKeyCriteria(value, studyCriteriaUid) {
  study
    .updateStudyCriteriaKeyCriteria(
      studiesGeneralStore.selectedStudy.uid,
      studyCriteriaUid,
      value
    )
    .then(() => {
      tableRef.value.filterTable()
    })
}

function updateIdentifier(identifier, studyCriteriaUid) {
  study
    .updateStudyCriteriaIdentifier(
      studiesGeneralStore.selectedStudy.uid,
      studyCriteriaUid,
      identifier
    )
    .then(() => {
      tableRef.value.filterTable()
    })
    .catch(() => {
      tableRef.value.filterTable()
    })
}

function updateStudyDesignPopulation(populationUids, studyCriteriaUid) {
  study
    .updateStudyCriteriaStudyDesignPopulation(
      studiesGeneralStore.selectedStudy.uid,
      studyCriteriaUid,
      populationUids ?? []
    )
    .then(() => {
      notificationHub.add({
        msg: t('EligibilityCriteriaTable.population_updated'),
      })
      tableRef.value.filterTable()
    })
    .catch((error) => {
      notificationHub.add({
        type: 'error',
        msg: error.response?.data?.message,
      })
    })
}

function populationLabels(populationUids) {
  const populations = resolvePopulations(populationUids)
  if (!populations.length) {
    return '—'
  }
  return populations.map(populationLabel).join(', ')
}

// Rendered as text: HistoryTable sanitizes HTML with the shared profile, which
// drops target, so a link here would reload the app out of the audit trail.
// The group id alone was ambiguous, so the name is spelled out.
function populationDescriptions(populationUids) {
  const populations = resolvePopulations(populationUids)
  if (!populations.length) {
    return '—'
  }
  return populations
    .map((population) => {
      const label = populationLabel(population)
      return population.name && population.name !== label
        ? `${label} (${population.name})`
        : label
    })
    .join(', ')
}

// Only GENERAL populations can be linked; already-linked ones stay listed so their chips render.
function selectablePopulations(linkedUids) {
  return studyDesignPopulations.value.filter(
    (population) =>
      population.population_type === branchingTypes.GENERAL ||
      (linkedUids ?? []).includes(population.uid)
  )
}

function resolvePopulations(populationUids) {
  const uids = populationUids ?? []
  if (!uids.length) {
    return []
  }
  return studyDesignPopulations.value.filter((population) =>
    uids.includes(population.uid)
  )
}

function populationLabel(population) {
  return population.group_id || population.name || population.uid
}

function populationRoute() {
  return {
    name: 'StudyPopulation',
    params: {
      study_id: studiesGeneralStore.selectedStudy.uid,
      tab: 'study-design-population',
    },
  }
}

function transformItems(items) {
  const result = []
  for (const item of items) {
    const newItem = { ...item }
    if (newItem.template) {
      newItem.name = item.template.name
      newItem.guidance_text = item.template.guidance_text
    } else {
      newItem.name = item.criteria.name
      newItem.guidance_text = item.criteria.template?.guidance_text
    }
    result.push(newItem)
  }
  return result
}

function needUpdate(item) {
  if (item.latest_criteria) {
    if (!isLatestRetired(item)) {
      return item.criteria.version !== item.latest_criteria.version
    }
  }
  return false
}

function criteriaUpdateAborted(item) {
  return item.accepted_version ? '' : 'error'
}

function isLatestRetired(item) {
  if (item.latest_criteria) {
    return item.latest_criteria.status === statuses.RETIRED
  }
  return false
}

async function updateVersion(item) {
  const options = {
    type: 'warning',
    width: 1000,
    cancelLabel: t('EligibilityCriteriaTable.keep_old_version'),
    agreeLabel: t('EligibilityCriteriaTable.use_new_version'),
  }
  const message =
    t('EligibilityCriteriaTable.update_version_alert') +
    '<br>' +
    t('EligibilityCriteriaTable.previous_version') +
    ' ' +
    item.criteria.name_plain +
    '<br>' +
    t('EligibilityCriteriaTable.new_version') +
    ' ' +
    item.latest_criteria.name_plain

  if (await confirm.value.open(message, options)) {
    study
      .updateStudyCriteriaLatestVersion(item.study_uid, item.study_criteria_uid)
      .then(() => {
        notificationHub.add({
          msg: t('EligibilityCriteriaTable.update_version_successful'),
        })
        tableRef.value.filterTable()
      })
      .catch((error) => {
        notificationHub.add({
          type: 'error',
          msg: error.response.data.message,
        })
      })
  } else {
    study
      .updateStudyCriteriaAcceptVersion(item.study_uid, item.study_criteria_uid)
      .then(() => {
        tableRef.value.filterTable()
      })
      .catch((error) => {
        notificationHub.add({
          type: 'error',
          msg: error.response.data.message,
        })
      })
  }
}

function addTypeFilterToHeader(jsonFilter, params) {
  if (params.field_name === 'criteria.name') {
    jsonFilter['criteria_type.sponsor_preferred_name_sentence_case'] = {
      v: [props.criteriaType.sponsor_preferred_name_sentence_case],
    }
  }
  return {
    jsonFilter,
    params,
  }
}
</script>
<style scoped>
tbody tr td {
  border-left-style: outset;
  border-bottom-style: outset;
  border-width: 1px !important;
  border-color: rgb(var(--v-theme-nnFadedBlue200)) !important;
}
</style>
