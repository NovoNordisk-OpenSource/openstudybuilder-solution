<template>
  <!-- Full screen: a release runs to thousands of codelists and
       tens of thousands of terms, and the point of this view is to work through them -
       the release page behind it adds nothing while that is happening. -->
  <v-card color="dfltBackground" class="h-100 d-flex flex-column">
    <v-card-title>
      <div class="d-flex align-center flex-wrap">
        <div class="page-title">
          {{ $t('StandardsImport.review_dialog_title') }}
        </div>
        <v-chip v-if="effectiveDate" size="small" variant="tonal" class="ml-3">
          {{ effectiveDate }}
        </v-chip>
      </div>
    </v-card-title>
    <v-divider />
    <v-card-text class="flex-grow-1 overflow-y-auto">
      <!-- A codelist opens in place of the tables rather than on a page of its own:
           the review is a pass through many of them, and coming back has to land on
           the same page of the same filtered table. -->
      <!-- A term opens the same way, from a codelist's terms or from the terms table,
           one level further in. -->
      <TermReviewDetail
        v-if="openTerm"
        :effective-date="effectiveDate"
        :concept-id="openTerm.conceptId"
        :catalogue="catalogueFilter"
        @resolved="onTermResolved"
      />
      <!-- Kept mounted behind an open term, so its terms card keeps its filters. -->
      <CodelistReviewDetail
        v-if="openCodelistId"
        v-show="!openTerm"
        ref="codelistDetail"
        :effective-date="effectiveDate"
        :codelist-id="openCodelistId"
        :catalogue="catalogueFilter"
        @resolved="onCodelistResolved"
        @open-term="openTermOfCodelist"
      />
      <!-- v-show rather than v-if, so the table keeps its page while a codelist or a
           term is open. -->
      <div v-show="!openCodelistId && !openTerm">
        <!-- The two tables answer the same question about different things, so they are
           one view with a switch rather than two tabs of separate state. Same control
           as the status selector on the activities tables. -->
        <div class="d-flex justify-center bg-white py-4">
          <v-btn-toggle
            v-model="entity"
            mandatory
            divided
            variant="outlined"
            density="compact"
            color="nnBaseBlue"
            class="layoutSelector"
          >
            <v-btn
              value="CODELIST"
              data-cy="standards-import-review-select-codelists"
            >
              {{ $t('StandardsImport.dashboard_codelists') }}
            </v-btn>
            <v-btn value="TERM" data-cy="standards-import-review-select-terms">
              {{ $t('StandardsImport.dashboard_terms') }}
            </v-btn>
          </v-btn-toggle>
        </div>

        <!-- One table, keyed on the entity: the two differ in their columns and in the
           endpoint behind them, but not in their shell, and remounting is what makes the
           new side ask for its own first page. -->
        <NNTable
          :key="entity"
          :headers="headers"
          :items="items"
          :items-length="total"
          :loading="loading"
          :item-value="isCodelists ? 'codelist_id' : 'concept_id'"
          :table-id="`standards-import-review-${isCodelists ? 'codelists' : 'terms'}`"
          hide-export-button
          hide-default-switches
          disable-filtering
          :modifiable-table="false"
          table-height="max(400px, calc(100vh - 420px))"
          :extra-item-class="() => 'cursor-pointer'"
          class="review-nntable"
          data-cy="standards-import-review-table"
          @filter="fetchPage"
          @click:row="onRowClick"
        >
          <!-- Every control of this bar has a caption above it, the table's own search
             field too: they line up on their bottom edge, and each says what it acts
             on. -->
          <template #beforeSearch>
            <div class="filter-group-label">
              {{
                isCodelists
                  ? $t('StandardsImport.search_in_codelists')
                  : $t('StandardsImport.search_in_terms')
              }}
            </div>
          </template>
          <template #afterSwitches>
            <!-- Cleared, it lists every catalogue's codelists. -->
            <div class="filter-group ml-4">
              <div class="filter-group-label">
                {{ $t('StandardsImport.catalogue') }}
              </div>
              <v-select
                v-model="catalogueFilter"
                :items="catalogues"
                :placeholder="$t('StandardsImport.catalogue_all')"
                :aria-label="$t('StandardsImport.catalogue')"
                persistent-placeholder
                clearable
                hide-details
                class="catalogue-select"
                data-cy="standards-import-review-catalogue"
              />
            </div>
            <!-- Each group of buttons filters one column of the table below, and says
               which. What changed, one state at a time: a codelist is never removed from
               a release (it is new, changed or left alone), so that choice is on the
               terms alone; an unchanged codelist is still listed when its terms or
               memberships change or it carries a finding, so that choice is on the
               codelists alone - a term the release leaves alone is never listed. -->
            <div class="filter-group ml-4">
              <div class="filter-group-label">
                {{ $t('StandardsImport.col_changed_attributes') }}
              </div>
              <v-btn-toggle
                v-model="changeFilter"
                mandatory
                divided
                variant="outlined"
                density="compact"
                color="nnBaseBlue"
                class="layoutSelector"
                data-cy="standards-import-review-change-filter"
              >
                <v-btn value="NEW">{{
                  $t('StandardsImport.change_new')
                }}</v-btn>
                <v-btn value="CHANGED">
                  {{ $t('StandardsImport.change_changed') }}
                </v-btn>
                <v-btn value="UNCHANGED">
                  {{ $t('StandardsImport.change_unchanged') }}
                </v-btn>
                <v-btn v-if="!isCodelists" value="REMOVED">
                  {{ $t('StandardsImport.dashboard_removed') }}
                </v-btn>
                <v-btn value="ALL">{{
                  $t('StandardsImport.review_filter_all')
                }}</v-btn>
              </v-btn-toggle>
            </div>
            <!-- A codelist's membership column counts the terms it gains, changes and
               loses; a term's counts the codelists it joins and leaves, which are never
               "changed". -->
            <div class="filter-group ml-4">
              <div class="filter-group-label">
                {{
                  isCodelists
                    ? $t('StandardsImport.col_term_changes')
                    : $t('StandardsImport.col_membership_changes')
                }}
              </div>
              <v-btn-toggle
                v-model="membershipFilter"
                mandatory
                divided
                variant="outlined"
                density="compact"
                color="nnBaseBlue"
                class="layoutSelector"
                data-cy="standards-import-review-membership-filter"
              >
                <v-btn value="ADDED">
                  {{ $t('StandardsImport.dashboard_added') }}
                </v-btn>
                <v-btn v-if="isCodelists" value="CHANGED">
                  {{ $t('StandardsImport.change_changed') }}
                </v-btn>
                <v-btn value="REMOVED">
                  {{ $t('StandardsImport.dashboard_removed') }}
                </v-btn>
                <v-btn value="ALL">{{
                  $t('StandardsImport.review_filter_all')
                }}</v-btn>
              </v-btn-toggle>
            </div>
            <!-- What blocks the import. Off, it lists every row whatever its findings;
               on, only those with an open one. Narrows whatever the other groups let
               through. -->
            <div class="filter-group ml-4">
              <div class="filter-group-label">
                {{ $t('StandardsImport.status') }}
              </div>
              <v-btn
                variant="outlined"
                density="compact"
                :color="onlyOpenIssues ? 'nnBaseBlue' : undefined"
                :active="onlyOpenIssues"
                :aria-pressed="onlyOpenIssues"
                :prepend-icon="toggleIcon(onlyOpenIssues)"
                class="layoutSelector filter-toggle"
                data-cy="standards-import-review-only-open-issues"
                @click="onlyOpenIssues = !onlyOpenIssues"
              >
                {{ $t('StandardsImport.review_filter_only_open_issues') }}
              </v-btn>
            </div>
            <!-- Codelists the sponsor has extended with terms of their own, which is where a
               release can collide with sponsor content. -->
            <div v-if="isCodelists" class="filter-group ml-4">
              <div class="filter-group-label">
                {{ $t('StandardsImport.review_filter_sponsor_terms') }}
              </div>
              <v-btn
                variant="outlined"
                density="compact"
                :color="onlySponsorTerms ? 'nnBaseBlue' : undefined"
                :active="onlySponsorTerms"
                :aria-pressed="onlySponsorTerms"
                :prepend-icon="toggleIcon(onlySponsorTerms)"
                class="layoutSelector"
                data-cy="standards-import-review-has-sponsor-terms"
                @click="onlySponsorTerms = !onlySponsorTerms"
              >
                {{ $t('StandardsImport.review_filter_has_sponsor_terms') }}
              </v-btn>
            </div>
            <!-- What still wants a reviewer: not marked as reviewed yet, or marked and
               reopened since by a finding. -->
            <div class="filter-group ml-4">
              <div class="filter-group-label">
                {{ $t('StandardsImport.col_review_state') }}
              </div>
              <v-btn-toggle
                v-model="reviewFilter"
                mandatory
                divided
                variant="outlined"
                density="compact"
                color="nnBaseBlue"
                class="layoutSelector"
                data-cy="standards-import-review-scope-filter"
              >
                <v-btn value="NOT_REVIEWED">
                  {{ $t('StandardsImport.review_not_reviewed') }}
                </v-btn>
                <v-btn value="ALL">
                  {{ $t('StandardsImport.review_filter_all') }}
                </v-btn>
              </v-btn-toggle>
            </div>
          </template>
          <template #[`item.submission_value`]="{ item }">
            <div class="d-flex align-center">
              <div>
                <div class="font-weight-medium">
                  {{ item.submission_value || item.codelist_id }}
                </div>
                <div v-if="item.name" class="text-caption text-medium-emphasis">
                  {{ item.name }}
                </div>
              </div>
              <ChangelogIndicator
                v-if="item.has_changelog"
                class="ml-auto flex-shrink-0 pl-2"
              />
            </div>
          </template>
          <template #[`item.term_changes`]="{ item }">
            <ReviewCountChips :counts="termChangeCounts(item)" />
          </template>
          <template #[`item.preferred_term`]="{ item }">
            <div class="d-flex align-center">
              <div>
                <div class="font-weight-medium">
                  {{ item.preferred_term || item.concept_id }}
                </div>
                <div class="text-caption text-medium-emphasis">
                  {{ item.concept_id }}
                </div>
              </div>
              <ChangelogIndicator
                v-if="item.has_changelog"
                class="ml-auto flex-shrink-0 pl-2"
              />
            </div>
          </template>
          <!-- What the release changes on the row itself, by attribute. A row that is
             new or dropped has no attribute to name, and one that only moves between
             codelists changes none. -->
          <template #[`item.change_status`]="{ item }">
            <template v-if="changedAttributes(item).length">
              <v-chip
                v-for="field in changedAttributes(item)"
                :key="field"
                size="small"
                variant="tonal"
                :color="changeStatusColor(item.change_status)"
                class="mr-1 my-1"
              >
                {{ $t(attributeLabelKey(field)) }}
              </v-chip>
            </template>
            <v-chip
              v-else
              size="small"
              variant="tonal"
              :color="changeStatusColor(unattributedStatus(item))"
            >
              {{ changeLabel(unattributedStatus(item)) }}
            </v-chip>
          </template>
          <!-- Where the term goes: the API leaves out memberships the release ends, so
             what it stays in is what holds it once this release lands, less what that
             release adds. -->
          <template #[`item.membership_changes`]="{ item }">
            <ReviewCountChips :counts="termMembershipCounts(item)" />
          </template>
          <!-- A codelist's own findings and those of its terms are two different jobs,
             so a codelist row reports them apart. A term has the one. -->
          <template #[`item.findings`]="{ item }">
            <div v-if="isCodelists" class="py-2">
              <div class="d-flex align-center my-1">
                <span class="finding-scope text-caption text-medium-emphasis">
                  {{ $t('StandardsImport.col_codelist') }}
                </span>
                <FindingIssuesChip
                  :open="item.codelist_findings.open"
                  :informational="item.codelist_findings.informational"
                />
              </div>
              <div class="d-flex align-center my-1">
                <span class="finding-scope text-caption text-medium-emphasis">
                  {{ $t('StandardsImport.dashboard_terms') }}
                </span>
                <FindingIssuesChip
                  :open="item.term_findings.open"
                  :informational="item.term_findings.informational"
                />
              </div>
            </div>
            <FindingIssuesChip
              v-else
              :open="item.findings.open"
              :informational="item.findings.informational"
            />
          </template>
          <template #[`item.review`]="{ item }">
            <ReviewStateChip :review="item.review" />
          </template>
        </NNTable>
      </div>
    </v-card-text>
    <!-- Bottom action bar, styled like the one the stepper forms carry: white with a
         thin top border. It is the card's last flex child rather than `.fixed-actions`,
         so the table's own pagination footer cannot end up underneath it. -->
    <v-card-actions class="bg-white border-t-thin py-4 px-6">
      <!-- One step back each time: from a term to the codelist it was opened from, or
           to the tables; from an open codelist to the tables. On the tables there is
           nothing to step back to - Close leaves the dialog. -->
      <v-btn
        v-if="openTerm || openCodelistId"
        class="secondary-btn"
        variant="outlined"
        min-width="120px"
        rounded="xl"
        :data-cy="
          openTerm
            ? 'standards-import-term-back'
            : 'standards-import-codelist-back'
        "
        @click="goBack"
      >
        {{
          openTerm && openCodelistId
            ? $t('StandardsImport.back_to_codelist')
            : $t('StandardsImport.back_to_review')
        }}
      </v-btn>
      <v-spacer />
      <v-btn
        color="primary"
        variant="flat"
        rounded="xl"
        min-width="120px"
        data-cy="standards-import-review-close"
        @click="emit('close')"
      >
        {{ $t('_global.close') }}
      </v-btn>
    </v-card-actions>
  </v-card>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import NNTable from '@/components/tools/NNTable.vue'
import ReviewCountChips from './ReviewCountChips.vue'
import FindingIssuesChip from './FindingIssuesChip.vue'
import ReviewStateChip from './ReviewStateChip.vue'
import CodelistReviewDetail from './CodelistReviewDetail.vue'
import TermReviewDetail from './TermReviewDetail.vue'
import ChangelogIndicator from './ChangelogIndicator.vue'
import codelistsApi from '@/api/standardsImport/codelists'
import {
  attributeLabelKey,
  changeStatusColor,
  toggleIcon,
} from '@/utils/standardsImport'

const { t } = useI18n()

const props = defineProps({
  effectiveDate: {
    type: String,
    default: '',
  },
  // The catalogue to filter on first: the card the review was opened from.
  catalogue: {
    type: String,
    default: null,
  },
  // The release's catalogues, to choose from.
  catalogues: {
    type: Array,
    default: () => [],
  },
  // Which table to land on: the review box the reader clicked decides it.
  entityType: {
    type: String,
    default: 'CODELIST',
  },
  // Whether to start on the open issues only. Off by default, so reviewing a release
  // lists everything there is to review; the card's "See issues" turns it on.
  openIssuesOnly: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['close', 'resolved'])

const codelistHeaders = [
  {
    title: t('StandardsImport.col_codelist'),
    key: 'submission_value',
    sortable: false,
    noFilter: true,
  },
  {
    title: t('StandardsImport.col_changed_attributes'),
    key: 'change_status',
    sortable: false,
    noFilter: true,
  },
  {
    title: t('StandardsImport.col_term_changes'),
    key: 'term_changes',
    sortable: false,
    noFilter: true,
  },
  {
    title: t('StandardsImport.status'),
    key: 'findings',
    sortable: false,
    noFilter: true,
  },
  { title: t('StandardsImport.col_review_state'), key: 'review' },
]

const termHeaders = [
  {
    title: t('StandardsImport.col_term'),
    key: 'preferred_term',
    sortable: false,
    noFilter: true,
  },
  {
    title: t('StandardsImport.col_changed_attributes'),
    key: 'change_status',
    sortable: false,
    noFilter: true,
  },
  {
    title: t('StandardsImport.col_membership_changes'),
    key: 'membership_changes',
    sortable: false,
    noFilter: true,
  },
  {
    title: t('StandardsImport.status'),
    key: 'findings',
    sortable: false,
    noFilter: true,
  },
  { title: t('StandardsImport.col_review_state'), key: 'review' },
]

const entity = ref(props.entityType || 'CODELIST')
// One table serves both halves, keyed on `entity` so switching remounts it: the two share
// three of their columns and all of their paging, and only the header set and the endpoint
// differ.
const isCodelists = computed(() => entity.value === 'CODELIST')
const headers = computed(() =>
  isCodelists.value ? codelistHeaders : termHeaders
)
const items = ref([])
const total = ref(0)
const loading = ref(false)
// Two filters on what is left to do, each narrowing whatever the other lets through, and
// only ever within what there is to review - codelists in scope, terms the release changes;
// a codelist with nothing to review is never listed here.
const onlyOpenIssues = ref(props.openIssuesOnly)
// One of NOT_REVIEWED or ALL. A stale review is a reviewed one that a finding reopened, so
// it is listed under ALL, not here.
const reviewFilter = ref('ALL')
// One of NEW, CHANGED, UNCHANGED, REMOVED or ALL. What each means to the API depends on
// the side: the two sides name their states differently, and only a term can be removed.
const changeFilter = ref('ALL')
const catalogueFilter = ref(props.catalogue || null)
// Codelists only: those holding terms the sponsor defined themselves.
const onlySponsorTerms = ref(false)
// What each button asks the API for. For a term, "changed" and "unchanged" are about
// its attributes, as the column is: a term listed for its memberships alone is a CHANGED
// one to the API, whose attributes did not change.
const CHANGE_PARAMS = {
  CODELIST: {
    NEW: { change_status: 'NEW' },
    CHANGED: { change_status: 'UPDATED' },
    UNCHANGED: { change_status: 'UNCHANGED' },
  },
  TERM: {
    NEW: { change_status: 'NEW' },
    CHANGED: { change_status: 'CHANGED', attributes_changed: true },
    UNCHANGED: { change_status: 'CHANGED', attributes_changed: false },
    REMOVED: { change_status: 'DELETED' },
  },
}
// One of ADDED, CHANGED, REMOVED or ALL. On a codelist, the terms this release adds to it,
// changes, or takes out; on a term, the codelists it is added to or taken out of (never
// changed).
const membershipFilter = ref('ALL')
// The codelist shown in place of the tables, if any.
const openCodelistId = ref(null)
const codelistDetail = ref(null)
// The term shown in place of either, if any: `{ conceptId, codelistId }`, the codelist
// being the one it was opened from - null from the terms table.
const openTerm = ref(null)
// Set once a finding is settled from the open codelist or term: the row counts behind
// it no longer hold, so the table re-asks on the way back.
let tableStale = false
// The same, for the codelist behind an open term.
let codelistStale = false

// NNTable drives the fetch, so the toggles in its header have no options of their own to
// pass. Keeping the last call's arguments is what lets them re-ask with the same page
// size.
let lastArgs = null

function pageParams(options) {
  const size = options?.itemsPerPage
  return {
    page_number: options?.page || 1,
    // NNTable says "all" with a non-positive size; the API spells that `page_size=0`.
    page_size: size > 0 ? size : 0,
  }
}

// NNTable's column filters are disabled, so nothing from `filters` reaches the API: the
// toggles and the search field are the only filters. `disable-filtering` leaves the
// search field in place, and the API matches it against the id and the names.
function buildParams(options, filtersUpdated) {
  if (filtersUpdated && options) {
    options.page = 1
  }
  const params = pageParams(options)
  const search = options?.search?.trim()
  if (search) {
    params.search = search
  }
  if (onlyOpenIssues.value) {
    params.has_open_findings = true
  }
  if (reviewFilter.value === 'NOT_REVIEWED') {
    params.review_status = ['NOT_REVIEWED']
  }
  if (catalogueFilter.value) {
    params.catalogue = catalogueFilter.value
  }
  if (isCodelists.value && onlySponsorTerms.value) {
    params.has_sponsor_terms = true
  }
  Object.assign(params, CHANGE_PARAMS[entity.value][changeFilter.value])
  if (membershipFilter.value !== 'ALL') {
    if (isCodelists.value) {
      params.term_membership = membershipFilter.value
    } else {
      // The API names a membership a term loses `ENDED`.
      params.membership_change =
        membershipFilter.value === 'REMOVED' ? 'ENDED' : 'ADDED'
    }
  }
  return params
}

function fetchPage(filters, options, filtersUpdated) {
  if (!props.effectiveDate) {
    return
  }
  lastArgs = [filters, options, filtersUpdated]
  loading.value = true
  const params = buildParams(options, filtersUpdated)
  // Codelists default to `show=in_scope` on the API side.
  const request = isCodelists.value
    ? codelistsApi.getCodelists(props.effectiveDate, params)
    : codelistsApi.getTerms(props.effectiveDate, params)
  request
    .then((response) => {
      items.value = response.data.items
      total.value = response.data.total
    })
    .finally(() => {
      loading.value = false
    })
}

// A term row lists the term once for all of its codelists, so none is picked for it:
// its detail view starts on the first.
function onRowClick(_event, { item }) {
  if (isCodelists.value) {
    openCodelistId.value = item.codelist_id
  } else {
    openTerm.value = { conceptId: item.concept_id, codelistId: null }
  }
}

function openTermOfCodelist(conceptId) {
  openTerm.value = { conceptId, codelistId: openCodelistId.value }
}

function onCodelistResolved() {
  tableStale = true
  emit('resolved')
}

function onTermResolved() {
  tableStale = true
  codelistStale = !!openCodelistId.value
  emit('resolved')
}

// Same page, same filters: only the rows are asked for again, and only if a decision
// was made while a codelist or a term was open.
function refreshTableIfStale() {
  if (tableStale && lastArgs) {
    const [filters, options] = lastArgs
    fetchPage(filters, options, false)
  }
  tableStale = false
}

function closeCodelist() {
  openCodelistId.value = null
  refreshTableIfStale()
}

// Back to the codelist the term was opened from, if any - refreshed in place if a
// decision was made on the term - or else to the tables.
function closeTerm() {
  openTerm.value = null
  if (openCodelistId.value) {
    if (codelistStale) {
      codelistDetail.value?.reload()
    }
    codelistStale = false
  } else {
    refreshTableIfStale()
  }
}

function goBack() {
  if (openTerm.value) {
    closeTerm()
  } else {
    closeCodelist()
  }
}

function termChangeCounts(item) {
  // A term never leaves the MDR, so "removed" here is a membership this release closes,
  // not a deletion - which is also why the two figures come from `memberships` and only
  // the middle one from the term diff.
  return [
    {
      label: t('StandardsImport.dashboard_added'),
      value: item.memberships.added,
      color: 'success',
    },
    {
      label: t('StandardsImport.dashboard_changed'),
      value: item.term_changes.updated,
      color: 'warning',
    },
    {
      label: t('StandardsImport.dashboard_removed'),
      value: item.memberships.ended,
      color: 'error',
    },
  ]
}

function changeLabel(status) {
  return t(`StandardsImport.change_${status.toLowerCase()}`)
}

// A codelist is UPDATED and a term CHANGED when attributes differ - or, for a term, when
// only its memberships do, which is not an attribute change and has its own column.
const ATTRIBUTE_CHANGE_STATUSES = ['UPDATED', 'CHANGED']

function changedAttributes(item) {
  if (!ATTRIBUTE_CHANGE_STATUSES.includes(item.change_status)) {
    return []
  }
  return (item.impacted || []).filter((field) => field !== 'membership')
}

// What to say of a row that names no attribute: new and dropped stay as they are, and
// one that changed without touching an attribute is unchanged as far as attributes go.
function unattributedStatus(item) {
  return ATTRIBUTE_CHANGE_STATUSES.includes(item.change_status)
    ? 'UNCHANGED'
    : item.change_status
}

function termMembershipCounts(item) {
  const added = item.memberships?.added || 0
  const stays = Math.max((item.codelist_count || 0) - added, 0)
  return [
    {
      label: t('StandardsImport.term_membership_stays_in'),
      value: stays,
      color: 'secondary',
    },
    {
      label: t('StandardsImport.term_membership_added_to'),
      value: added,
      color: 'success',
    },
    {
      label: t('StandardsImport.term_membership_removed_from'),
      value: item.memberships?.ended || 0,
      color: 'error',
    },
  ]
}

// Changing any scope filter re-asks with the same page size.
// Page 1, because the row that was on page 4 of the filtered set is not on page 4 of a
// wider one.
watch(
  [
    onlyOpenIssues,
    reviewFilter,
    changeFilter,
    membershipFilter,
    catalogueFilter,
    onlySponsorTerms,
  ],
  () => {
    if (!lastArgs) {
      return
    }
    const [filters, options] = lastArgs
    if (options) {
      options.page = 1
    }
    fetchPage(filters, options, false)
  }
)

// `:key="entity"` remounts the table, and the fresh one asks for its own first page - so
// nothing to fetch here, only the other side's rows to forget so a stale page cannot
// flash on the way back.
watch(entity, () => {
  lastArgs = null
  items.value = []
  total.value = 0
  changeFilter.value = 'ALL'
  membershipFilter.value = 'ALL'
})
</script>

<style scoped>
.layoutSelector {
  border-color: rgb(var(--v-theme-nnBaseBlue));
}
.layoutSelector :deep(.v-btn) {
  text-transform: none;
  height: 100%;
}
.filter-group .layoutSelector {
  height: 40px;
}
/* The single "only open issues" button is a layoutSelector itself, not inside one. */
.layoutSelector.v-btn {
  text-transform: none;
}
/* Captions on one line, then controls of one height under them: the search field and the
   select are 40px, so the button groups are too. */
.review-nntable :deep(.v-card-title) {
  align-items: flex-start;
}
.review-nntable :deep(.search-container) {
  flex-direction: column;
  align-items: flex-start;
}
.filter-group-label {
  font-size: 12px;
  line-height: 16px;
  margin-bottom: 2px;
  color: rgba(var(--v-theme-on-surface), var(--v-medium-emphasis-opacity));
}
.finding-scope {
  min-width: 64px;
}
.catalogue-select {
  min-width: 220px;
  max-width: 280px;
}
</style>
