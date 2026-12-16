<template>
  <SimpleFormDialog
    ref="formRef"
    :title="title"
    :open="open"
    @close="cancel"
    @submit="submit"
  >
    <template #body>
      <v-form ref="observer">
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.name"
              :label="$t('StudyStratifications.name')"
              data-cy="study-stratification-factor-name"
              :rules="[
                formRules.required,
                (value) => formRules.max(value, 200),
              ]"
              clearable
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.short_name"
              :label="$t('StudyStratifications.short_name')"
              data-cy="study-stratification-factor-short-name"
              :rules="[formRules.required, (value) => formRules.max(value, 20)]"
              clearable
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.code"
              :label="$t('StudyStratifications.code')"
              data-cy="study-stratification-factor-code"
              :rules="[(value) => formRules.max(value, 20)]"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="form.activity_instance_uid"
              v-model:search="instanceSearch"
              :label="$t('StudyStratifications.activity_instance')"
              data-cy="study-stratification-factor-activity-instance"
              :items="instanceItems"
              :loading="activityInstancesLoading"
              no-filter
              item-title="title"
              item-value="uid"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.description"
              :label="$t('_global.description')"
              data-cy="study-stratification-factor-description"
              clearable
            />
          </v-col>
        </v-row>
      </v-form>
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { computed, inject, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import studyStratificationsApi from '@/api/studyStratifications'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import { useFormStore } from '@/stores/form'

const props = defineProps({
  editedFactor: {
    type: Object,
    default: () => ({}),
  },
  activityInstances: {
    type: Array,
    default: () => [],
  },
  activityInstancesLoading: Boolean,
  open: Boolean,
})
const emit = defineEmits(['close', 'saved', 'search-instances'])

const { t } = useI18n()
const notificationHub = inject('notificationHub')
const formRules = inject('formRules')
const studiesGeneralStore = useStudiesGeneralStore()
const formStore = useFormStore()
const formRef = ref()
const observer = ref()
const form = ref({})
const instanceSearch = ref('')
// Keeps the selected instance listed while other options are searched
const selectedInstance = ref(null)
const instanceItems = computed(() => {
  const items = props.activityInstances
  const selected = selectedInstance.value
  return selected && !items.some((item) => item.uid === selected.uid)
    ? [selected, ...items]
    : items
})

let searchTimer
watch(instanceSearch, (term) => {
  if (term && term === selectedInstance.value?.title) return
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => emit('search-instances', term || ''), 300)
})
onBeforeUnmount(() => clearTimeout(searchTimer))
watch(
  () => [form.value.activity_instance_uid, props.activityInstances],
  ([uid, items]) => {
    const found = items.find((item) => item.uid === uid)
    if (found) selectedInstance.value = found
    else if (!uid) selectedInstance.value = null
  },
  { deep: true }
)

const isEdit = computed(() => Object.keys(props.editedFactor).length !== 0)
const title = computed(() =>
  isEdit.value
    ? t('StudyStratifications.edit_factor')
    : t('StudyStratifications.add_factor')
)

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) return
    instanceSearch.value = ''
    emit('search-instances', '')
  },
  { immediate: true }
)

watch(
  () => [props.open, props.editedFactor],
  () => {
    if (props.open && isEdit.value) {
      form.value = JSON.parse(JSON.stringify(props.editedFactor))
      formStore.save(form.value)
    }
  },
  { immediate: true }
)

// Resolves to true when the user confirms clearing, false when nothing has to
// be cleared and null when the user cancels
async function confirmClearingDataResponseValues(studyUid) {
  const newInstanceUid = form.value.activity_instance_uid || null
  if (newInstanceUid === (props.editedFactor.activity_instance_uid ?? null)) {
    return false
  }
  const resp =
    await studyStratificationsApi.getFactorDataResponseValueConflicts(
      studyUid,
      props.editedFactor.stratification_factor_uid,
      newInstanceUid
    )
  if (!resp.data.length) return false
  const msg = t(
    'StudyFactorLevels.confirm_clear_data_response_values_instance',
    {
      levels: resp.data
        .map(
          (level) =>
            `${level.selection_name} (${level.data_response_value_name})`
        )
        .join(', '),
    }
  )
  return (await formRef.value.confirm(msg, { type: 'warning' })) ? true : null
}

async function submit() {
  notificationHub.clearErrors()
  const studyUid = studiesGeneralStore.selectedStudy.uid
  const payload = {
    name: form.value.name,
    short_name: form.value.short_name,
    code: form.value.code || null,
    description: form.value.description || null,
    activity_instance_uid: form.value.activity_instance_uid || null,
  }
  try {
    if (isEdit.value) {
      const clearValues = await confirmClearingDataResponseValues(studyUid)
      if (clearValues === null) {
        formRef.value.working = false
        return
      }
      await studyStratificationsApi.editFactor(
        studyUid,
        props.editedFactor.stratification_factor_uid,
        payload,
        clearValues
      )
      notificationHub.add({ msg: t('StudyStratifications.factor_updated') })
    } else {
      await studyStratificationsApi.createFactor(studyUid, payload)
      notificationHub.add({ msg: t('StudyStratifications.factor_created') })
    }
    emit('saved')
    close()
  } catch {
    formRef.value.working = false
  }
}

function close() {
  notificationHub.clearErrors()
  form.value = {}
  formStore.reset()
  observer.value.reset()
  emit('close')
}

async function cancel() {
  if (formStore.isEmpty || formStore.isEqual(form.value)) {
    close()
    return
  }
  const options = {
    type: 'warning',
    cancelLabel: t('_global.cancel'),
    agreeLabel: t('_global.continue'),
  }
  if (await formRef.value.confirm(t('_global.cancel_changes'), options)) {
    close()
  }
}
</script>
