<template>
  <div class="section-header mb-1">
    <h3 class="text-headline-small font-weight-bold text-primary">
      {{ $t('ActivityInstanceOverview.summary_title') }}
    </h3>
  </div>
  <v-row class="mb-4">
    <v-col cols="12" md="6">
      <v-card color="white" class="summary-card" elevation="1">
        <v-card-title class="text-title-large font-weight-bold text-primary">
          {{ $t('ActivityInstanceOverview.attributes') }}
        </v-card-title>
        <v-list density="compact" bg-color="white">
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.version')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">{{
                activityInstance?.version || '-'
              }}</span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.status')
            }}</v-list-item-title>
            <template #append>
              <StatusChip
                v-if="activityInstance?.status"
                :status="activityInstance.status"
              />
              <span v-else>-</span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('ActivityInstanceOverview.instance_type')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">{{
                activityInstance?.is_derived
                  ? $t('ActivityInstanceOverview.derived')
                  : $t('ActivityInstanceOverview.collected')
              }}</span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.start_date')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">
                {{
                  activityInstance?.start_date
                    ? $filters.date(activityInstance.start_date)
                    : '-'
                }}
              </span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.end_date')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">
                {{
                  activityInstance?.end_date
                    ? $filters.date(activityInstance.end_date)
                    : '-'
                }}
              </span>
            </template>
          </v-list-item>
        </v-list>
      </v-card>
    </v-col>
    <v-col cols="12" md="6">
      <v-card color="white" class="summary-card" elevation="1">
        <v-card-title class="text-title-large font-weight-bold text-primary">
          {{ $t('ActivityInstanceOverview.groupings') }}
        </v-card-title>
        <v-list density="compact" bg-color="white">
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.version')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">{{
                groupingsVersion || '-'
              }}</span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.status')
            }}</v-list-item-title>
            <template #append>
              <StatusChip
                v-if="groupingsData?.status"
                :status="groupingsData.status"
              />
              <span v-else>-</span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.start_date')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">
                {{
                  groupingsData?.start_date
                    ? $filters.date(groupingsData.start_date)
                    : '-'
                }}
              </span>
            </template>
          </v-list-item>
          <v-list-item class="summary-label">
            <v-list-item-title class="text-label-large">{{
              $t('_global.end_date')
            }}</v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold">
                {{
                  groupingsData?.end_date
                    ? $filters.date(groupingsData.end_date)
                    : '-'
                }}
              </span>
            </template>
          </v-list-item>
        </v-list>
      </v-card>
    </v-col>
  </v-row>
  <v-row v-if="activityInstance?.is_derived" class="mb-4">
    <v-col cols="12" md="6">
      <v-card color="white" class="summary-card" elevation="1">
        <v-card-title class="text-title-large font-weight-bold text-primary">
          {{ $t('ActivityInstanceOverview.derivation_details') }}
        </v-card-title>
        <v-list density="compact" bg-color="white">
          <v-list-item
            v-for="field in derivationFields"
            :key="field.key"
            class="summary-label"
          >
            <v-list-item-title class="text-label-large">{{
              field.label
            }}</v-list-item-title>
            <!-- Free text can be long: shown under its label instead of beside it -->
            <div
              v-if="field.key === 'derivation_specification'"
              class="summary-value text-body-large font-weight-bold derivation-text"
            >
              {{ field.value }}
            </div>
            <template v-if="field.key !== 'derivation_specification'" #append>
              <span class="summary-value text-body-large font-weight-bold">{{
                field.value
              }}</span>
            </template>
          </v-list-item>
        </v-list>
      </v-card>
    </v-col>
    <v-col cols="12" md="6">
      <v-card color="white" class="summary-card" elevation="1">
        <v-card-title class="text-title-large font-weight-bold text-primary">
          {{ $t('ActivityInstanceOverview.derived_from') }}
          ({{ activityInstance.derived_from?.length || 0 }})
        </v-card-title>
        <v-list density="compact" bg-color="white">
          <v-list-item
            v-for="source in activityInstance.derived_from"
            :key="source.uid"
            class="summary-label"
          >
            <v-list-item-title class="text-label-large">
              <router-link
                :to="{
                  name: 'ActivityInstanceOverview',
                  params: { id: source.uid },
                }"
              >
                {{ source.name || source.uid }}
              </router-link>
            </v-list-item-title>
            <template #append>
              <span class="summary-value text-body-large font-weight-bold mr-2"
                >{{ $t('_global.version') }} {{ source.version }}</span
              >
              <StatusChip v-if="source.status" :status="source.status" />
            </template>
          </v-list-item>
          <v-list-item
            v-if="!activityInstance.derived_from?.length"
            class="summary-label"
          >
            <v-list-item-title class="text-label-large">-</v-list-item-title>
          </v-list-item>
        </v-list>
      </v-card>
    </v-col>
  </v-row>
</template>

<script setup>
import { computed, getCurrentInstance } from 'vue'
import { useI18n } from 'vue-i18n'
import StatusChip from '@/components/tools/StatusChip.vue'

const props = defineProps({
  activityInstance: {
    type: Object,
    default: () => ({}),
  },
  groupingsVersion: {
    type: [String, Number],
    default: null,
  },
  groupingsData: {
    type: Object,
    default: () => ({}),
  },
})

const $filters =
  getCurrentInstance().appContext.config.globalProperties.$filters

const { t } = useI18n()

const derivationFields = computed(() =>
  [
    'derivation_data_model_catalogue',
    'adam_param',
    'default_number_of_decimals',
    'conv_unit_topic_code',
    'adam_conv_unit_param_code',
    'adam_conv_unit_param',
    'derivation_specification',
  ]
    .map((key) => ({
      key,
      label: t(`ActivityInstanceOverview.${key}`),
      value: props.activityInstance?.[key],
    }))
    // 0 decimals is a real value, only null/empty fields are hidden
    .filter(
      (field) =>
        field.value !== null && field.value !== undefined && field.value !== ''
    )
)
</script>

<style scoped>
.summary-card.v-card.v-card {
  background-color: white !important;
  box-shadow:
    0 2px 1px -1px rgba(0, 0, 0, 0.2),
    0 1px 1px 0 rgba(0, 0, 0, 0.14),
    0 1px 3px 0 rgba(0, 0, 0, 0.12) !important;
}

.summary-label {
  color: var(--semantic-system-brand, #001965);
  margin-bottom: 4px;
  text-transform: none;
}

.summary-value {
  color: var(--semantic-system-brand, #001965);
}

.derivation-text {
  white-space: pre-line;
}
</style>
