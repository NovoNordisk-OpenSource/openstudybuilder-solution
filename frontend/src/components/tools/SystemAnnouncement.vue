<template>
  <v-alert
    v-if="!isDismissed"
    :color="getAlertColorFromAnnouncement()"
    :icon="getAlertIconFromAnnouncement()"
    :title="announcement.title"
    :text="announcement.description"
    class="text-nnTrueBlue text-pre-line mx-4 my-2"
    style="z-index: 20"
  >
    <template #append>
      <v-btn
        variant="outlined"
        size="small"
        density="comfortable"
        color="nnTrueBlue"
        icon
        data-cy="announcement-dismiss"
        @pointerdown="onPressStart"
        @contextmenu.prevent
        @click="onButtonClick"
      >
        <v-icon icon="mdi-bell-off-outline" />
        <v-tooltip activator="parent" location="left" :disabled="quickOpen">
          {{ $t('_global.hide_for_hours', { hours: DEFAULT_HOURS }) }}
        </v-tooltip>
      </v-btn>
      <v-menu
        v-model="quickOpen"
        :target="quickTarget"
        :open-on-click="false"
        :close-on-content-click="false"
        :close-on-back="false"
        persistent
        no-click-animation
        location="bottom end"
      >
        <v-list
          density="compact"
          class="quick-hours-list"
          data-cy="announcement-dismiss-list"
        >
          <v-list-item
            v-for="hours in DISMISS_OPTIONS"
            :key="hours"
            :title="$t('_global.hide_for_hours', { hours })"
            :class="{ 'quick-hours-hovered': quickHovered === hours }"
            :data-hours="hours"
            color="nnBaseBlue"
          />
        </v-list>
      </v-menu>
    </template>
  </v-alert>
</template>

<script setup>
import { onBeforeUnmount, ref } from 'vue'
import constants from '@/constants/notifications'

const props = defineProps({
  announcement: {
    type: Object,
    default: () => {},
  },
})

const DISMISS_KEY = 'systemAnnouncementDismissedUntil'
const DEFAULT_HOURS = 4
const DISMISS_OPTIONS = [1, 4, 12, 24, 72]
const LONG_PRESS_MS = 250

const isDismissed = ref(Number(localStorage.getItem(DISMISS_KEY)) > Date.now())
const quickOpen = ref(false)
const quickTarget = ref(null)
const quickHovered = ref(null)
let pressTimer = null
let suppressClick = false

function dismiss(hours = DEFAULT_HOURS) {
  localStorage.setItem(DISMISS_KEY, String(Date.now() + hours * 3600 * 1000))
  isDismissed.value = true
}

// Holding the button opens the list; the option under the pointer on release wins
function hoursUnderPointer(event) {
  const element = document
    .elementFromPoint(event.clientX, event.clientY)
    ?.closest('[data-hours]')
  return element ? Number(element.dataset.hours) : null
}

function stopPress() {
  clearTimeout(pressTimer)
  window.removeEventListener('pointermove', onPressMove)
  window.removeEventListener('pointerup', onPressEnd)
  window.removeEventListener('pointercancel', onPressCancel)
}

function onPressMove(event) {
  quickHovered.value = hoursUnderPointer(event)
}

function onPressEnd(event) {
  stopPress()
  if (!quickOpen.value) return
  const hours = hoursUnderPointer(event)
  quickOpen.value = false
  quickHovered.value = null
  if (hours) dismiss(hours)
}

function onPressCancel() {
  stopPress()
  quickOpen.value = false
  quickHovered.value = null
}

function onPressStart(event) {
  if (event.button !== 0) return
  suppressClick = false
  quickTarget.value = event.currentTarget
  window.addEventListener('pointermove', onPressMove)
  window.addEventListener('pointerup', onPressEnd)
  window.addEventListener('pointercancel', onPressCancel)
  pressTimer = setTimeout(() => {
    suppressClick = true
    quickOpen.value = true
  }, LONG_PRESS_MS)
}

// A click that ends a long press must not also dismiss with the default
function onButtonClick() {
  if (suppressClick) {
    suppressClick = false
    return
  }
  dismiss()
}

onBeforeUnmount(stopPress)

function getAlertColorFromAnnouncement() {
  switch (props.announcement.notification_type) {
    case constants.NOTIF_TYPE_WARNING:
      return '#FAEECC'
    case constants.NOTIF_TYPE_ERROR:
      return '#FADDD8'
    default:
      return 'nnLightBlue200'
  }
}

function getAlertIconFromAnnouncement() {
  switch (props.announcement.notification_type) {
    case constants.NOTIF_TYPE_WARNING:
      return '$warning'
    case constants.NOTIF_TYPE_ERROR:
      return '$error'
    default:
      return '$info'
  }
}
</script>

<style scoped>
.quick-hours-list :deep(.quick-hours-hovered),
.quick-hours-hovered {
  background: rgba(var(--v-theme-nnBaseBlue), 0.12);
}
</style>
