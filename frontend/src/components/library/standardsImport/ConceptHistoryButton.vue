<template>
  <!-- The same history popup as the package diff, for the concept this page is about. It
       is of one catalogue: the one chosen on the review page, if the concept is in it,
       and otherwise the first that ships it. -->
  <span v-if="catalogue">
    <v-btn
      variant="outlined"
      color="primary"
      rounded="xl"
      prepend-icon="mdi-history"
      data-cy="standards-import-concept-history"
      @click="open = true"
    >
      {{
        $t(
          conceptType === 'codelist'
            ? 'StandardsImport.history_see_codelist'
            : 'StandardsImport.history_see_term'
        )
      }}
    </v-btn>
    <v-dialog v-model="open" max-width="1440px" scrollable persistent>
      <ConceptHistoryDialog
        v-if="open"
        :catalogue="catalogue"
        :effective-date="effectiveDate"
        :concept-type="conceptType"
        :concept-id="conceptId"
        @close="open = false"
      />
    </v-dialog>
  </span>
</template>

<script setup>
import { computed, ref } from 'vue'
import ConceptHistoryDialog from './ConceptHistoryDialog.vue'

const props = defineProps({
  conceptType: {
    type: String,
    required: true,
    validator: (value) => ['term', 'codelist'].includes(value),
  },
  conceptId: {
    type: String,
    required: true,
  },
  effectiveDate: {
    type: String,
    required: true,
  },
  // The catalogues of the release that ship the concept.
  catalogues: {
    type: Array,
    default: () => [],
  },
  // The one selected on the review page, if any.
  preferredCatalogue: {
    type: String,
    default: null,
  },
})

const open = ref(false)

const catalogue = computed(() =>
  props.catalogues.includes(props.preferredCatalogue)
    ? props.preferredCatalogue
    : props.catalogues[0] || null
)
</script>
