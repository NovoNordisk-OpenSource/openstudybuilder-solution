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
              data-cy="study-stratification-level-name"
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
              data-cy="study-stratification-level-short-name"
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
              data-cy="study-stratification-level-code"
              :rules="[(value) => formRules.max(value, 20)]"
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="form.stratification_factor_uid"
              :label="$t('StudyStratifications.stratification_factor')"
              data-cy="study-stratification-level-factor"
              :items="factors"
              item-title="name"
              item-value="stratification_factor_uid"
              :rules="[formRules.required]"
              class="required"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-autocomplete
              v-model="form.data_response_value_uid"
              :label="$t('StudyStratifications.data_response_value')"
              data-cy="study-stratification-level-data-response-value"
              :items="dataResponseValues"
              item-title="name"
              item-value="term_uid"
              :disabled="!form.stratification_factor_uid"
              :hint="
                form.stratification_factor_uid
                  ? ''
                  : $t('StudyStratifications.factor_required_for_value')
              "
              persistent-hint
              clearable
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="form.description"
              :label="$t('_global.description')"
              data-cy="study-stratification-level-description"
              clearable
            />
          </v-col>
        </v-row>
      </v-form>
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { computed, inject, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import studyStratificationsApi from '@/api/studyStratifications'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import { useFormStore } from '@/stores/form'

const props = defineProps({
  editedLevel: {
    type: Object,
    default: () => ({}),
  },
  factors: {
    type: Array,
    default: () => [],
  },
  // Factor preselected when adding a level from a factor card
  defaultFactorUid: {
    type: String,
    default: null,
  },
  open: Boolean,
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const notificationHub = inject('notificationHub')
const formRules = inject('formRules')
const studiesGeneralStore = useStudiesGeneralStore()
const formStore = useFormStore()
const formRef = ref()
const observer = ref()
const form = ref({})
const dataResponseValues = ref([])

const isEdit = computed(() => Object.keys(props.editedLevel).length !== 0)
const title = computed(() =>
  isEdit.value
    ? t('StudyStratifications.edit_level')
    : t('StudyStratifications.add_level')
)

watch(
  () => [props.open, props.editedLevel, props.defaultFactorUid],
  () => {
    if (props.open && isEdit.value) {
      form.value = JSON.parse(JSON.stringify(props.editedLevel))
      formStore.save(form.value)
    } else if (props.open && props.defaultFactorUid) {
      form.value = { stratification_factor_uid: props.defaultFactorUid }
      formStore.save(form.value)
    }
  },
  { immediate: true }
)

watch(() => form.value.stratification_factor_uid, fetchDataResponseValues, {
  immediate: true,
})

async function fetchDataResponseValues(factorUid) {
  if (!factorUid) {
    dataResponseValues.value = []
    form.value.data_response_value_uid = null
    return
  }
  try {
    const resp = await studyStratificationsApi.getFactorDataResponseValues(
      studiesGeneralStore.selectedStudy.uid,
      factorUid
    )
    // Ignore a stale response if the factor changed meanwhile
    if (form.value.stratification_factor_uid !== factorUid) return
    dataResponseValues.value = resp.data
    const selected = form.value.data_response_value_uid
    if (selected && !resp.data.some((value) => value.term_uid === selected)) {
      form.value.data_response_value_uid = null
    }
  } catch {
    dataResponseValues.value = []
  }
}

async function submit() {
  notificationHub.clearErrors()
  const studyUid = studiesGeneralStore.selectedStudy.uid
  const payload = {
    name: form.value.name,
    short_name: form.value.short_name,
    code: form.value.code || null,
    description: form.value.description || null,
    stratification_factor_uid: form.value.stratification_factor_uid || null,
    data_response_value_uid: form.value.stratification_factor_uid
      ? form.value.data_response_value_uid || null
      : null,
  }
  try {
    if (isEdit.value) {
      await studyStratificationsApi.editLevel(
        studyUid,
        props.editedLevel.stratification_level_uid,
        payload
      )
      notificationHub.add({ msg: t('StudyStratifications.level_updated') })
    } else {
      await studyStratificationsApi.createLevel(studyUid, payload)
      notificationHub.add({ msg: t('StudyStratifications.level_created') })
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
  dataResponseValues.value = []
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
