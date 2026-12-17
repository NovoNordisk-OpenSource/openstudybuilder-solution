<template>
  <div data-cy="standards-import-resolution-rules">
    <div class="text-h6">
      {{ $t('StandardsImportConfig.rules_title') }}
    </div>
    <div class="text-body-2 text-medium-emphasis mt-1">
      {{ $t('StandardsImportConfig.rules_help') }}
    </div>

    <!-- Filtering is the API's: each change asks again, and what there is to choose
         from (`types`, `strategies`, `scopes`) comes with the answer. -->
    <div class="d-flex flex-wrap ga-4 mt-4">
      <v-text-field
        v-model="search"
        :label="$t('_global.search')"
        prepend-inner-icon="mdi-magnify"
        clearable
        hide-details
        class="rules-search"
        data-cy="standards-import-rules-search"
      />
      <v-select
        v-model="filters.inconsistency_type"
        :items="overview.types"
        item-title="label"
        item-value="value"
        :label="$t('StandardsImportConfig.rules_filter_type')"
        clearable
        hide-details
        class="rules-filter"
      />
      <v-select
        v-model="filters.strategy"
        :items="overview.strategies"
        item-title="label"
        item-value="value"
        :label="$t('StandardsImportConfig.rules_filter_strategy')"
        clearable
        hide-details
        class="rules-filter"
      />
      <v-select
        v-model="filters.scope"
        :items="overview.scopes"
        item-title="label"
        item-value="value"
        :label="$t('StandardsImportConfig.rules_filter_scope')"
        clearable
        hide-details
        class="rules-filter"
      />
      <v-select
        v-model="filters.state"
        :items="stateItems"
        :label="$t('StandardsImportConfig.rules_filter_state')"
        clearable
        hide-details
        class="rules-filter"
        data-cy="standards-import-rules-state"
      />
    </div>
    <div class="text-caption text-medium-emphasis mt-2">
      {{
        $t('StandardsImportConfig.rules_count', {
          shown: overview.total,
          all: overview.all_total,
        })
      }}
    </div>

    <v-data-table
      :headers="headers"
      :items="overview.items"
      :loading="loading"
      :items-per-page="25"
      item-value="uid"
      class="mt-2 rules-table"
      data-cy="standards-import-rules-table"
    >
      <template #[`item.enabled`]="{ item }">
        <v-switch
          :model-value="item.enabled"
          :disabled="!item.editable_fields.includes('enabled')"
          color="primary"
          hide-details
          density="compact"
          :data-cy="`standards-import-rule-enabled-${item.uid}`"
          @update:model-value="(value) => toggleEnabled(item, value)"
        />
      </template>
      <template #[`item.note`]="{ item }">
        <div>{{ item.note }}</div>
        <div class="text-caption text-medium-emphasis">{{ item.uid }}</div>
      </template>
      <template #[`item.applies_to`]="{ item }">
        <div>{{ item.applies_to }}</div>
        <div
          v-if="item.condition"
          class="text-caption text-medium-emphasis font-italic"
        >
          {{ item.condition }}
        </div>
      </template>
      <template #[`item.action`]="{ item }">
        <div class="font-weight-medium">{{ item.action }}</div>
        <div
          v-for="line in item.action_details"
          :key="line"
          class="text-caption text-medium-emphasis rules-detail"
        >
          {{ line }}
        </div>
      </template>
      <template #[`item.applied_count`]="{ item }">
        <template v-if="item.applied_count">
          <div>{{ item.applied_count }}</div>
          <div class="text-caption text-medium-emphasis">
            {{ $filters.date(item.last_applied_at) }}
          </div>
        </template>
        <span v-else class="text-medium-emphasis">
          {{ $t('StandardsImportConfig.rules_never_applied') }}
        </span>
      </template>
      <template #[`item.author_id`]="{ item }">
        <div>{{ item.author_id }}</div>
        <div class="text-caption text-medium-emphasis">
          {{ $filters.date(item.created_at) }}
        </div>
        <div
          v-if="item.updated_by"
          class="text-caption text-medium-emphasis font-italic"
        >
          {{
            $t('StandardsImportConfig.rules_edited_by', {
              user: item.updated_by,
              date: $filters.date(item.updated_at),
            })
          }}
        </div>
      </template>
      <template #[`item.actions`]="{ item }">
        <div class="d-flex justify-end text-no-wrap">
          <v-btn
            icon="mdi-pencil-outline"
            variant="text"
            size="small"
            :aria-label="$t('_global.edit')"
            :data-cy="`standards-import-rule-edit-${item.uid}`"
            @click="editing = item"
          />
          <v-btn
            icon="mdi-delete-outline"
            variant="text"
            size="small"
            :aria-label="$t('_global.delete')"
            :data-cy="`standards-import-rule-delete-${item.uid}`"
            @click="remove(item)"
          />
        </div>
      </template>
    </v-data-table>

    <ResolutionRuleEditDialog
      :open="!!editing"
      :rule="editing"
      @close="editing = null"
      @saved="load"
    />
    <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
  </div>
</template>

<script setup>
import { inject, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import ResolutionRuleEditDialog from './ResolutionRuleEditDialog.vue'
import resolutionRulesApi from '@/api/standardsImport/resolutionRules'

const { t } = useI18n()
const notificationHub = inject('notificationHub')

const EMPTY_OVERVIEW = {
  items: [],
  total: 0,
  all_total: 0,
  types: [],
  strategies: [],
  scopes: [],
}

const overview = ref(EMPTY_OVERVIEW)
const loading = ref(false)
const search = ref('')
const filters = reactive({
  inconsistency_type: null,
  strategy: null,
  scope: null,
  state: null,
})
const editing = ref(null)
const confirm = ref()

const stateItems = ['ENABLED', 'DISABLED', 'NEVER_APPLIED'].map((value) => ({
  value,
  title: t(`StandardsImportConfig.rules_state_${value.toLowerCase()}`),
}))

const headers = [
  { key: 'enabled', title: '', sortable: false, width: '60px' },
  {
    key: 'note',
    title: t('StandardsImportConfig.rules_col_rule'),
    sortable: false,
  },
  {
    key: 'applies_to',
    title: t('StandardsImportConfig.rules_col_applies_to'),
    sortable: false,
  },
  {
    key: 'action',
    title: t('StandardsImportConfig.rules_col_action'),
    sortable: false,
  },
  {
    key: 'priority',
    title: t('StandardsImportConfig.rules_col_priority'),
    sortable: false,
  },
  {
    key: 'applied_count',
    title: t('StandardsImportConfig.rules_col_applied'),
    sortable: false,
  },
  {
    key: 'author_id',
    title: t('StandardsImportConfig.rules_col_created_by'),
    sortable: false,
  },
  { key: 'actions', title: '', sortable: false },
]

function load() {
  loading.value = true
  const params = Object.fromEntries(
    Object.entries({ ...filters, search: search.value }).filter(
      ([, value]) => value
    )
  )
  return resolutionRulesApi
    .getOverview(params)
    .then((response) => {
      overview.value = response.data
    })
    .finally(() => {
      loading.value = false
    })
}

function toggleEnabled(item, enabled) {
  // The API's answer is what the switch shows: reloading also puts it back if refused.
  return resolutionRulesApi
    .update(item.uid, { enabled })
    .then(() => {
      notificationHub.add({
        type: 'success',
        msg: t('StandardsImportConfig.rule_update_success'),
      })
    })
    .finally(load)
}

async function remove(item) {
  const message = t('StandardsImportConfig.rule_confirm_delete', {
    rule: item.note || item.uid,
  })
  if (await confirm.value.open(message, { type: 'warning' })) {
    await resolutionRulesApi.delete(item.uid)
    notificationHub.add({
      type: 'success',
      msg: t('StandardsImportConfig.rule_delete_success'),
    })
    load()
  }
}

let searchTimer
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(load, 300)
})
watch(filters, load)
onMounted(load)
</script>

<style scoped>
.rules-search {
  min-width: 260px;
  max-width: 320px;
}
.rules-filter {
  min-width: 200px;
  max-width: 240px;
}
.rules-detail {
  font-family: monospace;
  white-space: pre-wrap;
}
.rules-table :deep(td) {
  vertical-align: top;
  padding-top: 8px;
  padding-bottom: 8px;
}
</style>
