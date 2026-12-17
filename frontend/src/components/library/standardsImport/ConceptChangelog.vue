<template>
  <!-- Everything that happened to one concept in this release, oldest first: what CDISC
       said about it, then each decision taken on a finding and each review mark. The
       CDISC entries carry no time of their own, so they lead rather than interleave. -->
  <v-sheet
    color="white"
    rounded="xl"
    elevation="0"
    class="pa-4 mt-4"
    data-cy="standards-import-concept-changelog"
  >
    <div class="card-title mb-3">
      {{ $t('StandardsImport.concept_changelog_title') }}
    </div>
    <div v-if="!entries.length && !events.length" class="text-medium-emphasis">
      {{ $t('StandardsImport.concept_changelog_empty') }}
    </div>
    <div v-else class="concept-changelog">
      <div
        v-if="entries.length"
        class="d-flex py-2"
        data-cy="standards-import-concept-changelog-cdisc"
      >
        <v-icon icon="mdi-notebook-outline" class="mr-3 mt-1" />
        <div class="flex-grow-1">
          <div class="font-weight-medium">
            {{ $t('StandardsImport.diff_changelog_available') }}
          </div>
          <ChangelogEntryList
            :entries="entries"
            :codelist-id="codelistId"
            class="mt-1"
          />
        </div>
      </div>
      <div
        v-for="event in events"
        :key="event.key"
        class="d-flex py-2"
        :data-cy="`standards-import-concept-changelog-${event.kind}`"
      >
        <v-icon :icon="event.icon" :color="event.color" class="mr-3 mt-1" />
        <div class="flex-grow-1">
          <div class="font-weight-medium">
            {{ event.title }}
            <v-chip
              v-if="event.stale"
              size="x-small"
              variant="tonal"
              color="warning"
              class="ml-1"
            >
              {{ $t('StandardsImport.review_reviewed_stale') }}
            </v-chip>
          </div>
          <div class="text-body-2 text-medium-emphasis">
            {{ event.byline }}
          </div>
          <div v-if="event.detail" class="text-body-2 mt-1">
            {{ event.detail }}
          </div>
          <div
            v-if="event.note"
            class="text-caption text-medium-emphasis font-italic mt-1"
          >
            {{ event.note }}
          </div>
        </div>
        <!-- A decision a person took can be taken back; one a stored rule took has
             nothing to revert here. -->
        <v-btn
          v-if="event.finding && canUndoFinding(event.finding)"
          variant="text"
          size="small"
          prepend-icon="mdi-undo"
          class="align-self-start"
          data-cy="standards-import-concept-changelog-undo"
          @click="emit('undo', event.finding)"
        >
          {{ $t('StandardsImport.undo_resolution') }}
        </v-btn>
      </div>
    </div>
  </v-sheet>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import ChangelogEntryList from './ChangelogEntryList.vue'
import filters from '@/filters'
import {
  canUndoFinding,
  findingStatusColor,
  findingTypeLabel,
  formatFindingValue,
} from '@/utils/standardsImport'

const { t } = useI18n()

const emit = defineEmits(['undo'])

const props = defineProps({
  // What CDISC reported about the concept (`detail.changelog`).
  changelog: {
    type: Array,
    default: () => [],
  },
  // Every finding about the concept, settled or not; only those with a decision are
  // listed.
  findings: {
    type: Array,
    default: () => [],
  },
  // `[{ review, codelist }]`: the review marks that answer for the concept. A codelist
  // has one of its own; a term inherits one from each codelist holding it, which is
  // why each says which (`codelist` is null where there is nothing to tell apart).
  reviews: {
    type: Array,
    default: () => [],
  },
  // The concept the section is on, so a finding can name the *other* concept it
  // involves (the term of a codelist's finding, or the codelist of a term's).
  subjectId: {
    type: String,
    required: true,
  },
  // Set on a codelist's view: names the term an entry is about.
  codelistId: {
    type: String,
    default: null,
  },
})

// A term held by several codelists is reported once for each, in sheets that differ only in
// the codelist they name - which the list does not show - so the same change would read
// several times over. What identifies an entry is what the list shows of it.
const entries = computed(() => {
  const seen = new Set()
  return props.changelog.filter((entry) => {
    const key = JSON.stringify([
      entry.nci_code,
      entry.change_type,
      entry.change_summary,
      [...(entry.request_codes || [])].sort(),
      entry.implementation_instructions,
    ])
    if (seen.has(key)) {
      return false
    }
    seen.add(key)
    return true
  })
})

const FINDING_ICONS = {
  RESOLVED: 'mdi-check-circle-outline',
  AUTO_RESOLVED: 'mdi-auto-fix',
  IGNORED: 'mdi-eye-off-outline',
  ACKNOWLEDGED: 'mdi-check-all',
}

function findingEvent(finding) {
  const decision = finding.resolution
  const status = finding.status
  const other = [finding.concept_id, finding.related_concept_id].find(
    (id) => id && id !== props.subjectId
  )
  const about = [finding.property, other].filter(Boolean).join(' · ')
  const title = [
    t(`StandardsImport.${status.toLowerCase()}`),
    findingTypeLabel(finding.type),
    about,
  ]
    .filter(Boolean)
    .join(' · ')
  const when = filters.date(decision.decided_at)

  const chosen = formatFindingValue(decision.resolved_value)
  const detail = [
    findingTypeLabel(decision.strategy),
    decision.chosen_catalogue && `(${decision.chosen_catalogue})`,
    chosen !== '' && `→ ${chosen}`,
  ]
    .filter(Boolean)
    .join(' ')

  return {
    key: `finding-${finding.uid}`,
    finding,
    kind: status === 'AUTO_RESOLVED' ? 'auto-resolved' : 'resolved',
    at: decision.decided_at,
    icon: FINDING_ICONS[status] || 'mdi-check-circle-outline',
    color: findingStatusColor(status),
    title,
    byline:
      status === 'AUTO_RESOLVED' || decision.rule_uid
        ? t('StandardsImport.concept_changelog_by_rule', {
            rule: decision.rule_uid || decision.author_id,
            date: when,
          })
        : t('StandardsImport.concept_changelog_by_user', {
            user: decision.author_id,
            date: when,
          }),
    detail,
    note: decision.note,
  }
}

function reviewEvent({ review, codelist }, index) {
  const params = {
    user: review.reviewed_by,
    date: filters.date(review.reviewed_at),
    codelist,
  }
  return {
    key: `review-${index}`,
    kind: 'review',
    at: review.reviewed_at,
    icon: 'mdi-clipboard-check-outline',
    color: 'primary',
    title: codelist
      ? t('StandardsImport.concept_changelog_reviewed_in', params)
      : t('StandardsImport.concept_changelog_reviewed', params),
    stale: review.status === 'REVIEWED_STALE',
  }
}

const events = computed(() =>
  [
    ...props.findings.filter((finding) => finding.resolution).map(findingEvent),
    ...props.reviews
      .filter(({ review }) => review?.reviewed_by && review?.reviewed_at)
      .map(reviewEvent),
  ].sort((a, b) => new Date(a.at) - new Date(b.at))
)
</script>

<style scoped>
.card-title {
  color: rgb(var(--v-theme-nnTrueBlue));
  font-size: 1.375rem;
  font-weight: 700;
  line-height: 1.75rem;
}
</style>
