<template>
  <HorizontalStepperForm
    ref="stepper"
    :title="title"
    :steps="steps"
    :help-items="helpItems"
    :form-observer-getter="getObserver"
    :edit-data="editData"
    single-step-stepper
    help-text=""
    custom-actions
    @close="close"
  >
    <template #[`step.branches`]>
      <div class="label mb-4">
        {{ $t('StudyBranchArms.set_branches_for_study') }}
      </div>
      <!-- Kept outside branchesForm: these fields only feed the rows below and
           must not take part in the step validation -->
      <div class="text-body-large font-weight-bold text-nnTrueBlue mb-2">
        {{ $t('StudyBranchArms.select_from_studies') }}
      </div>
      <v-row style="max-width: 80%" class="mb-2">
        <v-col cols="4">
          <StudySelectorField
            v-model="selectedSourceStudy"
            data-cy="source-study"
            :data="studies"
            :loading="studiesLoading"
            bg-color="white"
            color="nnBaseBlue"
            base-color="nnBaseBlue"
            hide-details
          />
        </v-col>
        <v-col cols="6">
          <v-autocomplete
            v-model="pickedSourceBranches"
            data-cy="source-branch-arms"
            :label="$t('StudyBranchArms.source_branches')"
            :items="sourceStudyBranches"
            item-title="name"
            item-value="branch_arm_uid"
            :item-props="getSourceBranchProps"
            :loading="sourceBranchesLoading"
            :disabled="!selectedSourceStudy || sourceBranchesLoading"
            :no-data-text="
              sourceStudyBranches.length
                ? undefined
                : $t('StudyBranchArms.no_branches_in_study')
            "
            bg-color="white"
            color="nnBaseBlue"
            base-color="nnBaseBlue"
            return-object
            multiple
            chips
            closable-chips
            clearable
            hide-details
          />
        </v-col>
        <v-col cols="2" class="d-flex align-center">
          <v-btn
            class="secondary-btn text-none"
            data-cy="add-source-branch-arms"
            variant="outlined"
            prepend-icon="mdi-plus"
            rounded="xl"
            :disabled="!pickedSourceBranches.length"
            @click="addSourceBranches"
          >
            {{ $t('_global.add') }}
          </v-btn>
        </v-col>
      </v-row>
      <v-divider class="my-4" />
      <v-form ref="branchesForm">
        <div class="text-body-large font-weight-bold text-nnTrueBlue mb-2">
          {{ $t('_global.create_new') }}
        </div>
        <v-btn
          class="secondary-btn text-none mb-4"
          data-cy="branch-arm-push"
          variant="outlined"
          prepend-icon="mdi-plus"
          rounded="xl"
          @click="rows.unshift({})"
        >
          {{ $t('StudyBranchArms.add_branch') }}
        </v-btn>
        <v-sheet
          v-for="(row, index) in rows"
          :key="getRowKey(row)"
          color="nnLightBlue100"
          rounded="xl"
          style="max-width: 80%"
          class="mb-4 px-4 py-4"
          border="sm"
        >
          <v-row>
            <v-col cols="4">
              <v-autocomplete
                v-model="row.arm_uid"
                :label="$t('StudyBranchArms.study_arm')"
                data-cy="study-arm"
                :items="arms"
                item-title="name"
                item-value="arm_uid"
                :rules="[formRules.required]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
                class="required"
              />
            </v-col>
            <v-col cols="4">
              <v-text-field
                v-model="row.name"
                :label="$t('StudyBranchArms.branch_arm_name')"
                data-cy="study-branch-arm-name"
                :rules="[
                  formRules.required,
                  (value) => formRules.max(value, 200),
                ]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
                class="required"
              />
            </v-col>
            <v-col cols="3">
              <v-text-field
                v-model="row.short_name"
                :label="$t('StudyBranchArms.branch_arm_short_name')"
                data-cy="study-branch-arm-short-name"
                :rules="[
                  formRules.required,
                  (value) => formRules.max(value, 20),
                ]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
                class="required"
              />
            </v-col>
            <v-col cols="1">
              <v-btn
                color="error"
                data-cy="remove-branch-arm"
                class="text-none"
                variant="flat"
                @click="removeRow(index)"
              >
                {{ $t('_global.remove') }}
              </v-btn>
            </v-col>
          </v-row>
          <v-row>
            <v-col cols="4">
              <div style="display: flex">
                <v-text-field
                  v-model="row.randomization_group"
                  :label="$t('StudyBranchArms.randomisation_group')"
                  data-cy="study-branch-arm-randomisation-group"
                  :rules="[(value) => formRules.max(value, 20)]"
                  class="mr-1"
                  bg-color="white"
                  color="nnBaseBlue"
                  base-color="nnBaseBlue"
                  clearable
                  @blur="enableRowCode(row)"
                />
                <v-text-field
                  v-model="row.code"
                  :label="$t('StudyBranchArms.code')"
                  data-cy="study-branch-arm-code"
                  :rules="[(value) => formRules.max(value, 20)]"
                  :disabled="!isRowCodeEnabled(row)"
                  class="ml-1"
                  bg-color="white"
                  color="nnBaseBlue"
                  base-color="nnBaseBlue"
                  clearable
                />
              </div>
            </v-col>
            <v-col cols="4">
              <v-text-field
                v-model="row.description"
                :label="$t('_global.description')"
                data-cy="study-branch-arm-description"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <v-col cols="3">
              <v-text-field
                v-model="row.number_of_subjects"
                :disabled="!row.arm_uid"
                :label="$t('StudyBranchArms.nuber_of_subjects')"
                data-cy="study-branch-arm-planned-number-of-subjects"
                :rules="[
                  (value) => formRules.min_value(value, 1),
                  (value) =>
                    numberOfSubjectsMaxValueRule(
                      value,
                      getArmMaxSubjects(row.arm_uid)
                    ),
                ]"
                type="number"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
          </v-row>
        </v-sheet>
      </v-form>
    </template>
    <template #customActions>
      <v-btn
        class="secondary-btn my-2 ml-2"
        variant="outlined"
        width="120px"
        rounded="xl"
        data-cy="cancel-button"
        :loading="loading"
        @click="cancel"
      >
        {{ $t('_global.cancel') }}
      </v-btn>
      <v-spacer />
      <v-btn
        class="mr-2"
        color="secondary"
        variant="flat"
        rounded="xl"
        data-cy="continue-stepper"
        :loading="loading"
        :disabled="checkContinueDisabled"
        @click="primaryAction()"
      >
        {{ $t('_global.save') }}
      </v-btn>
    </template>
  </HorizontalStepperForm>
  <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
</template>

<script setup>
import { computed, inject, onMounted, reactive, ref, toRaw, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import armsApi from '@/api/arms'
import cohortsApi from '@/api/cohorts'
import study from '@/api/study'
import HorizontalStepperForm from '@/components/tools/HorizontalStepperForm.vue'
import StudySelectorField from '@/components/studies/StudySelectorField.vue'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')
const studiesGeneralStore = useStudiesGeneralStore()

const props = defineProps({
  arms: {
    type: Array,
    default: () => [],
  },
})
const emit = defineEmits(['close'])

const selectedStudy = studiesGeneralStore.selectedStudy

const stepper = ref()
const confirm = ref()
const branchesForm = ref()

const editData = ref({})
const helpItems = ref([])
const loading = ref(false)

// The new, unsaved branch arms, created together on save
const rows = ref([{}])
const codeEnabledRowKeys = reactive(new Set())
const studies = ref([])
const studiesLoading = ref(false)
const selectedSourceStudy = ref(null)
const sourceStudyBranches = ref([])
const sourceBranchesLoading = ref(false)
const pickedSourceBranches = ref([])

const title = t('StudyBranchArms.add_branch')
const steps = [{ name: 'branches', title }]

const checkContinueDisabled = computed(() => rows.value.length === 0)

onMounted(() => {
  // Load the studies branch arms may be copied from (all but the current).
  studiesLoading.value = true
  study
    .getAllList()
    .then((resp) => {
      studies.value = resp.data.filter((item) => item.uid !== selectedStudy.uid)
    })
    .finally(() => {
      studiesLoading.value = false
    })
})

// Keeps the form store (used by the stepper's cancel guard) in sync with the
// rows. Blank rows and blank fields are left out, so an untouched form, or one
// whose input was cleared again, closes without asking.
watch(
  rows,
  (value) => {
    editData.value = {
      rows: value.filter((row) => !isBlankRow(row)).map(getFilledFields),
    }
  },
  { immediate: true, deep: true }
)

watch(selectedSourceStudy, () => {
  loadSourceStudyBranches()
})

function getObserver() {
  return branchesForm.value
}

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

function getArmMaxSubjects(armUid) {
  const arm = props.arms.find((item) => item.arm_uid === armUid)
  return arm ? arm.number_of_subjects : 0
}

async function primaryAction() {
  if (!(await stepper.value.validateStepObserver(stepper.value.currentStep))) {
    return
  }
  createBranches()
}

// New rows are added at the top, so an index would hand every existing row's
// field state (validation, focus) to its neighbour; key each row by identity.
// toRaw gives a row the same key before and after it joins the reactive list.
const rowKeys = new WeakMap()
let nextRowKey = 0
function getRowKey(row) {
  const target = toRaw(row)
  if (!rowKeys.has(target)) {
    rowKeys.set(target, nextRowKey++)
  }
  return rowKeys.get(target)
}

function isBlankValue(value) {
  return value === null || value === undefined || value === ''
}

// A row nobody has filled in, such as the placeholder the form starts with
function isBlankRow(row) {
  return Object.values(row).every(isBlankValue)
}

function getFilledFields(row) {
  return Object.fromEntries(
    Object.entries(row).filter(([, value]) => !isBlankValue(value))
  )
}

function toNumberOrNull(value) {
  return isBlankValue(value) ? null : Number(value)
}

function removeRow(index) {
  rows.value.splice(index, 1)
}

// The code stays disabled until leaving the randomisation group pre-fills it
function enableRowCode(row) {
  const key = getRowKey(row)
  if (!codeEnabledRowKeys.has(key)) {
    row.code = row.randomization_group
    codeEnabledRowKeys.add(key)
  }
}

function isRowCodeEnabled(row) {
  return codeEnabledRowKeys.has(getRowKey(row))
}

async function loadSourceStudyBranches() {
  pickedSourceBranches.value = []
  sourceStudyBranches.value = []
  const sourceStudy = selectedSourceStudy.value
  if (!sourceStudy) {
    sourceBranchesLoading.value = false
    return
  }
  // page_size 0 returns every branch arm rather than the API's default first
  // page
  const params = { study_uid: sourceStudy.uid, page_size: 0 }
  sourceBranchesLoading.value = true
  try {
    const resp = await armsApi.getAllBranchArms(sourceStudy.uid, params)
    // Drop a late response for a study that is no longer selected
    if (selectedSourceStudy.value?.uid === sourceStudy.uid) {
      sourceStudyBranches.value = resp.data.items
    }
  } catch (error) {
    // The error toast is already shown by the API interceptor
    console.error(error)
  } finally {
    if (selectedSourceStudy.value?.uid === sourceStudy.uid) {
      sourceBranchesLoading.value = false
    }
  }
}

// A copied branch arm is attached to the current study's arm of the same name
// as its parent arm in the source study, or to none when there is no such arm
function findCurrentStudyArmUid(sourceArm) {
  if (!sourceArm?.name) {
    return null
  }
  const arm = props.arms.find((item) => item.name === sourceArm.name)
  return arm ? arm.arm_uid : null
}

// A source branch arm counts as already on the list when a row has the same
// parent arm and the same name or short_name. Such branch arms cannot be
// picked, to avoid creating duplicates.
function isBranchOnList(branch) {
  const armUid = findCurrentStudyArmUid(branch.arm_root)
  return rows.value.some((row) => {
    if ((row.arm_uid || null) !== armUid) {
      return false
    }
    return row.name === branch.name || row.short_name === branch.short_name
  })
}

function getSourceBranchProps(branch) {
  return {
    subtitle: branch.arm_root?.name,
    disabled: isBranchOnList(branch),
  }
}

// Adds the picked branch arms at the top as new, unsaved rows. They are edited
// like any other row and created by createBranches(). The source study's
// identifiers are deliberately not copied, and no arm is created: a row whose
// parent arm has no namesake in this study is left without one, so the
// required rule makes the user pick it.
function addSourceBranches() {
  const newRows = pickedSourceBranches.value
    // Re-checked here, since a row may have been edited after the pick
    .filter((branch) => !isBranchOnList(branch))
    .map((branch) => ({
      arm_uid: findCurrentStudyArmUid(branch.arm_root),
      name: branch.name,
      short_name: branch.short_name,
      randomization_group: branch.randomization_group,
      code: branch.code,
      number_of_subjects: branch.number_of_subjects,
      description: branch.description,
    }))
  // The study stays selected so more of its branch arms can be added
  pickedSourceBranches.value = []
  if (!newRows.length) {
    return
  }
  // A copied row already has its code, so it is editable from the start
  newRows.forEach((row) => codeEnabledRowKeys.add(getRowKey(row)))
  rows.value = [...newRows, ...rows.value.filter((row) => !isBlankRow(row))]
}

function getCreateInput(row) {
  return {
    arm_uid: row.arm_uid,
    name: row.name,
    short_name: row.short_name,
    randomization_group: row.randomization_group,
    code: row.code,
    number_of_subjects: toNumberOrNull(row.number_of_subjects),
    description: row.description,
  }
}

// One check for the whole list: for each parent arm, the subjects of its
// existing branch arms plus those of the new rows must not exceed the arm's.
// Resolves to false when the user declines to save anyway.
async function confirmSubjectsWithinArms() {
  const newSubjectsByArm = new Map()
  for (const row of rows.value) {
    const subjects = toNumberOrNull(row.number_of_subjects)
    if (subjects) {
      newSubjectsByArm.set(
        row.arm_uid,
        (newSubjectsByArm.get(row.arm_uid) ?? 0) + subjects
      )
    }
  }
  const totals = await Promise.all(
    [...newSubjectsByArm].map(async ([armUid, newSubjects]) => {
      const resp = await armsApi.getAllBranchesForArm(selectedStudy.uid, armUid)
      const existingSubjects = resp.data.reduce(
        (sum, branch) => sum + (Number(branch.number_of_subjects) || 0),
        0
      )
      return { armUid, subjects: existingSubjects + newSubjects }
    })
  )
  const exceeded = totals.some(
    ({ armUid, subjects }) => Number(getArmMaxSubjects(armUid)) < subjects
  )
  if (!exceeded) {
    return true
  }
  const options = {
    type: 'warning',
    cancelLabel: t('_global.cancel'),
    agreeLabel: t('_global.save_anyway'),
  }
  return confirm.value.open(t('StudyBranchArms.subjects_exceeded'), options)
}

// study-branch-arms/batch answers with one entry per operation, in order. For
// a POST, 201 means created, while 200 means the API skipped the row because
// its arm already has a branch arm with that name or short name (the entry's
// notification says which). A row that was not created stays on the list to be
// fixed, so it is reported like a failure. Returns the rows that were created.
function getCreatedRows(savedRows, results) {
  const createdRows = []
  savedRows.forEach((row, index) => {
    const result = results?.[index]
    if (result?.response_code === 201) {
      createdRows.push(row)
      if (result.notification) {
        notificationHub.add({ msg: result.notification, type: 'warning' })
      }
      return
    }
    notificationHub.add({
      msg:
        result?.notification ||
        result?.content?.message ||
        t('StudyBranchArms.branch_not_created', { name: row.name }),
      type: 'error',
      timeout: 0,
    })
  })
  return createdRows
}

async function createBranches() {
  notificationHub.clearErrors()
  loading.value = true
  try {
    if (!(await confirmSubjectsWithinArms())) {
      return
    }
    // Created top to bottom, in the order shown
    const savedRows = [...rows.value]
    const payload = savedRows.map((row) => ({
      method: 'POST',
      content: getCreateInput(row),
    }))
    const resp = await cohortsApi.branchesBatchActions(
      selectedStudy.uid,
      payload
    )
    const createdRows = getCreatedRows(savedRows, resp.data)
    if (createdRows.length) {
      notificationHub.add({
        msg:
          createdRows.length === 1
            ? t('StudyBranchArms.branch_created')
            : t('StudyBranchArms.branches_created', {
                count: createdRows.length,
              }),
      })
    }
    if (createdRows.length === savedRows.length) {
      close()
      return
    }
    // The created rows are saved now; the rest stay to be corrected
    rows.value = rows.value.filter((row) => !createdRows.includes(row))
  } catch (error) {
    // The error toast is already shown by the API interceptor
    console.error(error)
  } finally {
    loading.value = false
  }
}

function cancel() {
  stepper.value.cancel()
}
function close() {
  notificationHub.clearErrors()
  emit('close')
}
</script>

<style scoped>
.label {
  font-weight: 700;
  font-size: 18px;
  line-height: 24px;
  letter-spacing: -0.02em;
  color: var(--semantic-system-brand, #001965);
  min-height: 24px;
}
</style>
