<template>
  <HorizontalStepperForm
    ref="stepper"
    :title="$t('SponsorModelImport.title')"
    :steps="steps"
    :form-observer-getter="getObserver"
    :extra-step-validation="validateStep"
    custom-actions
    @change="currentStep = $event"
    @close="emit('close')"
  >
    <template #[`step.model_info`]>
      <div class="text-body-medium mb-4">
        {{ $t('SponsorModelImport.model_info_intro') }}
      </div>
      <v-form ref="infoForm">
        <v-row>
          <v-col cols="12" md="4">
            <v-select
              v-model="form.ig_uid"
              :label="$t('SponsorModelImport.ig')"
              :items="igUids"
              :rules="[formRules.required]"
              data-cy="import-ig-uid"
              @update:model-value="onIgChange"
            />
          </v-col>
          <v-col cols="12" md="4">
            <v-select
              v-model="form.ig_version_number"
              :label="$t('SponsorModelImport.ig_version')"
              :items="igVersions"
              :rules="[formRules.required]"
              data-cy="import-ig-version"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.sponsor_model_version_number"
              :label="$t('SponsorModelImport.version_number')"
              :hint="$t('SponsorModelImport.version_number_hint')"
              :rules="[formRules.required, versionNumberRule]"
              persistent-hint
              data-cy="import-version-number"
              @update:model-value="versionTouched = true"
            />
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.name_qualifier"
              :label="`${$t('SponsorModelImport.name_qualifier')}${$t('_global.optional')}`"
              :rules="[nameRule]"
              clearable
              data-cy="import-name-qualifier"
            />
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.library_name"
              :label="$t('SponsorModelImport.library_name')"
              :rules="[formRules.required, nameRule]"
              data-cy="import-library-name"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12" md="8">
            <v-file-input
              v-model="modelInfoFile"
              accept=".json,application/json"
              :label="`${$t('SponsorModelImport.model_info_file')}${$t('_global.optional')}`"
              :hint="$t('SponsorModelImport.model_info_file_hint')"
              :error-messages="modelInfoFileError"
              prepend-icon=""
              prepend-inner-icon="mdi-paperclip"
              persistent-hint
              clearable
              data-cy="import-model-info-file"
              @update:model-value="onModelInfoFile"
            />
          </v-col>
        </v-row>
      </v-form>
    </template>

    <template #[`step.files`]>
      <div class="text-body-medium mb-4">
        {{ $t('SponsorModelImport.files_intro') }}
      </div>
      <v-form ref="filesForm">
        <v-row>
          <v-col cols="12" md="8">
            <v-file-input
              v-model="datasetsFile"
              accept=".csv,text/csv"
              :label="$t('SponsorModelImport.datasets_file')"
              :rules="[formRules.required]"
              prepend-icon=""
              prepend-inner-icon="mdi-paperclip"
              show-size
              data-cy="import-datasets-file"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12" md="8">
            <v-file-input
              v-model="variablesFile"
              accept=".csv,text/csv"
              :label="$t('SponsorModelImport.variables_file')"
              :rules="[formRules.required]"
              prepend-icon=""
              prepend-inner-icon="mdi-paperclip"
              show-size
              data-cy="import-variables-file"
            />
          </v-col>
        </v-row>
      </v-form>
      <v-progress-linear
        v-if="analyzing"
        indeterminate
        class="mt-4"
        data-cy="import-analyzing"
      />
      <div v-if="analyzing" class="text-body-medium mt-2">
        {{ $t('SponsorModelImport.analyzing') }}
      </div>
    </template>

    <template #[`step.review`]>
      <template v-if="analysis">
        <ImportReviewStep
          ref="reviewStep"
          v-model:definitions="definitions"
          :analysis="analysis"
          :current="analysisCurrent"
          :stale="stale"
          :rechecking="rechecking"
          @recheck="recheck"
        />
        <v-alert
          v-if="
            analysisCurrent &&
            !stale &&
            !analysis.can_commit &&
            !analysis.errors.length
          "
          type="warning"
          variant="tonal"
          class="mt-4"
        >
          {{ $t('SponsorModelImport.confirm.not_ready') }}
        </v-alert>
      </template>
    </template>

    <template #[`step.confirm`]>
      <template v-if="result">
        <v-alert
          type="success"
          variant="tonal"
          class="mb-4"
          data-cy="import-success"
        >
          <div class="font-weight-bold">
            {{
              $t('SponsorModelImport.success.title', {
                name: result.sponsor_model_name,
              })
            }}
          </div>
          <div>
            {{
              $t('SponsorModelImport.success.summary', {
                datasets: result.dataset_count,
                variables: result.variable_count,
                version: result.schema_version,
              })
            }}
          </div>
          <div>
            {{
              $t('SponsorModelImport.success.domain_terms_created', {
                count: result.domain_terms_created,
              })
            }}
          </div>
          <div v-if="result.warning_count">
            {{
              $t('SponsorModelImport.success.warning_count', {
                count: result.warning_count,
              })
            }}
          </div>
        </v-alert>
        <div v-if="result.created_schema_version">
          <v-btn
            color="secondary"
            variant="flat"
            prepend-icon="mdi-download"
            :loading="downloading"
            data-cy="import-download-schema"
            @click="downloadSchema"
          >
            {{
              $t('SponsorModelImport.success.download', {
                version: result.schema_version,
              })
            }}
          </v-btn>
          <div class="text-body-medium mt-2">
            {{
              $t('SponsorModelImport.success.download_hint', {
                file: schemaFileName(result.schema_version),
              })
            }}
          </div>
        </div>
      </template>
      <template v-else-if="analysis">
        <div class="dialog-sub-title mb-2">
          {{ $t('SponsorModelImport.confirm.title') }}
        </div>
        <v-table class="mb-4" data-cy="import-summary">
          <tbody>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.model_name') }}</td>
              <td class="font-weight-bold">
                {{ analysis.sponsor_model_name }}
              </td>
            </tr>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.library') }}</td>
              <td>{{ analysis.library_name }}</td>
            </tr>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.schema_version') }}</td>
              <td>
                {{ analysis.target_schema_version }}
                ({{
                  analysis.creates_new_schema_version
                    ? $t('SponsorModelImport.confirm.new_schema_version')
                    : $t('SponsorModelImport.confirm.existing_schema_version')
                }})
              </td>
            </tr>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.datasets') }}</td>
              <td>{{ analysis.dataset_count }}</td>
            </tr>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.variables') }}</td>
              <td>{{ analysis.variable_count }}</td>
            </tr>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.domain_terms') }}</td>
              <td>
                {{ analysis.domain_terms_to_create }}
                ({{
                  $t('SponsorModelImport.confirm.domain_terms_existing', {
                    count: analysis.domain_terms_existing,
                  })
                }})
              </td>
            </tr>
            <tr>
              <td>{{ $t('SponsorModelImport.confirm.warnings') }}</td>
              <td>{{ analysis.warnings.length }}</td>
            </tr>
          </tbody>
        </v-table>
        <v-alert v-if="!canImport" type="warning" variant="tonal" class="mb-4">
          {{
            analysisCurrent && !stale
              ? $t('SponsorModelImport.confirm.not_ready')
              : $t('SponsorModelImport.analysis_outdated_confirm')
          }}
        </v-alert>
        <v-progress-linear
          v-if="importing"
          indeterminate
          data-cy="import-running"
        />
      </template>
    </template>

    <template #customActions>
      <template v-if="result">
        <v-spacer />
        <v-btn
          color="secondary"
          variant="flat"
          width="120px"
          rounded="xl"
          data-cy="import-close"
          @click="stepper.close()"
        >
          {{ $t('_global.close') }}
        </v-btn>
      </template>
      <template v-else>
        <v-btn
          class="secondary-btn my-2 ml-2"
          variant="outlined"
          width="120px"
          rounded="xl"
          data-cy="cancel-button"
          :disabled="importing"
          @click="stepper.cancel()"
        >
          {{ $t('_global.cancel') }}
        </v-btn>
        <v-spacer />
        <v-btn
          v-if="currentStep > 1"
          class="secondary-btn mr-2"
          variant="outlined"
          width="120px"
          rounded="xl"
          data-cy="previous-button"
          :disabled="importing || analyzing"
          @click="previousStep"
        >
          {{ $t('_global.previous') }}
        </v-btn>
        <v-btn
          v-if="currentStep < steps.length"
          class="mr-2"
          color="secondary"
          variant="flat"
          width="120px"
          rounded="xl"
          data-cy="continue-button"
          :loading="analyzing"
          :disabled="rechecking"
          @click="stepper.goToNextStep()"
        >
          {{ $t('_global.continue') }}
        </v-btn>
        <v-btn
          v-else
          class="mr-2"
          color="secondary"
          variant="flat"
          rounded="xl"
          data-cy="import-button"
          :loading="importing"
          :disabled="!canImport"
          @click="submitImport"
        >
          {{ $t('SponsorModelImport.confirm.import') }}
        </v-btn>
      </template>
    </template>
  </HorizontalStepperForm>
</template>

<script setup>
import { computed, inject, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import HorizontalStepperForm from '@/components/tools/HorizontalStepperForm.vue'
import ImportReviewStep from '@/components/library/sponsorModelImport/ImportReviewStep.vue'
import standardsApi from '@/api/standards'
import jobsApi from '@/api/jobs'
import exportLoader from '@/utils/exportLoader'
import { useSponsorModelSchemasStore } from '@/stores/sponsor-model-schemas'

const props = defineProps({
  // The Implementation Guide the page shows models of.
  igUid: {
    type: String,
    default: 'SDTMIG',
  },
  // The Sponsor Models of that Implementation Guide, to suggest the next version.
  models: {
    type: Array,
    default: () => [],
  },
})
const emit = defineEmits(['close', 'imported'])

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')
const schemasStore = useSponsorModelSchemasStore()

const DEFAULT_IG_UID = 'SDTMIG'
const DEFAULT_LIBRARY_NAME = 'Sponsor'
const NAME_PATTERN = /^[A-Za-z0-9._-]+$/
const VERSION_NUMBER_PATTERN = /^[0-9]{1,6}$/
const LIST_TYPES = ['list_space_separated', 'list_comma_separated']

const steps = [
  { name: 'model_info', title: t('SponsorModelImport.steps.model_info') },
  { name: 'files', title: t('SponsorModelImport.steps.files') },
  { name: 'review', title: t('SponsorModelImport.steps.review') },
  { name: 'confirm', title: t('SponsorModelImport.steps.confirm') },
]

const stepper = ref()
const infoForm = ref()
const filesForm = ref()
const reviewStep = ref()
const currentStep = ref(1)

// Step 1: model info
const guides = ref([])
const form = reactive({
  ig_uid: props.igUid || DEFAULT_IG_UID,
  ig_version_number: '',
  sponsor_model_version_number: '',
  name_qualifier: '',
  library_name: DEFAULT_LIBRARY_NAME,
})
const versionTouched = ref(false)
const modelInfoFile = ref(null)
const modelInfoFileError = ref('')

// Step 2: files
const datasetsFile = ref(null)
const variablesFile = ref(null)

// Step 3: analysis and the field definitions for its undeclared columns
const analysis = ref(null)
// What the analysis was made from; it is current only while these still match.
const analyzedKeys = ref(null)
const definitions = ref([])
const analyzing = ref(false)
const rechecking = ref(false)
// The API refused the import: the analysis no longer matches what it would do.
const stale = ref(false)

// Step 4: import
const importing = ref(false)
const result = ref(null)
const downloading = ref(false)

// v-file-input yields a File, or an array of them in older versions.
const firstFile = (value) => (Array.isArray(value) ? value[0] : value) ?? null

const igUids = computed(() => [...new Set(guides.value.map((ig) => ig.uid))])
const igVersions = computed(() =>
  guides.value
    .filter((ig) => ig.uid === form.ig_uid)
    .map((ig) => ig.version_number)
    .sort((a, b) => b.localeCompare(a, undefined, { numeric: true }))
)

// The Sponsor Models of the page, read back from their names:
// <ig>_<prefix>[_<qualifier>]_<ig version>_<NN><number>.
const knownModels = computed(() =>
  props.models.map((model) => {
    const match = /_([^_]+)_[A-Za-z]+(\d+)$/.exec(model.name ?? '')
    const version = Number.parseInt(model.version, 10)
    return {
      igVersion: match ? match[1] : null,
      number: Number.isNaN(version)
        ? match
          ? Number.parseInt(match[2], 10)
          : NaN
        : version,
      qualifier: (model.name_qualifier ?? '').toLowerCase(),
    }
  })
)

const suggestedVersionNumber = computed(() => {
  if (form.ig_uid !== (props.igUid || DEFAULT_IG_UID)) return 1
  const qualifier = (form.name_qualifier ?? '').trim().toLowerCase()
  const numbers = knownModels.value
    .filter(
      (model) =>
        model.igVersion === form.ig_version_number &&
        model.qualifier === qualifier
    )
    .map((model) => model.number)
    .filter((number) => !Number.isNaN(number))
  return numbers.length ? Math.max(...numbers) + 1 : 1
})

watch(
  suggestedVersionNumber,
  (value) => {
    if (!versionTouched.value) {
      form.sponsor_model_version_number = String(value)
    }
  },
  { immediate: true }
)

onMounted(async () => {
  try {
    const resp = await standardsApi.getAllGuides({ page_size: 0 })
    guides.value = resp.data.items
  } catch {
    // The API error is already reported by the request interceptor.
    return
  }
  selectInitialGuide()
})

function selectInitialGuide() {
  const wanted = props.igUid || DEFAULT_IG_UID
  form.ig_uid = igUids.value.includes(wanted)
    ? wanted
    : (igUids.value[0] ?? wanted)
  // Start from the Implementation Guide version of the newest model on the page.
  const newest = knownModels.value
    .filter((model) => model.igVersion && !Number.isNaN(model.number))
    .sort((a, b) => b.number - a.number)[0]
  form.ig_version_number =
    newest && igVersions.value.includes(newest.igVersion)
      ? newest.igVersion
      : (igVersions.value[0] ?? '')
}

function previousStep() {
  stepper.value.currentStep -= 1
}

function onIgChange() {
  form.ig_version_number = igVersions.value[0] ?? ''
}

function nameRule(value) {
  return (
    !value ||
    (NAME_PATTERN.test(value) && value.length <= 100) ||
    t('SponsorModelImport.invalid_name_chars')
  )
}

function versionNumberRule(value) {
  return (
    !value ||
    VERSION_NUMBER_PATTERN.test(String(value).trim()) ||
    t('SponsorModelImport.invalid_version_number')
  )
}

// Reads only the keys the form has; sponsor_model_name, schema_version, exclude and
// anything else a model_info.json holds are ignored.
async function onModelInfoFile(value) {
  modelInfoFileError.value = ''
  const file = firstFile(value)
  if (!file) return
  let info
  try {
    info = JSON.parse(await file.text())
  } catch {
    info = null
  }
  if (info === null || typeof info !== 'object' || Array.isArray(info)) {
    modelInfoFileError.value = t('SponsorModelImport.model_info_file_invalid')
    return
  }
  if (
    typeof info.ig_uid === 'string' &&
    (!igUids.value.length || igUids.value.includes(info.ig_uid))
  ) {
    form.ig_uid = info.ig_uid
  }
  if (info.ig_version_number !== undefined && info.ig_version_number !== null) {
    form.ig_version_number = String(info.ig_version_number)
  }
  if (
    info.sponsor_model_version_number !== undefined &&
    info.sponsor_model_version_number !== null
  ) {
    form.sponsor_model_version_number = String(
      info.sponsor_model_version_number
    )
    versionTouched.value = true
  }
  if (typeof info.library_name === 'string' && info.library_name) {
    form.library_name = info.library_name
  }
  if ('name_qualifier' in info) {
    form.name_qualifier =
      typeof info.name_qualifier === 'string' ? info.name_qualifier : ''
  }
}

function buildModelInfo() {
  const info = {
    ig_uid: form.ig_uid,
    ig_version_number: form.ig_version_number,
    sponsor_model_version_number: String(
      form.sponsor_model_version_number ?? ''
    ).trim(),
    library_name: (form.library_name ?? '').trim(),
  }
  const qualifier = (form.name_qualifier ?? '').trim()
  if (qualifier) {
    info.name_qualifier = qualifier
  }
  return info
}

function fileKey(value) {
  const file = firstFile(value)
  return file ? [file.name, file.size, file.lastModified] : null
}

// Everything but the field definitions that the analysis depends on.
const inputsKey = computed(() =>
  JSON.stringify([
    buildModelInfo(),
    fileKey(datasetsFile.value),
    fileKey(variablesFile.value),
  ])
)

function toNewField(definition) {
  if (definition.ignore) {
    return {
      entity: definition.entity,
      source_field: definition.source_field,
      ignore: true,
    }
  }
  const field = {
    entity: definition.entity,
    source_field: definition.source_field,
    api_field: (definition.api_field ?? '').trim(),
    type: definition.type,
    default_visible: Boolean(definition.default_visible),
  }
  const value = definition.default
  if (
    !LIST_TYPES.includes(definition.type) &&
    value !== null &&
    value !== undefined &&
    value !== ''
  ) {
    field.default =
      definition.type === 'integer' ? Number.parseInt(value, 10) : value
  }
  if (
    definition.order !== null &&
    definition.order !== undefined &&
    definition.order !== ''
  ) {
    field.order = Number.parseInt(definition.order, 10)
  }
  return field
}

const newFields = computed(() => definitions.value.map(toNewField))
const definitionsKey = computed(() => JSON.stringify(newFields.value))

// Any change to the model info, a file or a definition invalidates the analysis
// and the fingerprint that came with it.
const analysisCurrent = computed(
  () =>
    Boolean(analysis.value) &&
    analyzedKeys.value?.inputs === inputsKey.value &&
    analyzedKeys.value?.definitions === definitionsKey.value
)

// can_commit is the only authority on whether the import may start.
const canImport = computed(
  () =>
    analysisCurrent.value &&
    !stale.value &&
    analysis.value.can_commit &&
    Boolean(analysis.value.analysis_fingerprint)
)

function reconcileDefinitions(columns) {
  const previous = new Map(
    definitions.value.map((item) => [
      `${item.entity}:${item.source_field}`,
      item,
    ])
  )
  definitions.value = columns.map(
    (column) =>
      previous.get(`${column.entity}:${column.header}`) ?? {
        entity: column.entity,
        source_field: column.header,
        api_field: column.default_api_field,
        type: column.suggested_type,
        default: null,
        default_visible: false,
        order: null,
        ignore: false,
      }
  )
}

// Returns whether the analysis could be made. A failed request is reported by the
// request interceptor, so nothing is shown from here.
async function runAnalysis(withDefinitions) {
  const loading = withDefinitions ? rechecking : analyzing
  loading.value = true
  notificationHub.clearErrors()
  const inputs = inputsKey.value
  const analyze = (newFieldsToSend) =>
    standardsApi.analyzeSponsorModelImport({
      modelInfo: buildModelInfo(),
      datasetsFile: firstFile(datasetsFile.value),
      variablesFile: firstFile(variablesFile.value),
      newFields: newFieldsToSend,
    })
  try {
    // The definitions belong to the columns of the files analysed before; a new
    // set of files starts without them.
    let sent = withDefinitions ? newFields.value : []
    let resp = await analyze(sent)
    if (!withDefinitions && resp.data.undeclared_columns.length) {
      // The columns the schema lacks now have suggested definitions. Analyse again
      // with them, so the review (the changes shown, whether the import can start,
      // the fingerprint) is the one of the definitions on screen, not an outdated one.
      reconcileDefinitions(resp.data.undeclared_columns)
      sent = newFields.value
      resp = await analyze(sent)
    }
    analysis.value = resp.data
    reconcileDefinitions(resp.data.undeclared_columns)
    analyzedKeys.value = { inputs, definitions: JSON.stringify(sent) }
    stale.value = false
    return true
  } catch {
    return false
  } finally {
    loading.value = false
  }
}

async function recheck() {
  const { valid } = await reviewStep.value.formRef.validate()
  if (valid) {
    await runAnalysis(true)
  }
}

function getObserver(step) {
  if (step === 1) return infoForm.value
  if (step === 2) return filesForm.value
  if (step === 3) return reviewStep.value?.formRef
  return undefined
}

async function validateStep(step) {
  if (step === 2) {
    // Back and forth without changes keeps the analysis, and the definitions.
    if (analysis.value && analyzedKeys.value?.inputs === inputsKey.value) {
      return true
    }
    return runAnalysis(false)
  }
  if (step === 3) {
    return analysisCurrent.value && !stale.value && analysis.value.can_commit
  }
  return true
}

function schemaFileName(version) {
  const library = (form.library_name ?? '').trim().toLowerCase()
  return `${library.replaceAll(' ', '_')}.v${version}.yaml`
}

async function downloadSchema() {
  downloading.value = true
  try {
    const resp = await standardsApi.downloadSponsorModelSchemaYaml(
      result.value.schema_version,
      form.library_name.trim()
    )
    exportLoader.generateDownload(
      resp.data,
      schemaFileName(result.value.schema_version)
    )
  } catch {
    // The API error is already reported by the request interceptor.
  } finally {
    downloading.value = false
  }
}

async function submitImport() {
  importing.value = true
  notificationHub.clearErrors()
  try {
    const resp = await standardsApi.importSponsorModel({
      modelInfo: buildModelInfo(),
      datasetsFile: firstFile(datasetsFile.value),
      variablesFile: firstFile(variablesFile.value),
      newFields: newFields.value,
      analysisFingerprint: analysis.value.analysis_fingerprint,
    })
    result.value = await jobsApi.waitForJobCompletion(
      resp.data.uid,
      t('SponsorModelImport.job_name', {
        name: analysis.value.sponsor_model_name,
      })
    )
  } catch (error) {
    if (error.response?.status === 409) {
      // The files or the published schemas changed since the analysis; the API
      // has reported it, the review step explains what to do.
      stale.value = true
      stepper.value.currentStep = 3
    } else if (!error.isAxiosError) {
      // A failed job: the job helper reports that it failed, not why.
      notificationHub.add({ msg: error.message, type: 'error' })
    }
    return
  } finally {
    importing.value = false
  }
  schemasStore.invalidate()
  emit('imported', result.value.sponsor_model_name)
  if (!result.value.created_schema_version) {
    stepper.value.close()
  }
}
</script>
