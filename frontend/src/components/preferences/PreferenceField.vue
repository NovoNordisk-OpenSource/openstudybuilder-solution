<template>
  <div>
    <!-- Integer field -->
    <v-text-field
      v-if="metadata.type === 'integer'"
      :model-value="value"
      :label="metadata.label"
      type="number"
      :rules="integerRules"
      hide-details="auto"
      @update:model-value="
        (val) => {
          const n = parseInt(val, 10)
          if (!isNaN(n)) $emit('update:value', n)
        }
      "
    />

    <!-- Boolean field -->
    <v-switch
      v-else-if="metadata.type === 'boolean'"
      :model-value="value"
      :label="metadata.label"
      hide-details
      @update:model-value="(val) => $emit('update:value', val)"
    />

    <!-- Theme field -->
    <v-select
      v-else-if="preferenceKey === 'theme'"
      :model-value="value"
      :label="metadata.label"
      :items="themeItems"
      item-title="title"
      item-value="value"
      hide-details="auto"
      @update:model-value="(val) => $emit('update:value', val)"
    />

    <!-- Default search mode field -->
    <v-select
      v-else-if="preferenceKey === 'default_search_mode'"
      :model-value="value"
      :label="metadata.label"
      :items="searchModeItems"
      item-title="title"
      item-value="value"
      hide-details="auto"
      data-cy="default-search-mode"
      @update:model-value="(val) => $emit('update:value', val)"
    />

    <!-- Enum field -->
    <v-select
      v-else-if="metadata.type === 'enum'"
      :model-value="value"
      :label="metadata.label"
      :items="enumItems"
      item-title="title"
      item-value="value"
      hide-details="auto"
      @update:model-value="(val) => $emit('update:value', val)"
    />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { APP_THEMES, THEME_NAMES } from '@/plugins/vuetify'
import { useFeatureFlagsStore } from '@/stores/feature-flags'

const { t } = useI18n()
const featureFlagsStore = useFeatureFlagsStore()

const props = defineProps({
  preferenceKey: {
    type: String,
    required: true,
  },
  value: {
    type: [String, Number, Boolean],
    required: true,
  },
  metadata: {
    type: Object,
    required: true,
  },
})

defineEmits(['update:value'])

const themeItems = computed(() => {
  return THEME_NAMES.map((name) => ({
    value: name,
    title: APP_THEMES[name].title,
  }))
})

// Semantic search is only offered when its feature flag is on, unless it is the current value
const searchModeItems = computed(() =>
  (props.metadata.allowed_values || [])
    .filter(
      (mode) =>
        mode !== 'semantic' ||
        props.value === 'semantic' ||
        featureFlagsStore.getFeatureFlag('semantic_search')
    )
    .map((mode) => ({ value: mode, title: t(`SearchField.mode_${mode}`) }))
)

// Show each language in its own name ("English", "Français") rather than its code
function languageName(code) {
  try {
    const name = new Intl.DisplayNames([code], { type: 'language' }).of(code)
    return name.charAt(0).toLocaleUpperCase(code) + name.slice(1)
  } catch {
    return code
  }
}

const enumItems = computed(() => {
  return (props.metadata.allowed_values || []).map((value) => ({
    value,
    title: props.preferenceKey === 'language' ? languageName(value) : value,
  }))
})

const integerRules = computed(() => {
  const rules = []
  if (props.metadata.min !== undefined) {
    rules.push(
      (v) =>
        v >= props.metadata.min ||
        t('PreferenceField.min_error', { min: props.metadata.min })
    )
  }
  if (props.metadata.max !== undefined) {
    rules.push(
      (v) =>
        v <= props.metadata.max ||
        t('PreferenceField.max_error', { max: props.metadata.max })
    )
  }
  return rules
})
</script>
