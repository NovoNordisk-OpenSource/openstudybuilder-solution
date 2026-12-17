<template>
  <SimpleFormDialog
    ref="form"
    :title="title"
    :help-items="helpItems"
    :open="open"
    @close="cancel"
    @submit="submit"
  >
    <template #body>
      <v-form ref="observer">
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.name"
              :label="$t('StudyCohorts.cohort_name')"
              data-cy="study-cohort-name"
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
            <v-select
              v-model="form.cohort_type"
              :label="$t('StudyCohorts.cohort_type')"
              :items="cohortTypes"
              :disabled="typeLocked"
              :hint="
                typeLocked
                  ? $t('StudyCohorts.type_locked_by_population')
                  : undefined
              "
              :persistent-hint="typeLocked"
              data-cy="study-cohort-type"
              :rules="[formRules.required]"
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="form.arm_uids"
              :label="$t('StudyCohorts.study_arm')"
              data-cy="study-arm"
              :items="arms"
              item-title="name"
              item-value="arm_uid"
              clearable
              multiple
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="form.branch_arm_uids"
              :label="$t('StudyCohorts.study_branch_arm')"
              data-cy="branch-arm"
              :items="branches"
              item-title="name"
              item-value="branch_arm_uid"
              clearable
              multiple
            />
          </v-col>
        </v-row>
        <v-row v-if="isStudyBranching">
          <v-col cols="12">
            <v-autocomplete
              v-model="form.design_population_uid"
              v-model:search="designPopulationSearch"
              :label="$t('StudyCohorts.design_populations')"
              data-cy="study-cohort-design-population"
              :items="designPopulations"
              :loading="designPopulationsLoading"
              item-title="title"
              item-value="uid"
              no-filter
              clearable
            />
          </v-col>
        </v-row>
        <v-row v-if="isStudyBranching">
          <v-col cols="12">
            <v-autocomplete
              v-model="form.data_response_value_uid"
              :label="$t('StudyCohorts.data_response_value')"
              data-cy="study-cohort-data-response-value"
              :items="dataResponseValues"
              item-title="name"
              item-value="term_uid"
              :disabled="!form.design_population_uid"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.short_name"
              :label="$t('StudyCohorts.cohort_short_name')"
              data-cy="study-cohort-short-name"
              :rules="[formRules.required, (value) => formRules.max(value, 20)]"
              clearable
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.code"
              :label="$t('StudyCohorts.cohort_code')"
              :rules="[formRules.required, (value) => formRules.max(value, 20)]"
              data-cy="study-cohort-code"
              clearable
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              :disabled="!form.arm_uids"
              :model-value="form.number_of_subjects"
              :label="$t('StudyCohorts.number_of_subjects')"
              :rules="[
                (value) => formRules.min_value(value, 1),
                (value) =>
                  numberOfSubjectsMaxValueRule(value, findMaxNuberOfSubjects()),
              ]"
              data-cy="study-cohort-planned-number-of-subjects"
              type="number"
              clearable
              @update:model-value="
                form.number_of_subjects = $event !== '' ? $event : null
              "
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.description"
              :label="$t('_global.description')"
              data-cy="study-cohort-description"
              clearable
            />
          </v-col>
        </v-row>
      </v-form>
    </template>
  </SimpleFormDialog>
</template>

<script>
import _pick from 'lodash/pick'
import arms from '@/api/arms'
import study from '@/api/study'
import branchingTypes from '@/constants/studyBranchingTypes'
import formUtils from '@/utils/forms'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import { useFormStore } from '@/stores/form'

export default {
  components: {
    SimpleFormDialog,
  },
  inject: ['notificationHub', 'formRules'],
  props: {
    editedCohort: {
      type: Object,
      default: undefined,
    },
    arms: {
      type: Array,
      default: () => [],
    },
    branches: {
      type: Array,
      default: () => [],
    },
    open: Boolean,
  },
  emits: ['close'],
  setup() {
    const studiesGeneralStore = useStudiesGeneralStore()
    const formStore = useFormStore()
    return {
      selectedStudy: studiesGeneralStore.selectedStudy,
      formStore,
    }
  },
  data() {
    return {
      form: { cohort_type: branchingTypes.GENERAL },
      helpItems: [],
      designPopulations: [],
      designPopulationSearch: '',
      designPopulationsLoading: false,
      designPopulationSearchTimer: null,
      dataResponseValues: [],
    }
  },
  computed: {
    typeLocked() {
      return !!this.editedCohort?.design_population?.uid
    },
    isStudyBranching() {
      return this.form.cohort_type === branchingTypes.STUDY_BRANCHING
    },
    cohortTypes() {
      return [branchingTypes.GENERAL, branchingTypes.STUDY_BRANCHING].map(
        (value) => ({
          value,
          title: this.$t(`StudyCohorts.cohort_types.${value}`),
        })
      )
    },
    title() {
      return Object.keys(this.editedCohort).length !== 0
        ? this.$t('StudyCohorts.edit_cohort')
        : this.$t('StudyCohorts.add_cohort')
    },
  },
  watch: {
    open(isOpen) {
      if (isOpen) {
        this.designPopulations = []
        this.fetchDesignPopulations()
      }
    },
    designPopulationSearch(value) {
      const selected = this.designPopulations.find(
        (population) => population.uid === this.form.design_population_uid
      )
      // the field echoes the selected title into the search box; do not refetch for that
      if (selected && value === selected.title) return
      clearTimeout(this.designPopulationSearchTimer)
      this.designPopulationSearchTimer = setTimeout(
        () => this.fetchDesignPopulations(value || ''),
        300
      )
    },
    'form.design_population_uid'(uid) {
      this.fetchDataResponseValues(uid)
    },
    editedCohort(value) {
      if (Object.keys(value).length !== 0) {
        arms
          .getStudyCohort(this.selectedStudy.uid, value.cohort_uid)
          .then((resp) => {
            this.form = JSON.parse(JSON.stringify(resp.data))
            this.form.design_population_uid =
              resp.data.design_population?.uid ?? null
            this.form.arm_uids = resp.data.arm_roots
              ? resp.data.arm_roots.map((el) => el.arm_uid)
              : null
            this.form.branch_arm_uids = resp.data.branch_arm_roots
              ? resp.data.branch_arm_roots.map((el) => el.branch_arm_uid)
              : null
            this.formStore.save(this.form)
          })
      }
    },
  },
  beforeUnmount() {
    clearTimeout(this.designPopulationSearchTimer)
  },
  mounted() {
    if (Object.keys(this.editedCohort).length !== 0) {
      this.form = JSON.parse(JSON.stringify(this.editedCohort))
      this.form.design_population_uid =
        this.editedCohort.design_population?.uid ?? null
      this.form.arm_uids = this.editedCohort.arm_roots
        ? this.editedCohort.arm_roots.map((el) => el.arm_uid)
        : null
      this.form.branch_arm_uids = this.editedCohort.branch_arm_roots
        ? this.editedCohort.branch_arm_roots.map((el) => el.branch_arm_uid)
        : null
      this.formStore.save(this.form)
    }
  },
  methods: {
    fetchDesignPopulations(search = '') {
      this.designPopulationsLoading = true
      const filters = {
        population_type: { v: [branchingTypes.STUDY_BRANCHING] },
      }
      if (search) {
        filters.name = { v: [search], op: 'co' }
      }
      return study
        .getStudyDesignPopulations(this.selectedStudy.uid, {
          page_size: 20,
          filters: JSON.stringify(filters),
        })
        .then((resp) => {
          const found = resp.data.items.map((population) => ({
            uid: population.uid,
            title: population.name || population.group_id || population.uid,
          }))
          // keep the selected value in the list so the field can render its title
          const selected =
            this.form.design_population_uid ??
            this.editedCohort?.design_population?.uid
          const kept = [
            this.editedCohort?.design_population,
            ...this.designPopulations,
          ]
            // without a selection, undefined?.uid === undefined would keep an undefined entry
            .filter((population) => selected && population?.uid === selected)
            .map((population) => ({
              uid: population.uid,
              title: population.title ?? population.name ?? population.uid,
            }))[0]
          this.designPopulations =
            kept && !found.some((population) => population.uid === kept.uid)
              ? [kept, ...found]
              : found
        })
        .finally(() => {
          this.designPopulationsLoading = false
        })
    },
    fetchDataResponseValues(populationUid) {
      if (!populationUid) {
        this.dataResponseValues = []
        this.form.data_response_value_uid = null
        return
      }
      study
        .getStudyDesignPopulationDataResponseValues(
          this.selectedStudy.uid,
          populationUid
        )
        .then((resp) => {
          // Ignore a stale response if the population changed meanwhile
          if (this.form.design_population_uid !== populationUid) return
          this.dataResponseValues = resp.data
          const selected = this.form.data_response_value_uid
          if (
            selected &&
            !resp.data.some((value) => value.term_uid === selected)
          ) {
            this.form.data_response_value_uid = null
          }
        })
    },
    // This rule is same as max_value generic rule but with custom message
    numberOfSubjectsMaxValueRule(value, max) {
      let result = true
      if (value !== undefined && value !== null) {
        if (Array.isArray(value)) {
          result =
            value.length > 0 &&
            value.every((val) => this.formRules.max_value(val, max))
        } else {
          result = Number(value) <= Number(max)
        }
      }
      return result || this.$t('StudyCohorts.number_of_subjects_exceeds')
    },
    async submit() {
      this.notificationHub.clearErrors()
      if (!this.isStudyBranching) {
        this.form.design_population_uid = null
        this.form.data_response_value_uid = null
      }

      if (Object.keys(this.editedCohort).length !== 0) {
        this.edit()
      } else {
        this.create()
      }
    },
    // An edited cohort starts from the API's response, which carries
    // read-only fields (arm_roots, order, dates, ...) the inputs do not declare
    payload() {
      return {
        ..._pick(this.form, [
          'cohort_uid',
          'cohort_type',
          'design_population_uid',
          'data_response_value_uid',
          'arm_uids',
          'branch_arm_uids',
          'name',
          'short_name',
          'code',
          'description',
        ]),
        number_of_subjects: formUtils.toNumberOrNull(
          this.form.number_of_subjects
        ),
      }
    },
    async create() {
      arms.createCohort(this.selectedStudy.uid, this.payload()).then(
        () => {
          this.notificationHub.add({
            msg: this.$t('StudyCohorts.cohort_created'),
          })
          this.close()
        },
        () => {
          this.$refs.form.working = false
        }
      )
    },
    edit() {
      arms
        .editCohort(
          this.selectedStudy.uid,
          this.editedCohort.cohort_uid,
          this.payload()
        )
        .then(
          () => {
            this.notificationHub.add({
              msg: this.$t('StudyCohorts.cohort_updated'),
            })
            this.close()
          },
          () => {
            this.$refs.form.working = false
          }
        )
    },
    close() {
      this.notificationHub.clearErrors()
      this.form = { cohort_type: branchingTypes.GENERAL }
      this.formStore.reset()
      this.$refs.observer.reset()
      this.$emit('close')
    },
    async cancel() {
      if (this.formStore.isEmpty || this.formStore.isEqual(this.form)) {
        this.close()
      } else {
        const options = {
          type: 'warning',
          cancelLabel: this.$t('_global.cancel'),
          agreeLabel: this.$t('_global.continue'),
        }
        if (
          await this.$refs.form.confirm(
            this.$t('_global.cancel_changes'),
            options
          )
        ) {
          this.close()
        }
      }
    },
    findMaxNuberOfSubjects() {
      let subjectsSum = 0
      if (this.form.arm_uids) {
        this.form.arm_uids.forEach((el) => {
          subjectsSum += this.arms.find(
            (e) => e.arm_uid === el
          ).number_of_subjects
        })
      }
      return subjectsSum
    },
  },
}
</script>
