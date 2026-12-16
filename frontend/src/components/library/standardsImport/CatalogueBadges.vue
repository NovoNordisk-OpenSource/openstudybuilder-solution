<template>
  <div v-if="uniqueCatalogues.length" class="d-flex flex-wrap ga-1 py-1">
    <v-chip
      v-for="catalogue in uniqueCatalogues"
      :key="catalogue"
      size="small"
      variant="tonal"
      label
    >
      {{ catalogue }}
    </v-chip>
  </div>
  <span v-else>-</span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  catalogues: {
    type: Array,
    default: () => [],
  },
})

const uniqueCatalogues = computed(() => [...new Set(props.catalogues || [])])
</script>
