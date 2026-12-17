<template>
  <v-card data-cy="form-body" color="dfltBackground">
    <v-card-title class="d-flex align-center">
      <span class="dialog-title">{{ $t('CodelistCataloguesForm.title') }}</span>
    </v-card-title>
    <v-card-text>
      <div class="bg-white px-2">
        <v-form ref="observer">
          <v-row class="mt-4">
            <v-col>
              <v-select
                v-model="form.catalogue_names"
                data-cy="catalogue-dropdown"
                :label="$t('CodelistCreationForm.catalogue')"
                :items="catalogues"
                item-title="name"
                item-value="name"
                multiple
                clearable
                persistent-hint
                :rules="[formRules.required]"
              />
            </v-col>
          </v-row>
        </v-form>
      </div>
    </v-card-text>
    <v-card-actions class="pb-6 px-6">
      <v-spacer />
      <v-btn class="secondary-btn" color="white" @click="cancel">
        {{ $t('_global.cancel') }}
      </v-btn>
      <v-btn
        data-cy="save-button"
        color="secondary"
        :loading="working"
        @click="submit"
      >
        {{ $t('_global.save') }}
      </v-btn>
    </v-card-actions>
    <ConfirmDialog ref="confirm" :text-cols="6" :action-cols="5" />
  </v-card>
</template>

<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import controlledTerminology from '@/api/controlledTerminology'
import ConfirmDialog from '@/components/tools/ConfirmDialog.vue'
import { useCtCataloguesStore } from '@/stores/library-ctcatalogues'
import { useFormStore } from '@/stores/form'

const props = defineProps({
  codelistUid: {
    type: String,
    required: true,
  },
  catalogueNames: {
    type: Array,
    default: () => [],
  },
})
const emit = defineEmits(['close', 'updated'])

const { t } = useI18n()
const formRules = inject('formRules')
const notificationHub = inject('notificationHub')
const formStore = useFormStore()
const ctCataloguesStore = useCtCataloguesStore()

const observer = ref()
const confirm = ref()
const working = ref(false)
const form = ref({ catalogue_names: [...props.catalogueNames] })
const catalogues = computed(() => ctCataloguesStore.catalogues)

onMounted(() => {
  formStore.save(form.value)
  if (!ctCataloguesStore.catalogues.length) {
    ctCataloguesStore.fetchCatalogues()
  }
})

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
  if (await confirm.value.open(t('_global.cancel_changes'), options)) {
    close()
  }
}

function close() {
  emit('close')
  notificationHub.clearErrors()
  formStore.reset()
}

async function submit() {
  const { valid } = await observer.value.validate()
  if (!valid) return

  notificationHub.clearErrors()
  working.value = true
  try {
    const resp = await controlledTerminology.updateCodelistCatalogues(
      props.codelistUid,
      form.value
    )
    emit('updated', resp.data)
    notificationHub.add({
      msg: t('CodelistCataloguesForm.update_success'),
    })
    close()
  } finally {
    working.value = false
  }
}
</script>
