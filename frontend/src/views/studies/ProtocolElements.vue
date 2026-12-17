<template>
  <div class="px-4">
    <div class="page-title d-flex align-center">
      {{ $t('StudyProtocolElementsView.title') }} ({{
        studiesGeneralStore.studyId
      }})
      <HelpButton :help-text="$t('_help.ProtocolElementsTable.general')" />
      <v-spacer />
      <v-btn
        v-if="currentTab === 'tab-1'"
        class="ml-2"
        icon
        size="small"
        variant="outlined"
        color="nnBaseBlue"
        :disabled="lockSettings"
        :loading="soaContentLoadingStore.loading"
        @click="openSoaSettings"
      >
        <v-icon left>mdi-cog-outline</v-icon>
        <v-tooltip activator="parent" location="top">
          {{ $t('ProtocolFlowchart.soa_settings') }}
        </v-tooltip>
      </v-btn>
    </div>
    <NavigationTabs v-if="ready" :tabs="tabs" @tab-changed="onTabChanged">
      <template #default="{ tabKeys }">
        <v-window-item value="tab-0">
          <ProtocolTitlePage :key="`tab-0-${tabKeys['tab-0']}`" />
        </v-window-item>
        <v-window-item value="tab-1">
          <ProtocolFlowchart
            :key="`tab-1-${tabKeys['tab-1']}`"
            :study-visits="studyVisits"
            :update="updateFlowchart"
          />
        </v-window-item>
        <v-window-item value="tab-2">
          <ProtocolElementsObjectiveTable
            :key="`tab-2-${tabKeys['tab-2']}`"
            :study-uid="selectedStudy.uid"
            :update="updateObjectives"
          />
        </v-window-item>
        <v-window-item value="tab-3">
          <ProtocolElementsStudyDesign
            :key="`tab-3-${tabKeys['tab-3']}`"
            :study-uid="selectedStudy.uid"
            :update="updateDesign"
          />
        </v-window-item>
        <v-window-item value="tab-4">
          <ProtocolElementsStudyPopulationSummary
            :key="`tab-4-${tabKeys['tab-4']}`"
          />
        </v-window-item>
        <v-window-item value="tab-5">
          <ProtocolElementsStudyInterventions
            :key="`tab-5-${tabKeys['tab-5']}`"
            :study-uid="selectedStudy.uid"
            :update="updateInterventions"
          />
        </v-window-item>
        <v-window-item value="tab-6">
          <ProtocolElementsProceduresAndActivities
            :key="`tab-6-${tabKeys['tab-6']}`"
          />
        </v-window-item>
      </template>
    </NavigationTabs>
    <v-dialog v-model="showSoaSettings" max-width="800px">
      <SoaSettingsForm @close="closeSoaSettings" />
    </v-dialog>
  </div>
</template>

<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import ProtocolElementsObjectiveTable from '@/components/studies/ProtocolElementsObjectiveTable.vue'
import ProtocolElementsStudyPopulationSummary from '@/components/studies/ProtocolElementsStudyPopulationSummary.vue'
import ProtocolElementsStudyDesign from '@/components/studies/ProtocolElementsStudyDesign.vue'
import ProtocolElementsStudyInterventions from '@/components/studies/ProtocolElementsStudyIntervention.vue'
import ProtocolElementsProceduresAndActivities from '@/components/studies/ProtocolElementsProceduresAndActivities.vue'
import ProtocolFlowchart from '@/components/studies/ProtocolFlowchart.vue'
import ProtocolTitlePage from '@/components/studies/ProtocolTitlePage.vue'
import HelpButton from '@/components/tools/HelpButton.vue'
import NavigationTabs from '@/components/tools/NavigationTabs.vue'
import SoaSettingsForm from '@/components/studies/SoaSettingsForm.vue'
import studyEpochs from '@/api/studyEpochs'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import { useSoaContentLoadingStore } from '@/stores/soa-content-loading'
import { useAccessGuard } from '@/composables/accessGuard'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const roles = inject('roles')
const studiesGeneralStore = useStudiesGeneralStore()
const soaContentLoadingStore = useSoaContentLoadingStore()
const { checkPermission } = useAccessGuard()

const selectedStudy = computed(() => studiesGeneralStore.selectedStudy)
const selectedStudyVersion = computed(
  () => studiesGeneralStore.selectedStudyVersion
)

const currentTab = ref(null)
// The tabs are shown only after the route carries the tab that was open last time
const ready = ref(false)
const studyVisits = ref([])
const updateFlowchart = ref(0)
const updateObjectives = ref(0)
const updateDesign = ref(0)
const updateInterventions = ref(0)
const showSoaSettings = ref(false)
const tabs = [
  { tab: 'tab-0', name: t('Sidebar.study.protocol_title') },
  { tab: 'tab-1', name: t('StudyProtocolElementsView.protocol_soa') },
  {
    tab: 'tab-2',
    name: t('Sidebar.study.objective_endpoints_estimands'),
  },
  { tab: 'tab-3', name: t('Sidebar.study.study_design') },
  { tab: 'tab-4', name: t('Sidebar.study.study_population') },
  {
    tab: 'tab-5',
    name: t('Sidebar.study.study_interventions_and_therapy'),
  },
  { tab: 'tab-6', name: t('Sidebar.study.study_activities') },
]

const lockSettings = computed(
  () =>
    !checkPermission(roles.STUDY_WRITE) || selectedStudyVersion.value !== null
)

onMounted(async () => {
  const lastTab = localStorage.getItem('templatesTab')
  if (!route.params.tab && tabs.some((item) => item.tab === lastTab)) {
    await router.replace({
      name: route.name,
      params: { ...route.params, tab: lastTab },
    })
  }
  ready.value = true
})

function onTabChanged(value) {
  currentTab.value = value
  localStorage.setItem('templatesTab', value)
  switch (value) {
    case 'tab-1':
      updateFlowchart.value++
      getStudyVisits()
      break
    case 'tab-2':
      updateObjectives.value++
      break
    case 'tab-3':
      updateDesign.value++
      break
    case 'tab-5':
      updateInterventions.value++
      break
  }
}

function getStudyVisits() {
  studyEpochs
    .getStudyVisits(selectedStudy.value.uid, {
      page_size: 0,
      lite: true,
    })
    .then((resp) => {
      studyVisits.value = resp.data.items
    })
    .catch((error) => {
      // The repository interceptor has already shown the error toast.
      console.error('Failed to load study visits', error)
    })
}

function openSoaSettings() {
  showSoaSettings.value = true
}

function closeSoaSettings() {
  updateFlowchart.value++
  showSoaSettings.value = false
}
</script>
