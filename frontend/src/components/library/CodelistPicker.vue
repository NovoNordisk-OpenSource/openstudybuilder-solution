<template>
  <div data-cy="codelist-picker">
    <div class="dialog-title mb-2">{{ pickerTitle }}</div>
    <div class="d-flex align-center flex-wrap">
      <v-radio-group v-model="searchMode" inline hide-details class="mr-6">
        <v-radio
          value="codelist"
          :label="$t('CodelistPicker.search_codelists')"
        />
        <v-radio value="term" :label="$t('CodelistPicker.search_terms')" />
      </v-radio-group>
      <v-switch
        v-model="onlyOrdinal"
        :label="$t('CodelistPicker.ordinal_codelists')"
        class="mr-4"
        hide-details
      />
      <v-switch
        v-model="onlyResponse"
        :label="$t('CodelistPicker.response_codelists')"
        hide-details
      />
    </div>
    <div
      v-if="searchMode === 'term'"
      class="text-body-medium text-medium-emphasis mb-2"
    >
      {{ $t('CodelistPicker.term_mode_hint') }}
    </div>
    <CodelistPickerCodelists
      v-if="searchMode === 'codelist'"
      v-model="selected"
      :only-ordinal="onlyOrdinal"
      :only-response="onlyResponse"
    />
    <CodelistPickerTerms
      v-else
      v-model="selected"
      :only-ordinal="onlyOrdinal"
      :only-response="onlyResponse"
    />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import CodelistPickerCodelists from '@/components/library/CodelistPickerCodelists.vue'
import CodelistPickerTerms from '@/components/library/CodelistPickerTerms.vue'

const props = defineProps({
  onlyResponseByDefault: {
    type: Boolean,
    default: false,
  },
})

// The codelist picked: { codelist_uid, sponsor_preferred_name, submission_value, library_name }
const selected = defineModel({ type: Object, default: null })

const { t } = useI18n()

const searchMode = ref('codelist')
const onlyOrdinal = ref(false)
const onlyResponse = ref(props.onlyResponseByDefault)

const pickerTitle = computed(() =>
  searchMode.value === 'codelist'
    ? t('CodelistPicker.select_codelist')
    : t('CodelistPicker.select_codelist_from_term')
)
</script>
