<template>
  <SimpleFormDialog
    ref="dialog"
    :title="title"
    :open="open"
    max-width="600px"
    @close="close"
    @submit="submit"
  >
    <template #body>
      <v-form ref="formRef">
        <label class="nn-label">{{
          $t('DictionarySelectionsTable.dictionary')
        }}</label>
        <v-autocomplete
          v-model="selectedCodelist"
          :items="codelists"
          :rules="[formRules.required]"
          item-title="name"
          item-value="codelist_uid"
          data-cy="dictionary-codelist-dropdown"
          clearable
          color="nnTrueBlue"
          @update:model-value="fetchTerms"
        />
        <label class="nn-label">{{
          $t('DictionarySelectionsTable.term')
        }}</label>
        <v-autocomplete
          v-model="selectedTerm"
          :items="terms"
          :rules="[formRules.required]"
          item-title="name"
          item-value="term_uid"
          data-cy="dictionary-term-dropdown"
          clearable
          :disabled="!selectedCodelist"
        />
        <label class="nn-label">{{ $t('_global.description') }}</label>
        <v-textarea
          v-model="form.description"
          data-cy="description-field"
          clearable
          rows="1"
          auto-grow
        />
      </v-form>
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { computed, inject, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useStudiesGeneralStore } from '@/stores/studies-general'
import dictionariesApi from '@/api/dictionaries'
import studyApi from '@/api/study'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'

const props = defineProps({
  dictionarySelection: {
    type: Object,
    default: null,
  },
  open: Boolean,
})
const emit = defineEmits(['close', 'save'])

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')
const studiesGeneralStore = useStudiesGeneralStore()

const codelists = ref([])
const dialog = ref()
const form = ref({})
const formRef = ref()
const selectedCodelist = ref(null)
const selectedTerm = ref(null)
const terms = ref([])

const title = computed(() => {
  return props.dictionarySelection
    ? t('DictionarySelectionsForm.edit_title')
    : t('DictionarySelectionsForm.add_title')
})

watch(
  () => props.dictionarySelection,
  (value) => {
    if (value) {
      selectedCodelist.value = value.dictionary_term.codelist_uid
      fetchTerms(selectedCodelist.value).then(() => {
        selectedTerm.value = value.dictionary_term.uid
      })
      form.value.description = value.description
    } else {
      selectedCodelist.value = null
      selectedTerm.value = null
      terms.value = []
      form.value.description = ''
    }
  },
  { immediate: true }
)

function close() {
  notificationHub.clearErrors()
  form.value = {}
  selectedCodelist.value = null
  selectedTerm.value = null
  terms.value = []
  emit('close')
}

async function fetchTerms(codelistUid) {
  selectedTerm.value = null
  terms.value = []
  if (!codelistUid) {
    return
  }
  const resp = await dictionariesApi.getTerms({
    codelist_uid: codelistUid,
    page_size: 0,
    sort_by: { name: false },
  })
  terms.value = resp.data.items
}

async function submit() {
  const { valid } = await formRef.value.validate()
  if (!valid) {
    dialog.value.working = false
    return
  }

  notificationHub.clearErrors()

  try {
    const data = {
      dictionary_term_uid: selectedTerm.value,
      description: form.value.description,
    }
    if (!props.dictionarySelection) {
      await studyApi.createStudyDictionarySelection(
        studiesGeneralStore.selectedStudy.uid,
        data
      )
      notificationHub.add({
        msg: t('DictionarySelectionsForm.add_success'),
      })
    } else {
      if (
        selectedTerm.value === props.dictionarySelection.dictionary_term.uid &&
        props.dictionarySelection.description === form.value.description
      ) {
        notificationHub.add({
          type: 'info',
          msg: t('_global.no_changes'),
        })
        close()
        return
      }
      await studyApi.updateStudyDictionarySelection(
        studiesGeneralStore.selectedStudy.uid,
        props.dictionarySelection.uid,
        data
      )
      notificationHub.add({
        msg: t('DictionarySelectionsForm.update_success'),
      })
    }
    emit('save')
    close()
  } finally {
    dialog.value.working = false
  }
}

dictionariesApi.getCodelists(undefined, { name: true }).then((resp) => {
  codelists.value = resp.data.items
})
</script>
