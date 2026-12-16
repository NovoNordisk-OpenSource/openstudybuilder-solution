<template>
  <!-- A real root element: v-tooltip renders none of its own, so without this a class
       passed to the component would land on the tooltip overlay, not on the button. -->
  <span class="d-inline-flex">
    <v-tooltip location="top">
      <template #activator="{ props }">
        <v-btn
          v-bind="props"
          icon="mdi-notebook-outline"
          variant="text"
          size="small"
          density="comfortable"
          :aria-label="$t('StandardsImport.changelog_available')"
          data-cy="standards-import-changelog-indicator"
        />
      </template>
      {{ $t('StandardsImport.changelog_available') }}
    </v-tooltip>
  </span>
</template>
