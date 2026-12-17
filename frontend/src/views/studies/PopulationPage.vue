<template>
  <div class="px-4">
    <div class="page-title d-flex align-center">
      {{ $t('StudyPopulationView.title') }} ({{ studiesGeneralStore.studyId }})
      <HelpButton :help-text="$t('_help.StudyPopulationTable.general')" />
    </div>
    <NavigationTabs :tabs="tabs" :persist="false">
      <template #default="{ tabKeys }">
        <v-window-item
          :key="`general-${tabKeys['general-population-attributes']}`"
          value="general-population-attributes"
        >
          <StudyPopulationSummary />
        </v-window-item>
        <v-window-item
          :key="`design-${tabKeys['study-design-population']}`"
          value="study-design-population"
        >
          <StudyDesignPopulationTable />
        </v-window-item>
      </template>
    </NavigationTabs>
  </div>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import StudyPopulationSummary from '@/components/studies/StudyPopulationSummary.vue'
import StudyDesignPopulationTable from '@/components/studies/StudyDesignPopulationTable.vue'
import HelpButton from '@/components/tools/HelpButton.vue'
import NavigationTabs from '@/components/tools/NavigationTabs.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'

const { t } = useI18n()
const studiesGeneralStore = useStudiesGeneralStore()

const tabs = [
  {
    tab: 'general-population-attributes',
    name: t('StudyPopulationView.tab_general'),
  },
  {
    tab: 'study-design-population',
    name: t('StudyPopulationView.tab_design_population'),
  },
]
</script>

<style scoped>
:deep(.v-window) {
  min-height: 50vh;
}
</style>
