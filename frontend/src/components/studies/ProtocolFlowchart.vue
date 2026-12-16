<template>
  <div class="pa-4 bg-white">
    <v-row class="mb-2">
      <!--
        cols="auto" rather than a fixed share: this column holds the Add row button and the Reorder
        rows switch side by side, and any fixed split either wraps this switch's label or squeezes
        the ones opposite. Sizing to content gives each side exactly what it needs.
      -->
      <v-col cols="auto" class="d-flex align-center">
        <v-btn
          v-if="customRowsEnabled"
          color="nnBaseBlue"
          rounded
          variant="flat"
          size="small"
          data-cy="add-custom-soa-row"
          @click="openCustomRowForm()"
        >
          <v-icon start>mdi-plus</v-icon>
          {{ $t('ProtocolFlowchart.add_custom_row') }}
          <v-tooltip activator="parent" location="top">
            {{ $t('ProtocolFlowchart.add_custom_row_help') }}
          </v-tooltip>
        </v-btn>
        <!--
          Grouped with Add row rather than with the switches on the right: both act on the rows
          themselves, while the right-hand switches change what the table shows. It is also a mode,
          not a stored preference — local state, dropped whenever the table under it is replaced.
        -->
        <span
          v-show="customRowsEnabled"
          class="ml-6 d-inline-flex align-center"
        >
          <v-switch
            v-model="reorderMode"
            :label="$t('ProtocolFlowchart.reorder_rows')"
            data-cy="reorder-soa-rows"
            hide-details
            :readonly="loading"
          />
          <v-tooltip activator="parent" location="top">
            {{ $t('ProtocolFlowchart.reorder_rows_help') }}
          </v-tooltip>
        </span>
        <span
          v-show="customRowsEnabled"
          class="ml-6 d-inline-flex align-center"
        >
          <v-switch
            v-model="visibilityMode"
            :label="$t('ProtocolFlowchart.show_hide_rows')"
            data-cy="show-hide-soa-rows"
            hide-details
            :readonly="loading"
          />
          <v-tooltip activator="parent" location="top">
            {{ $t('ProtocolFlowchart.show_hide_rows_help') }}
          </v-tooltip>
        </span>
      </v-col>
      <!--
        cols="auto" here too, plus ml-auto to stay right-aligned. Both groups now size to content, so
        when they no longer fit side by side the v-row wraps them onto two lines instead of squeezing
        this one — which it did once the third mode switch landed opposite, breaking "Show milestones"
        mid-word at 1280px.
      -->
      <v-col cols="auto" class="d-flex align-center ml-auto">
        <v-switch
          v-show="switchIsEnabled(['protocol'])"
          v-model="showSplitMenu"
          :label="$t('ProtocolFlowchart.show_split_menu')"
          data-cy="show-split-menu"
          hide-details
          class="mr-4"
          :readonly="loading || toggle.length !== 0"
          :disabled="toggle.length !== 0"
          :loading="loading ? 'warning' : null"
        />
        <v-switch
          v-show="switchIsEnabled(['protocol'])"
          v-model="studiesGeneralStore.soaPreferences.show_epochs"
          :label="$t('ProtocolFlowchart.show_epochs')"
          data-cy="show-epochs"
          hide-details
          class="mr-4"
          :readonly="loading"
          :loading="loading ? 'warning' : null"
          @update:model-value="updateSoaPreferences('show_epochs')"
        />
        <v-switch
          v-show="switchIsEnabled(['protocol'])"
          v-model="studiesGeneralStore.soaPreferences.show_milestones"
          :label="$t('ProtocolFlowchart.show_milestones')"
          data-cy="show-milestones"
          hide-details
          class="mr-4"
          :readonly="loading"
          :loading="loading ? 'warning' : null"
          @update:model-value="updateSoaPreferences('show_milestones')"
        />
        <v-switch
          v-show="switchIsEnabled(['protocol_lab_table'])"
          v-model="studiesGeneralStore.soaPreferences.show_all_visits_lab_table"
          :label="$t('ProtocolFlowchart.show_all_visits_lab_table')"
          data-cy="show-all-visits-lab-table"
          hide-details
          class="mr-4"
          :readonly="loading"
          :loading="loading ? 'warning' : null"
          @update:model-value="
            updateSoaPreferences('show_all_visits_lab_table')
          "
        />
        <!-- Footnotes are linked by clicking the cells of the HTML table, shown outside the row modes -->
        <ManageFootnotesButton
          v-if="supportsFootnotes && !rowMode"
          ref="manageFootnotes"
          :layout="layout"
          :editable="canEditStudy"
          :footnote-letters="footnoteLetters"
          @footnote-expanded="highlightFootnoteItems"
          @footnotes-changed="refreshFlowchartKeepingSelection"
          @linking-changed="onLinkingChanged"
          @scroll-to-item="scrollToItem"
        />
        <v-menu rounded location="bottom">
          <template #activator="{ props }">
            <v-btn
              class="ml-2"
              icon
              size="small"
              variant="outlined"
              color="nnBaseBlue"
              v-bind="props"
              :loading="loading"
            >
              <v-icon>mdi-download-outline</v-icon>
              <v-tooltip activator="parent" location="top">
                {{ $t('DataTableExportButton.export') }}
              </v-tooltip>
            </v-btn>
          </template>
          <v-list>
            <v-list-item link @click="downloadEXCEL">
              <v-list-item-title>EXCEL</v-list-item-title>
            </v-list-item>
            <v-list-item link @click="downloadCSV">
              <v-list-item-title>CSV</v-list-item-title>
            </v-list-item>
            <v-list-item link @click="downloadDocx">
              <v-list-item-title>DOCX</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-menu>
      </v-col>
    </v-row>
    <div v-if="layout === 'protocol' && showSplitMenu">
      <div class="text-center">
        {{ $t('ProtocolFlowchart.split_info_1') }}
      </div>
      <div class="text-center">
        {{ $t('ProtocolFlowchart.split_info_2') }}
      </div>
      <div class="d-flex flex-column align-center pa-2">
        <v-btn-toggle
          v-model="toggle"
          class="btn-toggle"
          variant="outlined"
          divided
          multiple
        >
          <v-slide-group show-arrows>
            <div
              v-for="visit in groupedVisits"
              :key="visit.uid"
              class="slide-div"
            >
              <v-btn
                selected-class="split-class"
                data-cy="split-class"
                variant="outlined"
                rounded="0"
                class="mt-2"
                height="40px"
                elevation="0"
                :value="visit.uid"
                :disabled="!switchIsEnabled(['protocol'])"
                @click="splitSoA(visit.uid)"
              >
                <template #prepend>
                  <v-icon
                    v-if="toggle.includes(visit.uid)"
                    icon="mdi-content-cut"
                    class="horizontal-flip"
                  />
                </template>
                {{ visit.group || visit.name }}
              </v-btn>

              <Transition name="slide-fade">
                <div
                  v-if="toggle.includes(visit.uid)"
                  style="text-align: center"
                >
                  <v-btn
                    variant="outlined"
                    class="mt-n2 go-to-btn"
                    data-cy="go-to-split"
                    elevation="0"
                    :loading="splitLoading"
                    @click="scrollToSplit(visit)"
                  >
                    {{ $t('_global.go_to') }}
                    <template #loader>
                      <v-progress-linear
                        style="width: 75%"
                        rounded
                        indeterminate
                      />
                    </template>
                  </v-btn>
                </div>
              </Transition>
            </div>
          </v-slide-group>
        </v-btn-toggle>
      </div>
    </div>
    <!--
      The row controls are added to this HTML by useSoaHtmlRowControls. The row modes fetch it with
      the hidden rows, and turn the footnote cell clicks off. Only the show/hide mode shows them.
    -->
    <div
      ref="flowchartWrapper"
      class="protocol-flowchart-wrapper"
      :class="{ 'soa-reorder-mode': rowMode === 'reorder' }"
    >
      <div
        id="protocolFlowchart"
        @click="onFlowchartClick"
        v-html="sanitizedFlowchart"
      />
      <ManageCellFootnotesPopover
        v-if="selectedCellRefs"
        ref="manageCellFootnotesPopover"
        :style="panelStyle"
        :cell-refs="selectedCellRefs"
        :layout="layout"
        :footnote-letters="footnoteLetters"
        @close="closeFootnotesPopover"
        @create-footnote="createFootnoteForSelectedCell"
        @footnotes-changed="refreshFlowchartKeepingSelection"
      />
    </div>

    <v-menu
      v-model="customRowMenu"
      :target="customRowMenuTarget"
      location="bottom end"
    >
      <v-list density="compact">
        <v-list-item
          v-for="action in customRowActions"
          :key="action.label"
          :title="action.label"
          @click="action.click(menuCustomRowUid)"
        >
          <template #prepend>
            <v-icon :color="action.iconColor">{{ action.icon }}</v-icon>
          </template>
        </v-list-item>
      </v-list>
    </v-menu>

    <v-dialog v-model="showCustomRowForm" max-width="800px" persistent>
      <!-- v-if: mounted per opening, so the form loads the current study activities -->
      <CustomSoaRowForm
        v-if="showCustomRowForm"
        :custom-row="editedCustomRow"
        :existing-rows="customRows"
        @close="closeCustomRowForm"
        @save="saveCustomRow"
      />
    </v-dialog>

    <ConfirmDialog ref="confirm" />
  </div>
</template>

<script setup>
import { computed, inject, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import study from '@/api/study'
import soaDownloads from '@/utils/soaDownloads'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import unitConstants from '@/constants/units'
import footnoteConstants from '@/constants/footnotes'
import units from '@/api/units'
import { useAccessGuard } from '@/composables/accessGuard'
import { sanitizeHTML } from '@/utils/sanitize'
import { referencedItemMatchesRef } from '@/utils/soaFootnotes'
import {
  CUSTOM_ROW_REF_TYPE,
  visibilityFlagOf,
  rowOrderAfterMove,
} from '@/utils/protocolSoaDrag'
import {
  extractRefs,
  useSoaHtmlRowControls,
} from '@/composables/soaHtmlRowControls'
import ManageCellFootnotesPopover from '@/components/studies/ManageCellFootnotesPopover.vue'
import ManageFootnotesButton from '@/components/studies/ManageFootnotesButton.vue'
import CustomSoaRowForm from '@/components/studies/ScheduleOfActivities/CustomSoaRowForm.vue'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'

const props = defineProps({
  update: {
    type: Number,
    default: 0,
  },
  layout: {
    type: String,
    default: 'protocol',
  },
  studyVisits: {
    type: Array,
    default: () => [],
  },
})

const supportsFootnotes = computed(() =>
  footnoteConstants.FOOTNOTE_LAYOUTS.includes(props.layout)
)

const studiesGeneralStore = useStudiesGeneralStore()
const accessGuard = useAccessGuard()
const roles = inject('roles')
const notificationHub = inject('notificationHub')
const { t } = useI18n()

// Write requests always target the latest study, so a selected version is read-only.
const canEditStudy = computed(
  () =>
    !studiesGeneralStore.selectedStudyVersion &&
    accessGuard.checkPermission(roles.STUDY_WRITE)
)

const protocolFlowchart = ref('')
const loading = ref(true)
const preferredTimeUnits = ref([])
const toggle = ref([])
const groupedVisits = ref([])
const showSplitMenu = ref(false)
const splitLoading = ref(false)

const OBJECT_ATTR_ALLOW_RE =
  /^object-(type|uid)(-\d+)?$|^object-propagated$|^object-level$/

const flowchartWrapper = ref(null)
const manageCellFootnotesPopover = ref(null)
const manageFootnotes = ref(null)
const isLinkingFootnote = ref(false)
const LOADING_CELL_CLASS = 'footnote-loading-cell'
// Refs of the cells whose footnote link is being saved, one entry per pending click.
const loadingCellRefs = []
let flowchartRefresh = Promise.resolve()
const selectedCellRefs = ref(null)
const selectedCellEl = ref(null)
const panelStyle = ref({})
const DEFAULT_PANEL_WIDTH = 360

const customRows = ref([])
const showCustomRowForm = ref(false)
const editedCustomRow = ref(undefined)
const confirm = ref()

/**
 * The two row modes are mutually exclusive — each puts its own icon at the left of the first cell —
 * so they are one value rather than two booleans kept in step by watchers, which would ping-pong.
 * The writable computeds below keep each switch's own v-model.
 */
const rowMode = ref(null) // null | 'reorder' | 'visibility'

function rowModeSwitch(name) {
  return computed({
    get: () => rowMode.value === name,
    set: (on) => {
      rowMode.value = on ? name : null
    },
  })
}

const reorderMode = rowModeSwitch('reorder')
const visibilityMode = rowModeSwitch('visibility')

/**
 * Custom rows and both row modes are a protocol-layout feature: protocol layout, write access, no
 * locked study version selected.
 */
const customRowsEnabled = computed(
  () => props.layout === 'protocol' && switchIsEnabled(['protocol'])
)

/**
 * The row visibility flags, custom rows and the row order all come from the API, which builds the
 * Protocol SoA from them. The controls to change them are added to its HTML.
 */
const rowControls = useSoaHtmlRowControls({
  container: () => flowchartWrapper.value?.querySelector('#protocolFlowchart'),
  reorderMode,
  visibilityMode,
  customRowsEnabled,
  customRows,
  onMove: onMoveRow,
  onToggleVisibility: onToggleRowVisibility,
  onCustomRowMenu: openCustomRowMenu,
  visibilityLabel,
  customRowMenuLabel: t('_global.actions'),
})

/** Tooltip and aria-label of the eye toggle of a row. */
function visibilityLabel(row) {
  if (row.merged) return t('ProtocolFlowchart.row_merged')
  return row.hide
    ? t('ProtocolFlowchart.row_hidden')
    : t('ProtocolFlowchart.row_visible')
}

const customRowMenu = ref(false)
const customRowMenuTarget = ref(null)
const menuCustomRowUid = ref(null)

function openCustomRowMenu(uid, target) {
  menuCustomRowUid.value = uid
  customRowMenuTarget.value = target
  customRowMenu.value = true
}

const customRowActions = [
  {
    label: t('_global.edit'),
    icon: 'mdi-pencil-outline',
    click: (uid) => openCustomRowForm(findCustomRow(uid)),
  },
  {
    label: t('_global.delete'),
    icon: 'mdi-delete-outline',
    iconColor: 'error',
    click: (uid) => deleteCustomRow(findCustomRow(uid)),
  },
]

function findCustomRow(uid) {
  return customRows.value.find((row) => row.uid === uid)
}

/** Leaves any row mode and fetches the flowchart once: leaving a mode fetches it already. */
function leaveRowModeAndUpdate() {
  if (rowMode.value) {
    rowMode.value = null
  } else {
    updateFlowchart()
  }
}
watch(
  () => props.layout,
  (newVal, oldVal) => {
    if (newVal !== oldVal) {
      leaveRowModeAndUpdate()
    }
  }
)
watch(
  () => props.update,
  (newVal, oldVal) => {
    if (newVal !== oldVal) {
      leaveRowModeAndUpdate()
    }
  }
)
// A row mode shows the hidden rows too. Until the HTML is fetched again, the controls go, and so do
// the hidden rows when leaving the mode.
watch(
  () => rowMode.value,
  (mode) => {
    rowControls.clear({ hiddenRows: !mode })
    markClickableCells()
    updateFlowchart()
  }
)
watch(
  () => props.studyVisits,
  () => loadVisits()
)
watch(canEditStudy, () => {
  // Selecting a locked study version makes the whole view read-only.
  rowMode.value = null
  closeFootnotesPopover()
  markClickableCells()
})

onMounted(() => {
  updateFlowchart()
  if (props.layout === 'protocol') loadCustomRows()
  units
    .getBySubset(unitConstants.TIME_UNIT_SUBSET_STUDY_PREFERRED_TIME_UNIT)
    .then((resp) => {
      preferredTimeUnits.value = resp.data.items
    })
  loadVisits()
  getSoASplits()
})

function scrollToSplit(visit) {
  toggle.value = toggle.value.filter(
    (item) => !(typeof item === 'number' && Number.isInteger(item))
  )
  const uidSet = new Set(toggle.value)
  const index = groupedVisits.value
    .filter((item) => uidSet.has(item.uid))
    .map((item) => item.uid)
    .indexOf(visit.uid)
  const els = document.querySelectorAll('table')
  els[index + 1].scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function loadVisits() {
  try {
    // These visit names are placeholders and should be excluded from split-menu grouping.
    const excludedVisitNames = new Set(['29500', '29999'])

    const visits = (props.studyVisits ?? []).map((v) => ({
      name: v.visit_short_name,
      uid: v.uid,
      show_visit: v.show_visit,
      group: v.consecutive_visit_group ?? null,
    }))

    const result = []
    let lastGroup = null
    let lastVisitInGroup = null

    for (const visit of visits.slice(1)) {
      if (!visit.show_visit) {
        continue
      }

      if (excludedVisitNames.has(`${visit.name}`.trim())) {
        continue
      }

      if (!visit.group) {
        if (lastVisitInGroup) {
          result.push(lastVisitInGroup)
          lastVisitInGroup = null
        }
        result.push(visit)
        lastGroup = null
      } else {
        if (!lastGroup) {
          lastVisitInGroup = visit
        } else if (visit.group === lastGroup) {
          lastVisitInGroup = visit
        } else {
          result.push(lastVisitInGroup)
        }
        lastGroup = visit.group
      }
    }
    groupedVisits.value = result
  } catch (error) {
    console.error('Failed to load visits', error)
  }
}
async function splitSoA(visitUid) {
  splitLoading.value = true
  loading.value = true
  if (toggle.value.includes(visitUid)) {
    const payload = { uid: visitUid }
    await study.splitSoA(studiesGeneralStore.selectedStudy.uid, payload)
    updateFlowchart()
  } else {
    await study.removeSoASplit(studiesGeneralStore.selectedStudy.uid, visitUid)
    updateFlowchart()
  }
}
async function getSoASplits() {
  const resp = await study.getSoASplits(studiesGeneralStore.selectedStudy.uid)
  toggle.value = resp.data.map((item) => item.uid)
  if (toggle.value.length) {
    showSplitMenu.value = true
  }
}
const sanitizedFlowchart = computed(() =>
  sanitizeHTML(protocolFlowchart.value, {
    allowAttrPattern: OBJECT_ATTR_ALLOW_RE,
  })
)
// StudySoAFootnote uid -> the letter the protocol prints for it
const footnoteLetters = computed(() => {
  const letters = {}
  if (!protocolFlowchart.value) {
    return letters
  }
  const doc = new DOMParser().parseFromString(
    protocolFlowchart.value,
    'text/html'
  )
  doc.querySelectorAll('p.footnote[object-uid]').forEach((p) => {
    const letter = p.querySelector('sup')?.textContent?.trim()
    if (letter) {
      letters[p.getAttribute('object-uid')] = letter
    }
  })
  return letters
})
const highlightedFootnoteItems = ref(null)
function applyFootnoteHighlight(items) {
  const wrapperEl = flowchartWrapper.value
  if (!wrapperEl) {
    return
  }
  wrapperEl.querySelectorAll('.highlighted-footnote-cell').forEach((cell) => {
    cell.classList.remove('highlighted-footnote-cell')
  })
  if (!items?.length) {
    return
  }
  wrapperEl.querySelectorAll('td, th').forEach((cell) => {
    if (
      extractRefs(cell).some((ref) =>
        items.some((item) => referencedItemMatchesRef(item, ref))
      )
    ) {
      cell.classList.add('highlighted-footnote-cell')
    }
  })
}
function highlightFootnoteItems(items) {
  highlightedFootnoteItems.value = items
  applyFootnoteHighlight(items)
}
function scrollToItem(item) {
  const wrapperEl = flowchartWrapper.value
  if (!wrapperEl) {
    return
  }
  const cell = Array.from(wrapperEl.querySelectorAll('td, th')).find((el) =>
    extractRefs(el).some((ref) => referencedItemMatchesRef(item, ref))
  )
  if (!cell) {
    return
  }
  cell.scrollIntoView({ behavior: 'smooth', block: 'center' })
  cell.classList.add('flash-highlight-cell')
  setTimeout(() => {
    cell.classList.remove('flash-highlight-cell')
  }, 2000)
}
function findObjectCell(el) {
  if (!supportsFootnotes.value) {
    return null
  }
  let node = el
  while (node && node !== flowchartWrapper.value) {
    if (
      (node.tagName === 'TD' || node.tagName === 'TH') &&
      node.attributes &&
      hasFootnoteRefs(node)
    ) {
      return node
    }
    node = node.parentElement
  }
  return null
}

function findCellByRefs(refs) {
  const wrapperEl = flowchartWrapper.value
  if (!wrapperEl || !refs?.length) {
    return null
  }
  return (
    Array.from(wrapperEl.querySelectorAll('td, th')).find((cell) => {
      const cellRefs = extractRefs(cell)
      return (
        cellRefs.length === refs.length &&
        refs.every((ref) =>
          cellRefs.some(
            (cellRef) =>
              cellRef.uid === ref.uid &&
              cellRef.type === ref.type &&
              cellRef.viaPropagatedCell === ref.viaPropagatedCell
          )
        )
      )
    }) ?? null
  )
}
function positionPanel(cell) {
  const wrapperEl = flowchartWrapper.value
  if (!wrapperEl) {
    return
  }
  const wrapperRect = wrapperEl.getBoundingClientRect()
  const cellRect = cell.getBoundingClientRect()
  const panelWidth =
    manageCellFootnotesPopover.value?.$el?.getBoundingClientRect().width ||
    DEFAULT_PANEL_WIDTH
  let left = cellRect.right - wrapperRect.left + 8
  if (left + panelWidth > wrapperEl.clientWidth) {
    left = Math.max(0, cellRect.left - wrapperRect.left - panelWidth - 8)
  }
  panelStyle.value = {
    top: `${cellRect.top - wrapperRect.top}px`,
    left: `${left}px`,
  }
}
function onLinkingChanged(isLinking) {
  isLinkingFootnote.value = isLinking
  if (isLinking) {
    closeFootnotesPopover()
  }
}
// The flowchart HTML is replaced after every change, so the class is reapplied by refs.
function applyCellLoading() {
  const wrapperEl = flowchartWrapper.value
  if (!wrapperEl) {
    return
  }
  wrapperEl.querySelectorAll(`.${LOADING_CELL_CLASS}`).forEach((cell) => {
    cell.classList.remove(LOADING_CELL_CLASS)
  })
  loadingCellRefs.forEach((refs) => {
    findCellByRefs(refs)?.classList.add(LOADING_CELL_CLASS)
  })
}
async function toggleFootnoteLink(cell) {
  const refs = extractRefs(cell)
  const pending = manageFootnotes.value?.toggleCellRefs(refs)
  // Picking cells for a new footnote is synchronous, there is nothing to wait for.
  if (!pending) {
    return
  }
  loadingCellRefs.push(refs)
  applyCellLoading()
  try {
    await pending
    await flowchartRefresh
  } catch {
    // Failed requests are already reported by the Axios interceptor.
  }
  loadingCellRefs.splice(loadingCellRefs.indexOf(refs), 1)
  applyCellLoading()
}
function onFlowchartClick(event) {
  // The row modes put their own controls into the cells
  if (!canEditStudy.value || rowMode.value) {
    return
  }
  const cell = findObjectCell(event.target)
  if (isLinkingFootnote.value) {
    if (cell) {
      toggleFootnoteLink(cell)
    }
    return
  }
  if (!cell) {
    closeFootnotesPopover()
    return
  }
  if (selectedCellEl.value === cell) {
    closeFootnotesPopover()
    return
  }
  selectedCellEl.value?.classList.remove('selected-object-cell')
  selectedCellEl.value = cell
  selectedCellEl.value.classList.add('selected-object-cell')
  selectedCellRefs.value = extractRefs(cell)
  nextTick(() => positionPanel(cell))
}
function createFootnoteForSelectedCell() {
  manageFootnotes.value?.openNewFootnote(selectedCellRefs.value ?? [])
}
function closeFootnotesPopover() {
  selectedCellEl.value?.classList.remove('selected-object-cell')
  selectedCellEl.value = null
  selectedCellRefs.value = null
}
function markClickableCells() {
  const wrapperEl = flowchartWrapper.value
  if (!wrapperEl) {
    return
  }
  wrapperEl.querySelectorAll('td, th').forEach((cell) => {
    cell.classList.toggle(
      'clickable-object-cell',
      supportsFootnotes.value &&
        canEditStudy.value &&
        !rowMode.value &&
        hasFootnoteRefs(cell)
    )
  })
}
// A custom row's own cell cannot be referenced by a footnote
function hasFootnoteRefs(cell) {
  return extractRefs(cell).some((ref) => ref.type !== CUSTOM_ROW_REF_TYPE)
}
function switchIsEnabled(layouts = []) {
  return canEditStudy.value && (!layouts || layouts.includes(props.layout))
}
function updateSoaPreferences(key) {
  loading.value = true
  studiesGeneralStore
    .setSoaPreferences({ [key]: studiesGeneralStore.soaPreferences[key] })
    .then(() => {
      updateFlowchart()
    })
}
// Fetches can overlap (e.g. one per saved footnote link) and finish out of order,
// so only the newest one may replace the flowchart or clear the loading state.
let flowchartFetchCount = 0
let latestFlowchartFetch = Promise.resolve()

// Resolves to whether this fetch was applied, i.e. was not superseded by a newer one.
function fetchFlowchart() {
  const fetchId = ++flowchartFetchCount
  const isLatest = () => fetchId === flowchartFetchCount
  const request = study
    .getStudyProtocolFlowchartHtml(studiesGeneralStore.selectedStudy.uid, {
      layout: props.layout,
      include_uids: supportsFootnotes.value,
      // In both modes, as the hidden rows are ordered with the others
      include_hidden: Boolean(rowMode.value),
    })
    .then(async (resp) => {
      if (!isLatest()) {
        // Wait for the newer fetch so callers resume once the flowchart is up to date.
        await latestFlowchartFetch.catch(() => {})
        return false
      }
      protocolFlowchart.value = resp.data
      splitLoading.value = false
      await nextTick()
      markClickableCells()
      applyFootnoteHighlight(highlightedFootnoteItems.value)
      applyCellLoading()
      rowControls.decorate()
      return true
    })
    .finally(() => {
      if (isLatest()) {
        stopLoading()
      }
    })
  latestFlowchartFetch = request
  return request
}
function updateFlowchart() {
  loading.value = true
  closeFootnotesPopover()
  return fetchFlowchart()
}
function refreshFlowchartKeepingSelection() {
  loading.value = true
  flowchartRefresh = fetchFlowchart().then((applied) => {
    const refs = selectedCellRefs.value
    // A newer fetch restores the selection itself.
    if (!applied || !refs) {
      return
    }
    const cell = findCellByRefs(refs)
    if (!cell) {
      closeFootnotesPopover()
      return
    }
    selectedCellEl.value?.classList.remove('selected-object-cell')
    selectedCellEl.value = cell
    selectedCellEl.value.classList.add('selected-object-cell')
    positionPanel(cell)
  })
  return flowchartRefresh
}

async function loadCustomRows() {
  const resp = await study.getProtocolSoaCustomRows(
    studiesGeneralStore.selectedStudy.uid
  )
  customRows.value = resp.data
}

/**
 * The Protocol SoA layout and the table built from it, after any change to either, fetched at
 * once: the controls are added again once the custom rows are in.
 */
async function reload() {
  updateFlowchart()
  await loadCustomRows()
}

/**
 * One completed drag, saved immediately as the whole Protocol SoA row order. The detailed SoA's
 * order is left alone.
 */
async function onMoveRow({ fromKey, toKey, position }) {
  const uids = rowOrderAfterMove(
    rowControls.rows.value,
    fromKey,
    toKey,
    position
  )
  if (!uids) return
  loading.value = true
  try {
    await study.saveProtocolSoaRowOrder(studiesGeneralStore.selectedStudy.uid, {
      uids,
    })
  } finally {
    updateFlowchart()
  }
}

const UPDATE_SELECTION = {
  StudySoAGroup: study.updateStudySoaGroup,
  StudyActivityGroup: study.updateStudyActivityGroup,
  StudyActivitySubGroup: study.updateStudyActivitySubGroup,
  StudyActivity: study.updateStudyActivity,
}

/**
 * One click on a row's eye icon sets the show_*_in_protocol_flowchart flag of its study selections,
 * which shows or hides that row only. The crosses of a hidden activity move to the row above.
 *
 * A row merging several selections is shown while any of them is; each is set, those already
 * set are left as they are by the API. The table is refetched once all are done, so it shows
 * what was saved even if one fails, whose error the API layer reports.
 */
async function onToggleRowVisibility({ row }) {
  const flag = visibilityFlagOf(row)
  if (!flag) return
  const studyUid = studiesGeneralStore.selectedStudy.uid
  const update = UPDATE_SELECTION[flag.type]
  loading.value = true
  try {
    await Promise.allSettled(
      flag.uids.map((uid) =>
        update.call(study, studyUid, uid, { [flag.field]: row.hide })
      )
    )
  } finally {
    updateFlowchart()
  }
}

function openCustomRowForm(customRow = undefined) {
  editedCustomRow.value = customRow
  showCustomRowForm.value = true
}

function closeCustomRowForm() {
  showCustomRowForm.value = false
  editedCustomRow.value = undefined
}

async function saveCustomRow(formValues, stopWorking) {
  const studyUid = studiesGeneralStore.selectedStudy.uid
  try {
    if (editedCustomRow.value) {
      await study.updateProtocolSoaCustomRow(
        studyUid,
        editedCustomRow.value.uid,
        formValues
      )
      notificationHub.add({ msg: t('CustomSoaRowForm.update_success') })
    } else {
      await study.createProtocolSoaCustomRow(studyUid, formValues)
      notificationHub.add({ msg: t('CustomSoaRowForm.add_success') })
    }
    await reload()
    closeCustomRowForm()
  } finally {
    stopWorking()
  }
}

async function deleteCustomRow(customRow) {
  if (!customRow) return
  const confirmed = await confirm.value.open(
    t('CustomSoaRowForm.confirm_delete', { name: customRow.name }),
    { type: 'warning' }
  )
  if (!confirmed) return
  await study.deleteProtocolSoaCustomRow(
    studiesGeneralStore.selectedStudy.uid,
    customRow.uid
  )
  await reload()
  notificationHub.add({ msg: t('CustomSoaRowForm.delete_success') })
}
async function downloadDocx() {
  loading.value = true
  try {
    await soaDownloads.docxDownload(props.layout)
  } finally {
    stopLoading()
  }
}
async function downloadCSV() {
  loading.value = true
  try {
    await soaDownloads.csvDownload(props.layout)
  } finally {
    stopLoading()
  }
}
async function downloadEXCEL() {
  loading.value = true
  try {
    await soaDownloads.excelDownload(props.layout)
  } finally {
    stopLoading()
  }
}
function stopLoading() {
  loading.value = false
}
</script>

<style lang="scss">
.split-class {
  color: red;
  border-inline-start-style: solid !important;
  border-left-color: red !important;
  border-left-width: medium !important;
  width: -webkit-fill-available;
}
.layoutSelect {
  max-width: 200px;
}
.horizontal-flip {
  transform: rotate(180deg);
}
.btn-toggle {
  overflow-x: auto;
  height: 70px !important;
}
.slide-div {
  display: inline-block;
  vertical-align: top;
}
.go-to-btn {
  width: -webkit-fill-available;
  border-bottom-left-radius: 5px !important;
  border-bottom-right-radius: 5px !important;
}
.protocol-flowchart-wrapper {
  position: relative;
}

// Reordering shows the Protocol SoA as it is: the hidden rows are only fetched to move with the
// rows they belong to, as the API orders them together
.soa-reorder-mode #protocolFlowchart tbody tr.soa-row-hidden {
  display: none;
}
#protocolFlowchart {
  padding-bottom: 1em;

  .clickable-object-cell {
    position: relative;
    cursor: pointer;

    &::after {
      content: '';
      position: absolute;
      top: 0;
      right: 0;
      width: 0;
      height: 0;
      border-style: solid;
      border-width: 0 6px 6px 0;
      border-color: transparent rgba(var(--v-theme-nnBaseBlue), 0.55)
        transparent transparent;
    }

    &:hover,
    &.selected-object-cell {
      background-color: rgba(var(--v-theme-nnBaseBlue), 0.15);

      &::after {
        border-color: transparent rgb(var(--v-theme-nnBaseBlue)) transparent
          transparent;
      }
    }
  }

  .footnote-loading-cell {
    position: relative;
    // Hides the cell content so the spinner is not drawn over it.
    color: transparent;

    &::before {
      content: '';
      position: absolute;
      inset: 0;
      margin: auto;
      width: 14px;
      height: 14px;
      box-sizing: border-box;
      border: 2px solid rgba(var(--v-theme-nnBaseBlue), 0.25);
      border-top-color: rgb(var(--v-theme-nnBaseBlue));
      border-radius: 50%;
      animation: footnote-cell-spin 0.8s linear infinite;
    }
  }

  .highlighted-footnote-cell,
  .flash-highlight-cell {
    outline-offset: -2px;
    transition:
      background-color 0.3s ease,
      outline-color 0.3s ease;
  }

  .highlighted-footnote-cell {
    outline: 2px solid rgb(var(--v-theme-warning));
  }

  .flash-highlight-cell {
    outline: 2px solid rgb(var(--v-theme-success));
  }

  // Opaque tint with a selector more specific than the grey group / header rules
  // below, so the highlight replaces their background instead of sitting under it.
  table tr > td,
  table tr > th {
    &.highlighted-footnote-cell {
      background-color: color-mix(
        in srgb,
        rgb(var(--v-theme-warning)) 25%,
        rgb(var(--v-theme-surface))
      );
    }

    &.flash-highlight-cell {
      background-color: color-mix(
        in srgb,
        rgb(var(--v-theme-success)) 35%,
        rgb(var(--v-theme-surface))
      );
    }
  }

  table {
    width: 100%;
    border-collapse: collapse;
    table-layout: auto;
    resize: both;
    margin-bottom: 1em;

    &:not(:first-child) {
      margin-top: 2em;
    }

    &,
    & th,
    & td {
      border: 1px solid black;
      padding: 1px 3px;
    }

    & thead {
      background-color: rgb(var(--v-theme-tableGray));

      & th {
        border-color: black;
      }

      & .header1:nth-child(n + 2) {
        vertical-align: top;
        text-orientation: mixed;
      }

      & th:first-child {
        text-align: left;
      }
    }

    & tbody {
      & th {
        text-align: left;
        font-weight: normal;
      }

      & tr td:nth-child(n + 2) {
        text-align: center;
        vertical-align: middle;
      }

      & .soaGroup {
        background-color: rgb(var(--v-theme-tableGray));
        font-weight: bold;
        // SoA group terms are stored upper case; a custom row at this level is free text
        text-transform: uppercase;
      }

      & .group {
        background-color: rgb(var(--v-theme-tableGray));
        font-weight: bold;
      }

      & .subGroup {
        background-color: rgb(var(--v-theme-tableGray));
      }

      // Rows hidden from the protocol, shown by the Show/hide rows mode. Explicit theme
      // tokens rather than `opacity`, for two reasons:
      //   - the eye toggle lives INSIDE this cell, and a child cannot paint above its parent's group
      //     alpha, so opacity would permanently dim the one control the user has to click;
      //   - nnBaseGray is #4D4D4D in the High contrast theme, so dimmed text stays legible there,
      //     whereas a fixed alpha lowers exactly the contrast that theme exists to raise.
      // The background it must beat is set by `#protocolFlowchart table tbody .group`. Colours only,
      // so `table-layout: auto` does not re-measure the columns when the mode is toggled.
      & tr.soa-row-hidden > * {
        background-color: rgb(var(--v-theme-nnBaseLight));
        color: rgb(var(--v-theme-nnBaseGray));
      }

      // The row controls added by useSoaHtmlRowControls
      & .soa-row-control {
        margin-right: 4px;
        border: 0;
        background: none;
        padding: 0;
        color: inherit;
        font-size: 16px;
        line-height: 1;
      }

      & .drag-handle {
        cursor: grab;

        &:active {
          cursor: grabbing;
        }
      }

      & .soa-hide-toggle {
        cursor: pointer;

        & .mdi-eye-outline {
          color: rgb(var(--v-theme-success));
        }
      }

      & .soa-custom-row-menu {
        margin: 0 0 0 4px;
        cursor: pointer;
      }

      & .soa-row-moving > * {
        opacity: 0.5;
      }

      // An inset shadow on the cells: with `border-collapse: collapse` a <tr> does not paint its own
      // border reliably.
      & .soa-drop-before > * {
        box-shadow: inset 0 3px 0 0 rgb(var(--v-theme-nnBaseBlue));
      }

      & .soa-drop-after > * {
        box-shadow: inset 0 -3px 0 0 rgb(var(--v-theme-nnBaseBlue));
      }

      & .activity:first-child,
      & .activityPlaceholder:first-child,
      & .activityPlaceholderSubmitted:first-child {
        padding-left: 1em;
      }

      & .activityInstance:first-child {
        padding-left: 2em;
        font-style: italic;
      }
    }
  }
}

@keyframes footnote-cell-spin {
  to {
    transform: rotate(360deg);
  }
}

.slide-fade-enter-active {
  transition: all 0.3s ease-out;
}

.slide-fade-enter-from {
  transform: translateY(15px);
}

.slide-fade-leave-active {
  animation: slideOut 0.2s ease-out;
}

@keyframes slideOut {
  0% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-30px);
  }
  100% {
    transform: translateX(150px);
  }
}

.slide-fade-leave-to {
  transform: translateX(150px);
}
</style>
