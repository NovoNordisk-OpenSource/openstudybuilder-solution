<template>
  <div class="px-4">
    <div class="page-title d-flex align-center">
      {{ $t('FootnotesView.title') }}
      <HelpButton :help-text="$t('_help.FootnotesTable.general')" />
    </div>
    <NavigationTabs v-if="tabs.length" :tabs="tabs" :persist="false">
      <template #default="{ tabKeys }">
        <v-window-item
          v-for="type in footnoteTypes"
          :key="type.term_uid"
          :value="type.sponsor_preferred_name"
        >
          <FootnoteTable
            :key="tabKeys[type.sponsor_preferred_name]"
            :footnote-type="type"
          />
        </v-window-item>
      </template>
    </NavigationTabs>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import FootnoteTable from '@/components/library/FootnoteTable.vue'
import HelpButton from '@/components/tools/HelpButton.vue'
import NavigationTabs from '@/components/tools/NavigationTabs.vue'
import terms from '@/api/controlledTerminology/terms'

const footnoteTypes = ref([])
const tabs = computed(() =>
  footnoteTypes.value.map((type) => ({
    tab: type.sponsor_preferred_name,
    name: type.sponsor_preferred_name,
  }))
)

onMounted(() => {
  terms.getTermsByCodelist('footnoteTypes').then((resp) => {
    footnoteTypes.value = resp.data.items
  })
})
</script>
