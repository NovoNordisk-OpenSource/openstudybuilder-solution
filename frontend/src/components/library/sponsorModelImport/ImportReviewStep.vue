<template>
  <div data-cy="sponsor-model-import-review">
    <div class="text-body-medium mb-4">
      {{ $t('SponsorModelImport.review_intro') }}
    </div>

    <v-alert
      v-if="!current || stale"
      type="warning"
      variant="tonal"
      class="mb-4"
      data-cy="sponsor-model-import-outdated"
    >
      {{
        stale
          ? $t('SponsorModelImport.analysis_stale')
          : $t('SponsorModelImport.analysis_outdated')
      }}
    </v-alert>

    <div class="d-flex flex-wrap align-center ga-2 mb-4">
      <span class="font-weight-bold">
        {{ $t('SponsorModelImport.model_name') }}:
      </span>
      <v-chip color="nnBaseBlue" variant="tonal" data-cy="sponsor-model-name">
        {{ analysis.sponsor_model_name }}
      </v-chip>
      <v-chip variant="outlined">
        {{ $t('SponsorModelImport.datasets') }}: {{ analysis.dataset_count }}
      </v-chip>
      <v-chip variant="outlined">
        {{ $t('SponsorModelImport.variables') }}: {{ analysis.variable_count }}
      </v-chip>
    </div>

    <v-alert
      v-if="analysis.model_exists"
      type="error"
      variant="tonal"
      class="mb-4"
    >
      {{ $t('SponsorModelImport.model_exists') }}
    </v-alert>

    <v-alert
      v-if="analysis.errors.length"
      type="error"
      variant="tonal"
      class="mb-4"
      data-cy="sponsor-model-import-errors"
    >
      <div class="font-weight-bold">
        {{
          $t('SponsorModelImport.errors_title', {
            count: analysis.errors.length,
          })
        }}
      </div>
      <div class="mb-2">{{ $t('SponsorModelImport.errors_hint') }}</div>
      <div
        v-for="group in errorGroups"
        :key="group.key"
        :data-cy="`sponsor-model-import-errors-${group.key}`"
      >
        <div
          v-if="showGroupTitle(errorGroups, group)"
          class="font-weight-bold mt-2"
        >
          {{ group.title }} ({{ group.issues.length }})
        </div>
        <ul class="pl-4">
          <li v-for="(issue, index) in group.issues" :key="index">
            {{ issueText(issue) }}
          </li>
        </ul>
      </div>
    </v-alert>

    <v-expansion-panels v-if="analysis.warnings.length" class="mb-4">
      <v-expansion-panel data-cy="sponsor-model-import-warnings">
        <v-expansion-panel-title>
          <v-icon color="warning" class="mr-2">mdi-alert-outline</v-icon>
          {{
            $t('SponsorModelImport.warnings_title', {
              count: analysis.warnings.length,
            })
          }}
        </v-expansion-panel-title>
        <v-expansion-panel-text>
          <div class="mb-2">{{ $t('SponsorModelImport.warnings_hint') }}</div>
          <div
            v-for="group in warningGroups"
            :key="group.key"
            :data-cy="`sponsor-model-import-warnings-${group.key}`"
          >
            <div
              v-if="showGroupTitle(warningGroups, group)"
              class="font-weight-bold mt-2"
            >
              {{ group.title }} ({{ group.issues.length }})
            </div>
            <ul class="pl-4">
              <li v-for="(issue, index) in group.issues" :key="index">
                {{ issueText(issue) }}
              </li>
            </ul>
          </div>
        </v-expansion-panel-text>
      </v-expansion-panel>
    </v-expansion-panels>

    <h3
      class="text-headline-small font-weight-bold text-primary mt-8 mb-3"
      data-cy="sponsor-model-import-schema-title"
    >
      {{ $t('SponsorModelImport.schema.title') }}
    </h3>
    <v-alert
      v-if="analysis.creates_new_schema_version"
      type="info"
      variant="tonal"
      class="mb-4"
      data-cy="sponsor-model-import-new-schema"
    >
      {{
        $t('SponsorModelImport.schema.new_version_note', {
          version: analysis.target_schema_version,
        })
      }}
    </v-alert>
    <div
      v-else-if="analysis.target_schema_version !== null"
      class="text-body-medium mb-4"
    >
      {{
        $t('SponsorModelImport.schema.follows', {
          version: analysis.target_schema_version,
        })
      }}
    </div>

    <div
      v-if="analysis.ignored_columns && analysis.ignored_columns.length"
      class="mb-4"
      data-cy="sponsor-model-import-ignored-columns"
    >
      <span class="text-medium-emphasis">
        {{ $t('SponsorModelImport.schema.ignored_columns') }}:
      </span>
      <v-chip
        v-for="column in analysis.ignored_columns"
        :key="`${column.entity}:${column.header}`"
        size="small"
        variant="tonal"
        class="ml-2"
      >
        {{ $t(`SponsorModelImport.entity.${column.entity}`) }}:
        {{ column.header }}
      </v-chip>
    </div>

    <v-form ref="formRef">
      <template v-if="definitions.length">
        <div class="text-body-medium mb-2">
          {{
            $t('SponsorModelImport.schema.undeclared_intro', {
              version: analysis.latest_schema_version,
            })
          }}
        </div>
        <section
          v-for="(section, sectionIndex) in definitionSections"
          :key="section.entity"
          class="mb-6"
          :data-cy="`sponsor-model-import-section-${section.entity}`"
        >
          <v-divider
            v-if="sectionIndex > 0"
            thickness="2"
            class="mt-10 mb-8"
            data-cy="sponsor-model-import-section-divider"
          />
          <h3 class="text-headline-small font-weight-bold text-primary mb-3">
            {{ section.title }}
          </h3>
          <v-card
            v-for="definition in section.definitions"
            :key="`${definition.entity}:${definition.source_field}`"
            variant="outlined"
            class="mb-3 pa-4"
            data-cy="sponsor-model-import-definition"
          >
            <div class="d-flex flex-wrap align-center ga-2 mb-3">
              <span class="font-weight-bold">
                {{ $t('SponsorModelImport.schema.column') }}:
                {{ definition.source_field }}
              </span>
              <template v-if="samplesOf(definition).length">
                <span class="text-medium-emphasis ml-2">
                  {{ $t('SponsorModelImport.schema.samples') }}:
                </span>
                <v-chip
                  v-for="sample in samplesOf(definition)"
                  :key="sample"
                  size="small"
                  variant="tonal"
                >
                  {{ sample }}
                </v-chip>
              </template>
              <v-spacer />
              <v-checkbox
                v-model="definition.ignore"
                :label="$t('SponsorModelImport.schema.ignore')"
                hide-details
                class="flex-grow-0"
                data-cy="definition-ignore"
              />
            </div>
            <div
              v-if="definition.ignore"
              class="text-medium-emphasis text-body-medium"
              data-cy="definition-ignored-note"
            >
              {{ $t('SponsorModelImport.schema.ignored_note') }}
            </div>
            <template v-else>
              <v-row>
                <v-col cols="12" md="4">
                  <v-text-field
                    v-model="definition.api_field"
                    :label="$t('SponsorModelImport.schema.api_field')"
                    :hint="$t('SponsorModelImport.schema.api_field_hint')"
                    :rules="[formRules.required, apiFieldRule]"
                    persistent-hint
                    data-cy="definition-api-field"
                  />
                </v-col>
                <v-col cols="12" md="4">
                  <v-select
                    v-model="definition.type"
                    :label="$t('SponsorModelImport.schema.type')"
                    :items="typeItems"
                    :rules="[formRules.required]"
                    data-cy="definition-type"
                    @update:model-value="definition.default = null"
                  />
                </v-col>
                <v-col cols="12" md="4">
                  <v-select
                    v-if="BOOLEAN_TYPES.includes(definition.type)"
                    v-model="definition.default"
                    :label="$t('SponsorModelImport.schema.default')"
                    :items="booleanItems"
                    clearable
                    data-cy="definition-default"
                  />
                  <v-text-field
                    v-else
                    v-model="definition.default"
                    :label="$t('SponsorModelImport.schema.default')"
                    :type="definition.type === 'date' ? 'date' : 'text'"
                    :disabled="LIST_TYPES.includes(definition.type)"
                    :hint="
                      LIST_TYPES.includes(definition.type)
                        ? $t('SponsorModelImport.schema.default_not_allowed')
                        : ''
                    "
                    :rules="definition.type === 'integer' ? [integerRule] : []"
                    persistent-hint
                    clearable
                    data-cy="definition-default"
                  />
                </v-col>
              </v-row>
              <v-row>
                <v-col cols="12" md="4">
                  <v-checkbox
                    v-model="definition.default_visible"
                    :label="$t('SponsorModelImport.schema.default_visible')"
                    hide-details
                    data-cy="definition-default-visible"
                  />
                </v-col>
                <v-col cols="12" md="4">
                  <v-text-field
                    v-model="definition.order"
                    :label="$t('SponsorModelImport.schema.order')"
                    :hint="$t('SponsorModelImport.schema.order_hint')"
                    persistent-hint
                    type="number"
                    min="0"
                    :rules="[formRules.numeric]"
                    clearable
                    data-cy="definition-order"
                  />
                </v-col>
              </v-row>
            </template>
          </v-card>
          <ImportColumnPreview
            v-if="section.preview"
            :columns="section.preview.columns"
            :hidden="section.preview.hidden"
            :version="analysis.latest_schema_version"
          />
        </section>
        <v-btn
          color="secondary"
          variant="flat"
          class="mb-2"
          :loading="rechecking"
          data-cy="sponsor-model-import-recheck"
          @click="emit('recheck')"
        >
          {{ $t('SponsorModelImport.schema.recheck') }}
        </v-btn>
      </template>
      <div v-else class="text-body-medium">
        {{ $t('SponsorModelImport.schema.no_undeclared') }}
      </div>
    </v-form>

    <h3 class="text-headline-small font-weight-bold text-primary mt-8 mb-3">
      {{ $t('SponsorModelImport.diff.title') }}
    </h3>
    <template v-if="diff">
      <v-alert
        v-if="diff.previous_model_name === null"
        type="info"
        variant="tonal"
        class="mb-4"
        data-cy="sponsor-model-import-first-version"
      >
        {{ $t('SponsorModelImport.diff.first_version') }}
      </v-alert>
      <div v-else class="text-body-medium mb-4">
        {{
          $t('SponsorModelImport.diff.compared_with', {
            name: diff.previous_model_name,
          })
        }}
      </div>

      <div
        v-for="section in sections"
        :key="section.entity"
        class="mb-6"
        :data-cy="`sponsor-model-import-diff-${section.entity}`"
      >
        <div class="font-weight-bold mb-2">{{ section.title }}</div>
        <div
          v-for="group in section.fieldGroups"
          :key="group.label"
          class="d-flex flex-wrap align-center ga-2 mb-2"
        >
          <span class="text-body-medium">{{ group.label }}:</span>
          <v-chip
            v-for="field in group.fields"
            :key="field"
            size="small"
            :color="group.color"
            variant="tonal"
          >
            {{ field }}
          </v-chip>
        </div>
        <v-row class="mb-2">
          <v-col
            v-for="tile in section.tiles"
            :key="tile.category"
            cols="6"
            md="3"
          >
            <v-card
              :color="tile.count ? tile.color : undefined"
              :variant="tile.count ? 'tonal' : 'outlined'"
              :disabled="!tile.count"
              :class="{
                'border-opacity-100 border-md':
                  selected[section.entity] === tile.category,
              }"
              class="pa-3 text-center"
              :data-cy="`diff-tile-${section.entity}-${tile.category}`"
              @click="toggle(section.entity, tile.category)"
            >
              <div class="text-headline-small">{{ tile.count }}</div>
              <div class="text-body-medium">{{ tile.label }}</div>
            </v-card>
          </v-col>
        </v-row>
        <div class="text-body-small text-medium-emphasis mb-2">
          {{
            $t('SponsorModelImport.diff.unchanged_count', {
              count: section.unchangedCount,
            })
          }}
        </div>
        <ImportDiffTable
          v-if="selected[section.entity]"
          :key="`${section.entity}-${selected[section.entity]}`"
          :items="section.itemsOf(selected[section.entity])"
          :entity="section.entity"
          :show-changes="
            ['changed', 'reordered'].includes(selected[section.entity])
          "
          :table-id="`${section.entity}-${selected[section.entity]}`"
        />
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, inject, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import ImportColumnPreview from './ImportColumnPreview.vue'
import ImportDiffTable from './ImportDiffTable.vue'
import { previewDefaultColumns } from '@/utils/sponsorModelColumns'
import { useSponsorModelSchemasStore } from '@/stores/sponsor-model-schemas'

const props = defineProps({
  // SponsorModelImportAnalysis
  analysis: {
    type: Object,
    required: true,
  },
  // Whether the analysis still matches the inputs on screen.
  current: {
    type: Boolean,
    default: true,
  },
  // The API refused the import because the analysis was out of date.
  stale: {
    type: Boolean,
    default: false,
  },
  rechecking: {
    type: Boolean,
    default: false,
  },
})
// One definition per undeclared column; edited in place.
const definitions = defineModel('definitions', {
  type: Array,
  default: () => [],
})
const emit = defineEmits(['recheck'])

const formRules = inject('formRules')
const { t, te } = useI18n()
const schemasStore = useSponsorModelSchemasStore()

const BOOLEAN_TYPES = ['boolean', 'reverse_boolean']
const LIST_TYPES = ['list_space_separated', 'list_comma_separated']
const TYPES = [
  'string',
  'boolean',
  'reverse_boolean',
  'integer',
  'date',
  ...LIST_TYPES,
]
const API_FIELD_PATTERN = /^[a-z][a-z0-9_]*$/
const INTEGER_PATTERN = /^-?\d+$/

const formRef = ref()
// Category open per entity: 'new' | 'changed' | 'removed' | 'reordered'.
const selected = reactive({ dataset: null, dataset_variable: null })

const diff = computed(() => props.analysis.diff)

// The schema the columns are checked against, for the table column preview.
const latestSchema = ref(null)
watch(
  () => [props.analysis.latest_schema_version, props.analysis.library_name],
  async ([version, library]) => {
    latestSchema.value = null
    if (version === null || version === undefined) return
    try {
      latestSchema.value = await schemasStore.fetchSchema(version, library)
    } catch {
      // Reported by the request interceptor; the review works without a preview.
    }
  },
  { immediate: true }
)

const definitionSections = computed(() =>
  [
    ['dataset', t('SponsorModelImport.schema.dataset_columns')],
    ['dataset_variable', t('SponsorModelImport.schema.variable_columns')],
  ]
    .map(([entity, title]) => {
      const entityDefinitions = definitions.value.filter(
        (definition) => definition.entity === entity
      )
      return {
        entity,
        title,
        definitions: entityDefinitions,
        preview: latestSchema.value
          ? previewDefaultColumns(
              latestSchema.value,
              entity,
              entityDefinitions,
              {
                t,
                te,
              }
            )
          : null,
      }
    })
    .filter((section) => section.definitions.length)
)

const typeItems = TYPES.map((type) => ({
  title: t(`SponsorModelImport.types.${type}`),
  value: type,
}))
const booleanItems = [
  { title: t('_global.yes'), value: true },
  { title: t('_global.no'), value: false },
]

const CATEGORIES = [
  { category: 'new', color: 'success' },
  { category: 'changed', color: 'warning' },
  { category: 'removed', color: 'error' },
  { category: 'reordered', color: 'info' },
]

const sections = computed(() => {
  if (!diff.value) return []
  return [
    ['dataset', 'datasets', t('SponsorModelImport.datasets')],
    [
      'dataset_variable',
      'dataset_variables',
      t('SponsorModelImport.variables'),
    ],
  ].map(([entity, key, title]) => {
    const entityDiff = diff.value[key]
    return {
      entity,
      title,
      unchangedCount: entityDiff.unchanged_count,
      tiles: CATEGORIES.map(({ category, color }) => ({
        category,
        color,
        count: entityDiff[`${category}_count`],
        label: t(`SponsorModelImport.diff.${category}`),
      })),
      fieldGroups: [
        {
          label: t('SponsorModelImport.diff.added_fields'),
          fields: entityDiff.added_fields,
          color: 'success',
        },
        {
          label: t('SponsorModelImport.diff.removed_fields'),
          fields: entityDiff.removed_fields,
          color: 'error',
        },
      ].filter((group) => group.fields.length),
      itemsOf: (category) => entityDiff[`${category}_items`],
    }
  })
})

function toggle(entity, category) {
  selected[entity] = selected[entity] === category ? null : category
}

// Issues are shown under the file they come from; the ones tied to neither
// (model name, schema, library...) come first as "General".
function groupIssues(issues) {
  const named = [
    ['dataset', t('SponsorModelImport.datasets')],
    ['dataset_variable', t('SponsorModelImport.variables')],
  ]
  const namedEntities = named.map(([entity]) => entity)
  return [
    [
      'general',
      t('SponsorModelImport.issues_general'),
      issues.filter((issue) => !namedEntities.includes(issue.entity)),
    ],
    ...named.map(([entity, title]) => [
      entity,
      title,
      issues.filter((issue) => issue.entity === entity),
    ]),
  ]
    .map(([key, title, groupIssues]) => ({ key, title, issues: groupIssues }))
    .filter((group) => group.issues.length)
}

const errorGroups = computed(() => groupIssues(props.analysis.errors))
const warningGroups = computed(() => groupIssues(props.analysis.warnings))

// A lone "General" group needs no heading.
function showGroupTitle(groups, group) {
  return groups.length > 1 || group.key !== 'general'
}

function issueText(issue) {
  const where = []
  if (issue.row !== null && issue.row !== undefined) {
    where.push(t('SponsorModelImport.issue_row', { row: issue.row }))
  }
  if (issue.column) {
    where.push(t('SponsorModelImport.issue_column', { column: issue.column }))
  }
  return where.length ? `${where.join(', ')}: ${issue.message}` : issue.message
}

function samplesOf(definition) {
  const column = props.analysis.undeclared_columns.find(
    (item) =>
      item.entity === definition.entity &&
      item.header === definition.source_field
  )
  return column ? column.samples : []
}

function apiFieldRule(value) {
  return (
    !value ||
    API_FIELD_PATTERN.test(value) ||
    t('SponsorModelImport.schema.invalid_api_field')
  )
}

function integerRule(value) {
  return (
    value === null ||
    value === undefined ||
    value === '' ||
    INTEGER_PATTERN.test(String(value)) ||
    t('SponsorModelImport.schema.invalid_integer')
  )
}

defineExpose({ formRef })
</script>
