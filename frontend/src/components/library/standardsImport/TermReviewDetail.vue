<template>
  <div>
    <div class="text-subtitle-2 text-medium-emphasis">
      {{ $t('StandardsImport.col_term') }}
    </div>
    <div class="d-flex align-center flex-wrap">
      <div class="text-h5">
        {{ detail?.preferred_term || conceptId }}
      </div>
      <template v-if="detail">
        <!-- Null for a term the release no longer ships: it has no change of its own,
             only memberships closing - which the alert below says. -->
        <v-chip
          v-if="detail.change_status"
          size="small"
          variant="tonal"
          class="ml-3"
          :color="changeStatusColor(detail.change_status)"
        >
          {{
            $t(`StandardsImport.change_${detail.change_status.toLowerCase()}`)
          }}
        </v-chip>
        <ReviewStateChip :review="detail.review" class="ml-2" />
        <v-spacer />
        <ConceptHistoryButton
          concept-type="term"
          :concept-id="detail.concept_id"
          :effective-date="effectiveDate"
          :catalogues="detail.catalogues"
          :preferred-catalogue="catalogue"
          class="mr-2"
        />
        <!-- Placed as on the codelist view, and refused up front for the same reason.
             It does nothing yet: the API keys every review mark on a codelist, and a
             term's state is only inherited from the codelists holding it. -->
        <v-tooltip
          v-if="detail.review?.status !== 'REVIEWED'"
          :disabled="!hasOpenFindings"
          location="top"
          :text="$t('StandardsImport.term_mark_reviewed_blocked')"
        >
          <template #activator="{ props: tooltipProps }">
            <span v-bind="tooltipProps">
              <v-btn
                variant="outlined"
                color="primary"
                rounded="xl"
                prepend-icon="mdi-check-circle-outline"
                :disabled="hasOpenFindings"
                data-cy="standards-import-term-mark-reviewed"
              >
                {{ $t('StandardsImport.codelist_mark_reviewed') }}
              </v-btn>
            </span>
          </template>
        </v-tooltip>
      </template>
    </div>
    <div v-if="detail" class="text-medium-emphasis mt-1">
      {{ detail.concept_id }}
    </div>

    <v-progress-linear v-if="loading" indeterminate class="mt-4" />

    <v-alert
      v-if="error"
      type="error"
      variant="tonal"
      class="alert-bordered mt-4"
      density="compact"
      :text="error"
    />

    <template v-else-if="detail">
      <!-- First, as on the codelist view: a finding is what can hold the release back.
           Only what is still to be dealt with is listed - the open ones, which block the
           import, and the informational ones, which want acknowledging; what has been
           settled is in the changelog below. Each is shown with the codelist it is
           about, or for every codelist where it is about the term itself. -->
      <v-sheet
        v-if="findingGroups.length"
        color="white"
        rounded="xl"
        elevation="0"
        class="pa-4 mt-4"
        data-cy="standards-import-term-findings"
      >
        <div class="card-title mb-3">
          {{ $t('StandardsImport.codelist_findings') }}
        </div>
        <div v-for="group in findingGroups" :key="group.key" class="mb-4">
          <div class="d-flex align-center mb-1">
            <div class="text-subtitle-1 font-weight-medium">
              {{ group.title }}
            </div>
            <v-chip
              size="x-small"
              variant="tonal"
              :color="findingStatusColor(group.key.toUpperCase())"
              class="ml-2"
            >
              {{ group.findings.length }}
            </v-chip>
          </div>
          <v-table
            class="review-table"
            density="comfortable"
            :data-cy="`standards-import-term-findings-${group.key}`"
          >
            <thead>
              <tr>
                <th class="actions-column" />
                <th>{{ $t('StandardsImport.type') }}</th>
                <th>{{ $t('StandardsImport.col_codelist') }}</th>
                <th>{{ $t('StandardsImport.candidates') }}</th>
                <th>{{ $t('StandardsImport.status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="finding in group.findings" :key="finding.uid">
                <td class="py-2">
                  <ActionsMenu :actions="actions" :item="finding" />
                </td>
                <td class="py-2">
                  {{ findingTypeLabel(finding.type) }}
                  <EnumInfoTooltip
                    enum-key="inconsistency_type"
                    :value="finding.type"
                  />
                </td>
                <td class="py-2">
                  <template v-if="finding.codelist">
                    <div class="font-weight-medium">
                      {{
                        finding.codelist.submission_value ||
                        finding.codelist.codelist_id
                      }}
                    </div>
                    <div class="text-caption text-medium-emphasis">
                      {{ finding.codelist.codelist_id }}
                    </div>
                  </template>
                  <span v-else class="text-medium-emphasis">
                    {{ $t('StandardsImport.term_findings_every_codelist') }}
                  </span>
                </td>
                <td class="py-2">
                  <FindingDetails :finding="finding" />
                </td>
                <td class="py-2">
                  <v-chip
                    size="small"
                    variant="tonal"
                    :color="findingStatusColor(finding.status)"
                  >
                    {{ $t(`StandardsImport.${finding.status.toLowerCase()}`) }}
                  </v-chip>
                </td>
              </tr>
            </tbody>
          </v-table>
        </div>
      </v-sheet>

      <v-sheet color="white" rounded="xl" elevation="0" class="pa-4 mt-4">
        <div class="card-title mb-3">
          {{ $t('StandardsImport.attributes') }}
        </div>

        <v-alert
          v-if="isNew"
          type="info"
          variant="tonal"
          class="alert-bordered mb-4"
          density="compact"
          :text="$t('StandardsImport.term_new_no_previous')"
        />
        <!-- The release says nothing about the term any more, so what is shown is
             what MDR holds - and the term keeps it, as nothing here deletes a term. -->
        <v-alert
          v-if="isDropped"
          type="info"
          variant="tonal"
          class="alert-bordered mb-4"
          density="compact"
          :text="$t('StandardsImport.term_dropped')"
        />
        <!-- Every attribute the release defines, changed or not. Those it changes carry
             the old and new words in one value, so what moved reads at a glance rather
             than by comparing two columns. A new term has nothing to set its values
             beside, so they are shown as they are. -->
        <v-table
          density="comfortable"
          class="review-table"
          data-cy="standards-import-term-attributes"
        >
          <thead>
            <tr>
              <th class="attribute-column">
                {{ $t('StandardsImport.codelist_col_attribute') }}
              </th>
              <th>{{ $t('StandardsImport.value') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="attribute in detail.attributes" :key="attribute.field">
              <td class="font-weight-medium py-2">
                {{ $t(attributeLabelKey(attribute.field)) }}
              </td>
              <td class="py-2">
                <AttributeDiff
                  :old-value="previousValue(attribute)"
                  :new-value="currentValue(attribute)"
                  side="inline"
                />
              </td>
            </tr>
          </tbody>
        </v-table>
      </v-sheet>

      <!-- What is already built on the term: what a change to it, or its leaving a
           codelist, would land on. Read live, and over the whole term - a reference
           goes to the term, not to the codelist it was picked from. -->
      <v-sheet color="white" rounded="xl" elevation="0" class="pa-4 mt-4">
        <div class="d-flex align-center mb-1">
          <div class="card-title">{{ $t('StandardsImport.term_usage') }}</div>
          <v-chip
            v-if="usageTotal"
            size="small"
            variant="tonal"
            color="warning"
            class="ml-3"
          >
            {{ $t('StandardsImport.term_usage_count', usageTotal) }}
          </v-chip>
        </div>
        <div class="text-caption text-medium-emphasis mb-3">
          {{ $t('StandardsImport.term_usage_hint') }}
        </div>
        <TermDownstreamUsage
          :usage="detail.usage"
          :codelists="codelists"
          :is-new="isNew"
        />
      </v-sheet>

      <!-- One row per codelist holding the term once this release lands, or leaving
           it: whether the release adds the term there, takes it out, or leaves it be,
           and its submission value there - which is the codelist's, not the term's. -->
      <v-sheet color="white" rounded="xl" elevation="0" class="pa-4 mt-4">
        <div class="card-title mb-3">
          {{ $t('StandardsImport.term_codelist_membership') }}
        </div>
        <div v-if="!codelists.length" class="text-medium-emphasis">
          {{ $t('StandardsImport.term_no_codelists') }}
        </div>
        <v-table
          v-else
          class="review-table"
          density="comfortable"
          data-cy="standards-import-term-membership"
        >
          <thead>
            <tr>
              <th>{{ $t('StandardsImport.col_codelist') }}</th>
              <th>{{ $t(attributeLabelKey('submission_value')) }}</th>
              <th>{{ $t('StandardsImport.status') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="codelist in codelists" :key="codelist.codelist_id">
              <td class="py-2">
                <div class="font-weight-medium">
                  {{ codelist.submission_value || codelist.codelist_id }}
                </div>
                <div
                  v-if="codelist.name"
                  class="text-caption text-medium-emphasis"
                >
                  {{ codelist.name }}
                </div>
              </td>
              <td class="py-2">
                <AttributeDiff
                  :old-value="submissionValues(codelist).previous"
                  :new-value="submissionValues(codelist).current"
                  side="inline"
                />
              </td>
              <td class="py-2">
                <v-chip
                  size="small"
                  variant="tonal"
                  :color="membershipChangeColor(codelist.membership_change)"
                  :data-cy="`standards-import-term-membership-${membershipKey(codelist)}`"
                >
                  {{
                    $t(`StandardsImport.membership_${membershipKey(codelist)}`)
                  }}
                </v-chip>
                <!-- A term is never deleted from MDR, only taken out of a codelist, so
                     one this release adds back is not new: say when it left. -->
                <div
                  v-if="codelist.previously_removed_on"
                  class="text-caption text-medium-emphasis mt-1"
                  data-cy="standards-import-term-membership-readded"
                >
                  {{
                    $t('StandardsImport.term_membership_readded', {
                      date: codelist.previously_removed_on,
                    })
                  }}
                </div>
              </td>
            </tr>
          </tbody>
        </v-table>
      </v-sheet>

      <!-- What CDISC said about the term, then every decision on it - its own findings
           and those about it in each codelist - and the review mark of each codelist
           holding it, which is where its review comes from. -->
      <ConceptChangelog
        :changelog="detail.changelog || []"
        :findings="historyFindings"
        :reviews="historyReviews"
        :subject-id="detail.concept_id"
        @undo="undoResolution"
      />
    </template>

    <ResolveInconsistencyDialog
      :open="resolveDialogOpen"
      :item="selectedFinding"
      @close="resolveDialogOpen = false"
      @resolved="onResolved"
    />
  </div>
</template>

<script setup>
import { computed, inject, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AttributeDiff from './AttributeDiff.vue'
import ConceptChangelog from './ConceptChangelog.vue'
import ConceptHistoryButton from './ConceptHistoryButton.vue'
import TermDownstreamUsage from './TermDownstreamUsage.vue'
import ReviewStateChip from './ReviewStateChip.vue'
import ResolveInconsistencyDialog from './ResolveInconsistencyDialog.vue'
import FindingDetails from './FindingDetails.vue'
import ActionsMenu from '@/components/tools/ActionsMenu.vue'
import EnumInfoTooltip from '@/components/tools/EnumInfoTooltip.vue'
import { useStandardsImportTypeDescriptionsStore } from '@/stores/standardsImportTypeDescriptions'
import codelistsApi from '@/api/standardsImport/codelists'
import inconsistenciesApi from '@/api/standardsImport/inconsistencies'
import {
  attributeLabelKey,
  canResolveFinding,
  canUndoFinding,
  changeStatusColor,
  findingStatusColor,
  findingTypeLabel,
} from '@/utils/standardsImport'

const { t } = useI18n()
const notificationHub = inject('notificationHub')

const props = defineProps({
  effectiveDate: {
    type: String,
    required: true,
  },
  conceptId: {
    type: String,
    required: true,
  },
  // The catalogue selected on the review page, which the history is of where the term
  // is in it.
  catalogue: {
    type: String,
    default: null,
  },
})
const emit = defineEmits(['resolved'])

const detail = ref(null)
const loading = ref(false)
const error = ref('')
const resolveDialogOpen = ref(false)
const selectedFinding = ref({})

// The same two actions the finding queue offers, under the same conditions.
const actions = [
  {
    label: t('StandardsImport.resolve'),
    icon: 'mdi-check-decagram',
    condition: canResolveFinding,
    click: (finding) => {
      selectedFinding.value = finding
      resolveDialogOpen.value = true
    },
  },
  {
    label: t('StandardsImport.undo_resolution'),
    icon: 'mdi-undo',
    condition: canUndoFinding,
    click: undoResolution,
  },
]

const isNew = computed(() => detail.value?.change_status === 'NEW')
const isDropped = computed(() => !!detail.value && !detail.value.change_status)
const changesByField = computed(
  () => new Map((detail.value?.changes || []).map((c) => [c.field, c]))
)

// What an attribute held before this release, where it changes it; otherwise the
// value as it stands, so an unchanged row diffs against itself and shows plain.
function previousValue(attribute) {
  const change = changesByField.value.get(attribute.field)
  return change && !isNew.value ? change.old_value : attribute.value
}

function currentValue(attribute) {
  const change = changesByField.value.get(attribute.field)
  return change ? change.new_value : attribute.value
}
const codelists = computed(() => detail.value?.codelists || [])

// What is still to be dealt with, by kind: the open findings, which block the import, and
// the informational ones, which want acknowledging. The term's own findings hold wherever
// it is held, so they carry no codelist; a pair finding carries the one it is about.
const findingGroups = computed(() => {
  const all = [
    ...(detail.value?.findings || []).map((finding) => ({
      ...finding,
      codelist: null,
    })),
    ...codelists.value.flatMap((codelist) =>
      (codelist.findings || []).map((finding) => ({ ...finding, codelist }))
    ),
  ]
  return [
    { key: 'open', title: t('StandardsImport.findings_group_open') },
    {
      key: 'informational',
      title: t('StandardsImport.findings_group_informational'),
    },
  ]
    .map((group) => ({
      ...group,
      findings: all.filter(
        (finding) => finding.status === group.key.toUpperCase()
      ),
    }))
    .filter((group) => group.findings.length)
})
// Everything decided about the term, in every codelist.
const historyFindings = computed(() => [
  ...(detail.value?.findings || []),
  ...codelists.value.flatMap((codelist) => codelist.findings || []),
])
const historyReviews = computed(() =>
  codelists.value.map((codelist) => ({
    review: codelist.review,
    codelist: codelist.submission_value || codelist.codelist_id,
  }))
)
// Mirrors `blocks_review` in the API, over every codelist: the term's review is
// inherited from all of them.
const REVIEW_BLOCKING_STATUSES = ['OPEN', 'INFORMATIONAL']
function blocksReview(finding) {
  return REVIEW_BLOCKING_STATUSES.includes(finding.status)
}
const hasOpenFindings = computed(
  () =>
    (detail.value?.findings || []).some(blocksReview) ||
    codelists.value.some((codelist) => codelist.findings.some(blocksReview))
)

// The term's submission value in one codelist, before and after the release. The same on
// both sides where it does not move, so the diff shows it plain; a membership the release
// opens or closes has the one value it has, MDR's for one that closes.
function submissionValues(codelist) {
  switch (codelist.membership_change) {
    case 'ADDED':
    case 'ENDED':
      return {
        previous: codelist.term_submission_value,
        current: codelist.term_submission_value,
      }
    default:
      return {
        previous:
          codelist.previous_submission_value ?? codelist.term_submission_value,
        current: codelist.term_submission_value,
      }
  }
}

const usageTotal = computed(() => detail.value?.usage?.total || 0)

// Which `StandardsImport.membership_*` label a codelist's row takes.
function membershipKey(codelist) {
  switch (codelist.membership_change) {
    case 'ADDED':
      return 'added'
    case 'ENDED':
      return 'ended'
    default:
      return 'stays'
  }
}

function membershipChangeColor(change) {
  if (!change) {
    return 'secondary'
  }
  return change === 'ADDED' ? 'success' : 'error'
}

// `reset` blanks the view first, for a different term. After a decision it stays up
// while the new state loads, so the cards do not vanish and reappear.
function load({ reset = true } = {}) {
  if (reset) {
    detail.value = null
  }
  loading.value = true
  error.value = ''
  codelistsApi
    .getTerm(props.effectiveDate, props.conceptId)
    .then((response) => {
      detail.value = response.data
    })
    .catch((err) => {
      error.value =
        err.response?.data?.message || t('StandardsImport.term_load_error')
    })
    .finally(() => {
      loading.value = false
    })
}

// A decision moves the finding's status, and can move the review state of the
// codelists the term inherits it from, so the whole detail is asked for afresh - and
// whoever holds counts about the release is told.
function onResolved() {
  load({ reset: false })
  emit('resolved')
}

function undoResolution(finding) {
  inconsistenciesApi.deleteResolution(finding.uid).then(() => {
    notificationHub.add({
      type: 'success',
      msg: t('StandardsImport.undo_success'),
    })
    onResolved()
  })
}

watch(
  () => [props.effectiveDate, props.conceptId],
  () => load(),
  { immediate: true }
)

// The type tooltips read from here; only the releases list loads it otherwise.
// Fetched once per session.
useStandardsImportTypeDescriptionsStore()
  .fetchTypeDescriptions()
  .catch(() => {})
</script>

<style scoped>
.card-title {
  color: rgb(var(--v-theme-nnTrueBlue));
  font-size: 1.375rem;
  font-weight: 700;
  line-height: 1.75rem;
}
.attribute-column {
  width: 180px;
}
.actions-column {
  width: 56px;
}
/* Values run to several lines; the label stays level with their first one. */
td {
  vertical-align: top;
}
</style>
