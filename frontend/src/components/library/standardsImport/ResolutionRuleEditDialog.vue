<template>
  <!-- What can be changed comes from the rule itself (`editable_fields`): which of
       these it shows depends on what the rule does, and the API is what knows that. -->
  <SimpleFormDialog
    :title="$t('StandardsImportConfig.rule_edit_title')"
    :open="open"
    @close="emit('close')"
    @submit="submit"
  >
    <template #body>
      <v-form ref="observer">
        <div class="text-body-2 mb-1">{{ rule?.applies_to }}</div>
        <div
          v-if="rule?.condition"
          class="text-caption text-medium-emphasis mb-1"
        >
          {{ rule.condition }}
        </div>
        <div class="text-caption text-medium-emphasis mb-4">
          {{ rule?.action }}
        </div>

        <template v-for="field in fields" :key="field">
          <template v-if="field === 'value'">
            <v-combobox
              v-if="Array.isArray(form.value)"
              v-model="form.value"
              :label="label(field)"
              multiple
              chips
              closable-chips
              data-cy="standards-import-rule-value"
            />
            <v-text-field
              v-else
              v-model="form.value"
              :label="label(field)"
              data-cy="standards-import-rule-value"
            />
          </template>
          <v-text-field
            v-else-if="field === 'pattern'"
            v-model="form.pattern"
            :label="label(field)"
            data-cy="standards-import-rule-pattern"
          />
          <template v-else-if="field === 'steps'">
            <div class="text-subtitle-2 mb-2">{{ label(field) }}</div>
            <v-row
              v-for="(step, index) in form.steps"
              :key="index"
              dense
              align="center"
            >
              <v-col cols="5">
                <v-text-field
                  v-model="step.pattern"
                  :label="$t('StandardsImportConfig.rule_step_pattern')"
                />
              </v-col>
              <v-col cols="5">
                <v-text-field
                  v-model="step.replacement"
                  :label="$t('StandardsImportConfig.rule_step_replacement')"
                />
              </v-col>
              <v-col cols="2">
                <v-btn
                  icon="mdi-delete-outline"
                  variant="text"
                  size="small"
                  @click="form.steps.splice(index, 1)"
                />
              </v-col>
            </v-row>
            <v-btn
              variant="text"
              prepend-icon="mdi-plus"
              class="mb-4"
              @click="form.steps.push({ pattern: '', replacement: '' })"
            >
              {{ $t('StandardsImportConfig.rule_add_step') }}
            </v-btn>
          </template>
          <v-text-field
            v-else-if="field === 'when'"
            v-model="form.when"
            :label="label(field)"
            :hint="$t('StandardsImportConfig.rule_field_when_hint')"
            persistent-hint
            clearable
            class="mb-2"
            data-cy="standards-import-rule-when"
          />
          <v-checkbox
            v-else-if="field === 'title_case'"
            v-model="form.title_case"
            :label="label(field)"
            hide-details
          />
          <v-text-field
            v-else-if="field === 'catalogue'"
            v-model="form.catalogue"
            :label="label(field)"
          />
          <v-text-field
            v-else-if="field === 'priority'"
            v-model.number="form.priority"
            :label="label(field)"
            :hint="$t('StandardsImportConfig.rule_field_priority_hint')"
            persistent-hint
            type="number"
            class="mb-2"
            data-cy="standards-import-rule-priority"
          />
          <v-textarea
            v-else-if="field === 'note'"
            v-model="form.note"
            :label="label(field)"
            :rules="[(value) => formRules.required((value || '').trim())]"
            rows="2"
            data-cy="standards-import-rule-note"
          />
        </template>
      </v-form>
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { computed, inject, reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import resolutionRulesApi from '@/api/standardsImport/resolutionRules'

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')

const props = defineProps({
  open: Boolean,
  // A rule as `GET /resolution-rules/overview` describes it.
  rule: {
    type: Object,
    default: null,
  },
})
const emit = defineEmits(['close', 'saved'])

// Switching a rule on or off has its own control in the list.
const fields = computed(() =>
  (props.rule?.editable_fields || []).filter((field) => field !== 'enabled')
)

const form = reactive({})

function label(field) {
  return t(`StandardsImportConfig.rule_field_${field}`)
}

watch(
  () => [props.open, props.rule],
  () => {
    if (!props.open || !props.rule) {
      return
    }
    Object.assign(form, {
      value: Array.isArray(props.rule.value)
        ? [...props.rule.value]
        : (props.rule.value ?? ''),
      pattern: props.rule.pattern ?? '',
      steps: (props.rule.steps || []).map((step) => ({ ...step })),
      when: props.rule.when ?? '',
      title_case: !!props.rule.title_case,
      catalogue: props.rule.catalogue ?? '',
      priority: props.rule.priority,
      note: props.rule.note ?? '',
    })
  },
  { immediate: true }
)

function submit() {
  const data = {}
  for (const field of fields.value) {
    data[field] = form[field]
  }
  if ('when' in data) {
    data.when = data.when || null
  }
  if ('steps' in data) {
    data.steps = data.steps.filter((step) => step.pattern)
  }
  resolutionRulesApi.update(props.rule.uid, data).then(() => {
    notificationHub.add({
      type: 'success',
      msg: t('StandardsImportConfig.rule_update_success'),
    })
    emit('saved')
    emit('close')
  })
}
</script>
