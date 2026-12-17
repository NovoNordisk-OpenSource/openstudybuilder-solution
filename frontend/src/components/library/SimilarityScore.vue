<template>
  <span class="d-inline-flex" data-cy="similarity-score">
    <v-icon
      :icon="level.icon"
      :color="level.color"
      :aria-label="$t(level.label)"
    />
    <v-tooltip activator="parent" location="top">
      {{ $t(level.label) }}
    </v-tooltip>
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  score: {
    type: Number,
    required: true,
  },
})

// Cosine similarity between the search text and the codelist name. Levels are
// based on the rounded percentage, so that 89.6% is not shown as a blue 90%.
// The icon shape backs up the color for users who cannot tell them apart.
const VERY_GOOD_MATCH_PERCENT = 90
const FAIR_MATCH_PERCENT = 80
const UNCERTAIN_MATCH_PERCENT = 70

const level = computed(() => {
  const percent = Math.round(props.score * 100)
  if (percent >= VERY_GOOD_MATCH_PERCENT) {
    return {
      color: 'success',
      icon: 'mdi-check-circle',
      label: 'SimilarityScore.very_good',
    }
  }
  if (percent >= FAIR_MATCH_PERCENT) {
    return {
      color: 'info',
      icon: 'mdi-check-circle-outline',
      label: 'SimilarityScore.fair',
    }
  }
  if (percent >= UNCERTAIN_MATCH_PERCENT) {
    return {
      color: 'warning',
      icon: 'mdi-help-circle-outline',
      label: 'SimilarityScore.uncertain',
    }
  }
  return {
    color: 'error',
    icon: 'mdi-alert-circle-outline',
    label: 'SimilarityScore.unlikely',
  }
})
</script>
