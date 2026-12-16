<template>
  <SimpleFormDialog
    content-class="h-100"
    :title="props.title"
    :open="props.open"
    @close="close"
    @submit="submit"
  >
    <template #body>
      <CodelistPicker v-if="props.open" v-model="selectedCodelist" />
    </template>
  </SimpleFormDialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import CodelistPicker from '@/components/library/CodelistPicker.vue'
import SimpleFormDialog from '@/components/tools/SimpleFormDialog.vue'

const props = defineProps({
  open: Boolean,
  title: {
    type: String,
    default: null,
  },
})
const emit = defineEmits(['close', 'selected'])

const codelist = defineModel('codelist', { type: Object, default: null })

const selectedCodelist = ref(null)

// The forms using this dialog read the codelist as
// { uid, sponsor_preferred_name, submission_value }
function toFormCodelist(item) {
  if (!item) return null
  return {
    ...item,
    uid: item.uid || item.codelist_uid || null,
    codelist_uid: item.codelist_uid || item.uid || null,
    sponsor_preferred_name:
      item.sponsor_preferred_name ||
      item.name?.sponsor_preferred_name ||
      item.name?.name ||
      '',
    submission_value:
      item.submission_value || item.attributes?.submission_value || '',
  }
}

watch(
  () => props.open,
  (isOpen) => {
    selectedCodelist.value = isOpen ? toFormCodelist(codelist.value) : null
  }
)

function close() {
  emit('close')
}

function submit() {
  codelist.value = toFormCodelist(selectedCodelist.value)
  emit('selected')
  close()
}
</script>
