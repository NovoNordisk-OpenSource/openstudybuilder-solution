<template>
  <SimpleFormDialog
    ref="form"
    :title="title"
    :open="open"
    @close="close"
    @submit="submit"
  >
    <template #body>
      <v-form ref="observer">
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="formData.group_id"
              :label="$t('StudyDesignPopulationForm.group_id')"
              data-cy="sdp-group-id"
              :rules="[atLeastOneFieldRule]"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="formData.name"
              :label="$t('StudyDesignPopulationForm.name')"
              data-cy="sdp-name"
              :rules="[atLeastOneFieldRule]"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-select
              v-model="formData.population_type"
              :label="$t('StudyDesignPopulationForm.population_type')"
              :items="populationTypes"
              :disabled="typeLockedHint !== null"
              :hint="typeLockedHint ?? undefined"
              :persistent-hint="typeLockedHint !== null"
              data-cy="sdp-population-type"
              :rules="[formRules.required]"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="formData.activity_instance_uid"
              v-model:search="activityInstanceSearch"
              :label="
                $t(
                  'StudyDesignPopulationForm.data_collection_activity_instances'
                )
              "
              :items="activityInstances"
              :loading="activityInstancesLoading"
              item-title="title"
              item-value="uid"
              no-filter
              data-cy="sdp-activity-instances"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-textarea
              v-model="formData.definition"
              :label="$t('StudyDesignPopulationForm.definition')"
              data-cy="sdp-definition"
              rows="3"
              :rules="[atLeastOneFieldRule]"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-textarea
              v-model="formData.notes"
              :label="$t('StudyDesignPopulationForm.notes')"
              data-cy="sdp-notes"
              rows="3"
              :rules="[atLeastOneFieldRule]"
              clearable
            />
          </v-col>
        </v-row>
      </v-form>
    </template>
  </SimpleFormDialog>
  <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
</template>

<script setup>
import { computed, inject, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import study from '@/api/study'
import activitiesApi from '@/api/activities'
import branchingTypes from '@/constants/studyBranchingTypes'
import { cohortWithValue } from '@/utils/studyCohorts'
import activityInstanceClasses from '@/constants/activityInstanceClasses'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  sdp: {
    type: Object,
    default: null,
  },
  // Criteria can only be linked to General populations, so the type is locked.
  hasLinkedCriteria: {
    type: Boolean,
    default: false,
  },
})
// 'saved' carries the saved population record so the caller can chain the
// separate criteria-assignment step (population creation/update and
// criteria assignment are two independent API calls).
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const notificationHub = inject('notificationHub')
const formRules = inject('formRules')
const studiesGeneralStore = useStudiesGeneralStore()
const form = ref()
const confirm = ref()
const observer = ref()
const formData = ref({})

const typeLockedHint = computed(() => {
  if (props.sdp?.study_cohorts?.length) {
    return t('StudyDesignPopulationForm.type_locked_by_cohorts')
  }
  return props.hasLinkedCriteria
    ? t('StudyDesignPopulationForm.type_locked_by_criteria')
    : null
})

const populationTypes = computed(() =>
  [branchingTypes.GENERAL, branchingTypes.STUDY_BRANCHING].map((value) => ({
    value,
    title: t(`StudyDesignPopulationForm.population_types.${value}`),
  }))
)
const defaultPopulationType = branchingTypes.GENERAL
const activityInstances = ref([])
const activityInstanceSearch = ref('')
const activityInstancesLoading = ref(false)
let searchTimer = null
const ACTIVITY_INSTANCE_LIMIT = 20

function selectedActivityInstanceItem() {
  const selected = props.sdp?.activity_instance
  return selected
    ? { uid: selected.uid, title: selected.name || selected.uid }
    : null
}

function fetchActivityInstances(searchString = '') {
  activityInstancesLoading.value = true
  return activitiesApi
    .get(
      {
        page_size: ACTIVITY_INSTANCE_LIMIT,
        // the API rejects an empty `search`
        ...(searchString ? { search: searchString } : {}),
        filters: JSON.stringify({
          'activity_instance_class.name': {
            v: [activityInstanceClasses.CATEGORIC_FINDINGS],
          },
          status: { v: ['Final'] },
        }),
      },
      'activity-instances'
    )
    .then((resp) => {
      const found = (resp.data.items ?? []).map((item) => ({
        uid: item.uid,
        title: item.name || item.uid,
      }))
      const selected = selectedActivityInstanceItem()
      const current = formData.value.activity_instance_uid
      // keep the selected value in the list so the field can render its title
      const keep = [selected, ...activityInstances.value].find(
        (item) => item && item.uid === current
      )
      activityInstances.value =
        keep && !found.some((item) => item.uid === keep.uid)
          ? [keep, ...found]
          : found
    })
    .finally(() => {
      activityInstancesLoading.value = false
    })
}

watch(activityInstanceSearch, (value) => {
  const selected = activityInstances.value.find(
    (item) => item.uid === formData.value.activity_instance_uid
  )
  // the field echoes the selected title into the search box; do not refetch for that
  if (selected && value === selected.title) return
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => fetchActivityInstances(value || ''), 300)
})
onBeforeUnmount(() => clearTimeout(searchTimer))
const title = computed(() =>
  props.sdp
    ? t('StudyDesignPopulationForm.edit_title')
    : t('StudyDesignPopulationForm.add_title')
)

function atLeastOneFieldRule() {
  const { group_id, name, definition, notes } = formData.value
  return (
    !!(group_id || name || definition || notes) ||
    t('StudyDesignPopulationForm.at_least_one_required')
  )
}

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) return
    formData.value = props.sdp
      ? {
          ...props.sdp,
          activity_instance_uid: props.sdp.activity_instance?.uid,
        }
      : { population_type: defaultPopulationType }
    activityInstances.value = []
    fetchActivityInstances()
  },
  { immediate: true }
)

function close() {
  emit('close')
  notificationHub.clearErrors()
  formData.value = {}
  observer.value?.reset()
}

// Resolves to true when the user confirms clearing, false when nothing has to
// be cleared and null when the user cancels
async function confirmClearingDataResponseValues(studyUid) {
  const newInstanceUid = formData.value.activity_instance_uid ?? null
  if (
    !props.sdp.study_cohorts?.length ||
    newInstanceUid === (props.sdp.activity_instance?.uid ?? null)
  ) {
    return false
  }
  const resp = await study.getStudyDesignPopulationDataResponseValueConflicts(
    studyUid,
    props.sdp.uid,
    newInstanceUid
  )
  if (!resp.data.length) return false
  const msg = t(
    'StudyDesignPopulationForm.confirm_clear_data_response_values',
    {
      cohorts: resp.data.map(cohortWithValue).join(', '),
    }
  )
  return (await confirm.value.open(msg, { type: 'warning' })) ? true : null
}

async function submit() {
  notificationHub.clearErrors()
  // Cohort and criteria links are set on the cohort/criteria, not on the population
  const {
    study_cohorts: _cohorts,
    activity_instance: _activityInstance,
    inclusion_criteria: _inclusion,
    exclusion_criteria: _exclusion,
    ...data
  } = formData.value
  const studyUid = studiesGeneralStore.selectedStudy.uid

  try {
    let savedUid
    if (props.sdp) {
      const clearValues = await confirmClearingDataResponseValues(studyUid)
      if (clearValues === null) {
        form.value.working = false
        return
      }
      await study.updateStudyDesignPopulation(
        studyUid,
        props.sdp.uid,
        data,
        clearValues
      )
      savedUid = props.sdp.uid
      notificationHub.add({
        msg: t('StudyDesignPopulationForm.update_success'),
      })
    } else {
      const resp = await study.createStudyDesignPopulation(studyUid, data)
      savedUid = resp.data.uid
      notificationHub.add({ msg: t('StudyDesignPopulationForm.add_success') })
    }
    form.value.working = false
    emit('saved', { uid: savedUid, ...data })
    close()
  } catch {
    form.value.working = false
  }
}
</script>
