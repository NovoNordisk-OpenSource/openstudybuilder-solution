<template>
  <div
    class="segmented-switch"
    role="radiogroup"
    :aria-disabled="disabled ? 'true' : undefined"
    :aria-busy="loading ? 'true' : undefined"
  >
    <button
      v-for="option in options"
      :key="String(option.value)"
      type="button"
      role="radio"
      class="segment"
      :aria-checked="String(option.value === modelValue)"
      :disabled="disabled"
      :aria-disabled="loading ? 'true' : undefined"
      :data-cy="option.dataCy"
      @click="select(option)"
    >
      {{ option.label }}
    </button>
    <v-progress-linear
      v-if="loading"
      absolute
      location="bottom"
      indeterminate
      color="nnBaseBlue"
      height="2"
      aria-hidden="true"
    />
  </div>
</template>

<script setup>
const props = defineProps({
  modelValue: {
    type: [String, Number, Boolean],
    default: null,
  },
  // [{ value, label, dataCy? }] — labels are already translated by the caller
  options: {
    type: Array,
    required: true,
    validator: (value) => value.length >= 2,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['update:modelValue'])

// No internal selection state: the checked option is always modelValue, so a
// parent that does not accept a change keeps the old option shown
function select(option) {
  if (props.disabled || props.loading || option.value === props.modelValue) {
    return
  }
  emit('update:modelValue', option.value)
}
</script>

<style scoped lang="scss">
.segmented-switch {
  position: relative;
  display: grid;
  grid-auto-flow: column;
  // minmax(0, 1fr) rather than 1fr, so a long label cannot widen its column
  grid-auto-columns: minmax(0, 1fr);
  padding: 4px;
  border: 1px solid rgb(var(--v-theme-nnBaseBlue));
  border-radius: 12px;
  background-color: rgb(var(--v-theme-surface));
  overflow: hidden;
}

// Vuetify's reset already gives buttons font: inherit and the pointer cursor
// (default for [disabled] and [aria-disabled=true])
.segment {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 6px 12px;
  border: 0;
  border-radius: 8px;
  background-color: transparent;
  color: rgb(var(--v-theme-nnBaseBlue));
  line-height: 1.25;
  overflow-wrap: anywhere;

  &:hover {
    background-color: rgba(var(--v-theme-nnBaseBlue), 0.08);
  }

  // After :hover on purpose: same specificity, so the checked fill wins
  &[aria-checked='true'] {
    background-color: rgb(var(--v-theme-nnBaseBlue));
    color: white;
    font-weight: 700;
    cursor: default;
  }
}

.segmented-switch[aria-disabled='true'],
.segmented-switch[aria-busy='true'] {
  opacity: 0.6;
  pointer-events: none;
}
</style>
