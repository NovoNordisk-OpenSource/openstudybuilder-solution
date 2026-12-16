<template>
  <v-chip
    v-if="label"
    size="x-small"
    label
    variant="tonal"
    color="primary"
    class="ml-1"
    :title="title"
  >
    {{ label }}
  </v-chip>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { getSdtmigVersionLabel } from '@/utils/activityItemCtTerms'

// Badge showing the SDTMIG version range of an activity item CT term mapping.
// Renders nothing for mappings without version information.
const props = defineProps({
  term: {
    type: Object,
    default: null,
  },
})

const { t } = useI18n()

const label = computed(() => getSdtmigVersionLabel(props.term, t))

const title = computed(() => {
  if (props.term?.from_sdtmig_version) {
    return t('SdtmigVersionChip.from_title', {
      version: props.term.from_sdtmig_version,
    })
  }
  if (props.term?.to_sdtmig_version) {
    return t('SdtmigVersionChip.until_title', {
      version: props.term.to_sdtmig_version,
    })
  }
  return ''
})
</script>
