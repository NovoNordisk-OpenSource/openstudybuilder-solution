<template>
  <div class="search-field-container d-flex align-center">
    <v-text-field
      ref="searchFieldRef"
      v-model="search"
      clearable
      clear-icon="mdi-close"
      prepend-inner-icon="mdi-magnify"
      :label="
        MODE_LABELS[searchMode]
          ? $t(MODE_LABELS[searchMode])
          : $t('_global.search')
      "
      single-line
      color="nnBaseBlue"
      hide-details
      style="width: 300px"
      class="searchFieldLabel ml-0"
      data-cy="search-field"
      v-bind="$attrs"
      @update:focused="textFocused = $event"
    >
      <template #append-inner>
        <v-menu
          v-model="menuOpen"
          :close-on-content-click="false"
          :open-on-click="false"
          :target="searchFieldRef?.$el"
          location="bottom end"
        >
          <template #activator="{ props: menuProps }">
            <v-badge
              dot
              color="nnBaseBlue"
              :model-value="hasActiveOption"
              offset-x="4"
              offset-y="4"
            >
              <v-btn
                icon
                variant="text"
                size="x-small"
                color="nnBaseBlue"
                data-cy="advanced-search-button"
                v-bind="menuProps"
                @mousedown.stop
                @pointerdown="onPressStart"
                @contextmenu.prevent
                @click.stop="onButtonClick"
              >
                <v-icon
                  :icon="BUTTON_ICONS[searchMode] ?? 'mdi-tune-variant'"
                />
                <v-tooltip
                  activator="parent"
                  location="bottom"
                  :disabled="quickOpen"
                >
                  {{
                    $t('SearchField.options_tooltip', {
                      mode: selectedModeOption?.title ?? '',
                    })
                  }}
                </v-tooltip>
              </v-btn>
            </v-badge>
          </template>

          <v-card width="360" data-cy="advanced-search-menu">
            <v-card-title class="text-h6 pb-2">
              {{ $t('SearchField.options_title') }}
            </v-card-title>
            <v-divider />
            <v-card-text class="pt-4 pb-3">
              <div class="text-subtitle-2 font-weight-bold mb-2">
                {{ $t('SearchField.search_type') }}
              </div>
              <v-btn-toggle
                v-model="searchType"
                mandatory
                divided
                variant="outlined"
                density="compact"
                color="nnBaseBlue"
                class="layoutSelector w-100"
                data-cy="search-mode-group"
              >
                <v-btn
                  v-for="option in typeOptions"
                  :key="option.mode"
                  :value="option.mode"
                  :disabled="Boolean(option.disabledReason)"
                  :title="option.disabledReason || undefined"
                  class="search-type-btn flex-grow-1"
                  :data-cy="`search-mode-${option.mode}`"
                >
                  <v-icon
                    v-if="option.mode === 'semantic'"
                    :icon="MODE_ICONS.semantic"
                    size="small"
                    start
                  />
                  {{ option.title }}
                </v-btn>
              </v-btn-toggle>
              <v-switch
                v-if="wordOption"
                v-model="wholeWords"
                :label="wordOption.title"
                :disabled="searchType !== 'contains' || wordDisabled"
                :title="wordOption.disabledReason || undefined"
                color="nnBaseBlue"
                hide-details
                class="mt-1"
                data-cy="search-mode-word"
              />
              <div
                v-if="selectedModeOption"
                class="text-caption text-medium-emphasis mt-1"
                data-cy="search-mode-description"
              >
                {{ selectedModeOption.description }}
              </div>
              <template v-if="searchFieldOptions.length">
                <div class="d-flex align-center mt-5">
                  <span class="text-subtitle-2 font-weight-bold">
                    {{ $t('SearchField.search_in') }}
                  </span>
                  <v-spacer />
                  <v-btn
                    v-if="searchFieldsModified"
                    variant="text"
                    size="small"
                    color="nnBaseBlue"
                    data-cy="reset-search-fields"
                    @click="emit('resetSearchFields')"
                  >
                    {{ $t('SearchField.reset_fields') }}
                  </v-btn>
                </div>
                <v-checkbox
                  v-for="option in searchFieldOptions"
                  :key="option.key"
                  v-model="searchFields"
                  :value="option.key"
                  :label="option.title"
                  :disabled="!option.supported || isLastSelected(option.key)"
                  :title="
                    option.supported
                      ? undefined
                      : $t('SearchField.field_unsupported')
                  "
                  hide-details
                  data-cy="search-in-field"
                />
                <div
                  v-if="lastFieldLocked"
                  class="text-caption text-medium-emphasis"
                  data-cy="search-in-last-field"
                >
                  {{ $t('SearchField.last_field') }}
                </div>
              </template>
            </v-card-text>
          </v-card>
        </v-menu>
        <v-menu
          v-model="quickOpen"
          :target="quickTarget"
          :open-on-click="false"
          :close-on-content-click="false"
          :close-on-back="false"
          persistent
          no-click-animation
          location="bottom end"
        >
          <v-list
            density="compact"
            class="quick-mode-list"
            data-cy="quick-mode-list"
          >
            <v-list-item
              v-for="option in searchModeOptions"
              :key="option.mode"
              :title="option.title"
              :prepend-icon="BUTTON_ICONS[option.mode]"
              :active="searchMode === option.mode"
              :class="{ 'quick-mode-hovered': quickHovered === option.mode }"
              :disabled="Boolean(option.disabledReason)"
              :data-quick-mode="option.mode"
              :data-disabled="option.disabledReason ? '' : undefined"
              color="nnBaseBlue"
            />
          </v-list>
        </v-menu>
      </template>
    </v-text-field>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'

defineOptions({
  inheritAttrs: false,
})

const props = defineProps({
  // Fields a user can search: { key, title, supported }, where supported tells
  // whether the current search type can search the field.
  searchFieldOptions: {
    type: Array,
    default: () => [],
  },
  searchFieldsModified: {
    type: Boolean,
    default: false,
  },
  // Ways of searching: { mode, title, description, disabledReason }, where a
  // disabledReason makes the option unavailable
  searchModeOptions: {
    type: Array,
    default: () => [],
  },
  // The search mode used until the user picks another one
  defaultSearchMode: {
    type: String,
    default: 'contains',
  },
})

const emit = defineEmits(['resetSearchFields'])

const search = defineModel('search', { type: String, default: '' })
// Keys of the fields searched
const searchFields = defineModel('searchFields', {
  type: Array,
  default: () => [],
})
// How the text is searched: contains, word, fulltext or semantic
const searchMode = defineModel('searchMode', {
  type: String,
  default: 'contains',
})

const MODE_ICONS = { fulltext: 'mdi-text-search', semantic: 'mdi-creation' }
// Icon of the options button, showing the chosen search mode
const BUTTON_ICONS = {
  contains: 'mdi-tune-variant',
  word: 'mdi-format-letter-matches',
  ...MODE_ICONS,
}
const MODE_LABELS = {
  fulltext: 'SearchField.fulltext_label',
  semantic: 'SearchField.semantic_label',
}

// Whether the user is working with the search: typing in the box or choosing
// its options. Lets the table mark the columns that are searched.
const active = defineModel('active', { type: Boolean, default: false })

const menuOpen = ref(false)
const textFocused = ref(false)
const searchFieldRef = ref(null)
watch(
  [textFocused, menuOpen],
  ([focused, open]) => {
    active.value = focused || open
  },
  { immediate: true }
)

const selectedModeOption = computed(() =>
  props.searchModeOptions.find((option) => option.mode === searchMode.value)
)

// The search types offered as buttons. Whole words is a refinement of the
// contains search, so it is a switch and not a button of its own.
const CONTAINS_MODES = ['contains', 'word']
const typeOptions = computed(() =>
  props.searchModeOptions.filter((option) => option.mode !== 'word')
)
const wordOption = computed(() =>
  props.searchModeOptions.find((option) => option.mode === 'word')
)
const wordDisabled = computed(() => Boolean(wordOption.value?.disabledReason))

// Kept apart from searchMode so the choice survives a visit to another type
const wholeWords = ref(searchMode.value === 'word')
watch(searchMode, (mode) => {
  if (CONTAINS_MODES.includes(mode)) {
    wholeWords.value = mode === 'word'
  }
})
const containsMode = computed(() =>
  wholeWords.value && !wordDisabled.value ? 'word' : 'contains'
)
const searchType = computed({
  get: () =>
    CONTAINS_MODES.includes(searchMode.value) ? 'contains' : searchMode.value,
  set: (type) => {
    searchMode.value = type === 'contains' ? containsMode.value : type
  },
})
// Holding the options button opens a small list of the modes: the one under
// the pointer when the button is released gets selected
const LONG_PRESS_MS = 250
const quickOpen = ref(false)
const quickTarget = ref(null)
const quickHovered = ref(null)
let pressTimer = null
let suppressClick = false

function modeUnderPointer(event) {
  const element = document.elementFromPoint(event.clientX, event.clientY)
  const mode = element?.closest('[data-quick-mode]')
  return mode && !mode.hasAttribute('data-disabled')
    ? mode.dataset.quickMode
    : null
}

function stopPress() {
  clearTimeout(pressTimer)
  window.removeEventListener('pointermove', onPressMove)
  window.removeEventListener('pointerup', onPressEnd)
  window.removeEventListener('pointercancel', onPressCancel)
}

function onPressMove(event) {
  quickHovered.value = modeUnderPointer(event)
}

function onPressEnd(event) {
  stopPress()
  if (!quickOpen.value) return
  const mode = modeUnderPointer(event)
  if (mode) {
    searchMode.value = mode
  }
  quickOpen.value = false
  quickHovered.value = null
}

function onPressCancel() {
  stopPress()
  quickOpen.value = false
  quickHovered.value = null
}

function onPressStart(event) {
  if (event.button !== 0) return
  suppressClick = false
  quickTarget.value = event.currentTarget
  window.addEventListener('pointermove', onPressMove)
  window.addEventListener('pointerup', onPressEnd)
  window.addEventListener('pointercancel', onPressCancel)
  pressTimer = setTimeout(() => {
    suppressClick = true
    menuOpen.value = false
    quickOpen.value = true
  }, LONG_PRESS_MS)
}

// A click that ends a long press must not toggle the options menu as well
function onButtonClick() {
  if (suppressClick) {
    suppressClick = false
    return
  }
  menuOpen.value = !menuOpen.value
}
onBeforeUnmount(stopPress)

watch(wholeWords, () => {
  if (searchType.value === 'contains') {
    searchMode.value = containsMode.value
  }
})

const hasActiveOption = computed(
  () =>
    searchMode.value !== props.defaultSearchMode || props.searchFieldsModified
)

// At least one field must stay searched: to replace a field, tick the other one first
function isLastSelected(key) {
  return searchFields.value.length === 1 && searchFields.value[0] === key
}

// Only worth saying when there is another field to tick instead
const lastFieldLocked = computed(
  () =>
    searchFields.value.length === 1 &&
    props.searchFieldOptions.some(
      (option) => option.supported && !searchFields.value.includes(option.key)
    )
)
</script>

<style scoped>
.quick-mode-list :deep(.quick-mode-hovered) {
  background: rgba(var(--v-theme-nnBaseBlue), 0.12);
}

.search-field-container {
  min-height: 42px;
}

.searchFieldLabel.v-text-field {
  margin-left: 0 !important;
}

.layoutSelector {
  border-color: rgb(var(--v-theme-nnBaseBlue));
}

.layoutSelector :deep(.v-btn) {
  text-transform: none;
}

.search-type-btn.v-btn--disabled {
  pointer-events: auto;
  cursor: not-allowed;
}

.searchFieldLabel.v-text-field label {
  font-size: 14px;
}

.searchFieldLabel.v-text-field :deep(input) {
  color: rgba(0, 0, 0, 0.87) !important;
}
</style>
