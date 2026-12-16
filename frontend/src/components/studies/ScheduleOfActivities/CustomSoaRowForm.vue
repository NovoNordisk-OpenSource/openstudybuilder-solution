<template>
  <v-card bg-color="dfltBackground" data-cy="form-body" rounded="xl">
    <v-card-title class="d-flex align-center">
      <span class="dialog-title">{{ title }}</span>
      <HelpButton :help-text="$t('_help.CustomSoaRowForm.general')" />
    </v-card-title>
    <v-divider />
    <v-card-text class="mt-4">
      <div class="bg-white">
        <v-form ref="observer">
          <v-text-field
            v-model="form.name"
            :label="$t('CustomSoaRowForm.name')"
            data-cy="custom-soa-row-name"
            color="nnBaseBlue"
            class="mb-2"
            :rules="[formRules.required]"
          />
          <v-radio-group
            v-model="form.level"
            :label="$t('CustomSoaRowForm.level')"
            data-cy="custom-soa-row-level"
            aria-required="true"
            color="nnBaseBlue"
            class="level-picker mb-10"
            :rules="[formRules.required]"
            :messages="[$t('CustomSoaRowForm.level_hint')]"
          >
            <v-row dense class="ml-n1">
              <v-col
                v-for="option in levelItems"
                :key="option.value"
                cols="12"
                sm="4"
                class="level-column d-flex"
              >
                <v-radio
                  :value="option.value"
                  class="level-option rounded-lg"
                  :class="{
                    'level-option--selected': form.level === option.value,
                  }"
                  data-cy="custom-soa-row-level-card"
                >
                  <template #label>
                    <div class="w-100">
                      <div class="level-option-title">{{ option.title }}</div>
                      <table
                        :class="['level-preview', LEVEL_CLASSES[option.value]]"
                        class="mt-3"
                        data-cy="custom-soa-row-level-preview"
                        aria-hidden="true"
                      >
                        <tbody>
                          <tr>
                            <td>{{ levelPreviewName }}</td>
                            <td />
                            <td />
                          </tr>
                        </tbody>
                      </table>
                      <div class="text-caption text-medium-emphasis mt-2">
                        {{ option.description }}
                      </div>
                    </div>
                  </template>
                </v-radio>
              </v-col>
            </v-row>
          </v-radio-group>
          <v-autocomplete
            v-model="form.activity_uids"
            :label="$t('CustomSoaRowForm.activities')"
            data-cy="custom-soa-row-activities"
            :items="activityItems"
            item-title="name"
            item-value="uid"
            color="nnBaseBlue"
            class="mb-4"
            multiple
            chips
            closable-chips
            :custom-filter="filterActivities"
          >
            <template #item="{ internalItem, props: itemProps }">
              <v-list-item
                v-bind="itemProps"
                class="activity-option"
                :subtitle="internalItem.raw.groupPath"
                :disabled="internalItem.raw.claimedByOther"
              />
            </template>
          </v-autocomplete>
          <v-radio-group
            v-model="form.type"
            :label="$t('CustomSoaRowForm.type')"
            class="mb-2"
          >
            <v-radio
              v-for="option in typeItems"
              :key="option.value"
              :value="option.value"
              data-cy="custom-soa-row-type"
              class="ml-4"
            >
              <template #label>
                <div class="px-2 py-1">
                  <div>{{ option.title }}</div>
                  <div class="type-hint text-medium-emphasis">
                    {{ option.hint }}
                  </div>
                </div>
              </template>
            </v-radio>
          </v-radio-group>
        </v-form>
      </div>
    </v-card-text>
    <v-divider />
    <v-card-actions class="pr-6 my-2">
      <v-spacer />
      <v-btn
        class="secondary-btn"
        variant="outlined"
        rounded
        width="120px"
        @click="close"
      >
        {{ $t('_global.cancel') }}
      </v-btn>
      <v-btn
        color="nnBaseBlue"
        rounded
        variant="flat"
        width="120px"
        :loading="working"
        data-cy="save-custom-soa-row"
        @click="submit"
      >
        {{ $t('_global.save') }}
      </v-btn>
    </v-card-actions>
  </v-card>
</template>

<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import study from '@/api/study'
import HelpButton from '@/components/tools/HelpButton.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'

/** The levels and types a custom row accepts, see StudyProtocolSoaCustomRowInput in the API. */
const CUSTOM_ROW_LEVELS = ['soaGroup', 'activityGroup', 'activitySubgroup']
const CUSTOM_ROW_TYPES = ['rollup', 'custom_group']
// Class of the row in the Protocol SoA table, see CUSTOM_ROW_STYLES in study_flowchart.py
const LEVEL_CLASSES = {
  soaGroup: 'soaGroup',
  activityGroup: 'group',
  activitySubgroup: 'subGroup',
}

const { t } = useI18n()
const formRules = inject('formRules')

const props = defineProps({
  /** The row being edited, or undefined when creating. */
  customRow: {
    type: Object,
    default: undefined,
  },
  /** All existing rows, used to grey out activities another row already claims. */
  existingRows: {
    type: Array,
    default: () => [],
  },
})
const emit = defineEmits(['close', 'save'])

const studiesGeneralStore = useStudiesGeneralStore()

const working = ref(false)
/**
 * The study activities available to link, with the library grouping they sit in. Those hidden in
 * the Protocol SoA too: a custom row gathers them as well, and gets their crosses, see
 * apply_custom_rows in api/clinical_mdr_api/services/studies/study_flowchart.py.
 */
const activityOptions = ref([])
const observer = ref()
// Mounted per opening, see ProtocolFlowchart.vue
const form = ref(
  props.customRow
    ? {
        name: props.customRow.name,
        level: props.customRow.level,
        type: props.customRow.type,
        activity_uids: [...(props.customRow.activity_uids || [])],
      }
    : {
        name: '',
        level: 'activitySubgroup',
        type: 'rollup',
        activity_uids: [],
      }
)

const title = computed(() =>
  props.customRow
    ? t('CustomSoaRowForm.edit_title')
    : t('CustomSoaRowForm.add_title')
)

const levelItems = computed(() =>
  CUSTOM_ROW_LEVELS.map((value) => ({
    value,
    title: t(`CustomSoaRowForm.level_${value}`),
    description: t(`CustomSoaRowForm.level_${value}_description`),
  }))
)

const levelPreviewName = computed(() =>
  form.value.name?.trim()
    ? form.value.name
    : t('CustomSoaRowForm.level_example_row')
)

const typeItems = computed(() =>
  CUSTOM_ROW_TYPES.map((value) => ({
    value,
    title: t(`CustomSoaRowForm.type_${value}`),
    hint: t(`CustomSoaRowForm.type_${value}_hint`),
  }))
)

/**
 * An activity belongs to at most one custom row, so anything another row already links is shown
 * but disabled. The row being edited keeps its own selections available.
 */
const activityItems = computed(() => {
  const claimedElsewhere = new Set()
  for (const row of props.existingRows) {
    if (props.customRow && row.uid === props.customRow.uid) continue
    for (const uid of row.activity_uids || []) claimedElsewhere.add(uid)
  }
  return activityOptions.value.map((option) => ({
    ...option,
    claimedByOther: claimedElsewhere.has(option.uid),
  }))
})

// Matches on both the displayed title (name) and subtitle (groupPath), not just the title.
function filterActivities(value, query, item) {
  const search = query.toLocaleLowerCase()
  const name = (item?.raw?.name ?? value ?? '').toString().toLocaleLowerCase()
  const groupPath = (item?.raw?.groupPath ?? '').toString().toLocaleLowerCase()
  return name.includes(search) || groupPath.includes(search)
}

onMounted(async () => {
  const resp = await study.getStudyActivities(
    studiesGeneralStore.selectedStudy.uid,
    { page_size: 0 }
  )
  activityOptions.value = resp.data.items.map((studyActivity) => ({
    uid: studyActivity.study_activity_uid,
    name: studyActivity.activity?.name ?? '',
    groupPath: [
      [
        studyActivity.study_soa_group?.soa_group_term_name,
        studyActivity.study_activity_group?.activity_group_name,
        studyActivity.study_activity_subgroup?.activity_subgroup_name,
      ]
        .filter(Boolean)
        .join(' / '),
      studyActivity.show_activity_in_protocol_flowchart
        ? ''
        : t('CustomSoaRowForm.hidden_activity'),
    ]
      .filter(Boolean)
      .join(' · '),
  }))
})

function close() {
  emit('close')
}

async function submit() {
  const { valid } = await observer.value.validate()
  if (!valid) return

  working.value = true
  // The parent owns persistence so it can refresh the table; it calls stopWorking() on failure.
  emit('save', { ...form.value }, stopWorking)
}

function stopWorking() {
  working.value = false
}
</script>

<style lang="scss" scoped>
.level-picker,
.level-column {
  min-width: 0;
}

.level-picker :deep(.v-messages__message) {
  padding-inline-start: 16px;
  line-height: 1.5;
  font-size: 0.75rem;
}

.level-option .text-caption {
  font-size: 0.75rem !important;
  line-height: 1.4 !important;
}

// The radio's label fills the card, so the preview and caption also select it without
// adding another interactive control or replacing native radio keyboard behavior.
.level-option {
  position: relative;
  width: 100%;
  min-width: 0;
  align-items: stretch;
  border: 1px solid rgba(var(--v-theme-on-surface), var(--v-border-opacity));

  &:hover,
  &--selected {
    border-color: rgb(var(--v-theme-nnBaseBlue));
  }

  &--selected {
    box-shadow: 0 0 0 1px rgb(var(--v-theme-nnBaseBlue));
  }

  &:focus-within {
    outline: 3px solid rgb(var(--v-theme-nnBaseBlue));
    outline-offset: 3px;
  }

  :deep(.v-selection-control__wrapper) {
    position: absolute;
    inset-block-start: 12px;
    inset-inline-start: 8px;
  }

  :deep(.v-label) {
    display: flex;
    flex: 1;
    min-width: 0;
    padding: 12px;
    white-space: normal;
    opacity: 1;
    cursor: pointer;
  }
}

.level-option-title {
  display: flex;
  align-items: center;
  min-height: 32px;
  padding-inline-start: 32px;
  font-size: 0.8125rem;
  font-weight: 600;
  overflow-wrap: anywhere;
}

// Match the existing Protocol row styles, independently of card selection.
// Keep .soaGroup, .group and .subGroup in step with ProtocolFlowchart.vue.
.level-preview {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  color: rgb(var(--v-theme-on-surface));
  font-size: 16px;
  font-weight: normal;
  line-height: 24px;
  letter-spacing: normal;

  &,
  & td {
    border: 1px solid black;
    padding: 1px 3px;
  }

  td {
    text-align: left;
  }

  td:first-child {
    width: 80%;
    background-color: rgb(var(--v-theme-tableGray));
    white-space: break-spaces;
    overflow-wrap: anywhere;
  }

  &.soaGroup,
  &.group {
    font-weight: bold;
  }

  &.soaGroup {
    text-transform: uppercase;
  }
}

// Smaller than text-caption (0.75rem), which is as small as Vuetify's typography classes go.
.type-hint {
  font-size: 0.7rem;
  line-height: 1.3;
}

// The menu is teleported to the overlay container, but these list items are authored in this
// component's template so they carry its scope id and :deep() still reaches their internals.
//
// Vuetify's default subtitle (0.875rem) is actually LARGER than a list title here, because
// styles/global.scss pins every .v-list-item-title to 13px !important app-wide. So the fix is to
// bring the subtitle down rather than push the title up: overriding that global would need a
// competing !important and would make this dropdown inconsistent with every other one.
.activity-option {
  :deep(.v-list-item-title) {
    font-weight: 500;
  }

  :deep(.v-list-item-subtitle) {
    font-size: 0.72rem;
  }
}
</style>
