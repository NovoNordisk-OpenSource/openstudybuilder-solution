<template>
  <div class="px-4">
    <div class="page-title d-flex align-center">
      {{ $t('DictionaryTermTable.meddra_title') }}
      <HelpButton :help-text="$t('_help.MedDraTable.general')" />
    </div>
    <DictionaryTermTable
      v-if="codelistUid"
      :codelist-uid="codelistUid"
      :dictionary-name="dictionaryName"
      :headers="headers"
      column-data-resource="dictionaries/terms"
    />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import dictionaries from '@/api/dictionaries'
import libraries from '@/constants/libraries'
import DictionaryTermTable from '@/components/library/DictionaryTermTable.vue'
import HelpButton from '@/components/tools/HelpButton.vue'

const { t } = useI18n()

const codelistUid = ref(null)
const dictionaryName = libraries.LIBRARY_MEDDRA
const headers = [
  { title: '', key: 'actions', width: '1%' },
  { title: t('DictionaryTermTable.meddra_id'), key: 'dictionary_id' },
  { title: t('DictionaryTermTable.meddra_name'), key: 'name' },
  {
    title: t('DictionaryTermTable.meddra_name_lower_case'),
    key: 'name_sentence_case',
  },
  { title: t('DictionaryTermTable.abbreviation'), key: 'abbreviation' },
  { title: t('_global.definition'), key: 'definition' },
  { title: t('_global.status'), key: 'status' },
  { title: t('_global.version'), key: 'version' },
  { title: t('_global.modified'), key: 'start_date' },
]

onMounted(() => {
  dictionaries.getCodelists(dictionaryName).then((resp) => {
    codelistUid.value = resp.data.items[0]?.codelist_uid ?? null
  })
})
</script>
