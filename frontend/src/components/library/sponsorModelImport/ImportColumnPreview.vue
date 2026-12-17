<template>
  <div class="mt-2 mb-4" data-cy="sponsor-model-import-column-preview">
    <div class="font-weight-bold mb-1">
      {{ $t('SponsorModelImport.schema.preview_title') }}
    </div>
    <div class="text-medium-emphasis text-body-medium mb-2">
      {{ $t('SponsorModelImport.schema.preview_intro', { version }) }}
    </div>
    <v-table v-if="columns.length" density="compact" class="preview-table">
      <thead>
        <tr>
          <th class="preview-order">
            {{ $t('SponsorModelImport.schema.preview_order') }}
          </th>
          <th>{{ $t('SponsorModelImport.schema.column') }}</th>
          <th />
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="column in columns"
          :key="column.key"
          :class="{ 'bg-nnLightBlue200': column.isNew }"
          :data-cy="column.isNew ? 'preview-new-column' : 'preview-column'"
        >
          <td>{{ column.order ?? '-' }}</td>
          <td>{{ column.title }}</td>
          <td>
            <v-chip
              v-if="column.isNew"
              size="small"
              color="nnBaseBlue"
              variant="flat"
            >
              {{ $t('SponsorModelImport.schema.preview_new') }}
            </v-chip>
          </td>
        </tr>
      </tbody>
    </v-table>
    <div v-else class="text-body-medium">
      {{ $t('SponsorModelImport.schema.preview_empty') }}
    </div>
    <div
      v-if="hidden.length"
      class="text-medium-emphasis text-body-medium mt-2"
      data-cy="preview-hidden-columns"
    >
      {{
        $t('SponsorModelImport.schema.preview_hidden', {
          fields: hidden.map((column) => column.title).join(', '),
        })
      }}
    </div>
  </div>
</template>

<script setup>
defineProps({
  // [{ key, title, order, isNew }] in table order.
  columns: {
    type: Array,
    required: true,
  },
  // New columns that are not displayed by default: [{ key, title, order }].
  hidden: {
    type: Array,
    default: () => [],
  },
  version: {
    type: Number,
    required: true,
  },
})
</script>

<style scoped>
.preview-table {
  max-width: 560px;
}
.preview-order {
  width: 90px;
}
</style>
