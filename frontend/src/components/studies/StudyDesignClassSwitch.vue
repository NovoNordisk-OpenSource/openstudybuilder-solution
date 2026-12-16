<template>
  <div class="d-flex align-center">
    <SegmentedSwitch
      class="flex-grow-1"
      :model-value="designClass"
      :options="options"
      :loading="working"
      :aria-label="$t('StudyStructureOverview.design_class_label')"
      data-cy="design-class-switch"
      @update:model-value="onSelect"
    />
    <v-tooltip location="top" max-width="420">
      <template #activator="{ props: activatorProps }">
        <v-btn
          class="ml-2"
          color="nnBaseBlue"
          icon="mdi-information-outline"
          variant="text"
          size="small"
          data-cy="design-class-info"
          :aria-label="$t('StudyStructureOverview.design_class_info_title')"
          v-bind="activatorProps"
        />
      </template>
      <div class="font-weight-bold">
        {{ $t('StudyStructureOverview.design_class_info_title') }}
      </div>
      <div class="mt-1">
        {{ $t('StudyStructureOverview.design_class_info_assisted') }}
      </div>
      <div class="mt-1">
        {{ $t('StudyStructureOverview.design_class_info_manual') }}
      </div>
      <div class="mt-1">
        {{ $t('StudyStructureOverview.design_class_info_switch') }}
      </div>
    </v-tooltip>
    <ConfirmDialog ref="confirmDialog" />
  </div>
</template>

<script setup>
import { computed, inject, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import cohortsApi from '@/api/cohorts'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import SegmentedSwitch from '@/components/tools/SegmentedSwitch.vue'
import cohortConstants from '@/constants/cohorts'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const props = defineProps({
  designClass: {
    type: String,
    default: null,
  },
})
const emit = defineEmits(['saved'])

const { t } = useI18n()
const notificationHub = inject('notificationHub')
const studiesGeneralStore = useStudiesGeneralStore()

const confirmDialog = ref()
const working = ref(false)

const options = computed(() => [
  {
    value: cohortConstants.MANUAL,
    label: t('CohortsStepper.manual_mode'),
    dataCy: 'design-class-manual',
  },
  {
    value: cohortConstants.FULL,
    label: t('CohortsStepper.assisted_mode'),
    dataCy: 'design-class-full',
  },
])

function getDesignClassLabel(value) {
  return options.value.find((option) => option.value === value)?.label ?? value
}

// Switching to assisted mode removes the branch arms, so it is confirmed first
async function confirmChange(currentClass, newClass, studyUid) {
  // Asked now rather than cached: true means the study has no arms and no
  // cohorts, so the change loses nothing
  const resp = await cohortsApi.checkDesignClassEditable(studyUid)
  const message = resp.data
    ? t('StudyStructureOverview.change_class_confirm', {
        from: getDesignClassLabel(currentClass),
        to: getDesignClassLabel(newClass),
      })
    : t('CohortsStepper.change_class_warning_1')
  const confirmOptions = {
    type: 'warning',
    width: 800,
    cancelLabel: t('CohortsStepper.keep_class'),
    agreeLabel: t('CohortsStepper.change_class'),
  }
  return confirmDialog.value.open(message, confirmOptions)
}

// The switch is controlled: its value only changes once the parent passes the
// new class back, so declining the confirmation leaves the old one shown
async function onSelect(newClass) {
  if (working.value || newClass === props.designClass) {
    return
  }
  const studyUid = studiesGeneralStore.selectedStudy.uid
  working.value = true
  try {
    if (
      newClass === cohortConstants.FULL &&
      !(await confirmChange(props.designClass, newClass, studyUid))
    ) {
      return
    }
    await cohortsApi.changeStudyDesignClass(studyUid, { value: newClass })
    notificationHub.add({
      msg: t('StudyStructureOverview.design_class_changed'),
    })
    emit('saved', newClass)
  } catch (error) {
    // The error toast is already shown by the API interceptor
    console.error(t('CohortsStepper.error_update_class'), error)
  } finally {
    working.value = false
  }
}
</script>
