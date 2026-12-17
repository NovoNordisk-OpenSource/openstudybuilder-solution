<template>
  <HorizontalStepperForm
    ref="stepper"
    :title="title"
    :steps="steps"
    :help-items="helpItems"
    :form-observer-getter="getObserver"
    :single-step-stepper="steps.length === 1"
    help-text=""
    :reset-loading="resetLoading"
    custom-actions
    @close="close"
  >
    <template #[`step.arms`]>
      <div class="label mb-4">
        {{ $t('CohortsStepper.set_arms_for_study') }}
      </div>
      <!-- Kept outside armsForm: these fields only feed the rows below and
           must not take part in the step validation -->
      <div class="text-body-large font-weight-bold text-nnTrueBlue mb-2">
        {{ $t('CohortsStepper.select_from_studies') }}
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
            v-model="pickedSourceArms"
            data-cy="source-arms"
            :label="$t('CohortsStepper.source_arms')"
            :items="sourceStudyArms"
            item-title="name"
            item-value="arm_uid"
            :item-props="getSourceArmProps"
            :loading="sourceArmsLoading"
            :disabled="!selectedSourceStudy || sourceArmsLoading"
            :no-data-text="
              sourceStudyArms.length
                ? undefined
                : $t('CohortsStepper.no_arms_in_study')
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
            data-cy="add-source-arms"
            variant="outlined"
            prepend-icon="mdi-plus"
            rounded="xl"
            :disabled="!pickedSourceArms.length || armsLoading"
            @click="addSourceArms"
          >
            {{ $t('_global.add') }}
          </v-btn>
        </v-col>
      </v-row>
      <v-divider class="my-4" />
      <v-form ref="armsForm">
        <div class="text-body-large font-weight-bold text-nnTrueBlue mb-2">
          {{ $t('_global.create_new') }}
        </div>
        <v-btn
          class="secondary-btn text-none mb-4"
          data-cy="arm-push"
          variant="outlined"
          prepend-icon="mdi-plus"
          width="120px"
          rounded="xl"
          @click="arms.unshift({})"
        >
          {{ $t('CohortsStepper.add_arm') }}
        </v-btn>
        <v-sheet
          v-for="(arm, index) in arms"
          :key="getArmKey(arm)"
          color="nnLightBlue100"
          rounded="xl"
          style="max-width: 80%"
          class="mb-4 px-4 py-4"
          border="sm"
        >
          <v-row>
            <v-col cols="4">
              <v-autocomplete
                v-model="arm.arm_type_uid"
                data-cy="arm-type"
                :label="$t('CohortsStepper.study_arm_type')"
                :rules="[formRules.required]"
                :items="armTypes"
                bg-color="white"
                open-on-clear
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                item-title="sponsor_preferred_name"
                item-value="term_uid"
                clearable
              />
            </v-col>
            <v-col cols="4">
              <v-text-field
                v-model="arm.name"
                data-cy="arm-name"
                :label="$t('CohortsStepper.arm_name')"
                :rules="[formRules.required, formRules.max(arm.name, 200)]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
                class="smallfont"
              />
            </v-col>
            <v-col cols="3">
              <v-text-field
                v-model="arm.short_name"
                data-cy="arm-short-name"
                :label="$t('CohortsStepper.arm_short_name')"
                :rules="[formRules.required, formRules.max(arm.short_name, 20)]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <v-col cols="1">
              <v-btn
                color="error"
                data-cy="remove-arm"
                class="text-none"
                variant="flat"
                @click="removeArm(arm, index)"
              >
                {{ $t('_global.remove') }}
              </v-btn>
            </v-col>
          </v-row>
          <v-row v-if="isArmsOnly">
            <v-col cols="4">
              <v-text-field
                v-model="arm.label"
                data-cy="arm-label"
                :label="$t('CohortsStepper.arm_label')"
                :rules="[formRules.max(arm.label, 40)]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
          </v-row>
          <v-row>
            <v-col cols="4">
              <div style="display: flex">
                <v-text-field
                  v-if="isArmsOnly"
                  v-model="arm.number_of_subjects"
                  data-cy="number-of-subjects"
                  :label="$t('CohortsStepper.no_participants')"
                  type="number"
                  :rules="[formRules.min_value(arm.number_of_subjects, 0)]"
                  class="flex-1-1-0 mr-1"
                  bg-color="white"
                  color="nnBaseBlue"
                  base-color="nnBaseBlue"
                  clearable
                />
                <v-text-field
                  v-model="arm.randomization_group"
                  data-cy="randomization-group"
                  :label="$t('CohortsStepper.rand_group_optional')"
                  class="flex-1-1-0 mr-1"
                  bg-color="white"
                  color="nnBaseBlue"
                  base-color="nnBaseBlue"
                  clearable
                />
                <v-text-field
                  v-if="!isArmsOnly"
                  v-model="arm.code"
                  data-cy="arm-code"
                  :label="$t('CohortsStepper.arm_code_optional')"
                  :rules="[formRules.max(arm.code, 20)]"
                  class="flex-1-1-0 ml-1"
                  bg-color="white"
                  color="nnBaseBlue"
                  base-color="nnBaseBlue"
                  clearable
                />
              </div>
            </v-col>
            <v-col cols="4">
              <v-text-field
                v-model="arm.description"
                data-cy="arm-description"
                :label="$t('CohortsStepper.desc')"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <!-- Hidden for now, will be used later
            <v-col v-if="!isArmsOnly" cols="3">
              <v-switch
                v-model="arm.merge_branch_for_this_arm_for_sdtm_adam"
                inset
                hide-details
                class="mt-n2"
              >
                <template #label>
                  <div style="font-size: 14px; color: #454b5c">
                    {{ $t('CohortsStepper.merge_branch') }}
                  </div>
                </template>
              </v-switch>
            </v-col> -->
            <v-col v-if="isArmsOnly" cols="3">
              <v-text-field
                v-model="arm.code"
                data-cy="arm-code"
                :label="$t('CohortsStepper.arm_code_optional')"
                :rules="[formRules.max(arm.code, 20)]"
                class="ml-1"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <v-col v-else cols="3">
              <v-text-field
                v-model="arm.label"
                data-cy="arm-label"
                :label="$t('CohortsStepper.arm_label')"
                :rules="[formRules.max(arm.label, 40)]"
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
    <template #[`step.cohorts`]>
      <v-form ref="cohortsForm">
        <div class="label mb-4">
          {{ $t('CohortsStepper.set_cohorts_for_study') }}
        </div>
        <v-row>
          <v-col cols="3">
            <v-autocomplete
              v-model="sourceVariable.source_variable"
              data-cy="source-variable"
              :label="$t('CohortsStepper.source_var_optional')"
              :items="sourceVariables"
              bg-color="white"
              open-on-clear
              color="nnBaseBlue"
              base-color="nnBaseBlue"
              clearable
            />
          </v-col>
          <v-col cols="3">
            <v-text-field
              v-model="sourceVariable.source_variable_description"
              data-cy="source-variable-description"
              :label="$t('CohortsStepper.source_var_desc')"
              bg-color="white"
              color="nnBaseBlue"
              base-color="nnBaseBlue"
              clearable
            />
          </v-col>
          <v-col cols="3">
            <v-autocomplete
              v-model="cohortPopulationUid"
              data-cy="cohort-design-population"
              :label="$t('CohortsStepper.design_population_all_cohorts')"
              :items="designPopulations"
              item-title="title"
              item-value="uid"
              bg-color="white"
              color="nnBaseBlue"
              base-color="nnBaseBlue"
              clearable
            />
          </v-col>
        </v-row>
        <v-sheet
          v-for="(cohort, index) in cohorts"
          :key="index"
          color="nnLightBlue100"
          rounded="xl"
          style="max-width: 80%"
          class="mb-4 px-4 py-4"
          border="xs"
        >
          <v-row>
            <v-col cols="2">
              <v-text-field
                v-model="cohort.code"
                data-cy="cohort-code"
                :label="$t('CohortsStepper.cohort_code')"
                :rules="[formRules.required]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <v-col cols="4">
              <v-text-field
                v-model="cohort.name"
                data-cy="cohort-name"
                :label="$t('CohortsStepper.cohort_name')"
                :rules="[formRules.required, formRules.max(cohort.name, 200)]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <v-col cols="4">
              <v-text-field
                v-model="cohort.short_name"
                data-cy="cohort-short-name"
                :label="$t('CohortsStepper.cohort_short_name')"
                :rules="[
                  formRules.required,
                  formRules.max(cohort.short_name, 20),
                ]"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
            <v-col cols="2">
              <v-btn
                color="error"
                class="text-none"
                variant="flat"
                data-cy="remove-cohort"
                @click="removeCohort(cohort, index)"
              >
                {{ $t('_global.remove') }}
              </v-btn>
            </v-col>
          </v-row>
          <v-row>
            <v-col cols="10">
              <v-text-field
                v-model="cohort.description"
                data-cy="cohort-description"
                :label="$t('CohortsStepper.desc')"
                bg-color="white"
                color="nnBaseBlue"
                base-color="nnBaseBlue"
                clearable
              />
            </v-col>
          </v-row>
        </v-sheet>
        <v-btn
          class="secondary-btn text-none"
          variant="outlined"
          prepend-icon="mdi-plus"
          data-cy="cohort-push"
          rounded="xl"
          @click="addCohort"
        >
          {{ $t('CohortsStepper.add_cohort') }}
        </v-btn>
      </v-form>
    </template>
    <template #[`step.linking`]>
      <v-form ref="linkingForm">
        <div class="label mb-4">
          {{ $t('CohortsStepper.link_arms_cohorts') }}
        </div>
        <v-alert
          color="nnLightBlue200"
          style="width: 75vw"
          class="mb-2 text-nnTrueBlue"
          type="info"
          rounded="lg"
          :text="$t('CohortsStepper.link_info')"
        />
        <div style="display: flex">
          <div style="display: grid">
            <v-sheet
              rounded="lg"
              width="300px"
              height="110px"
              class="mr-2 pt-2"
              style="justify-items: center; align-content: center"
            >
              <div style="color: grey">
                {{ $t('CohortsStepper.total_amount') }}
              </div>
              <v-text-field
                v-model="totalParticipants"
                data-cy="total-participants"
                prepend-inner-icon="mdi-account"
                width="110px"
                bg-color="white"
                color="nnBaseBlue"
                rounded
                clearable
                disabled
              />
            </v-sheet>
            <v-sheet
              v-for="cohort in cohorts"
              :key="cohort.name"
              data-cy="cohort-name"
              rounded="lg"
              border
              width="300px"
              height="100px"
              color="nnLightBlue100"
              class="mr-2 ps-4"
            >
              <v-row class="mt-1">
                <v-col class="text-nnTrueBlue">
                  <div class="text-body-medium">
                    {{ $t('CohortsStepper.cohort_name') }}
                  </div>
                  <div
                    class="text-body-large font-weight-bold"
                    style="line-height: 1.25"
                  >
                    {{ cohort.name }}
                  </div>
                </v-col>
                <v-col style="display: flex">
                  <div
                    class="mt-4 ml-n4"
                    style="color: grey; font-size: 0.9rem"
                  >
                    {{ $t('CohortsStepper.total') }}
                  </div>
                  <v-text-field
                    v-model="cohort.number_of_subjects"
                    prepend-inner-icon="mdi-account"
                    data-cy="number-of-subjects"
                    label="0"
                    single-line
                    width="85px"
                    bg-color="white"
                    color="nnBaseBlue"
                    rounded
                    clearable
                    disabled
                    class="mt-1"
                    style="scale: 80%; height: 60px"
                  />
                </v-col>
              </v-row>
            </v-sheet>
          </div>
          <div
            v-for="(arm, armIndex) in branches"
            :key="arm.name"
            style="display: grid"
          >
            <v-sheet
              rounded="lg"
              width="300px"
              height="100px"
              border
              color="nnLightBlue100"
              class="mb-2 mr-2 ps-4"
            >
              <v-row class="mt-1">
                <v-col class="text-nnTrueBlue">
                  <div class="text-body-medium">
                    {{ $t('CohortsStepper.arm_name') }}
                  </div>
                  <div
                    class="text-body-large font-weight-bold"
                    style="line-height: 1.25"
                  >
                    {{ arm.name }}
                  </div>
                </v-col>
                <v-col style="display: flex">
                  <div
                    class="mt-4 ml-n5"
                    style="color: grey; font-size: 0.9rem"
                  >
                    {{ $t('CohortsStepper.total') }}
                  </div>
                  <v-text-field
                    v-model="arm.number_of_subjects"
                    data-cy="number-of-subjects"
                    prepend-inner-icon="mdi-account"
                    width="85px"
                    bg-color="white"
                    color="nnBaseBlue"
                    rounded
                    clearable
                    disabled
                    class="mt-1"
                    style="scale: 80%; height: 60px"
                  />
                </v-col>
              </v-row>
            </v-sheet>
            <div
              v-for="(cohort, index) in arm.study_cohorts"
              :key="cohort.name"
              style="display: flex"
            >
              <v-sheet
                rounded="lg"
                width="300px"
                height="100px"
                border
                :class="
                  cohort.study_branch_arms[0].number_of_subjects > 0
                    ? 'mb-2 mr-2 tile'
                    : 'mb-2 mr-2 tile bg-greyBackground'
                "
                style="justify-content: center"
              >
                <div class="text-nnTrueBlue">
                  <p class="tile-name text-body-medium ml-3">
                    {{ cohort.study_branch_arms[0].name }}
                    <v-tooltip activator="parent" location="top">
                      {{ cohort.study_branch_arms[0].name }}
                    </v-tooltip>
                  </p>
                  <div style="display: flex; justify-content: center">
                    <v-number-input
                      :key="cohort.study_branch_arms[0].name"
                      v-model="cohort.study_branch_arms[0].number_of_subjects"
                      data-cy="number-of-subjects-single-arm"
                      :reverse="false"
                      control-variant="split"
                      :min="0"
                      inset
                      hide-details
                      style="max-width: 160px"
                      @update:model-value="
                        (value) => updateParticipants(value, index, armIndex)
                      "
                    ></v-number-input>
                    <v-btn
                      class="mt-1 ml-2"
                      size="x-small"
                      variant="outlined"
                      color="nnBaseBlue"
                      icon="mdi-pencil"
                      data-cy="edit-branch"
                      @click="openBranchEditForm(cohort.study_branch_arms[0])"
                    />
                  </div>
                </div>
              </v-sheet>
              <v-btn
                v-if="index === 0 && armIndex === arms.length - 1"
                class="secondary-btn ml-2 mt-4"
                variant="outlined"
                rounded="xl"
                data-cy="copy-branches"
                :loading="loading"
                @click="copyBranches"
              >
                {{ $t('CohortsStepper.copy_row') }}
              </v-btn>
            </div>
          </div>
        </div>
      </v-form>
    </template>
    <template #customActions>
      <v-btn
        class="secondary-btn my-2 ml-2"
        variant="outlined"
        width="120px"
        rounded="xl"
        data-cy="cancel-stepper"
        :loading="loading"
        @click="cancel"
      >
        {{ $t('_global.cancel') }}
      </v-btn>
      <v-btn
        class="secondary-btn"
        variant="outlined"
        width="120px"
        rounded="xl"
        data-cy="save-close-stepper"
        :loading="loading"
        @click="saveAndClose"
      >
        {{ $t('_global.save_exit') }}
      </v-btn>
      <v-spacer />
      <v-btn
        v-if="stepper && stepper.currentStep > 1"
        class="secondary-btn"
        variant="outlined"
        width="120px"
        rounded="xl"
        :loading="loading"
        data-cy="previous-stepper"
        @click="previousStep()"
      >
        {{ $t('_global.previous') }}
      </v-btn>
      <v-btn
        class="mr-2"
        color="secondary"
        variant="flat"
        rounded="xl"
        data-cy="continue-stepper"
        :loading="loading"
        :disabled="checkContinueDisabled"
        @click="saveAndContinue()"
      >
        {{ continueLabel }}
      </v-btn>
    </template>
  </HorizontalStepperForm>
  <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
  <BranchEditForm
    :branch="editBranch"
    :open="showBranchEditForm"
    @save="applyBranchChanges"
    @close="closeBranchEditForm"
  />
</template>

<script setup>
import { inject, onMounted, ref, watch, computed } from 'vue'
import HorizontalStepperForm from '@/components/tools/HorizontalStepperForm.vue'
import codelists from '@/api/controlledTerminology/terms'
import cohortsApi from '@/api/cohorts'
import armsApi from '@/api/arms'
import study from '@/api/study'
import StudySelectorField from '@/components/studies/StudySelectorField.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import BranchEditForm from './BranchEditForm.vue'
import _isEmpty from 'lodash/isEmpty'
import { useI18n } from 'vue-i18n'
import cohortConstants from '@/constants/cohorts'
import branchingTypes from '@/constants/studyBranchingTypes'

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')
const studiesGeneralStore = useStudiesGeneralStore()
const emit = defineEmits(['close'])

// The batch endpoints (study-arms/batch, study-cohorts/batch,
// study-branch-arms/batch) return a multi-status array where each entry carries
// its own `response_code` and `content`; a per-item failure no longer rejects
// the HTTP call. Surface those failures as error notifications and report
// whether the batch fully succeeded so callers can avoid advancing on error.
function reportBatchErrors(responseData) {
  let hasError = false
  for (const subResponse of responseData || []) {
    if (subResponse.response_code >= 400) {
      hasError = true
      notificationHub.add({
        msg: subResponse.content?.message,
        type: 'error',
        timeout: 0,
      })
    }
  }
  return hasError
}

const stepper = ref()
const confirm = ref()

const props = defineProps({
  designClass: {
    type: String,
    default: null,
  },
  // 1-based; the arms step is always step 1
  initialStep: {
    type: Number,
    default: 1,
  },
})

const fullStepperSteps = [
  { name: 'arms', title: t('CohortsStepper.set_arms') },
  { name: 'cohorts', title: t('CohortsStepper.set_cohorts') },
  { name: 'linking', title: t('CohortsStepper.linking') },
]

const manuallyDefinedSteps = [
  { name: 'arms', title: t('CohortsStepper.set_arms') },
]

const resetLoading = ref(0)
const selectedSourceStudy = ref(null)
const studies = ref([])
const studiesLoading = ref(false)
const sourceStudyArms = ref([])
const sourceArmsLoading = ref(false)
const pickedSourceArms = ref([])
const armsForm = ref()
const cohortsForm = ref()
const linkingForm = ref()
const arms = ref([{}])
// getArms() replaces the rows, so adding arms from another study waits for it
const armsLoading = ref(false)
const armTypes = ref([])
const designPopulations = ref([])
// The API returns the linked population as an object; edits post its uid
function withPopulationUid(cohort) {
  return {
    ...cohort,
    design_population_uid: cohort.design_population?.uid ?? null,
  }
}
const newCohort = () => ({ cohort_type: branchingTypes.STUDY_BRANCHING })
const cohorts = ref([newCohort()])
// One Design population applies to all Study Branching cohorts
const cohortPopulationUid = computed({
  get: () =>
    cohorts.value.find(
      (cohort) => cohort.cohort_type === branchingTypes.STUDY_BRANCHING
    )?.design_population_uid ?? null,
  set: (uid) => {
    cohorts.value.forEach((cohort) => {
      if (cohort.cohort_type === branchingTypes.STUDY_BRANCHING) {
        cohort.design_population_uid = uid ?? null
        cohort.data_response_value_uid = null
      }
    })
  },
})
function addCohort() {
  cohorts.value.push({
    ...newCohort(),
    design_population_uid: cohortPopulationUid.value,
  })
}
const branches = ref([])
const totalParticipants = ref(0)
const loading = ref(false)
const showBranchEditForm = ref(false)
const editBranch = ref(null)
const sourceVariable = ref({})
const sourceVariables = [
  t('CohortsStepper.cohort'),
  t('CohortsStepper.subgroup'),
  t('CohortsStepper.stratum'),
]
const currentDesignClass = ref('')
const helpItems = ref([
  'CohortsStepper.set_arms_for_study',
  'CohortsStepper.study_arm_type',
  'CohortsStepper.arm_name',
  'CohortsStepper.arm_short_name',
  'CohortsStepper.arm_label',
  'CohortsStepper.rand_group',
  'CohortsStepper.arm_code',
  'CohortsStepper.set_cohorts_for_study',
  'CohortsStepper.source_var',
  'CohortsStepper.cohort_code',
  'CohortsStepper.cohort_name',
  'CohortsStepper.cohort_short_name',
  'CohortsStepper.link_arms_cohorts',
])

onMounted(async () => {
  study
    .getStudyDesignPopulations(studiesGeneralStore.selectedStudy.uid, {
      page_size: 0,
    })
    .then((resp) => {
      designPopulations.value = resp.data.items
        .filter(
          (population) =>
            population.population_type === branchingTypes.STUDY_BRANCHING
        )
        .map((population) => ({
          uid: population.uid,
          title: population.name || population.group_id || population.uid,
        }))
    })
  codelists.getTermsByCodelist('armTypes').then((resp) => {
    armTypes.value = resp.data.items
  })
  studiesLoading.value = true
  study
    .getAllList()
    .then((resp) => {
      studies.value = resp.data.filter(
        (item) => item.uid !== studiesGeneralStore.selectedStudy.uid
      )
    })
    .finally(() => {
      studiesLoading.value = false
    })
  // Clamped because an arms-only study has a single step
  stepper.value.currentStep = Math.min(
    Math.max(props.initialStep, 1),
    steps.value.length
  )
  if (currentStepName.value === 'arms') {
    getArms()
  } else if (currentStepName.value === 'cohorts') {
    await getArms()
    await getCohorts()
    cohortsApi
      .getSourceVariable(studiesGeneralStore.selectedStudy.uid)
      .then((resp) => {
        if (resp.data) {
          sourceVariable.value = resp.data
        }
      })
  } else if (currentStepName.value === 'linking') {
    await getArms()
    await getCohorts()
    cohortsApi
      .getSourceVariable(studiesGeneralStore.selectedStudy.uid)
      .then((resp) => {
        if (resp.data) {
          sourceVariable.value = resp.data
        }
      })
    cohorts.value.forEach((cohort) => {
      if (!cohort.branch_arm_roots) {
        cohort.branch_arm_roots = []
        arms.value.forEach(() => {
          cohort.branch_arm_roots.push({ number_of_subjects: 0 })
        })
      }
    })
    getBranches()
  }
})

// The design class is not chosen here but in the study structure overview.
// Kept in local state because the prop is only refreshed by the parent once
// the stepper closes, while ensureDesignClass() may set it in the meantime.
watch(
  () => props.designClass,
  (value) => {
    currentDesignClass.value = value
  },
  { immediate: true }
)

watch(selectedSourceStudy, () => {
  loadSourceStudyArms()
})

const title = computed(() => {
  return arms.value.length > 0 || cohorts.value.length > 0
    ? t('CohortsStepper.update_structure')
    : t('CohortsStepper.create_stucture')
})

// A study without a design class yet gets the full stepper (see
// ensureDesignClass)
const isArmsOnly = computed(
  () => currentDesignClass.value === cohortConstants.MANUAL
)

const steps = computed(() =>
  isArmsOnly.value ? manuallyDefinedSteps : fullStepperSteps
)

// Step behaviour is keyed on the step name rather than its position, since
// the number of steps depends on the design class
const currentStepName = computed(
  () => steps.value[(stepper.value?.currentStep ?? 1) - 1]?.name
)
const isLastStep = computed(
  () => stepper.value?.currentStep === steps.value.length
)

const continueLabel = computed(() => {
  if (currentStepName.value === 'linking') {
    return t('CohortsStepper.create_stucture')
  } else if (isArmsOnly.value && currentStepName.value === 'arms') {
    return t('CohortsStepper.create_arms')
  }
  return t('_global.save_continue')
})

const checkContinueDisabled = computed(() => {
  if (
    currentStepName.value === 'cohorts' &&
    (arms.value.length === 0 || cohorts.value.length === 0)
  ) {
    return true
  }
  return false
})

function updateParticipants(value, cohortIndex, armIndex) {
  try {
    let armCounter = 0
    branches.value[armIndex].study_cohorts.forEach((cohort) => {
      armCounter += cohort.study_branch_arms[0].number_of_subjects
    })
    branches.value[armIndex].number_of_subjects = armCounter

    let cohortCounter = 0
    if (!cohorts.value[cohortIndex].branch_arm_roots[armIndex]) {
      const iterations =
        armIndex + 1 - cohorts.value[cohortIndex].branch_arm_roots.length
      for (let i = iterations; i > 0; i--) {
        cohorts.value[cohortIndex].branch_arm_roots.push({
          number_of_subjects: 0,
        })
      }
    }
    cohorts.value[cohortIndex].branch_arm_roots[armIndex].number_of_subjects =
      value
    cohorts.value[cohortIndex].branch_arm_roots.forEach((branch) => {
      cohortCounter += branch.number_of_subjects
    })
    cohorts.value[cohortIndex].number_of_subjects = cohortCounter
    totalParticipants.value = 0
    cohorts.value.forEach((cohort) => {
      totalParticipants.value += cohort.number_of_subjects
    })
  } catch (error) {
    console.error(error)
  }
}

async function saveAndContinue() {
  if (!(await stepper.value.validateStepObserver(stepper.value.currentStep))) {
    return
  }
  loading.value = true
  if (currentStepName.value === 'arms') {
    // Arms-only studies have no further step, so saving closes the stepper
    saveArms(isLastStep.value)
    getCohorts()
    cohortsApi
      .getSourceVariable(studiesGeneralStore.selectedStudy.uid)
      .then((resp) => {
        if (resp.data) {
          sourceVariable.value = resp.data
        }
      })
  } else if (currentStepName.value === 'cohorts') {
    saveSourceVariable()
    saveCohorts()
  } else if (currentStepName.value === 'linking') {
    saveBranches()
  }
}

// A study without a design class gets FULL. It is persisted only right
// before the first arms save, so cancelling the stepper leaves nothing
// behind. An existing class is never changed here.
async function ensureDesignClass() {
  if (currentDesignClass.value) {
    return true
  }
  try {
    await cohortsApi.setStudyDesignClass(
      studiesGeneralStore.selectedStudy.uid,
      { value: cohortConstants.FULL }
    )
    currentDesignClass.value = cohortConstants.FULL
    return true
  } catch (error) {
    // The error toast is already shown by the API interceptor
    console.error(t('CohortsStepper.error_update_class'), error)
    return false
  }
}

async function saveArms(close = false) {
  if (!(await ensureDesignClass())) {
    loading.value = false
    return
  }
  const payload = []
  arms.value.forEach((arm, index) => {
    if (arm.arm_uid) {
      payload.push({ method: 'PATCH', content: arm })
    } else {
      // New rows sit above the existing ones, so tell the API where they go
      // instead of letting it append them at the end
      payload.push({ method: 'POST', content: { ...arm, order: index + 1 } })
    }
  })
  cohortsApi
    .armsBatchActions(studiesGeneralStore.selectedStudy.uid, payload)
    .then((resp) => {
      loading.value = false
      if (reportBatchErrors(resp.data)) {
        return
      }
      notificationHub.add({ msg: t('CohortsStepper.arms_saved') })
      if (close) {
        stepper.value.close()
        return
      }
      arms.value = resp.data.map((arm) => arm.content)
      arms.value.forEach((arm) => (arm.arm_type_uid = arm.arm_type.term_uid))
      stepper.value.currentStep += 1
      return
    })
    .catch((error) => {
      console.error(t('CohortsStepper.error_update_arms'), error)
      loading.value = false
    })
}
function saveSourceVariable() {
  if (sourceVariable.value.start_date) {
    cohortsApi.editSourceVariable(
      studiesGeneralStore.selectedStudy.uid,
      sourceVariable.value
    )
  } else if (!_isEmpty(sourceVariable.value)) {
    cohortsApi.setSourceVariable(
      studiesGeneralStore.selectedStudy.uid,
      sourceVariable.value
    )
  }
}
async function saveCohorts(close = false) {
  const payload = []
  cohorts.value.forEach((cohort) => {
    payload.push({
      method: cohort.cohort_uid ? 'PATCH' : 'POST',
      content: cohort,
    })
  })
  cohortsApi
    .cohortsBatchActions(studiesGeneralStore.selectedStudy.uid, payload)
    .then((resp) => {
      loading.value = false
      if (reportBatchErrors(resp.data)) {
        return
      }
      notificationHub.add({ msg: t('CohortsStepper.cohorts_saved') })
      if (close) {
        stepper.value.close()
        return
      }
      cohorts.value = resp.data.map((cohort) =>
        withPopulationUid(cohort.content)
      )
      cohorts.value.forEach((cohort) => {
        if (!cohort.branch_arm_roots) {
          cohort.branch_arm_roots = []
          arms.value.forEach(() => {
            cohort.branch_arm_roots.push({ number_of_subjects: 0 })
          })
        }
      })
      getBranches()
      stepper.value.currentStep += 1
    })
    .catch((error) => {
      console.error(t('CohortsStepper.error_update_cohorts'), error)
      loading.value = false
    })
}
function saveBranches() {
  loading.value = true
  const payload = []
  branches.value.forEach((arm) => {
    arm.study_cohorts.forEach((cohort) => {
      if (cohort.study_branch_arms[0].number_of_subjects > 0) {
        payload.push({
          method: cohort.study_branch_arms[0].branch_arm_uid ? 'PATCH' : 'POST',
          content: cohort.study_branch_arms[0],
        })
      } else if (
        cohort.study_branch_arms[0].branch_arm_uid &&
        !cohort.study_branch_arms[0].number_of_subjects
      ) {
        payload.push({
          method: 'DELETE',
          content: {
            branch_arm_uid: cohort.study_branch_arms[0].branch_arm_uid,
          },
        })
      }
    })
  })
  cohortsApi
    .branchesBatchActions(studiesGeneralStore.selectedStudy.uid, payload)
    .then((resp) => {
      loading.value = false
      if (reportBatchErrors(resp.data)) {
        return
      }
      notificationHub.add({ msg: t('CohortsStepper.branches_saved') })
      stepper.value.close()
      return
    })
    .catch((error) => {
      console.error(t('CohortsStepper.error_update_branches'), error)
      loading.value = false
    })
}
function copyBranches() {
  try {
    let numbersArray = []
    branches.value.forEach((arm) => {
      numbersArray.push(
        arm.study_cohorts[0].study_branch_arms[0].number_of_subjects
      )
    })
    branches.value.forEach((arm, index) => {
      arm.study_cohorts.forEach((cohort) => {
        arm.number_of_subjects = numbersArray[index] * cohorts.value.length
        cohort.study_branch_arms[0].number_of_subjects = numbersArray[index]
      })
    })
    const numbersCount = numbersArray.reduce((acc, curr) => acc + curr, 0)
    cohorts.value.forEach((cohort) => {
      cohort.number_of_subjects = numbersCount
    })
    totalParticipants.value = numbersCount * cohorts.value.length
  } catch (error) {
    console.error(error)
  }
}
function cancel() {
  stepper.value.cancel()
}
function close() {
  emit('close')
}
async function saveAndClose() {
  if (!(await stepper.value.validateStepObserver(stepper.value.currentStep))) {
    return
  }
  loading.value = true
  if (currentStepName.value === 'arms') {
    saveArms(true)
  } else if (currentStepName.value === 'cohorts') {
    saveSourceVariable()
    saveCohorts(true)
  } else if (currentStepName.value === 'linking') {
    saveBranches()
  }
}
function previousStep() {
  stepper.value.currentStep -= 1
}
function createBranchesMatrix(matrix) {
  matrix.forEach((arm) => {
    totalParticipants.value += arm.number_of_subjects
    const armUid = arm.uid
    arm.study_cohorts.forEach((cohort) => {
      const cohortUid = cohort.uid
      if (cohort.study_branch_arms[0]) {
        cohort.study_branch_arms[0].arm_uid = armUid
        cohort.study_branch_arms[0].study_cohort_uid = cohortUid
        cohort.study_branch_arms[0].branch_arm_uid =
          cohort.study_branch_arms[0].uid
        delete cohort.study_branch_arms[0].uid
      } else {
        cohort.study_branch_arms[0] = {
          name: `${arm.name} ${cohort.name}`,
          number_of_subjects: 0,
          short_name: `${arm.short_name} ${cohort.short_name}`,
          code: null,
          randomization_group: null,
          arm_uid: arm.uid,
          study_cohort_uid: cohort.uid,
        }
      }
    })
  })
  branches.value = matrix
}
function getObserver(step) {
  const stepName = steps.value[step - 1]?.name
  if (stepName === 'arms') {
    return armsForm.value
  } else if (stepName === 'cohorts') {
    return cohortsForm.value
  } else if (stepName === 'linking') {
    return linkingForm.value
  }
}

async function getArms() {
  const params = {
    study_uid: studiesGeneralStore.selectedStudy.uid,
  }
  armsLoading.value = true
  await armsApi
    .getAllForStudy(studiesGeneralStore.selectedStudy.uid, { params })
    .then((resp) => {
      if (resp.data.items.length === 0) {
        return
      }
      arms.value = resp.data.items
      arms.value.forEach((arm) => (arm.arm_type_uid = arm.arm_type.term_uid))
    })
    .finally(() => {
      armsLoading.value = false
    })
}

async function loadSourceStudyArms() {
  pickedSourceArms.value = []
  sourceStudyArms.value = []
  const sourceStudy = selectedSourceStudy.value
  if (!sourceStudy) {
    sourceArmsLoading.value = false
    return
  }
  // page_size 0 returns every arm rather than the API's default first page
  const params = { study_uid: sourceStudy.uid, page_size: 0 }
  sourceArmsLoading.value = true
  try {
    const resp = await armsApi.getAllForStudy(sourceStudy.uid, { params })
    // Drop a late response for a study that is no longer selected
    if (selectedSourceStudy.value?.uid === sourceStudy.uid) {
      sourceStudyArms.value = resp.data.items
    }
  } catch (error) {
    // The error toast is already shown by the API interceptor
    console.error(error)
  } finally {
    if (selectedSourceStudy.value?.uid === sourceStudy.uid) {
      sourceArmsLoading.value = false
    }
  }
}

// A source arm counts as already on the list when a row, saved or not, has
// the same arm type and the same name or short_name. Such arms cannot be
// picked, to avoid creating duplicates. Rows are compared on arm_type_uid,
// which is what the arm type field edits.
function isArmInCurrentStudy(arm) {
  const armTypeUid = arm.arm_type?.term_uid
  if (!armTypeUid) {
    return false
  }
  return arms.value.some((existing) => {
    if (existing.arm_type_uid !== armTypeUid) {
      return false
    }
    return existing.name === arm.name || existing.short_name === arm.short_name
  })
}

function getSourceArmProps(arm) {
  return {
    subtitle: arm.arm_type?.term_name ?? arm.arm_type?.sponsor_preferred_name,
    disabled: isArmInCurrentStudy(arm),
  }
}

// New rows are added at the top, so an index would hand every existing row's
// field state (validation, focus) to its neighbour; key each row by identity
const armKeys = new WeakMap()
let nextArmKey = 0
function getArmKey(arm) {
  if (!armKeys.has(arm)) {
    armKeys.set(arm, nextArmKey++)
  }
  return armKeys.get(arm)
}

// A row nobody has filled in, such as the placeholder a new study starts with
function isBlankArm(arm) {
  return (
    !arm.arm_uid &&
    Object.values(arm).every(
      (value) => value === null || value === undefined || value === ''
    )
  )
}

// Adds the picked arms at the top as new, unsaved rows. They are edited like any
// other row and created by saveArms(), which POSTs rows without an arm_uid.
// The source study's identifiers are deliberately not copied.
function addSourceArms() {
  const newArms = pickedSourceArms.value
    // Re-checked here, since a row may have been edited after the pick
    .filter((arm) => !isArmInCurrentStudy(arm))
    .map((arm) => {
      const row = {
        arm_type_uid: arm.arm_type?.term_uid ?? null,
        name: arm.name,
        short_name: arm.short_name,
        label: arm.label,
        code: arm.code,
        randomization_group: arm.randomization_group,
        description: arm.description,
      }
      // In the full design the participants come from the linking step
      if (isArmsOnly.value) {
        row.number_of_subjects = arm.number_of_subjects
      }
      return row
    })
  // The study stays selected so more of its arms can be added
  pickedSourceArms.value = []
  if (!newArms.length) {
    return
  }
  if (arms.value.every(isBlankArm)) {
    arms.value = []
  }
  arms.value.unshift(...newArms)
}

async function getCohorts() {
  const params = {
    study_uid: studiesGeneralStore.selectedStudy.uid,
  }
  await armsApi
    .getAllCohorts(studiesGeneralStore.selectedStudy.uid, params)
    .then((resp) => {
      if (resp.data.items.length === 0) {
        return
      }
      cohorts.value = resp.data.items.map(withPopulationUid)
    })
}

function getBranches() {
  cohortsApi
    .getStudyStructure(studiesGeneralStore.selectedStudy.uid)
    .then((resp) => {
      createBranchesMatrix(resp.data)
    })
}

async function removeArm(arm, index) {
  if (arm.arm_uid) {
    const options = {
      type: 'error',
      cancelLabel: t('CohortsStepper.keep_arm'),
      agreeLabel: t('CohortsStepper.remove_arm'),
    }
    if (
      await confirm.value.open(t('CohortsStepper.remove_arm_warning'), options)
    ) {
      cohortsApi
        .removeArm(studiesGeneralStore.selectedStudy.uid, arm.arm_uid)
        .then(() => {
          arms.value.splice(index, 1)
        })
    }
  } else {
    arms.value.splice(index, 1)
  }
}
async function removeCohort(cohort, index) {
  if (cohort.cohort_uid) {
    const options = {
      type: 'error',
      cancelLabel: t('CohortsStepper.keep_cohort'),
      agreeLabel: t('CohortsStepper.remove_cohort'),
    }
    if (
      await confirm.value.open(
        t('CohortsStepper.remove_cohort_warning'),
        options
      )
    ) {
      cohortsApi
        .removeCohort(
          studiesGeneralStore.selectedStudy.uid,
          cohort.cohort_uid,
          true
        )
        .then(() => {
          cohorts.value.splice(index, 1)
        })
    }
  } else {
    cohorts.value.splice(index, 1)
  }
}
function openBranchEditForm(branch) {
  editBranch.value = branch
  showBranchEditForm.value = true
}
function closeBranchEditForm() {
  editBranch.value = null
  showBranchEditForm.value = false
}
function applyBranchChanges(updatedBranch) {
  branches.value.forEach((arm) => {
    arm.study_cohorts.forEach((cohort) => {
      if (
        cohort.study_branch_arms[0].arm_uid === updatedBranch.arm_uid &&
        cohort.study_branch_arms[0].study_cohort_uid ===
          updatedBranch.study_cohort_uid
      ) {
        cohort.study_branch_arms[0] = updatedBranch
      }
    })
  })
  closeBranchEditForm()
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
.tile {
  padding: 8px 20px;
  display: inline-flex;
  align-items: center;
}
.tile-name {
  /* Replaces the paragraph's default 1em margins, which would not fit */
  margin-top: 0;
  margin-bottom: 4px;
  line-height: 1.25;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
}
#v-field__field > label.v-label.v-field-label {
  font-size: 10px !important;
}
</style>
