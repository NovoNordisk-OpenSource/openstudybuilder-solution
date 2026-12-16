<template>
  <div class="px-4 pb-4">
    <!-- The effective date is the page title, so the header carries no second copy of
         it. What is left is the release's state and the way back out. -->
    <div class="d-flex align-center">
      <div data-cy="page-title" class="page-title d-flex align-center">
        {{ pageTitle }}
        <HelpButton :help-text="$t('StandardsImport.general')" />
      </div>
      <!-- Hidden while running: the banner below says it in one word for both jobs. -->
      <v-chip
        v-if="stage && !analysing"
        class="ml-3"
        size="small"
        variant="tonal"
        :color="releaseStatusColor(release.status)"
      >
        {{ $t(`StandardsImport.stage_${stage}`) }}
      </v-chip>
      <div v-if="isNewRelease" class="text-caption text-medium-emphasis ml-3">
        {{ $t('StandardsImport.new_release_hint') }}
      </div>
      <v-spacer />
      <!-- Analysis starts by itself; this is only there to retry a step that failed,
           which leaves the release where it was before that step. -->
      <v-btn
        v-if="nextStep && !analysing"
        variant="flat"
        color="secondary"
        size="small"
        rounded="xl"
        class="mr-2"
        data-cy="standards-import-run-analysis"
        @click="advance"
      >
        {{ $t('StandardsImport.run_analysis') }}
      </v-btn>
      <!-- The assessment follows every analysis by itself; this is for running it again
           (sponsor data moved on) or after it failed or never started. -->
      <v-btn
        v-if="canAssess"
        variant="flat"
        color="secondary"
        size="small"
        rounded="xl"
        class="mr-2"
        data-cy="standards-import-run-assessment"
        @click="startAssessment"
      >
        {{
          assessmentCurrent
            ? $t('StandardsImport.reassess_sponsor_impact')
            : $t('StandardsImport.run_sponsor_impact')
        }}
      </v-btn>
      <!-- bg-white because `outlined` leaves the button transparent, and the page sits
           on the light-blue app background. -->
      <v-btn
        variant="outlined"
        color="primary"
        size="small"
        rounded="xl"
        class="bg-white"
        prepend-icon="mdi-arrow-left"
        :to="{ name: 'StandardsImport' }"
      >
        {{ $t('StandardsImport.back_to_releases') }}
      </v-btn>
    </div>

    <v-alert
      v-if="release?.status === 'IMPORTED'"
      type="info"
      variant="tonal"
      rounded="xl"
      class="alert-bordered mt-4"
      :text="$t('StandardsImport.release_locked')"
    />

    <v-alert
      v-if="analysing"
      type="info"
      variant="tonal"
      rounded="xl"
      icon="mdi-timer-sand"
      class="alert-bordered mt-4"
      data-cy="standards-import-analysis-in-progress"
    >
      <div class="font-weight-bold">
        {{ $t('StandardsImport.analysis_in_progress') }}
      </div>
      <div class="text-body-2">
        {{ $t('StandardsImport.analysis_in_progress_hint') }}
      </div>
      <v-progress-linear indeterminate rounded color="info" class="mt-2" />
    </v-alert>

    <!-- The analysis is done but its assessment is not: it failed (the job says why), or
         the API declined to start it, which leaves no job to read. Either way the page
         must not look finished. -->
    <v-alert
      v-if="assessmentOutdated"
      :type="assessmentFailure ? 'error' : 'warning'"
      variant="tonal"
      rounded="xl"
      class="alert-bordered mt-4"
      data-cy="standards-import-assessment-outdated"
    >
      <div class="font-weight-bold">
        {{
          assessmentFailure
            ? $t('StandardsImport.assessment_failed')
            : $t('StandardsImport.assessment_not_run')
        }}
      </div>
      <div class="text-body-2">
        {{
          assessmentFailure
            ? $t('StandardsImport.assessment_failed_hint')
            : $t('StandardsImport.assessment_not_run_hint')
        }}
      </div>
      <div
        v-if="assessmentFailure?.error"
        class="text-body-2 mt-1 text-break"
        data-cy="standards-import-assessment-error"
      >
        {{ assessmentFailure.error }}
      </div>
      <template #append>
        <v-btn
          variant="flat"
          color="secondary"
          size="small"
          rounded="xl"
          data-cy="standards-import-retry-assessment"
          @click="startAssessment"
        >
          {{
            assessmentFailure
              ? $t('StandardsImport.retry_assessment')
              : $t('StandardsImport.run_sponsor_impact')
          }}
        </v-btn>
      </template>
    </v-alert>

    <!-- A decision only reaches the staged values with the next analysis, which is also
         what assesses sponsor impact for the concepts it settles. -->
    <v-alert
      v-if="showPendingDecisions"
      type="warning"
      variant="tonal"
      rounded="xl"
      class="alert-bordered mt-4"
      :text="$t('StandardsImport.pending_decisions_warning')"
      data-cy="standards-import-pending-decisions"
    >
      <template #append>
        <v-btn
          variant="flat"
          color="secondary"
          size="small"
          rounded="xl"
          :loading="jobRunning"
          data-cy="standards-import-reanalyze"
          @click="startAnalysis"
        >
          {{ $t('StandardsImport.pending_decisions_reanalyze') }}
        </v-btn>
      </template>
    </v-alert>

    <v-row class="mt-4" align="stretch">
      <v-col
        v-for="catalogue in catalogues"
        :key="catalogue"
        cols="12"
        sm="6"
        lg="4"
      >
        <ReleaseCatalogueCard
          :catalogue="catalogue"
          :effective-date="effectiveDate"
          :file="fileOf(catalogue)"
          :findings="findingsOf(catalogue)"
          :review="reviewOf(catalogue)"
          :mandatory="mandatoryCatalogues.includes(catalogue)"
          :expects-workbook="workbookCatalogues.includes(catalogue)"
          :uploading="uploadingCatalogue === catalogue"
          :changelog-entries="changelogEntries[catalogue] || 0"
          :pairing-files="release?.pairing_files || 0"
          :disabled="uploadsDisabled"
          :reviewable="!!reviewDialog"
          @upload="(kind) => pickFile(kind, catalogue)"
          @review="openReviewDialog(catalogue)"
          @review-issues="openReviewDialog(catalogue, { issues: true })"
        />
      </v-col>
      <!-- Any other catalogue: the API reads which one a file is from the file itself,
           so there is nothing to choose first. -->
      <v-col cols="12" sm="6" lg="4">
        <v-card
          flat
          rounded="xl"
          class="h-100 d-flex flex-column align-center justify-center pa-6 catalogue-add"
          :disabled="uploadsDisabled"
          data-cy="standards-import-add-catalogue"
          @click="pickFile('package', null)"
        >
          <v-avatar color="primary" variant="tonal" size="56">
            <v-icon icon="mdi-tray-arrow-up" size="28" />
          </v-avatar>
          <div class="text-body-1 font-weight-bold text-nnTrueBlue mt-3">
            {{ $t('StandardsImport.catalogue_add') }}
          </div>
          <div class="text-body-2 text-medium-emphasis text-center mb-4">
            {{ $t('StandardsImport.package_files_hint') }}
          </div>
          <!-- The click reaches the card, which opens the file picker. -->
          <!-- Not `block`: in this column it would stretch the button's height too. -->
          <v-btn
            variant="outlined"
            color="primary"
            rounded="xl"
            class="w-100 flex-grow-0"
          >
            {{ $t('StandardsImport.catalogue_browse_files') }}
          </v-btn>
        </v-card>
      </v-col>
    </v-row>

    <input ref="fileInput" type="file" class="d-none" @change="onFilesPicked" />

    <v-dialog
      :model-value="openReview === 'diff'"
      fullscreen
      persistent
      content-class="fullscreen-dialog"
    >
      <PackageDiffDialog
        v-if="openReview === 'diff' && diffCatalogue"
        :catalogue="diffCatalogue"
        :catalogues="files.map((file) => file.catalogue)"
        :effective-date="effectiveDate"
        @update:catalogue="diffCatalogue = $event"
        @close="closeReviewDialog"
      />
    </v-dialog>

    <v-dialog
      :model-value="openReview === 'queue'"
      max-width="1440px"
      scrollable
      persistent
    >
      <v-card color="dfltBackground" rounded="xl">
        <v-card-title>
          <div class="page-title">
            {{ $t('StandardsImport.task_resolve_queue') }}
          </div>
        </v-card-title>
        <v-divider />
        <v-card-text>
          <ReviewQueueStep
            v-if="openReview === 'queue'"
            :effective-date="effectiveDate"
            :release="release"
            review-pass="ANALYSIS"
            @resolved="loadRelease"
          />
        </v-card-text>
        <v-divider />
        <v-card-actions class="bg-white border-t-thin py-4 px-6">
          <v-spacer />
          <v-btn
            color="primary"
            variant="flat"
            rounded="xl"
            min-width="120px"
            data-cy="standards-import-review-close"
            @click="closeReviewDialog"
          >
            {{ $t('_global.close') }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog
      :model-value="openReview === 'tables'"
      fullscreen
      persistent
      content-class="fullscreen-dialog"
    >
      <ReleaseReviewDialog
        v-if="openReview === 'tables'"
        :effective-date="effectiveDate"
        :catalogue="diffCatalogue"
        :catalogues="files.map((file) => file.catalogue)"
        :open-issues-only="reviewOpenIssuesOnly"
        @close="closeReviewDialog"
        @resolved="loadRelease"
      />
    </v-dialog>
  </div>
</template>

<script setup>
import { computed, inject, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useAppStore } from '@/stores/app'
import HelpButton from '@/components/tools/HelpButton.vue'
import ReleaseCatalogueCard from '@/components/library/standardsImport/ReleaseCatalogueCard.vue'
import PackageDiffDialog from '@/components/library/standardsImport/PackageDiffDialog.vue'
import ReviewQueueStep from '@/components/library/standardsImport/ReviewQueueStep.vue'
import ReleaseReviewDialog from '@/components/library/standardsImport/ReleaseReviewDialog.vue'
import effectiveDatesApi from '@/api/standardsImport/effectiveDates'
import packagesApi from '@/api/standardsImport/packages'
import changelogApi from '@/api/standardsImport/changelog'
import pairingsApi from '@/api/standardsImport/pairings'
import analysisApi from '@/api/standardsImport/analysis'
import sponsorImpactApi from '@/api/standardsImport/sponsorImpact'
import codelistsApi from '@/api/standardsImport/codelists'
import jobsApi from '@/api/standardsImport/jobs'
import configApi from '@/api/standardsImport/config'
import { releaseStage, releaseStatusColor } from '@/utils/standardsImport'

const { t } = useI18n()
const appStore = useAppStore()
const notificationHub = inject('notificationHub')
const route = useRoute()
const router = useRouter()

// 'new' is the placeholder the dashboard's "Start new release" button routes to.
// The real effective date only becomes known once the first package file is
// uploaded — the API reads it out of the file, it is not client-chosen.
const NEW_RELEASE_PARAM = 'new'

const ACCEPT = { package: '.json', changelog: '.xls', pairings: '.xlsx' }

const BUSY_STATUSES = ['ANALYZING', 'ASSESSING', 'IMPORTING']

const effectiveDate = ref(
  route.params.effective_date === NEW_RELEASE_PARAM
    ? ''
    : route.params.effective_date
)
const release = ref(null)
// The catalogue-priority config, most authoritative first. Null until loaded, and
// on failure, so analysis is never started against a mandatory set nobody read.
const catalogueConfig = ref(null)
const changelogEntries = ref({})
// The dashboard's per-catalogue codelist review progress; empty until it is worth
// reading.
const catalogueReview = ref([])
// CDISC conflict decisions made since the last analysis, so not in the staged values.
const pendingDecisions = ref(0)
// A job started from this page and not finished yet. The release only says
// ANALYZING / ASSESSING once the job has been accepted, and the page knows sooner.
const jobRunning = ref(false)
// What the hidden file input is picking for: `{ kind, catalogue }`.
const pending = ref({ kind: 'package', catalogue: null })
// The catalogue whose upload is under way; '' for the "add" card.
const uploadingCatalogue = ref(null)
const fileInput = ref(null)

const isNewRelease = computed(() => !effectiveDate.value)
// "New import" until the release is imported: it is the one being worked on.
const pageTitle = computed(() => {
  if (isNewRelease.value) {
    return t('StandardsImport.new_release')
  }
  return t(
    release.value?.status === 'IMPORTED'
      ? 'StandardsImport.release_title'
      : 'StandardsImport.release_title_new',
    { date: effectiveDate.value }
  )
})
const stage = computed(() => releaseStage(release.value))

const mandatoryCatalogues = computed(() =>
  (catalogueConfig.value || [])
    .filter((entry) => entry.mandatory)
    .map((entry) => entry.catalogue_name)
)
const workbookCatalogues = computed(() =>
  (catalogueConfig.value || [])
    .filter((entry) => entry.expects_workbook)
    .map((entry) => entry.catalogue_name)
)

const files = computed(() => release.value?.files || [])
const fileOf = (catalogue) =>
  files.value.find((file) => file.catalogue === catalogue) || null

// Only once analysed, and not while a new analysis is replacing them. A catalogue
// none of whose codelists carries a finding is not listed: that is zero.
const findingsOf = (catalogue) => {
  if (
    !fileOf(catalogue) ||
    analysing.value ||
    ['FILES_STAGED', undefined].includes(release.value?.status)
  ) {
    return null
  }
  return (
    release.value.catalogue_findings?.find(
      (entry) => entry.catalogue === catalogue
    ) || { open: 0, informational: 0 }
  )
}

// Codelists are reviewed in the sponsor impact tables, so only from that stage on; a
// catalogue none of whose codelists is in scope is not listed, and gets no bar.
const REVIEW_STAGES = ['assessment', 'importing', 'imported']
const reviewTracked = computed(
  () => !analysing.value && REVIEW_STAGES.includes(stage.value)
)
const reviewOf = (catalogue) =>
  (reviewTracked.value &&
    fileOf(catalogue) &&
    catalogueReview.value.find((entry) => entry.catalogue === catalogue)) ||
  null

// Presence-only, mirroring `guard_mandatory_catalogues_present` in the API.
const missingMandatory = computed(() =>
  mandatoryCatalogues.value.filter((name) => !fileOf(name))
)

// Mandatory placeholders plus whatever was staged, in the configured priority order;
// catalogues the config does not know go last.
const catalogues = computed(() => {
  const order = (catalogueConfig.value || []).map((e) => e.catalogue_name)
  const rank = (name) =>
    order.includes(name) ? order.indexOf(name) : order.length
  return [
    ...new Set([
      ...mandatoryCatalogues.value,
      ...files.value.map((file) => file.catalogue),
    ]),
  ].sort((a, b) => rank(a) - rank(b) || a.localeCompare(b))
})

// The CDISC analysis and the sponsor impact assessment are one "analysis" to the
// reader: the API chains them, and this covers either.
const JOB_STATUSES = ['ANALYZING', 'ASSESSING']
// This page's analysis job is done and the API is about to start the assessment it
// chains to: for a moment the release reads ANALYZED with no current assessment.
const awaitingAssessment = ref(false)
const analysing = computed(
  () =>
    jobRunning.value ||
    awaitingAssessment.value ||
    JOB_STATUSES.includes(release.value?.status)
)

// The staging service refuses uploads once imported and while any job holds the
// release.
const uploadsDisabled = computed(
  () =>
    analysing.value ||
    uploadingCatalogue.value !== null ||
    release.value?.status === 'IMPORTED' ||
    BUSY_STATUSES.includes(release.value?.status)
)

// An assessment only describes the release if it is newer than the last analysis.
const assessmentCurrent = computed(
  () =>
    !!release.value?.assessed_at &&
    new Date(release.value.assessed_at) > new Date(release.value.analyzed_at)
)

// The statuses the API assesses from: analysed, not imported, not busy.
const ASSESSABLE_STATUSES = ['ANALYZED', 'BLOCKED', 'READY']
const canAssess = computed(
  () =>
    !analysing.value &&
    uploadingCatalogue.value === null &&
    !!release.value?.analyzed_at &&
    ASSESSABLE_STATUSES.includes(release.value?.status)
)
const assessmentOutdated = computed(
  () => canAssess.value && !assessmentCurrent.value
)
// The last assessment job, when it failed after the current analysis: `{ error }`.
// Null when there is none to blame, which with an outdated assessment means the API
// never started one.
const assessmentFailure = ref(null)

// Locked releases take no decisions, so there is nothing to apply there.
const showPendingDecisions = computed(
  () =>
    pendingDecisions.value > 0 &&
    !analysing.value &&
    ['ANALYZED', 'BLOCKED'].includes(release.value?.status)
)

// Whether the analysis can start on its own. Every upload (package, workbook) puts the
// release back to FILES_STAGED, so this is both "never analysed" and "out of date". The
// assessment is not the page's to start: the API goes on to it by itself.
const nextStep = computed(
  () =>
    !analysing.value &&
    uploadingCatalogue.value === null &&
    release.value?.status === 'FILES_STAGED' &&
    !!catalogueConfig.value &&
    !missingMandatory.value.length
)

// Each stage reviews in its own dialog: before analysis, what the new files change;
// after it, the CDISC conflicts left open; once assessed, the sponsor impact tables.
const REVIEW_DIALOG = {
  review: 'diff',
  analysis: 'queue',
  assessment: 'tables',
  importing: 'tables',
}
const reviewDialog = computed(() =>
  analysing.value || uploadingCatalogue.value !== null
    ? null
    : REVIEW_DIALOG[stage.value] || null
)
const openReview = ref(null)
const diffCatalogue = ref('')

// Whether the tables open on the open issues only: from "See issues", not from "Review".
const reviewOpenIssuesOnly = ref(false)

function openReviewDialog(catalogue, { issues = false } = {}) {
  diffCatalogue.value = catalogue
  reviewOpenIssuesOnly.value = issues
  openReview.value = reviewDialog.value
}

// Settling the CDISC conflicts can put the release back to FILES_STAGED; the analysis
// it then needs waits for the dialog to close, so it does not lock the release mid-review.
function closeReviewDialog() {
  openReview.value = null
  loadRelease().then(advance)
}

function pickFile(kind, catalogue) {
  pending.value = { kind, catalogue }
  // Set directly rather than bound: the picker opens now, before a re-render would.
  const input = fileInput.value
  input.accept = ACCEPT[kind]
  input.multiple = kind === 'package'
  input.value = ''
  input.click()
}

const readFile = (file, asText) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result)
    reader.onerror = () => reject(reader.error)
    asText ? reader.readAsText(file) : reader.readAsArrayBuffer(file)
  })

// Failed API calls are already toasted by the repository interceptor; only a file
// the browser could not read needs saying here.
function reportUploadFailure(error) {
  if (!error.response) {
    notificationHub.add({
      type: 'error',
      msg: error.message || t('StandardsImport.upload_error'),
    })
  }
}

// The API derives both catalogue and effective date from each file's own contents.
// Sequential, so a release's files cannot race each other into the staging database.
async function uploadPackages(selected) {
  const uploaded = []
  for (const file of selected) {
    try {
      const { data } = await packagesApi.uploadFile(await readFile(file, true))
      uploaded.push(data)
    } catch (error) {
      reportUploadFailure(error)
    }
  }
  if (!uploaded.length) {
    return
  }
  notificationHub.add({
    type: 'success',
    msg: t('StandardsImport.upload_success', { count: uploaded.length }),
  })
  // A brand-new release learns its effective date here, from the first file that
  // landed; swap the placeholder URL so the page is reloadable and shareable.
  if (!effectiveDate.value) {
    effectiveDate.value = uploaded[0].effective_date
    router.replace({
      name: 'StandardsImportRelease',
      params: { effective_date: effectiveDate.value },
    })
  }
  // Files whose own effective date or catalogue is not the one asked for went
  // somewhere else - say so rather than leaving them unaccounted for.
  for (const date of new Set(uploaded.map((file) => file.effective_date))) {
    if (date !== effectiveDate.value) {
      notificationHub.add({
        type: 'warning',
        msg: t('StandardsImport.date_mismatch_warning', { date }),
      })
    }
  }
  const expected = pending.value.catalogue
  if (expected && !uploaded.some((file) => file.catalogue === expected)) {
    notificationHub.add({
      type: 'warning',
      msg: t('StandardsImport.catalogue_mismatch_warning', {
        expected,
        catalogues: uploaded.map((file) => file.catalogue).join(', '),
      }),
    })
  }
}

async function uploadSupportingFile(kind, file) {
  const api = kind === 'changelog' ? changelogApi : pairingsApi
  try {
    const { data } = await api.upload(
      effectiveDate.value,
      file.name,
      await readFile(file, false)
    )
    notificationHub.add({
      type: 'success',
      msg:
        kind === 'changelog'
          ? t('StandardsImport.changelog_upload_success', {
              count: data.entries,
              catalogue: data.catalogue,
            })
          : t('StandardsImport.upload_success', { count: 1 }),
    })
  } catch (error) {
    reportUploadFailure(error)
  }
}

async function onFilesPicked(event) {
  const selected = [...(event.target.files || [])]
  if (!selected.length) {
    return
  }
  const { kind, catalogue } = pending.value
  uploadingCatalogue.value = catalogue ?? ''
  if (kind === 'package') {
    await uploadPackages(selected)
  } else {
    await uploadSupportingFile(kind, selected[0])
  }
  uploadingCatalogue.value = null
  await Promise.all([loadRelease(), loadChangelog()])
  advance()
}

// Set on leaving the page, so nothing is started or polled from a page nobody is on.
let leftPage = false
// The success message to announce once the job this page has seen running is over, or
// null when it has seen none.
let following = null
let graceSpent = false

// The whole point of the page: once every mandatory catalogue is in, the analysis
// starts by itself. The job poller announces it; the release is then followed until
// the API's chain (analysis, then assessment) stops.
function advance() {
  if (leftPage || !nextStep.value) {
    return
  }
  startAnalysis()
}

// Starts a job, follows it to its end and leaves the rest to the release poll. An
// analysis goes on to the assessment by itself, so only it awaits one.
function runJob({ start, jobName, errorKey, successKey, chainsAssessment }) {
  jobRunning.value = true
  following = successKey
  assessmentFailure.value = null
  start(effectiveDate.value)
    .then(({ data: job }) => {
      loadRelease()
      return jobsApi.waitForJobCompletion(job.uid, jobName)
    })
    .then(() => {
      awaitingAssessment.value = chainsAssessment
    })
    .catch((error) => {
      // The interceptor has already reported a refused start; a job that failed has
      // not been, and carries the reason.
      if (!error.response) {
        notificationHub.add({
          type: 'error',
          msg: error.message || t(errorKey),
        })
      }
    })
    .finally(() => {
      jobRunning.value = false
      loadRelease()
    })
}

const startAnalysis = () =>
  runJob({
    start: analysisApi.run,
    jobName: t('StandardsImport.analysis_job'),
    errorKey: 'StandardsImport.analysis_error',
    successKey: 'StandardsImport.analysis_success',
    chainsAssessment: true,
  })

const startAssessment = () =>
  runJob({
    start: sponsorImpactApi.run,
    jobName: t('StandardsImport.sponsor_impact_job'),
    errorKey: 'StandardsImport.sponsor_impact_error',
    successKey: 'StandardsImport.sponsor_impact_success',
    chainsAssessment: false,
  })

// Re-reads the release while a job holds it - started here, elsewhere, or before a
// reload - and says so once the chain has stopped.
const POLL_MS = 5000
let pollTimer = null

function followRelease() {
  clearTimeout(pollTimer)
  if (leftPage || jobRunning.value) {
    return
  }
  const status = release.value?.status
  if (JOB_STATUSES.includes(status)) {
    following = following || 'StandardsImport.analysis_success'
    awaitingAssessment.value = false
    pollTimer = setTimeout(loadRelease, POLL_MS)
    return
  }
  // One more read to let the chained assessment start; after that, the API declined
  // it (the assessment cannot run).
  if (
    awaitingAssessment.value &&
    !graceSpent &&
    (status === 'ANALYZED' || status === 'BLOCKED') &&
    !assessmentCurrent.value
  ) {
    graceSpent = true
    pollTimer = setTimeout(loadRelease, POLL_MS)
    return
  }
  awaitingAssessment.value = false
  graceSpent = false
  // FILES_STAGED again means the analysis failed, already reported by the job poller;
  // an assessment that did not complete is shown by the page itself.
  if (following && assessmentCurrent.value) {
    notificationHub.add({ type: 'success', msg: t(following) })
  }
  following = null
}

// Why the assessment is not current, when a job failed: the chain's assessment is a
// second job nobody was waiting on, so this is the only place its error is read. A job
// from before the current analysis says nothing about it.
function loadAssessmentFailure() {
  if (!assessmentOutdated.value) {
    assessmentFailure.value = null
    return
  }
  const analyzedAt = release.value.analyzed_at
  jobsApi
    .getJobs({ effective_date: effectiveDate.value, kind: 'SPONSOR_IMPACT' })
    .then(({ data: jobs }) => {
      const last = jobs?.[0]
      assessmentFailure.value =
        last?.status === 'FAILED' &&
        new Date(last.started_at) >= new Date(analyzedAt)
          ? { error: last.error }
          : null
    })
    .catch(() => {
      assessmentFailure.value = null
    })
}

function loadRelease() {
  if (!effectiveDate.value) {
    release.value = null
    return Promise.resolve()
  }
  return effectiveDatesApi
    .get(effectiveDate.value)
    .then((response) => {
      release.value = response.data
      followRelease()
      loadAssessmentFailure()
      loadDashboard()
    })
    .catch(() => {
      // A release only exists once its first package file has landed.
      release.value = null
    })
}

// Catalogues overlap, so a change both SDTM and SEND reported comes back as one
// entry carrying both; it counts under each, since each sheet really did say it.
function loadChangelog() {
  if (!effectiveDate.value) {
    changelogEntries.value = {}
    return Promise.resolve()
  }
  return changelogApi
    .getAll(effectiveDate.value)
    .then((response) => {
      const counts = {}
      for (const entry of response.data || []) {
        for (const catalogue of entry.catalogues || []) {
          counts[catalogue] = (counts[catalogue] || 0) + 1
        }
      }
      changelogEntries.value = counts
    })
    .catch(() => {
      changelogEntries.value = {}
    })
}

// The dashboard carries both the per-catalogue review progress and the decisions not yet
// applied; neither means anything before an analysis, or while one is replacing them.
function loadDashboard() {
  if (!release.value?.analyzed_at || analysing.value) {
    catalogueReview.value = []
    pendingDecisions.value = 0
    return
  }
  codelistsApi
    .getDashboard(effectiveDate.value)
    .then(({ data }) => {
      catalogueReview.value = reviewTracked.value
        ? data?.catalogue_review || []
        : []
      pendingDecisions.value = data?.inconsistencies?.pending_decisions || 0
    })
    .catch(() => {
      catalogueReview.value = []
      pendingDecisions.value = 0
    })
}

// An org-wide setting, and the same source the API's analysis guard reads.
function loadCatalogueConfig() {
  return configApi
    .getCataloguePriority()
    .then((response) => {
      catalogueConfig.value = response.data || []
    })
    .catch(() => {
      catalogueConfig.value = null
    })
}

onMounted(() => {
  appStore.addBreadcrumbsLevel(
    t('StandardsImport.title'),
    { name: 'StandardsImport' },
    3,
    true
  )
  appStore.addBreadcrumbsLevel(
    isNewRelease.value ? t('StandardsImport.new_release') : effectiveDate.value,
    {
      name: 'StandardsImportRelease',
      params: { effective_date: route.params.effective_date },
    },
    4,
    true
  )
  // Also on arrival: a release whose files were staged elsewhere (CDISC discovery),
  // or whose chain was cut short by leaving the page, carries on once someone opens it.
  Promise.all([loadRelease(), loadCatalogueConfig(), loadChangelog()]).then(
    advance
  )
})

onUnmounted(() => {
  leftPage = true
  clearTimeout(pollTimer)
})
</script>

<style scoped lang="scss">
.catalogue-add {
  border: 2px dashed rgba(var(--v-theme-primary), 0.4);
  background: transparent;
}
</style>
