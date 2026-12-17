<template>
  <div class="px-4">
    <div class="page-title d-flex align-center">
      {{ $t('Sidebar.study.study_criteria') }} ({{
        studiesGeneralStore.studyId
      }})
      <HelpButtonWithPanels :items="helpItems" />
    </div>
    <NavigationTabs v-if="tabs.length" :tabs="tabs">
      <template #default="{ tabKeys }">
        <v-window-item
          v-for="type in criteriaTypes"
          :key="type.term_uid"
          :value="type.sponsor_preferred_name"
        >
          <EligibilityCriteriaTable
            :key="`${type.sponsor_preferred_name}-${tabKeys[type.sponsor_preferred_name]}`"
            :criteria-type="type"
          />
        </v-window-item>
      </template>
    </NavigationTabs>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import EligibilityCriteriaTable from '@/components/studies/EligibilityCriteriaTable.vue'
import HelpButtonWithPanels from '@/components/tools/HelpButtonWithPanels.vue'
import NavigationTabs from '@/components/tools/NavigationTabs.vue'
import terms from '@/api/controlledTerminology/terms'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const studiesGeneralStore = useStudiesGeneralStore()

const criteriaTypes = ref([])
const tabs = computed(() =>
  criteriaTypes.value.map((type) => ({
    tab: type.sponsor_preferred_name,
    name: type.sponsor_preferred_name,
  }))
)

const helpItems = [
  'StudyCriteriaTable.general',
  'StudyCriteriaTable.study_criteria',
]

onMounted(() => {
  terms.getTermsByCodelist('criteriaTypes').then((resp) => {
    criteriaTypes.value = resp.data.items
  })
})
</script>

<style scoped>
:deep(.v-window) {
  min-height: 50vh;
}
</style>
