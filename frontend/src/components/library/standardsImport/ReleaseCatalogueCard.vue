<template>
  <v-card
    flat
    border="thin"
    rounded="xl"
    class="h-100 d-flex flex-column"
    :loading="uploading"
    :class="{ 'catalogue-placeholder': !file }"
    :data-cy="`standards-import-catalogue-${catalogue}`"
  >
    <v-card-title class="d-flex align-center flex-wrap ga-2 pt-4 px-4">
      <span class="text-h6 font-weight-bold text-nnTrueBlue">
        {{ catalogue }}
      </span>
      <v-chip v-if="mandatory" size="small" variant="tonal" label>
        {{ $t('StandardsImport.catalogue_mandatory') }}
      </v-chip>
    </v-card-title>

    <v-card-text class="flex-grow-1 px-4">
      <template v-if="file">
        <div class="catalogue-meta">
          <div>
            <div class="text-body-2 text-medium-emphasis">
              {{ $t('StandardsImport.catalogue_file_name') }}
            </div>
            <div class="font-weight-bold">
              {{ file.package_name }}
              <v-tooltip
                v-if="file.replaced_previous_upload"
                location="top"
                :text="$t('StandardsImport.replaced_previous_upload')"
              >
                <template #activator="{ props: tooltipProps }">
                  <v-icon
                    v-bind="tooltipProps"
                    icon="mdi-refresh"
                    size="small"
                    class="ml-1"
                  />
                </template>
              </v-tooltip>
            </div>
          </div>
          <div>
            <div class="text-body-2 text-medium-emphasis">
              {{ $t('StandardsImport.uploaded_at') }}
            </div>
            <div class="font-weight-bold">
              {{ $filters.date(file.uploaded_at) }}
            </div>
          </div>
        </div>
        <div v-if="findings" class="d-flex flex-wrap align-center ga-2 mt-3">
          <v-chip
            v-if="findings.open"
            size="small"
            variant="tonal"
            color="error"
            label
            :data-cy="`standards-import-catalogue-${catalogue}-open`"
          >
            {{
              $t('StandardsImport.catalogue_open_findings', {
                count: findings.open,
              })
            }}
          </v-chip>
          <v-chip
            v-if="findings.informational"
            size="small"
            variant="tonal"
            color="info"
            label
            :data-cy="`standards-import-catalogue-${catalogue}-informational`"
          >
            {{
              $t('StandardsImport.catalogue_informational_findings', {
                count: findings.informational,
              })
            }}
          </v-chip>
          <v-chip
            v-if="!findings.open && !findings.informational"
            size="small"
            variant="tonal"
            label
            :data-cy="`standards-import-catalogue-${catalogue}-no-conflicts`"
          >
            {{ $t('StandardsImport.catalogue_no_conflicts') }}
          </v-chip>
          <!-- Straight to what blocks the import, where Review opens everything. Informational
               findings block nothing, so a catalogue with only those has no use for it. -->
          <v-btn
            v-if="reviewable && findings.open"
            size="small"
            rounded="xl"
            variant="flat"
            color="error"
            :data-cy="`standards-import-catalogue-${catalogue}-fix-open-issues`"
            @click="emit('review-issues')"
          >
            {{ $t('StandardsImport.catalogue_fix_open_issues') }}
          </v-btn>
        </div>
        <div
          v-if="review"
          class="mt-3"
          :data-cy="`standards-import-catalogue-${catalogue}-review-progress`"
        >
          <div class="d-flex text-body-2">
            {{ $t('StandardsImport.catalogue_review_progress') }}
            <v-spacer />
            <span class="text-medium-emphasis">
              {{ review.reviewed }} / {{ review.in_scope }}
            </span>
          </div>
          <v-progress-linear
            :model-value="
              review.in_scope ? (review.reviewed / review.in_scope) * 100 : 100
            "
            :aria-label="$t('StandardsImport.catalogue_review_progress')"
            color="success"
            height="8"
            rounded
            class="mt-1"
          />
        </div>

        <v-divider class="my-4" />

        <!-- What the release still lacks reads as a warning with the way to fix it
             beside it, what it has as a confirmation. Neither blocks anything. -->
        <v-alert
          :type="changelogEntries ? 'success' : 'warning'"
          :icon="changelogEntries ? 'mdi-check-circle' : 'mdi-close-circle'"
          variant="tonal"
          density="compact"
          class="alert-bordered"
          :data-cy="`standards-import-catalogue-${catalogue}-changelog`"
        >
          <span class="font-weight-bold">
            {{ $t('StandardsImport.catalogue_changelog') }}
          </span>
          {{
            changelogEntries
              ? $t('StandardsImport.catalogue_changelog_uploaded', {
                  count: changelogEntries,
                })
              : $t('StandardsImport.catalogue_not_uploaded')
          }}
          <v-btn
            v-if="!changelogEntries && changelogUrl"
            icon="mdi-open-in-new"
            size="x-small"
            variant="text"
            color="primary"
            :href="changelogUrl"
            target="_blank"
            rel="noopener"
            :title="$t('StandardsImport.catalogue_download_changelog')"
            :aria-label="$t('StandardsImport.catalogue_download_changelog')"
            :data-cy="`standards-import-catalogue-${catalogue}-download-changelog`"
          />
          <template #append>
            <v-btn
              size="small"
              rounded="xl"
              variant="outlined"
              :disabled="disabled"
              :data-cy="`standards-import-catalogue-${catalogue}-upload-changelog`"
              @click="emit('upload', 'changelog')"
            >
              {{
                changelogEntries
                  ? $t('StandardsImport.catalogue_replace')
                  : $t('StandardsImport.catalogue_upload')
              }}
            </v-btn>
          </template>
        </v-alert>
        <!-- ponytail: the API records pairing workbooks per release, not per
             catalogue, so this is the release-wide count. -->
        <v-alert
          v-if="expectsWorkbook"
          :type="pairingFiles ? 'success' : 'warning'"
          :icon="pairingFiles ? 'mdi-check-circle' : 'mdi-close-circle'"
          variant="tonal"
          density="compact"
          class="alert-bordered mt-2"
          :data-cy="`standards-import-catalogue-${catalogue}-workbook`"
        >
          <span class="font-weight-bold">
            {{ $t('StandardsImport.catalogue_workbook') }}
          </span>
          {{
            pairingFiles
              ? $t('StandardsImport.catalogue_uploaded')
              : $t('StandardsImport.catalogue_not_uploaded')
          }}
          <v-btn
            v-if="!pairingFiles && pairedViewUrl"
            icon="mdi-open-in-new"
            size="x-small"
            variant="text"
            color="primary"
            :href="pairedViewUrl"
            target="_blank"
            rel="noopener"
            :title="$t('StandardsImport.catalogue_download_workbook')"
            :aria-label="$t('StandardsImport.catalogue_download_workbook')"
            :data-cy="`standards-import-catalogue-${catalogue}-download-workbook`"
          />
          <template #append>
            <v-btn
              size="small"
              rounded="xl"
              variant="outlined"
              :disabled="disabled"
              :data-cy="`standards-import-catalogue-${catalogue}-upload-workbook`"
              @click="emit('upload', 'pairings')"
            >
              {{
                pairingFiles
                  ? $t('StandardsImport.catalogue_replace')
                  : $t('StandardsImport.catalogue_upload')
              }}
            </v-btn>
          </template>
        </v-alert>
      </template>
      <div v-else class="text-body-2 text-medium-emphasis">
        {{ $t('StandardsImport.catalogue_placeholder') }}
      </div>
    </v-card-text>

    <v-divider v-if="file" class="mx-4" />
    <!-- Replacing the package feeds the release; reviewing it is where the work on the
         release starts. -->
    <v-card-actions class="px-4 py-4 ga-3">
      <v-btn
        class="flex-grow-1"
        rounded="xl"
        :variant="file ? 'outlined' : 'flat'"
        :color="file ? 'primary' : 'secondary'"
        :prepend-icon="file ? 'mdi-sync' : 'mdi-upload'"
        :disabled="disabled"
        :data-cy="`standards-import-catalogue-${catalogue}-upload-package`"
        @click="emit('upload', 'package')"
      >
        {{
          file
            ? $t('StandardsImport.catalogue_replace_package')
            : $t('StandardsImport.catalogue_upload_package')
        }}
      </v-btn>
      <v-btn
        v-if="file && reviewable"
        class="flex-grow-1"
        rounded="xl"
        variant="flat"
        color="secondary"
        prepend-icon="mdi-magnify"
        :data-cy="`standards-import-catalogue-${catalogue}-review`"
        @click="emit('review')"
      >
        {{ $t('StandardsImport.review') }}
      </v-btn>
    </v-card-actions>
  </v-card>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  catalogue: {
    type: String,
    required: true,
  },
  effectiveDate: {
    type: String,
    default: '',
  },
  // The staged package file, or null for a mandatory catalogue still awaited.
  file: {
    type: Object,
    default: null,
  },
  // `{ open, informational }` review items touching this catalogue, or null while
  // there is no current analysis to count them from.
  findings: {
    type: Object,
    default: null,
  },
  // `{ in_scope, reviewed, ... }` - the codelists of this catalogue worth a look and
  // how many are marked reviewed; null while codelists are not up for review.
  review: {
    type: Object,
    default: null,
  },
  mandatory: {
    type: Boolean,
    default: false,
  },
  expectsWorkbook: {
    type: Boolean,
    default: false,
  },
  // Whether the release's current stage has something to review.
  reviewable: {
    type: Boolean,
    default: false,
  },
  uploading: {
    type: Boolean,
    default: false,
  },
  changelogEntries: {
    type: Number,
    default: 0,
  },
  pairingFiles: {
    type: Number,
    default: 0,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['upload', 'review', 'review-issues'])

// Where CDISC publishes the changes sheet, by catalogue ("SDTM CT" -> "SDTM"; the API
// spells ADaM "ADAM CT"). Known for these only: a guessed URL for another catalogue
// 404s, which reads as "no such file this release".
const standard = computed(() => props.catalogue.split(' ')[0].toUpperCase())
const CHANGELOG_PATHS = {
  SDTM: 'SDTM/Archive/SDTM/SDTM',
  ADAM: 'ADaM/Archive/ADaM',
}
const changelogUrl = computed(() =>
  props.effectiveDate && CHANGELOG_PATHS[standard.value]
    ? `https://evs.nci.nih.gov/ftp1/CDISC/${CHANGELOG_PATHS[standard.value]}` +
      `%20Terminology%20Changes%20${props.effectiveDate}.xls`
    : ''
)
const pairedViewUrl = computed(() =>
  props.effectiveDate && standard.value === 'SDTM'
    ? 'https://www.cdisc.org/system/files/members/standard/terminology/' +
      `SDTM_paired_view_${props.effectiveDate.replaceAll('-', '_')}.xlsx`
    : ''
)
</script>

<style scoped lang="scss">
.catalogue-meta {
  display: flex;
  flex-wrap: wrap;
  column-gap: 48px;
  row-gap: 8px;
}
.catalogue-placeholder {
  border: 2px dashed rgba(var(--v-theme-on-surface), 0.25);
  background: transparent;
}
</style>
