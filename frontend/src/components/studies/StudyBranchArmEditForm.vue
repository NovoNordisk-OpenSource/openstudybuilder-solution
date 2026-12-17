<template>
  <SimpleFormDialog
    ref="formRef"
    :title="$t('StudyBranchArms.edit_branch')"
    :open="open"
    @close="cancel"
    @submit="submit"
  >
    <template #body>
      <v-form ref="observer">
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="form.arm_uid"
              :label="$t('StudyBranchArms.study_arm')"
              data-cy="study-arm"
              :items="arms"
              item-title="name"
              item-value="arm_uid"
              :rules="[formRules.required]"
              clearable
              disabled
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.name"
              :label="$t('StudyBranchArms.branch_arm_name')"
              data-cy="study-branch-arm-name"
              :rules="[
                formRules.required,
                (value) => formRules.max(value, 200),
              ]"
              clearable
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.short_name"
              :label="$t('StudyBranchArms.branch_arm_short_name')"
              data-cy="study-branch-arm-short-name"
              :rules="[formRules.required, (value) => formRules.max(value, 20)]"
              clearable
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.randomization_group"
              :label="$t('StudyBranchArms.randomisation_group')"
              data-cy="study-branch-arm-randomisation-group"
              :rules="[(value) => formRules.max(value, 20)]"
              clearable
              @blur="fillCodeFromRandomizationGroup"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.code"
              :label="$t('StudyBranchArms.code')"
              data-cy="study-branch-arm-code"
              :rules="[(value) => formRules.max(value, 20)]"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.number_of_subjects"
              :disabled="!form.arm_uid"
              :label="$t('StudyBranchArms.nuber_of_subjects')"
              data-cy="study-branch-arm-planned-number-of-subjects"
              :rules="[
                (value) => formRules.min_value(value, 1),
                (value) => numberOfSubjectsMaxValueRule(value, armMaxSubjects),
              ]"
              type="number"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.description"
              :label="$t('_global.description')"
              data-cy="study-branch-arm-description"
              clearable
            />
          </v-col>
        </v-row>
      </v-form>
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { computed, inject, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import _isEqual from 'lodash/isEqual'
import armsApi from '@/api/arms'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const props = defineProps({
  editedBranchArm: {
    type: Object,
    default: () => ({}),
  },
  arms: {
    type: Array,
    default: () => [],
  },
  open: Boolean,
})
const emit = defineEmits(['close'])

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')
const studiesGeneralStore = useStudiesGeneralStore()

const formRef = ref()
const observer = ref()
const form = ref({})
// The form as loaded, to tell whether Cancel would throw away any changes
let loadedForm = {}

const armMaxSubjects = computed(() => {
  const arm = props.arms.find((item) => item.arm_uid === form.value.arm_uid)
  return arm ? arm.number_of_subjects : 0
})

watch(
  () => props.open,
  async (isOpen) => {
    const branchArmUid = props.editedBranchArm.branch_arm_uid
    if (!isOpen || !branchArmUid) {
      return
    }
    const resp = await armsApi.getStudyBranchArm(
      studiesGeneralStore.selectedStudy.uid,
      branchArmUid
    )
    // Drop a late response: the dialog was closed meanwhile, or reopened for
    // another branch arm, whose values this would otherwise overwrite
    if (!props.open || props.editedBranchArm.branch_arm_uid !== branchArmUid) {
      return
    }
    form.value = JSON.parse(JSON.stringify(resp.data))
    form.value.arm_uid = resp.data.arm_root.arm_uid
    loadedForm = JSON.parse(JSON.stringify(form.value))
  }
)

// This rule is same as max_value generic rule but with custom message
function numberOfSubjectsMaxValueRule(value, max) {
  let result = true
  if (value !== undefined && value !== null) {
    if (Array.isArray(value)) {
      result =
        value.length > 0 && value.every((val) => formRules.max_value(val, max))
    } else {
      result = Number(value) <= Number(max)
    }
  }
  return result || t('StudyBranchArms.number_of_subjects_exceeds')
}

// Only fills an empty code, so a code that was set on purpose is never
// overwritten just by leaving the randomisation group field
function fillCodeFromRandomizationGroup() {
  if (!form.value.code) {
    form.value.code = form.value.randomization_group
  }
}

// The arm's planned number of subjects must cover all of its branch arms
async function confirmSubjectsWithinArm() {
  const resp = await armsApi.getAllBranchesForArm(
    studiesGeneralStore.selectedStudy.uid,
    form.value.arm_uid
  )
  const otherSubjects = resp.data.reduce(
    (sum, branch) =>
      branch.branch_arm_uid === props.editedBranchArm.branch_arm_uid
        ? sum
        : sum + (Number(branch.number_of_subjects) || 0),
    0
  )
  const subjects = otherSubjects + (Number(form.value.number_of_subjects) || 0)
  if (Number(armMaxSubjects.value) >= subjects) {
    return true
  }
  const options = {
    type: 'warning',
    cancelLabel: t('_global.cancel'),
    agreeLabel: t('_global.save_anyway'),
  }
  return formRef.value.confirm(t('StudyBranchArms.subjects_exceeded'), options)
}

async function submit() {
  notificationHub.clearErrors()
  try {
    if (!(await confirmSubjectsWithinArm())) {
      return
    }
    await armsApi.editBranchArm(
      studiesGeneralStore.selectedStudy.uid,
      props.editedBranchArm.branch_arm_uid,
      form.value
    )
    notificationHub.add({ msg: t('StudyBranchArms.branch_updated') })
    close()
  } catch (error) {
    // The error toast is already shown by the API interceptor
    console.error(error)
  } finally {
    formRef.value.working = false
  }
}

async function cancel() {
  if (_isEqual(loadedForm, form.value)) {
    close()
    return
  }
  const options = {
    type: 'warning',
    cancelLabel: t('_global.cancel'),
    agreeLabel: t('_global.continue'),
  }
  if (await formRef.value.confirm(t('_global.cancel_changes'), options)) {
    close()
  }
}

function close() {
  notificationHub.clearErrors()
  form.value = {}
  loadedForm = {}
  observer.value.resetValidation()
  emit('close')
}
</script>
