<template>
  <div class="px-4">
    <div class="page-title d-flex align-center">
      {{ $t('CriteriaView.title') }}
      <HelpButton :help-text="$t('_help.ObjectivesTable.general')" />
    </div>
    <NavigationTabs v-if="tabs.length" :tabs="tabs">
      <template #default="{ tabKeys }">
        <v-window-item
          v-for="type in criteriaTypes"
          :key="type.term_uid"
          :value="type.sponsor_preferred_name"
        >
          <CriteriaTable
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
import CriteriaTable from '@/components/library/CriteriaTable.vue'
import HelpButton from '@/components/tools/HelpButton.vue'
import NavigationTabs from '@/components/tools/NavigationTabs.vue'
import terms from '@/api/controlledTerminology/terms'

const criteriaTypes = ref([])
const tabs = computed(() =>
  criteriaTypes.value.map((type) => ({
    tab: type.sponsor_preferred_name,
    name: type.name.sponsor_preferred_name,
  }))
)

onMounted(() => {
  terms.getTermsByCodelist('criteriaTypes').then((resp) => {
    criteriaTypes.value = resp.data.items
  })
})
</script>
