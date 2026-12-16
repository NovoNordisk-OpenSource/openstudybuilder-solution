<template>
  <div ref="tableRoot">
    <v-card :elevation="elevation" class="rounded-0 pt-6">
      <v-card-title
        v-if="!noTitle"
        style="z-index: 3; position: relative"
        class="d-flex align-center flex-wrap ga-2"
        :class="props.noPadding ? 'pa-0' : 'pt-0'"
      >
        <div class="search-container d-flex align-center pl-0">
          <slot name="beforeSearch" />
          <SearchField
            v-if="advancedSearch && (!hideSearchField || onlyTextSearch)"
            v-model:search="search"
            v-model:search-mode="searchMode"
            v-model:search-fields="effectiveSearchFields"
            v-model:active="searchBoxActive"
            :search-mode-options="searchModeOptions"
            :default-search-mode="defaultSearchMode"
            :search-field-options="searchFieldOptions"
            :search-fields-modified="searchFieldsModified"
            @reset-search-fields="resetSearchFields"
          />
          <v-text-field
            v-else-if="!hideSearchField || onlyTextSearch"
            v-model="search"
            clearable
            clear-icon="mdi-close"
            prepend-inner-icon="mdi-magnify"
            :label="$t('_global.search')"
            single-line
            color="nnBaseBlue"
            hide-details
            style="min-width: 240px; max-width: 300px"
            class="searchFieldLabel ml-0"
            data-cy="search-field"
          />
          <slot name="afterSearch" />
        </div>

        <slot name="beforeSwitches" />

        <!-- Toggle switches -->
        <template v-if="!hideDefaultSwitches">
          <div
            :title="$t('NNTableTooltips.select_rows')"
            class="ml-4 selectRowsSwitch"
          >
            <v-switch
              v-model="showSelectBoxes"
              data-cy="select-rows"
              :label="$t('NNTable.show_select_boxes_label')"
              class="mr-6"
              hide-details
              :title="$t('NNTableTooltips.select_rows')"
            />
          </div>
        </template>

        <slot name="afterSwitches" />
        <slot name="headerCenter" />
        <v-spacer />

        <!-- Right-side actions -->
        <slot name="beforeActions" />
        <v-radio-group
          v-if="showColumnNamesToggleButton"
          v-model="showColumnNames"
          inline
          hide-details
        >
          <v-radio :label="$t('NNTable.column_labels')" :value="false" />
          <v-radio :label="$t('NNTable.column_names')" :value="true" />
        </v-radio-group>

        <div v-if="!hideActionsMenu" class="actions-container">
          <slot
            name="actions"
            :show-select-boxes="showSelectBoxes"
            :selected="selected"
          />
          <v-btn
            v-if="!disableFiltering && !onlyTextSearch"
            class="ml-2"
            variant="outlined"
            color="nnBaseBlue"
            icon
            size="small"
            data-cy="filters-button"
            :active="showFilterBar"
            @click="enableFiltering"
          >
            <v-icon>mdi-filter-outline</v-icon>
            <v-tooltip activator="parent" location="top">
              {{ $t('NNTableTooltips.filters') }}
            </v-tooltip>
          </v-btn>
          <v-menu rounded offset-y :close-on-content-click="false">
            <template #activator="{ props }">
              <v-btn
                v-if="(modifiableTable || modifyOnlyColumns) && !onlyTextSearch"
                class="ml-2"
                variant="outlined"
                color="nnBaseBlue"
                icon
                size="small"
                v-bind="props"
                data-cy="columns-layout-button"
              >
                <v-icon>mdi-table-column</v-icon>
                <v-tooltip activator="parent" location="top">
                  {{ $t('NNTableTooltips.select_columns') }}
                </v-tooltip>
              </v-btn>
            </template>
            <v-list data-cy="show-columns-form" class="columnList">
              <v-list-item>
                <v-list-item-title class="font-weight-bold fontSize16">{{
                  $t('NNTable.select_columns')
                }}</v-list-item-title>
              </v-list-item>
              <div
                v-for="column in pinnedColumns"
                :key="column.key"
                class="d-flex align-center"
              >
                <v-icon class="ml-3" size="small" color="grey">
                  mdi-pin-outline
                </v-icon>
                <v-switch
                  v-model="selectedColumns"
                  :value="column"
                  class="ml-1 mr-n2 scale80"
                  :label="column.title"
                  inset
                  :disabled="disableColumnSwitch(column)"
                  hide-details
                />
              </div>
              <div :ref="bindColumnList">
                <div
                  v-for="column in draggableColumns"
                  :key="column.key"
                  class="d-flex align-center"
                >
                  <v-icon
                    class="ml-3"
                    :class="{ columnDragHandle: !columnOrderLocked }"
                    :style="columnOrderLocked ? { visibility: 'hidden' } : null"
                    size="small"
                  >
                    mdi-drag
                  </v-icon>
                  <v-switch
                    v-model="selectedColumns"
                    :value="column"
                    class="ml-1 mr-n2 scale80"
                    :label="column.title"
                    inset
                    :disabled="disableColumnSwitch(column)"
                    hide-details
                  />
                </div>
              </div>
            </v-list>
          </v-menu>
          <DataTableExportButton
            v-if="!hideExportButton"
            class="ml-2"
            :object-label="exportConfig?.objectLabel || ''"
            :data-url="exportConfig?.dataUrl || ''"
            :data-url-params="exportConfig?.dataUrlParams"
            :headers="exportVisibleColumnsOnly ? shownColumns : displayHeaders"
            :items="selected.length ? selected : []"
            :filters="savedFilters"
            :include-export-fields="exportVisibleColumnsOnly"
            data-cy="export-data-button"
            @export="confirmExport"
          />
          <v-btn
            v-if="historyConfig?.dataFetcher"
            class="ml-2"
            variant="outlined"
            color="nnBaseBlue"
            icon
            size="small"
            @click="openHistory"
          >
            <v-icon>mdi-history</v-icon>
            <v-tooltip activator="parent" location="top">
              {{ $t('NNTableTooltips.history') }}
            </v-tooltip>
          </v-btn>
        </div>

        <slot name="beforeTable" />

        <!-- Below all the toolbar fields, so that they stay aligned with or without it -->
        <div
          v-if="showSearchHint"
          class="w-100 text-body-small text-medium-emphasis"
          data-cy="search-hint"
        >
          {{ searchHint }}
        </div>
      </v-card-title>
      <v-card-text :class="{ 'pa-0': props.noPadding }">
        <slot name="customFiltering" />
        <v-fade-transition>
          <v-toolbar
            v-show="showFilterBar"
            flat
            class="filteringBar pt-1"
            color="nnGray200"
          >
            <slot name="afterFilter" />
            <v-slide-group show-arrows class="mb-5">
              <FilterAutocomplete
                v-for="item in itemsToFilter"
                :key="item.key"
                :load-filters="loadFilters"
                :clear-input="trigger"
                :item="item"
                :filters="savedFilters"
                :library="library"
                :resource="[columnDataResource, codelistUid]"
                :parameters="columnDataParameters"
                :boolean-filter="isBooleanColumn(item)"
                :initial-data="getColumnInitialData(item)"
                :fixed-data="getColumnFixedData(item)"
                :selected-data="getColumnSelectedData(item)"
                :filters-modify-function="filtersModifyFunction"
                :table-items="items"
                @filter="columnFilter"
              />
            </v-slide-group>
            <v-spacer />
            <v-btn
              prepend-icon="mdi-close"
              color="nnWhite"
              variant="flat"
              class="mr-3 mb-5 clearAllBtn"
              rounded
              :text="$t('NNTableTooltips.clear_filters_content')"
              @click="clearFilters()"
            />
          </v-toolbar>
        </v-fade-transition>
        <ResizingDiv>
          <template #resizing-area="areaProps">
            <v-data-table-server
              v-model="selected"
              v-model:sort-by="sortBy"
              data-cy="data-table"
              :item-value="itemValue"
              return-object
              hover
              :show-select="showSelectBoxes"
              :items-per-page="computedItemsPerPage"
              :items-per-page-options="computedItemsPerPageOptions"
              :items-per-page-text="$t('Settings.rows')"
              class="py-4 mr-0 data-table-visible"
              :row-props="rowProps"
              :loading="loading"
              :height="
                tableHeight || (props.noPadding ? 'auto' : areaProps.areaHeight)
              "
              :items="items"
              :search="search"
              :headers="tableHeaders"
              :fixed-header="fixedHeader"
              :no-data-text="noDataText"
              :hide-default-body="hideDefaultBody"
              :hide-default-footer="hideDefaultFooter"
              :items-length="
                itemsLength === -1
                  ? tablesConstants.UNKNOWN_TOTAL_PLACEHOLDER
                  : itemsLength
              "
              disable-sort
              v-bind="$attrs"
              @update:options="handleTableOptionsUpdate"
              @update:sort-by="customSort"
            >
              <template #loading>
                <v-skeleton-loader type="list-item@10"></v-skeleton-loader>
              </template>
              <template
                v-for="header in shownColumns"
                :key="header.key"
                #[getHeaderSlotName(header)]
              >
                <div class="d-flex headerRow align-center">
                  <v-chip
                    v-if="header.color"
                    size="small"
                    :color="header.color"
                    class="mt-1 mr-1"
                    variant="flat"
                  >
                    <span>&nbsp;</span>
                    <span>&nbsp;</span>
                  </v-chip>
                  <v-icon
                    v-if="header.icon && !showColumnNames"
                    :icon="header.icon"
                    :aria-label="header.title"
                    data-cy="icon-header"
                  >
                    <v-tooltip activator="parent" location="top">
                      <span style="white-space: pre-line">{{
                        header.help || header.title
                      }}</span>
                    </v-tooltip>
                  </v-icon>
                  <div
                    v-else-if="!showColumnNames"
                    :class="{
                      'nn-searched-column': searchedColumnKeys.has(header.key),
                    }"
                  >
                    {{ header.title }}
                  </div>
                  <div
                    v-else
                    class="mt-1"
                    :class="{
                      'nn-searched-column': searchedColumnKeys.has(header.key),
                    }"
                  >
                    {{ header.key }}
                  </div>
                  <v-icon v-if="sortBy.length && sortBy[0].key === header.key">
                    <template v-if="sortBy[0].order === 'asc'">
                      mdi-arrow-up-thin
                    </template>
                    <template v-else> mdi-arrow-down-thin </template>
                  </v-icon>
                  <v-menu
                    v-if="
                      header.title !== '' &&
                      !header.noMenu &&
                      modifiableTable &&
                      !onlyTextSearch
                    "
                    offset-y
                  >
                    <template #activator="{ props }">
                      <v-btn
                        icon
                        v-bind="props"
                        variant="plain"
                        class="pb-1"
                        @mouseover="columnValueIndex = header.key"
                      >
                        <v-icon v-show="header.key === columnValueIndex">
                          mdi-dots-vertical
                        </v-icon>
                      </v-btn>
                    </template>
                    <v-list v-if="modifiableTable && !onlyTextSearch">
                      <template v-for="(item, index) in headerActions">
                        <v-list-item
                          v-if="
                            item.available &&
                            (!item.availableFor || item.availableFor(header))
                          "
                          :key="index"
                          @mouseover="columnValueIndex = header.key"
                          @mouseleave="columnValueIndex = ''"
                        >
                          <v-btn
                            variant="text"
                            class="disableUpperCase"
                            @click="item.click(header)"
                          >
                            {{
                              itemsToFilter[
                                itemsToFilter.findIndex(
                                  (el) => el.key === header.key
                                )
                              ] && item.label === $t('NNTable.add_to_filter')
                                ? $t('NNTable.remove_from_filter')
                                : item.label
                            }}
                          </v-btn>
                        </v-list-item>
                      </template>
                    </v-list>
                  </v-menu>
                  <div
                    v-else-if="!isIconOnlyActions(header) && !header.noMenu"
                    style="width: 50px"
                  ></div>
                </div>
              </template>
              <template
                v-for="header in shownColumns"
                #[`item.${header.key}`]="{ item }"
              >
                <template
                  v-for="(cellValue, cellIndex) in [getCellValue(item, header)]"
                  :key="cellIndex"
                >
                  <v-tooltip
                    v-if="cellValue && cellValue.length > 60"
                    location="top"
                  >
                    <template #activator="{ props }">
                      <span v-bind="props">
                        {{ cellValue.substring(0, 60) + '...' }}
                      </span>
                    </template>
                    <span>{{ cellValue }}</span>
                  </v-tooltip>
                  <div v-else>{{ cellValue }}</div>
                </template>
              </template>
              <template v-for="(_, slot) of $slots" #[slot]="scope">
                <slot
                  :name="slot"
                  v-bind="scope"
                  :show-select-boxes="showSelectBoxes"
                />
              </template>
              <template #bottom="{ isDisabled }">
                <div class="v-data-table-footer">
                  <div class="v-data-table-footer__items-per-page">
                    <v-tooltip
                      v-if="props.disablePagination"
                      activator="parent"
                      location="top"
                    >
                      {{ $t('NNTableTooltips.pagination_disabled') }}
                    </v-tooltip>
                    <span>{{ $t('Settings.rows') }}:</span>
                    <v-select
                      :model-value="currentItemsPerPageValue"
                      :items="computedItemsPerPageOptions"
                      hide-details
                      :disabled="isDisabled || props.disablePagination"
                      @update:model-value="
                        (value) => updateItemsPerPage(value, currentPageNumber)
                      "
                    />
                  </div>
                  <div class="v-data-table-footer__info">
                    {{ getPaginationStartNumber() }}-{{
                      getPaginationEndNumber()
                    }}
                    {{ $t('Pagination.of') }}
                    {{ getPaginationTotalDisplay() }}
                  </div>
                  <div class="v-data-table-footer__pagination">
                    <v-tooltip
                      v-if="props.disablePagination"
                      activator="parent"
                      location="top"
                    >
                      {{ $t('NNTableTooltips.pagination_disabled') }}
                    </v-tooltip>
                    <v-btn
                      icon="$first"
                      variant="text"
                      :disabled="
                        currentPageNumber === 1 ||
                        isDisabled ||
                        props.disablePagination
                      "
                      @click="updatePage(1, currentItemsPerPageValue)"
                    />
                    <v-btn
                      icon="$prev"
                      variant="text"
                      :disabled="
                        currentPageNumber === 1 ||
                        isDisabled ||
                        props.disablePagination
                      "
                      @click="
                        updatePage(
                          currentPageNumber - 1,
                          currentItemsPerPageValue
                        )
                      "
                    />
                    <v-btn
                      icon="$next"
                      variant="text"
                      :disabled="
                        isDisabled ||
                        props.disablePagination ||
                        (props.itemsLength > 0 &&
                          currentPageNumber >=
                            Math.ceil(
                              props.itemsLength / currentItemsPerPageValue
                            ))
                      "
                      @click="
                        updatePage(
                          currentPageNumber + 1,
                          currentItemsPerPageValue
                        )
                      "
                    />
                    <v-btn
                      icon="$last"
                      variant="text"
                      :disabled="
                        isDisabled ||
                        props.disablePagination ||
                        props.itemsLength === -1 ||
                        (props.itemsLength > 0 &&
                          currentPageNumber >=
                            Math.ceil(
                              props.itemsLength / currentItemsPerPageValue
                            ))
                      "
                      @click="
                        updatePage(
                          Math.ceil(
                            props.itemsLength / currentItemsPerPageValue
                          ),
                          currentItemsPerPageValue
                        )
                      "
                    />
                  </div>
                </div>
              </template>
            </v-data-table-server>
          </template>
        </ResizingDiv>
      </v-card-text>
    </v-card>

    <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />

    <v-dialog
      v-model="showHistory"
      :fullscreen="$globals.historyDialogFullscreen"
      persistent
      @keydown.esc="closeHistory"
    >
      <HistoryTable
        :headers="historyHeaders"
        :items="historyItems"
        :items-total="historyItemsTotal"
        :comparison-items="historyComparisonItems"
        :identity-key="historyConfig?.identityKey || ''"
        :title="historyConfig?.title || ''"
        :html-fields="historyConfig?.htmlFields || []"
        :simple-styling="historyConfig?.simpleStyling || false"
        :change-field="historyConfig?.changeField || ''"
        :change-field-label="historyConfig?.changeFieldLabel || ''"
        :excluded-headers="historyConfig?.excludedHeaders || []"
        :loading="loading"
        @close="closeHistory"
        @refresh="(options) => getHistoryData(options)"
      />
    </v-dialog>
  </div>
</template>

<script>
const SEARCH_HIGHLIGHT_NAME = 'nn-search-highlight'

// A single shared Highlight object is kept in the global CSS.highlights
// registry under a constant name. Multiple NNTable instances can be rendered
// on the same page, so each instance only ever adds/removes its own Range
// objects instead of replacing or deleting the whole highlight.
function getSharedHighlight() {
  if (typeof CSS === 'undefined' || !CSS.highlights || !window.Highlight) {
    return null
  }
  let highlight = CSS.highlights.get(SEARCH_HIGHLIGHT_NAME)
  if (!highlight) {
    highlight = new window.Highlight()
    CSS.highlights.set(SEARCH_HIGHLIGHT_NAME, highlight)
  }
  return highlight
}

// Removes the given ranges from the shared Highlight and drops the shared
// object from the registry once it no longer contains any ranges.
function removeRangesFromSharedHighlight(ranges) {
  if (typeof CSS === 'undefined' || !CSS.highlights) {
    return
  }
  const highlight = CSS.highlights.get(SEARCH_HIGHLIGHT_NAME)
  if (!highlight) {
    return
  }
  ranges.forEach((range) => highlight.delete(range))
  if (highlight.size === 0) {
    CSS.highlights.delete(SEARCH_HIGHLIGHT_NAME)
  }
}
</script>

<script setup>
import {
  computed,
  onMounted,
  onUnmounted,
  onUpdated,
  ref,
  shallowRef,
  watch,
} from 'vue'
import { useI18n } from 'vue-i18n'
import { tearDown } from '@formkit/drag-and-drop'
import { dragAndDrop } from '@formkit/drag-and-drop/vue'
import { useAppStore } from '@/stores/app'
import { useFeatureFlagsStore } from '@/stores/feature-flags'
import {
  applyColumnOrder,
  isReorderable,
  mergeLayoutForSave,
  resolveColumnOrder,
  resolveVisibleKeys,
} from '@/stores/column-layout'
import { useTablesLayoutStore } from '@/stores/tables-layout'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import DataTableExportButton from '@/components/tools/DataTableExportButton.vue'
import FilterAutocomplete from './FilterAutocomplete.vue'
import HistoryTable from './HistoryTable.vue'
import ResizingDiv from './ResizingDiv.vue'
import SearchField from './SearchField.vue'
import { i18n } from '@/plugins/i18n'
import { useRoute } from 'vue-router'
import tablesConstants from '@/constants/tables'
import {
  fieldType,
  findSearchMode,
  isFilterable,
  sameKeys,
  searchableKeys,
} from '@/utils/tableSchema'

const props = defineProps({
  // Data
  headers: {
    type: Array,
    default: () => [],
  },
  defaultHeaders: {
    type: Array,
    default: () => [],
  },
  items: {
    type: Array,
    default: () => [],
  },
  itemValue: {
    type: [String, Function],
    default: '',
  },
  itemsLength: {
    type: Number,
    default: 0,
  },

  // Layout & display
  elevation: {
    type: String,
    default: '0',
  },
  noPadding: {
    type: Boolean,
    default: false,
  },
  noTitle: {
    type: Boolean,
    default: false,
  },
  noDataText: {
    type: String,
    default: () => i18n.t('NNTable.no_data'),
  },
  fixedHeader: {
    type: Boolean,
    default: true,
  },
  tableHeight: {
    type: String,
    default: null,
  },
  subTables: {
    type: Boolean,
    default: false,
  },
  extraItemClass: {
    type: Function,
    default: undefined,
  },

  // Visibility toggles
  hideDefaultSwitches: {
    type: Boolean,
    default: false,
  },
  hideActionsMenu: {
    type: Boolean,
    default: false,
  },
  hideExportButton: {
    type: Boolean,
    default: false,
  },
  hideSearchField: {
    type: Boolean,
    default: false,
  },
  hideDefaultFooter: {
    type: Boolean,
    default: false,
  },
  disablePagination: {
    type: Boolean,
    default: false,
  },

  // Selection
  showSelect: {
    type: Boolean,
    default: false,
  },

  // Search & filtering
  onlyTextSearch: {
    type: Boolean,
    default: false,
  },
  advancedSearch: {
    type: Boolean,
    default: false,
  },
  // API filter key the search box applies to ('*' = every field).
  searchKey: {
    type: String,
    default: '*',
  },
  // Labels of the fields searched, listed in the hint under the search box.
  searchFields: {
    type: Array,
    default: () => [],
  },
  // Labels of the searchable fields that have no column, by key. The title of
  // the column is used otherwise.
  searchFieldLabels: {
    type: Object,
    default: () => ({}),
  },
  // What the API says about the fields of the items: which ones can be
  // searched, and filtered. Nothing is restricted while it is null.
  tableSchema: {
    type: Object,
    default: null,
  },
  allowSemanticSearch: {
    type: Boolean,
    default: false,
  },
  semanticSearchDisabledReason: {
    type: String,
    default: null,
  },
  disableFiltering: {
    type: Boolean,
    default: false,
  },
  showFilterBarByDefault: {
    type: Boolean,
    default: false,
  },
  defaultFilters: {
    type: Array,
    default: null,
  },
  initialFilters: {
    type: Object,
    default: undefined,
  },
  library: {
    type: String,
    default: '',
  },
  columnDataResource: {
    type: String,
    default: '',
  },
  columnDataParameters: {
    type: Object,
    default: undefined,
  },
  initialColumnData: {
    type: Object,
    default: undefined,
  },
  fixedColumnData: {
    type: Object,
    default: undefined,
  },
  codelistUid: {
    type: String,
    default: undefined,
  },
  filtersModifyFunction: {
    type: Function,
    default: undefined,
  },

  // Sorting & pagination
  initialSortBy: {
    type: Array,
    default: () => [],
  },
  itemsPerPage: {
    type: Number,
    default: null,
  },
  itemsPerPageOptions: {
    type: Array,
    default: null,
  },

  // Columns
  modifiableTable: {
    type: Boolean,
    default: true,
  },
  modifyOnlyColumns: {
    type: Boolean,
    default: false,
  },
  // The consumer draws the rows itself (e.g. Reorder content mode), with cells
  // in the order its headers are declared in; the columns follow that order.
  hideDefaultBody: {
    type: Boolean,
    default: false,
  },
  // Set by a consumer that draws those rows from the exposed `shownColumns`, so
  // the user's column order can be kept while `hideDefaultBody` is on.
  cellsFollowColumns: {
    type: Boolean,
    default: false,
  },
  // The columns keep the order the headers are declared in, whatever order the
  // user has set for this table, and the picker does not let them change it.
  lockColumnOrder: {
    type: Boolean,
    default: false,
  },
  showColumnNamesToggleButton: {
    type: Boolean,
    default: false,
  },

  // Export config: { objectLabel, dataUrl, dataUrlParams }
  exportConfig: {
    type: Object,
    default: undefined,
  },
  exportVisibleColumnsOnly: {
    type: Boolean,
    default: false,
  },

  // History config: { dataFetcher, title, htmlFields, simpleStyling, changeField, changeFieldLabel, excludedHeaders, externalHeaders }
  historyConfig: {
    type: Object,
    default: undefined,
  },

  // Loading
  loadingWatcher: {
    type: Boolean,
    required: false,
  },

  // Unique identifier for localStorage column persistence when multiple tables share the same route
  tableId: {
    type: String,
    default: '',
  },
})
const emit = defineEmits(['filter', 'customSort'])

const { t } = useI18n()
const appStore = useAppStore()
const featureFlagsStore = useFeatureFlagsStore()
const tablesLayoutStore = useTablesLayoutStore()
const route = useRoute()
const storageKey = computed(() =>
  props.tableId ? `${route.path}::${props.tableId}` : route.path
)
const columnValueIndex = ref('')
const tableRoot = ref(null)
// Range objects contributed by this instance to the shared Highlight.
const instanceHighlightRanges = new Set()
const loading = ref(true)
const showSelectBoxes = ref(false)
const showFilterBar = ref(false)
const shownColumns = ref([])
const selected = ref([])
const search = ref('')
const itemsToFilter = ref([])
const historyItems = ref([])
const historyItemsTotal = ref(0)
const historyComparisonItems = ref([])
let historyRequestId = 0
let historyOptions = null
const historyPageCache = new Map()
const apiParams = new Map()
const trigger = ref(0)
const showColumnNames = ref(false)
const showHistory = ref(false)
const sortBy = ref(props.initialSortBy)
const selectedColumnData = ref({})
const confirm = ref()
const selectedColumns = ref([])
// Keys in the user's column order; null until they reorder, then the headers'
// own order applies.
const columnOrder = ref(null)
const loadFilters = ref(false)
const externalColumns = ref([])
const currentPageNumber = ref(1)
const currentItemsPerPageValue = ref(25)

const headerActions = [
  {
    label: t('NNTable.sort_asc'),
    click: sortAscending,
    available: true,
  },
  {
    label: t('NNTable.sort_desc'),
    click: sortDescending,
    available: true,
  },
  {
    label: t('NNTable.add_to_filter'),
    click: addToFilter,
    available: Boolean(!props.disableFiltering),
    availableFor: canFilter,
  },
  {
    label: t('NNTable.hide_column'),
    click: hideColumn,
    available: true,
  },
]
let timeout
let savedOptions = {}
const savedFilters = ref('{}')

const orderedHeaders = computed(() =>
  applyColumnOrder(props.headers, columnOrder.value)
)
const columnOrderLocked = computed(
  () =>
    props.lockColumnOrder ||
    (props.hideDefaultBody && !props.cellsFollowColumns)
)
const displayHeaders = computed(() =>
  columnOrderLocked.value ? props.headers : orderedHeaders.value
)
// Pinned columns sit left of the reorderable ones in the table, so the picker
// lists them first and only the rest can be dragged.
const pinnedColumns = computed(() =>
  displayHeaders.value.filter(
    (header) => header.title !== '' && !isReorderable(header)
  )
)
const reorderableColumns = computed(() =>
  displayHeaders.value.filter(isReorderable)
)
// The drag library reorders this list itself while a column is being dragged
// and the rows are rendered from it, so it is kept apart from the computed.
const draggableColumns = shallowRef([])
watch(
  reorderableColumns,
  (columns) => {
    draggableColumns.value = columns
  },
  { immediate: true }
)

const computedItemsPerPage = computed(() => {
  return props.itemsPerPage ? props.itemsPerPage : appStore.rowsPerPage
})
const computedItemsPerPageOptions = computed(() => {
  return props.itemsPerPageOptions
    ? props.itemsPerPageOptions
    : tablesConstants.ITEMS_PER_PAGE_OPTIONS
})
// A header with `fixed: true` stays pinned to the left while the table scrolls
// sideways; the `actions` column is always pinned. Vuetify offsets each pinned
// column by the declared `width` of the ones before it, so those need a numeric
// width. The icon-only `actions` column therefore gets a fixed, exact width.
// Keep pinned columns adjacent, right after `actions`.
const ACTIONS_COLUMN_WIDTH = 45
const iconOnlyActionsProps = { class: 'nn-actions-column' }
function isIconOnlyActions(header) {
  return header.key === 'actions' && header.title === ''
}
const tableHeaders = computed(() =>
  shownColumns.value.map((header) => {
    if (header.key !== 'actions') {
      return header
    }
    if (!isIconOnlyActions(header)) {
      return { ...header, fixed: 'start' }
    }
    return {
      ...header,
      fixed: 'start',
      width: ACTIONS_COLUMN_WIDTH,
      minWidth: ACTIONS_COLUMN_WIDTH,
      headerProps: iconOnlyActionsProps,
      cellProps: iconOnlyActionsProps,
    }
  })
)
const historyHeaders = computed(() => {
  if (props.historyConfig?.externalHeaders) {
    return props.historyConfig.externalHeaders
  }
  const result = [...props.headers]
  result.unshift({
    title: t('_global.uid'),
    key: props.itemValue,
  })
  return result
})

watch(
  () => props.headers,
  () => {
    if (externalColumns.value.length > 0) {
      shownColumns.value = externalColumns.value
      selectedColumns.value = externalColumns.value
      externalColumns.value = []
    } else {
      updateColumns()
    }
  }
)
watch(
  () => props.loadingWatcher,
  (value) => {
    loading.value = value
  }
)
watch(
  () => props.items,
  (val) => {
    if (val !== undefined) {
      loading.value = false
    }
  }
)
watch(showSelectBoxes, (val) => {
  if (!val) {
    selected.value = []
  }
})
// updateColumns() reassigns selectedColumns on mount, so this also runs on
// mount; that first save is what records `known` for legacy layouts.
watch([selectedColumns, columnOrder], () => {
  const arr = displayHeaders.value.filter(function (item) {
    return (
      item.title === '' ||
      selectedColumns.value.find((ele) => ele.key === item.key)
    )
  })
  shownColumns.value = arr.map((e) => ({ ...e, sortable: false }))
  if (props.modifiableTable || props.modifyOnlyColumns) {
    persistColumnLayout(shownColumns.value.map((header) => header.key))
  }
})
// Re-sorts the columns already shown, so a column hidden from its header menu
// stays hidden when the consumer switches the body.
watch(columnOrderLocked, () => {
  const rank = new Map(
    displayHeaders.value.map((header, index) => [header.key, index])
  )
  const rankOf = (column) => rank.get(column.key) ?? rank.size
  shownColumns.value = [...shownColumns.value].sort(
    (a, b) => rankOf(a) - rankOf(b)
  )
})
watch(
  () => props.showSelect,
  (value) => {
    showSelectBoxes.value = value
  }
)
// What the API says overrides what the table declares for a column
// The API declares a column as boolean: its filter needs no list of values
function isBooleanColumn(column) {
  return fieldType(props.tableSchema, column.key) === 'boolean'
}
function canFilter(header) {
  return (
    header.key !== 'actions' &&
    !header.noFilter &&
    isFilterable(props.tableSchema, header.key)
  )
}
watch(
  () => props.tableSchema,
  () => {
    itemsToFilter.value = itemsToFilter.value.filter((item) =>
      isFilterable(props.tableSchema, item.key)
    )
  }
)
watch(itemsToFilter, () => {
  apiParams.forEach((value, key) => {
    const check = (obj) => obj.key === key
    if (!itemsToFilter.value.some(check)) {
      apiParams.delete(key)
    }
  })
})

watch(search, (newValue, oldValue) => {
  if (newValue !== oldValue) {
    currentPageNumber.value = 1
  }
})

// Ways of searching a user can choose from, in the order they are offered
const SEARCH_MODES = ['contains', 'word', 'fulltext', 'semantic']
// These modes order the results by relevance and are not filters
const RANKED_SEARCH_MODES = ['fulltext', 'semantic']
// Without a schema nothing says what the API can do: only the owner of the
// table can allow semantic search, and full-text search is not offered
const SEARCH_MODES_WITHOUT_SCHEMA = ['contains', 'word', 'semantic']
function searchModeDisabledReason(mode) {
  if (mode === 'semantic' && props.semanticSearchDisabledReason) {
    return props.semanticSearchDisabledReason
  }
  const modeSchema = findSearchMode(props.tableSchema, mode)
  return modeSchema && !modeSchema.enabled
    ? t('SearchField.mode_disabled')
    : null
}
const searchModeOptions = computed(() =>
  SEARCH_MODES.filter((mode) =>
    props.tableSchema
      ? Boolean(findSearchMode(props.tableSchema, mode))
      : SEARCH_MODES_WITHOUT_SCHEMA.includes(mode)
  )
    .filter(
      (mode) =>
        mode !== 'semantic' ||
        (props.allowSemanticSearch &&
          featureFlagsStore.getFeatureFlag('semantic_search'))
    )
    .map((mode) => ({
      mode,
      title: t(`SearchField.mode_${mode}`),
      description: t(`SearchField.mode_${mode}_description`),
      disabledReason: searchModeDisabledReason(mode),
    }))
)
// What the user preferred, when that is not available in this table or without
// the feature flag, falls back to full-text (semantic only) and then to contains
const SEARCH_MODE_FALLBACKS = {
  semantic: ['semantic', 'fulltext', 'contains'],
  fulltext: ['fulltext', 'contains'],
  word: ['word', 'contains'],
  contains: ['contains'],
}
const isModeAvailable = (mode) =>
  searchModeOptions.value.some(
    (option) => option.mode === mode && !option.disabledReason
  )
const defaultSearchMode = computed(() => {
  if (!props.advancedSearch) {
    return 'contains'
  }
  const candidates =
    SEARCH_MODE_FALLBACKS[appStore.defaultSearchMode] ??
    SEARCH_MODE_FALLBACKS.fulltext
  return candidates.find(isModeAvailable) ?? 'contains'
})
// The mode the user picked in this table, kept apart so that it is the preference
// that applies until a choice is made
const pickedSearchMode = ref(null)
const searchMode = computed({
  get: () =>
    pickedSearchMode.value && isModeAvailable(pickedSearchMode.value)
      ? pickedSearchMode.value
      : defaultSearchMode.value,
  set: (mode) => {
    pickedSearchMode.value = mode
  },
})
watch(searchMode, () => {
  // The default settling (schema or preferences loading) changes nothing
  // visible while nothing is searched
  if (!pickedSearchMode.value && !search.value) {
    return
  }
  currentPageNumber.value = 1
  filterTable({ ...savedOptions, page: 1 })
})

// The fields a user ticked to search, by search type: a type without an entry
// searches its default fields, as declared by the schema
const SEARCH_FIELDS_STORAGE_KEY = 'searchFields'
function readStoredSearchFields() {
  try {
    const stored = JSON.parse(localStorage.getItem(SEARCH_FIELDS_STORAGE_KEY))
    const selection = stored?.[storageKey.value]
    return selection && !Array.isArray(selection) ? selection : {}
  } catch {
    return {}
  }
}
function storeSearchFields(selection) {
  try {
    const stored =
      JSON.parse(localStorage.getItem(SEARCH_FIELDS_STORAGE_KEY)) ?? {}
    if (Object.keys(selection).length) {
      stored[storageKey.value] = selection
    } else {
      delete stored[storageKey.value]
    }
    localStorage.setItem(SEARCH_FIELDS_STORAGE_KEY, JSON.stringify(stored))
  } catch {
    // Storage is unavailable: the selection is just not remembered
  }
}
const selectedSearchFields = ref(readStoredSearchFields())

const supportedSearchFields = computed(
  () => findSearchMode(props.tableSchema, searchMode.value)?.fields ?? []
)
// The fields searched by default, among those the search type supports
const defaultSearchFields = computed(() =>
  props.tableSchema
    ? props.tableSchema.search.default_fields.filter((key) =>
        supportedSearchFields.value.includes(key)
      )
    : []
)
// The fields searched: those ticked that the search type supports, or else the default ones
const effectiveSearchFields = computed({
  get() {
    const chosen = (selectedSearchFields.value[searchMode.value] ?? []).filter(
      (key) => supportedSearchFields.value.includes(key)
    )
    return chosen.length ? chosen : defaultSearchFields.value
  },
  set(keys) {
    const ordered = searchableKeys(props.tableSchema).filter((key) =>
      keys.includes(key)
    )
    const selection = { ...selectedSearchFields.value }
    if (sameKeys(ordered, defaultSearchFields.value)) {
      delete selection[searchMode.value]
    } else {
      selection[searchMode.value] = ordered
    }
    selectedSearchFields.value = selection
  },
})
function resetSearchFields() {
  const selection = { ...selectedSearchFields.value }
  delete selection[searchMode.value]
  selectedSearchFields.value = selection
}
const searchFieldsModified = computed(
  () =>
    Boolean(props.tableSchema) &&
    !sameKeys(effectiveSearchFields.value, defaultSearchFields.value)
)
// null when the default fields are searched: the API then decides which
const searchFieldsParam = computed(() =>
  searchFieldsModified.value ? effectiveSearchFields.value.join(',') : null
)
function searchFieldTitle(key) {
  return (
    props.searchFieldLabels[key] ??
    props.headers.find((header) => header.key === key)?.title ??
    key
  )
}
// A field with no column and no label could only be named by its key: it is left out
const searchFieldOptions = computed(() =>
  props.tableSchema
    ? searchableKeys(props.tableSchema)
        .filter(
          (key) =>
            key in props.searchFieldLabels ||
            props.headers.some((header) => header.key === key)
        )
        .map((key) => ({
          key,
          title: searchFieldTitle(key),
          supported: supportedSearchFields.value.includes(key),
        }))
    : []
)
watch(selectedSearchFields, (keys) => {
  storeSearchFields(keys)
  currentPageNumber.value = 1
  filterTable({ ...savedOptions, page: 1 })
})

// The columns the search field looks into, marked in the table header while the
// user is working with the search box
const searchBoxActive = ref(false)
const searchedColumnKeys = computed(() =>
  props.advancedSearch && props.tableSchema && searchBoxActive.value
    ? new Set(effectiveSearchFields.value)
    : new Set()
)

const searchedFieldsText = computed(() =>
  props.tableSchema
    ? effectiveSearchFields.value.map(searchFieldTitle).join(', ')
    : props.searchFields.join(', ')
)
const searchHint = computed(() => {
  if (!searchedFieldsText.value) {
    return t('SearchField.hint_all_fields')
  }
  const hintKeys = {
    fulltext: 'SearchField.hint_fulltext',
    semantic: 'SearchField.hint_semantic',
  }
  return t(hintKeys[searchMode.value] ?? 'SearchField.hint_fields', {
    fields: searchedFieldsText.value,
  })
})
const showSearchHint = computed(
  () =>
    props.advancedSearch &&
    (!props.hideSearchField || props.onlyTextSearch) &&
    Boolean(searchHint.value)
)

onMounted(() => {
  showSelectBoxes.value = props.showSelect
  tablesLayoutStore.initiateColumns()
  updateColumns()

  // Initialize pagination state
  currentItemsPerPageValue.value = computedItemsPerPage.value

  if (props.showFilterBarByDefault) {
    itemsToFilter.value = props.headers.filter(canFilter)
  } else if (props.defaultFilters) {
    itemsToFilter.value = props.defaultFilters
  } else if (
    !props.defaultFilters &&
    !props.disableFiltering &&
    !props.onlyTextSearch
  ) {
    itemsToFilter.value = shownColumns.value.filter(canFilter)
  }
  if (props.items && props.items.length) {
    loading.value = false
  }
  if (props.initialFilters !== undefined) {
    selectedColumnData.value = props.initialFilters
    const filters = {}
    for (const key in props.initialFilters) {
      filters[key] = { v: props.initialFilters[key] }
      apiParams.set(key, props.initialFilters[key])
    }
    filters.value = JSON.stringify(filters)
  }
})

let cleanupHeaderListeners = null

onUpdated(() => {
  if (cleanupHeaderListeners) {
    cleanupHeaderListeners()
  }

  const headers = document.querySelectorAll(
    'div[class*="v-window-item--active"] th'
  )
  const handlers = []

  for (let index = 0; index < shownColumns.value.length; index++) {
    const header = headers[index]
    if (!header) {
      continue
    }
    const onMouseover = () => {
      const realIndex = showSelectBoxes.value ? index - 1 : index
      if (realIndex >= 0) {
        columnValueIndex.value = shownColumns.value[realIndex].key
      }
    }
    const onMouseleave = () => {
      columnValueIndex.value = ''
    }
    header.addEventListener('mouseover', onMouseover)
    header.addEventListener('mouseleave', onMouseleave)
    handlers.push({ header, onMouseover, onMouseleave })
  }

  cleanupHeaderListeners = () => {
    handlers.forEach(({ header, onMouseover, onMouseleave }) => {
      header.removeEventListener('mouseover', onMouseover)
      header.removeEventListener('mouseleave', onMouseleave)
    })
  }

  highlightSearchMatches()
})

onUnmounted(() => {
  if (cleanupHeaderListeners) {
    cleanupHeaderListeners()
  }
  removeRangesFromSharedHighlight(instanceHighlightRanges)
  instanceHighlightRanges.clear()
})

function enableFiltering() {
  showFilterBar.value = !showFilterBar.value
  loadFilters.value = true
}

// Highlights the currently searched text within the rendered table cells only
// (i.e. the data actually displayed, not the full API objects).
function highlightSearchMatches() {
  if (typeof CSS === 'undefined' || !CSS.highlights || !window.Highlight) {
    return
  }
  // Clear only this instance's previously registered ranges so other
  // NNTable instances keep their highlights intact.
  removeRangesFromSharedHighlight(instanceHighlightRanges)
  instanceHighlightRanges.clear()
  const term = (search.value || '').trim()
  if (!term || !tableRoot.value) {
    return
  }
  const lowerTerm = term.toLowerCase()
  const cells = tableRoot.value.querySelectorAll('table tbody td')
  const ranges = []
  cells.forEach((cell) => {
    const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT)
    let node
    while ((node = walker.nextNode())) {
      const text = node.nodeValue
      if (!text) {
        continue
      }
      const lowerText = text.toLowerCase()
      let fromIndex = 0
      let matchIndex = lowerText.indexOf(lowerTerm, fromIndex)
      while (matchIndex !== -1) {
        const range = document.createRange()
        range.setStart(node, matchIndex)
        range.setEnd(node, matchIndex + term.length)
        ranges.push(range)
        fromIndex = matchIndex + term.length
        matchIndex = lowerText.indexOf(lowerTerm, fromIndex)
      }
    }
  })
  if (ranges.length) {
    const highlight = getSharedHighlight()
    if (highlight) {
      ranges.forEach((range) => {
        highlight.add(range)
        instanceHighlightRanges.add(range)
      })
    }
  }
}

function titledColumnKeys(headers) {
  return headers
    .filter((header) => header.title !== '')
    .map((header) => header.key)
}

function persistColumnLayout(visibleKeys) {
  if (!props.headers.length) {
    return
  }
  const layoutMap = new Map()
  layoutMap.set(
    storageKey.value,
    mergeLayoutForSave(
      tablesLayoutStore.columns[storageKey.value],
      visibleKeys,
      props.headers.map((header) => header.key),
      // The table id can change under a mounted table, leaving the order of the
      // previous layout in columnOrder; a locked table has no order to save.
      columnOrderLocked.value ? null : columnOrder.value
    )
  )
  tablesLayoutStore.setColumns(layoutMap)
}

// The menu content is created anew each time the menu opens, so the drag
// library is attached to the list from a function ref rather than once. Vue
// calls a function ref on every patch, hence the same-element bail-out: the
// library already follows changes to the rows with its own MutationObserver.
let columnListEl = null
function bindColumnList(el) {
  if (el === columnListEl) {
    return
  }
  if (columnListEl) {
    tearDown(columnListEl)
    columnListEl = null
  }
  if (el) {
    columnListEl = el
    dragAndDrop({
      parent: el,
      values: draggableColumns,
      dragHandle: '.columnDragHandle',
      onDragend: saveDraggedColumnOrder,
    })
  }
}

function saveDraggedColumnOrder({ values }) {
  const keys = values.map((header) => header.key)
  const current = reorderableColumns.value.map((header) => header.key)
  if (
    keys.length !== current.length ||
    keys.every((key, index) => key === current[index])
  ) {
    return
  }
  let next = 0
  columnOrder.value = orderedHeaders.value.map((header) =>
    isReorderable(header) ? keys[next++] : header.key
  )
}

function updateColumns() {
  if (!props.modifiableTable && !props.modifyOnlyColumns) {
    if (props.defaultHeaders && props.defaultHeaders.length !== 0) {
      shownColumns.value = props.defaultHeaders
    } else {
      shownColumns.value = JSON.parse(JSON.stringify(props.headers))
    }
    return
  }
  const defaultSource =
    props.defaultHeaders && props.defaultHeaders.length !== 0
      ? props.defaultHeaders
      : props.headers
  // Keys absent from `known` were added after the user last saw this table,
  // so they follow the default instead of inheriting "off" from the cache.
  const visibleKeys = resolveVisibleKeys(
    tablesLayoutStore.columns[storageKey.value],
    titledColumnKeys(props.headers),
    titledColumnKeys(defaultSource)
  )
  const savedOrder = tablesLayoutStore.columns[storageKey.value]?.order
  columnOrder.value = savedOrder
    ? resolveColumnOrder(
        savedOrder,
        props.headers.map((header) => header.key)
      )
    : null
  const visible = new Set(visibleKeys)
  shownColumns.value = displayHeaders.value
    .filter((header) => header.title === '' || visible.has(header.key))
    .map((header) => ({ ...header }))
  selectedColumns.value = props.headers.filter((header) =>
    shownColumns.value.some((column) => column.key === header.key)
  )
}
function headersHasAction() {
  return Boolean(props.headers.find((ele) => ele.title === ''))
}
function getValueByColumn(item, columnName) {
  const keys = columnName.split('.')
  return keys.reduce((acc, key) => (acc ? acc[key] : undefined), item)
}
// Resolves what a cell displays. A header may declare `fallbackKey` for a
// `key` that runs through a nullable object — e.g. a study activity instance
// reduced to a placeholder, where the instance name is gone but the activity
// name is still there. `key` is left untouched because it doubles as the
// server-side sort/filter field; only the displayed value falls back.
// Only a genuinely absent value falls back — matching the "value is not None
// and value != ''" rule the API-side export resolver uses, so a legitimate 0 or
// false is displayed rather than being mistaken for a missing value.
//
// `key` is the server-side sort/filter field, so it has to name a scalar. When
// what should be displayed differs from what should be sorted — e.g. a dose
// value rendered as "10 mg" but sorted numerically — a header may set
// `displayKey` for rendering and leave `key` pointing at the sortable scalar.
function getCellValue(item, header) {
  const value = getValueByColumn(item, header.displayKey || header.key)
  const isMissing = value === null || value === undefined || value === ''
  if (isMissing && header.fallbackKey) {
    return getValueByColumn(item, header.fallbackKey)
  }
  return value
}
function getHeaderSlotName(header) {
  return `header.${header.key}`
}
function getColumnInitialData(column) {
  return props.initialColumnData
    ? props.initialColumnData[column.key]
    : undefined
}
function getColumnFixedData(column) {
  return props.fixedColumnData ? props.fixedColumnData[column.key] : undefined
}
function getColumnSelectedData(column) {
  return selectedColumnData.value
    ? selectedColumnData.value[column.key]
    : undefined
}
function sortAscending(header) {
  sortBy.value = [{ key: header.sortKey || header.key, order: 'asc' }]
  filterTable()
}
function sortDescending(header) {
  sortBy.value = [{ key: header.sortKey || header.key, order: 'desc' }]
  filterTable()
}
function disableColumnSwitch(column) {
  const firstHeaderIndex = headersHasAction() ? 1 : 0
  return (
    selectedColumns.value.length === 1 + firstHeaderIndex &&
    column.title === selectedColumns.value[firstHeaderIndex].title
  )
}
function addToFilter(header) {
  if (
    itemsToFilter.value[
      itemsToFilter.value.findIndex((el) => el.key === header.key)
    ]
  ) {
    itemsToFilter.value.splice(
      itemsToFilter.value.findIndex((el) => el.key === header.key),
      1
    )
  } else {
    itemsToFilter.value.push(header)
  }
  showFilterBar.value = true
}
function hideColumn(header) {
  // With a picker, switching the column off there is enough: the selectedColumns
  // watcher rebuilds shownColumns and saves the layout. Assigning selectedColumns
  // on a table without one would rebuild shownColumns from nothing.
  if (selectedColumns.value.some((column) => column.key === header.key)) {
    selectedColumns.value = selectedColumns.value.filter(
      (column) => column.key !== header.key
    )
    return
  }
  shownColumns.value.splice(
    shownColumns.value.findIndex((el) => el.key === header.key),
    1
  )
  persistColumnLayout(shownColumns.value.map((column) => column.key))
}
function rowProps(data) {
  let result = props.subTables ? 'subRowsTable' : ''
  if (props.extraItemClass) {
    result += props.extraItemClass(data.item)
  }
  return {
    class: result,
  }
}
function clearFilters() {
  apiParams.clear()
  search.value = null
  trigger.value += 1
  currentPageNumber.value = 1
  emit('filter')
}
function columnFilter(params) {
  apiParams.set(params.column, params.data)
  savedOptions.page = 1
  currentPageNumber.value = 1
  filterTable()
}

function filterTable(options) {
  loading.value = true
  if (timeout) clearTimeout(timeout)

  if (options) {
    savedOptions = { ...savedOptions, ...options }
  } else {
    options = savedOptions || {}
  }

  // Reset to page 1 if search term changes
  if (options.search && options.search !== (savedOptions.search || '')) {
    options.page = 1
    savedOptions.page = 1
    currentPageNumber.value = 1
  }

  // Ensure page is never less than 1, and ignore Vuetify's page calculation when itemsLength is -1
  if (options.page && options.page < 1) {
    options.page = 1
    savedOptions.page = 1
    currentPageNumber.value = 1
  } else if (
    options.page &&
    options.page !== currentPageNumber.value &&
    props.itemsLength !== -1
  ) {
    // Only sync with Vuetify's page when we have a known total
    currentPageNumber.value = options.page
  }

  apiParams.delete('*')
  timeout = setTimeout(() => {
    if (options.sortBy === undefined) {
      options.sortBy = sortBy.value
    }
    for (const elem of apiParams.entries()) {
      if (elem[1].length === 0) {
        apiParams.delete(elem[0])
      }
    }
    const filterObj = {}
    for (const [key, values] of apiParams.entries()) {
      if (values.length === 0) continue
      filterObj[key] = { v: values }
    }
    // Merged here rather than stored in apiParams so a search on a field that
    // also has a column filter overrides it without erasing it. Without a
    // searchKey the search is not a filter: the owner reads the term from
    // `options.search` and sends it as a search.
    if (
      options.search &&
      props.searchKey &&
      !RANKED_SEARCH_MODES.includes(searchMode.value)
    ) {
      filterObj[props.searchKey] = { v: [options.search] }
    }
    const dateKeys = [
      'start_date',
      'name.start_date',
      'attributes.start_date',
      'Timestamp',
    ]
    for (const key of dateKeys) {
      if (filterObj[key]) {
        const vals = apiParams.get(key)
        filterObj[key].op = vals[0] === vals[1] ? 'co' : 'bw'
      }
    }
    const newFilters = JSON.stringify(filterObj)
    const filtersUpdated =
      savedFilters.value && newFilters !== savedFilters.value
    savedFilters.value = newFilters
    emit('filter', savedFilters.value, options, filtersUpdated)
  }, 500)
}
async function confirmExport(resolve) {
  if (!selected.value.length) {
    const msg = t('NNTable.export_confirmation')
    if (!(await confirm.value.open(msg, { type: 'warning' }))) {
      return resolve(false)
    }
  }
  resolve(true)
}
async function getHistoryData(options) {
  const normalizedOptions = {
    ...options,
    itemsPerPage:
      options.itemsPerPage > 0
        ? options.itemsPerPage
        : computedItemsPerPage.value,
  }
  historyOptions = normalizedOptions
  const requestId = ++historyRequestId
  loading.value = true
  try {
    const page = normalizedOptions.page || 1
    const pageSize = normalizedOptions.itemsPerPage
    const pageKey = getHistoryPageKey(page, pageSize)
    const cachedItems = historyPageCache.get(pageKey)
    const resp = cachedItems
      ? { items: cachedItems, total: historyItemsTotal.value }
      : await props.historyConfig.dataFetcher(normalizedOptions)
    if (requestId !== historyRequestId) return

    if (resp.items) {
      historyItems.value = resp.items
      historyItemsTotal.value = resp.total
      historyPageCache.set(pageKey, resp.items)
      historyComparisonItems.value = await getHistoryComparisonItems(
        normalizedOptions,
        resp.total,
        requestId
      )
      if (requestId !== historyRequestId) return
    } else {
      historyItems.value = resp
      historyItemsTotal.value = resp.length
      historyComparisonItems.value = resp
    }
  } finally {
    if (requestId === historyRequestId) loading.value = false
  }
}
async function getHistoryComparisonItems(options, total, requestId) {
  const page = options.page || 1
  const pageSize = options.itemsPerPage
  if (!pageSize || pageSize < 1 || total <= pageSize) {
    return historyItems.value
  }

  const lastPage = Math.ceil(total / pageSize)
  const pages = [page - 1, page, page + 1].filter(
    (pageNumber) => pageNumber >= 1 && pageNumber <= lastPage
  )
  await Promise.all(
    pages.map(async (pageNumber) => {
      const pageKey = getHistoryPageKey(pageNumber, pageSize)
      if (historyPageCache.has(pageKey)) return
      const response = await props.historyConfig.dataFetcher({
        ...options,
        page: pageNumber,
      })
      if (requestId !== historyRequestId) return
      historyPageCache.set(pageKey, response.items || [])
    })
  )
  return pages.flatMap(
    (pageNumber) =>
      historyPageCache.get(getHistoryPageKey(pageNumber, pageSize)) || []
  )
}
function getHistoryPageKey(page, pageSize) {
  return `${pageSize}:${page}`
}
async function openHistory() {
  historyPageCache.clear()
  historyItems.value = []
  historyItemsTotal.value = 0
  historyComparisonItems.value = []
  showHistory.value = true
  if (historyOptions) await getHistoryData(historyOptions)
}
function closeHistory() {
  historyRequestId += 1
  loading.value = false
  showHistory.value = false
}
function customSort(data) {
  emit('customSort', data)
}
function setExternalColumns(columns) {
  externalColumns.value = columns
}
function updatePage(newPage, itemsPerPage) {
  // Ensure page number is never less than 1
  const validPage = Math.max(1, newPage)
  currentPageNumber.value = validPage
  currentItemsPerPageValue.value = itemsPerPage
  const newOptions = {
    ...savedOptions,
    page: validPage,
    itemsPerPage: itemsPerPage,
  }
  filterTable(newOptions)
}
function updateItemsPerPage(newItemsPerPage) {
  currentPageNumber.value = 1
  currentItemsPerPageValue.value = newItemsPerPage
  const newOptions = {
    ...savedOptions,
    page: 1,
    itemsPerPage: newItemsPerPage,
  }
  filterTable(newOptions)
}

function handleTableOptionsUpdate(options) {
  // Prevent page 0 or negative pages from ever being processed
  if (options.page && options.page < 1) {
    options.page = 1
  }

  // When itemsLength is -1, ignore Vuetify's page calculations completely
  if (props.itemsLength === -1) {
    // Only update if it's a legitimate change (search, sort, items per page)
    const legitimateUpdate =
      options.search !== undefined ||
      options.sortBy !== undefined ||
      (options.itemsPerPage &&
        options.itemsPerPage !== currentItemsPerPageValue.value)

    if (legitimateUpdate) {
      // Keep our current page unless it's a search/filter change
      if (options.search !== undefined) {
        options.page = 1
        currentPageNumber.value = 1
      } else {
        options.page = currentPageNumber.value
      }
    } else {
      // Ignore page-only updates when total is unknown
      return
    }
  }

  filterTable(options)
}

function getPaginationStartNumber() {
  return (currentPageNumber.value - 1) * currentItemsPerPageValue.value + 1
}

function getPaginationEndNumber() {
  if (currentItemsPerPageValue.value === -1) {
    return props.items.length
  }

  if (props.itemsLength === -1) {
    return currentPageNumber.value * currentItemsPerPageValue.value
  }

  return Math.min(
    currentPageNumber.value * currentItemsPerPageValue.value,
    props.itemsLength
  )
}

function getPaginationTotalDisplay() {
  return props.itemsLength === -1 ? 'many' : props.itemsLength
}

defineExpose({
  filterTable,
  clearFilters,
  selected,
  setExternalColumns,
  search,
  searchMode,
  searchFieldsParam,
  selectedColumns,
  shownColumns,
  showFilterBar,
  loadFilters,
})
</script>

<style>
.disableUpperCase {
  text-transform: capitalize;
}
::highlight(nn-search-highlight) {
  background-color: #ffe28a;
  color: rgba(0, 0, 0, 0.87);
}
.headerRow {
  flex-wrap: unset;
  max-height: 16px;
}
.nn-searched-column {
  text-decoration: underline;
  text-decoration-color: rgb(var(--v-theme-nnSeaBlue300));
  text-decoration-thickness: 3px;
  text-underline-offset: 5px;
}
.fontSize16 {
  font-size: 16px !important;
}
.columnList {
  border-radius: 15px !important;
  max-height: 600px !important;
}
.columnDragHandle {
  cursor: grab;
}
.filteringBar {
  height: 50px;
  border-radius: 4px;
}

.v-text-field .v-input__control .v-input__slot .v-text-field__slot {
  display: flex !important;
  min-height: 30px;
}

.v-text-field:not(.v-select--is-multi):not(.v-textarea--auto-grow)
  .v-input__control
  .v-input__slot {
  height: 30px !important;
}

.subRowsTable {
  background-color: #e3f2fd;
}
.subRowsTable > .v-data-table-column--fixed {
  background-color: #e3f2fd;
}
.v-data-table .nn-actions-column {
  padding-right: 0 !important;
}

.searchFieldLabel.v-text-field label {
  font-size: 14px;
}
.scale80 {
  scale: 80%;
  /* Row width follows the label; scaling around the centre would shift the left edge per row */
  transform-origin: left center;
}
.clearAllBtn {
  color: rgb(var(--v-theme-nnBaseBlue)) !important;
}

/* Prevent the "Select rows" switch label from wrapping/shrinking */
.selectRowsSwitch {
  flex-shrink: 0;
}

.selectRowsSwitch :deep(.v-label) {
  white-space: nowrap;
}

/* Essential search container styling */
.search-container {
  min-height: 42px;
  padding-left: 0 !important;
  margin-left: 0 !important;
}

.searchFieldLabel.v-text-field {
  margin-left: 0 !important;
}

.searchFieldLabel.v-text-field :deep(.v-field__outline) {
  border-radius: 4px !important;
}

/* Only essential card styling */
:deep(.v-card) {
  border-radius: 0 !important;
  overflow: visible;
}

:deep(.v-card-title) {
  padding-left: 0 !important;
  padding-right: 16px;
}

/* Search field white background */
.searchFieldLabel.v-text-field .v-field__overlay,
[data-cy='search-field'] .v-field__overlay {
  background-color: white !important;
  opacity: 1 !important;
}

/* Ensure text remains visible */
.searchFieldLabel.v-text-field input {
  color: rgba(0, 0, 0, 0.87) !important;
}

/* Essential white background styles */
.v-field__overlay {
  background-color: white !important;
  opacity: 1 !important;
}
</style>
