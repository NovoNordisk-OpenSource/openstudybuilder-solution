<template>
  <!-- What is built on the term, in two tables: every study reference in one, most urgent
       first, and the library's in the other. A study is judged by whether this release
       reaches it, which depends on the sponsor CT package it is pinned to. -->
  <div data-cy="standards-import-term-usage">
    <div v-if="isNew" class="text-medium-emphasis">
      {{ $t('StandardsImport.term_usage_new') }}
    </div>
    <div v-else-if="!usage.total" class="text-medium-emphasis">
      {{ $t('StandardsImport.term_usage_none') }}
    </div>
    <template v-else>
      <section
        v-if="studyRows.length"
        class="mb-6"
        data-cy="standards-import-usage-study"
      >
        <div class="usage-title mb-2">
          {{ $t('StandardsImport.usage_study') }}
        </div>
        <v-table density="comfortable" class="review-table">
          <thead>
            <tr>
              <th>{{ $t('StandardsImport.usage_col_priority') }}</th>
              <th>{{ $t('StandardsImport.usage_col_study_id') }}</th>
              <th>{{ $t('StandardsImport.usage_col_study_status') }}</th>
              <th>{{ $t('StandardsImport.usage_col_type') }}</th>
              <th>{{ $t('StandardsImport.usage_col_name') }}</th>
              <th>{{ $t('StandardsImport.usage_col_used_as') }}</th>
              <th>{{ $t('StandardsImport.usage_col_changed_by') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, index) in studyRows" :key="index">
              <td class="py-2">
                <div class="d-flex align-center">
                  <v-chip
                    size="small"
                    variant="tonal"
                    :color="PRIORITIES[row.study.severity].color"
                    data-cy="standards-import-usage-priority"
                  >
                    {{ $t(PRIORITIES[row.study.severity].label) }}
                  </v-chip>
                  <v-tooltip location="top" max-width="420">
                    <template #activator="{ props: tooltipProps }">
                      <v-icon
                        v-bind="tooltipProps"
                        size="16"
                        class="ml-1"
                        data-cy="standards-import-usage-priority-help"
                      >
                        mdi-help-circle-outline
                      </v-icon>
                    </template>
                    <div>{{ $t(PRIORITIES[row.study.severity].hint) }}</div>
                    <div class="mt-1">{{ packageSentence(row.study) }}</div>
                  </v-tooltip>
                </div>
              </td>
              <td class="py-2">
                <div class="font-weight-medium">
                  {{ studyLabel(row.study) }}
                </div>
                <div
                  v-if="row.study.acronym"
                  class="text-caption text-medium-emphasis"
                >
                  {{ row.study.acronym }}
                </div>
              </td>
              <td class="py-2">
                <div
                  v-for="version in row.item.study_versions"
                  :key="`${version.status}-${version.version}`"
                  class="d-flex align-center"
                >
                  <StatusChip :status="version.status" />
                  <span
                    v-if="version.version"
                    class="text-caption text-medium-emphasis ml-2"
                  >
                    {{ version.version }}
                  </span>
                </div>
              </td>
              <td class="py-2 font-weight-medium">{{ row.item.kind }}</td>
              <td class="py-2">
                <div>{{ row.item.name || row.item.uid || '—' }}</div>
                <div
                  v-for="line in row.item.context"
                  :key="line"
                  class="text-caption text-medium-emphasis"
                >
                  {{ line }}
                </div>
              </td>
              <td class="py-2">
                <div>{{ row.item.used_as }}</div>
                <div
                  v-if="viaCodelists(row.item)"
                  class="text-caption text-medium-emphasis"
                >
                  {{ viaCodelists(row.item) }}
                </div>
              </td>
              <td class="py-2">
                <div>{{ row.item.last_changed_by || '—' }}</div>
                <div class="text-caption text-medium-emphasis">
                  {{ formatDate(row.item.last_changed_at) }}
                </div>
              </td>
            </tr>
          </tbody>
        </v-table>
        <div
          v-if="studyNotShown"
          class="text-caption text-medium-emphasis mt-2"
        >
          {{ $t('StandardsImport.usage_not_shown', { count: studyNotShown }) }}
        </div>
      </section>

      <section
        v-if="usage.library_count"
        data-cy="standards-import-usage-library"
      >
        <div class="usage-title mb-2">
          {{ $t('StandardsImport.usage_library') }}
        </div>
        <v-table density="comfortable" class="review-table">
          <thead>
            <tr>
              <th>{{ $t('StandardsImport.usage_col_type') }}</th>
              <th>{{ $t('StandardsImport.usage_col_name') }}</th>
              <th>{{ $t('StandardsImport.usage_col_used_as') }}</th>
              <th>{{ $t('StandardsImport.usage_col_status') }}</th>
              <th>{{ $t('StandardsImport.usage_col_changed_by') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(item, index) in usage.library" :key="index">
              <td class="py-2 font-weight-medium">{{ item.kind }}</td>
              <td class="py-2">
                <div>{{ item.name || item.uid || '—' }}</div>
                <div
                  v-if="item.name && item.uid"
                  class="text-caption text-medium-emphasis"
                >
                  {{ item.uid }}
                </div>
              </td>
              <td class="py-2">
                <div>
                  {{ item.used_as }}
                  <span v-if="item.references > 1" class="text-medium-emphasis">
                    ×{{ item.references }}
                  </span>
                </div>
                <div
                  v-if="viaCodelists(item)"
                  class="text-caption text-medium-emphasis"
                >
                  {{ viaCodelists(item) }}
                </div>
              </td>
              <td class="py-2">
                <div v-if="item.status" class="d-flex align-center">
                  <StatusChip :status="item.status" />
                  <span
                    v-if="item.version"
                    class="text-caption text-medium-emphasis ml-2"
                  >
                    {{ item.version }}
                  </span>
                </div>
              </td>
              <td class="py-2">
                <div>{{ item.last_changed_by || '—' }}</div>
                <div class="text-caption text-medium-emphasis">
                  {{ formatDate(item.last_changed_at) }}
                </div>
              </td>
            </tr>
          </tbody>
        </v-table>
        <div
          v-if="usage.library_not_shown"
          class="text-caption text-medium-emphasis mt-2"
        >
          {{
            $t('StandardsImport.usage_not_shown', {
              count: usage.library_not_shown,
            })
          }}
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import StatusChip from '@/components/tools/StatusChip.vue'

const { t } = useI18n()

const props = defineProps({
  usage: {
    type: Object,
    required: true,
  },
  codelists: {
    type: Array,
    default: () => [],
  },
  isNew: {
    type: Boolean,
    default: false,
  },
})

// The API ranks a study by how much this release matters to it; a reviewer reads that as
// a priority. Each row's help icon gives the hint, then that study's package sentence.
const PRIORITIES = {
  LIVE_STUDY: {
    color: 'error',
    label: 'StandardsImport.usage_priority_high',
    hint: 'StandardsImport.usage_priority_hint_high',
  },
  LIVE_STUDY_OLDER_CT_PACKAGE: {
    color: 'warning',
    label: 'StandardsImport.usage_priority_medium',
    hint: 'StandardsImport.usage_priority_hint_medium',
  },
  FROZEN_STUDY: {
    color: 'info',
    label: 'StandardsImport.usage_priority_low',
    hint: 'StandardsImport.usage_priority_hint_low',
  },
}

// One row per reference, in the order the API serves the studies: most urgent first.
const studyRows = computed(() =>
  props.usage.studies.flatMap((study) =>
    study.items.map((item) => ({ study, item }))
  )
)
const studyNotShown = computed(() =>
  props.usage.studies.reduce((total, study) => total + study.items_not_shown, 0)
)

function studyLabel(study) {
  return study.study_id || study.study_uid
}

function formatDate(value) {
  return value ? new Date(value).toLocaleDateString() : ''
}

// Only worth saying which codelist when the term is in several: otherwise it is the one.
function viaCodelists(item) {
  if (props.codelists.length < 2 || !item.codelist_ids.length) {
    return ''
  }
  const names = item.codelist_ids.map((id) => {
    const codelist = props.codelists.find((c) => c.codelist_id === id)
    return codelist?.submission_value || id
  })
  return t('StandardsImport.usage_via_codelists', {
    codelists: names.join(', '),
  })
}

// What the study's sponsor CT package means for this release, in a sentence.
function packageSentence(study) {
  const pkg = study.ct_package
  if (!pkg) {
    return t('StandardsImport.usage_package_none')
  }
  return pkg.cdisc_package
    ? t('StandardsImport.usage_package_pinned', {
        name: pkg.name,
        cdisc: pkg.cdisc_package,
      })
    : t('StandardsImport.usage_package_pinned_no_base', { name: pkg.name })
}
</script>

<style scoped>
.usage-title {
  color: rgb(var(--v-theme-nnTrueBlue));
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.5rem;
}
</style>
