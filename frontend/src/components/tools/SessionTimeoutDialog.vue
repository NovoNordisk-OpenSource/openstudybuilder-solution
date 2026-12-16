<template>
  <v-dialog
    :model-value="visible"
    max-width="500"
    persistent
    :style="dialogStyle"
    role="alertdialog"
    aria-labelledby="session-timeout-title"
    aria-describedby="session-timeout-message"
  >
    <v-card elevation="0" rounded="xl">
      <v-card-title id="session-timeout-title" class="d-flex align-center">
        <v-icon icon="mdi-timer-sand" color="warning" class="mr-2" />
        {{ $t('_global.session_timeout_title') }}
      </v-card-title>
      <v-divider />
      <v-card-text id="session-timeout-message" class="text-body-large pa-6">
        {{
          $t(
            '_global.session_timeout_message',
            { seconds: secondsLeft },
            secondsLeft
          )
        }}
      </v-card-text>
      <v-divider />
      <v-card-actions class="justify-end pr-6 my-2">
        <v-btn
          variant="outlined"
          rounded
          data-cy="session-timeout-logout"
          @click="logout"
        >
          {{ $t('_global.logout') }}
        </v-btn>
        <v-btn
          color="primary"
          variant="flat"
          rounded
          data-cy="session-timeout-stay-signed-in"
          @click="staySignedIn"
        >
          {{ $t('_global.session_stay_signed_in') }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { auth } from '@/plugins/auth'
import { useSessionTimeoutStore } from '@/stores/session-timeout'

const sessionTimeoutStore = useSessionTimeoutStore()

// Above ConfirmDialog (3000), below the notification stack. Set through style,
// as ConfirmDialog does: VDialog ignores its zIndex prop while another overlay
// is open. (The role/aria-* attributes replace VDialog's own role="dialog".)
const dialogStyle = { zIndex: 4000 }

const visible = computed(() => sessionTimeoutStore.warningDeadline !== null)
const secondsLeft = ref(0)
let deadline = 0
let countdownTimer = null

// Recomputed from the absolute deadline rather than decremented, so the
// countdown stays in step with the auth plugin's logout timer.
function updateSecondsLeft() {
  secondsLeft.value = Math.max(0, Math.ceil((deadline - Date.now()) / 1000))
}

function stopCountdown() {
  clearInterval(countdownTimer)
  countdownTimer = null
}

// The auth plugin shows and clears the warning; this dialog only follows it.
watch(
  () => sessionTimeoutStore.warningDeadline,
  (newDeadline) => {
    stopCountdown()
    if (newDeadline === null) {
      return
    }
    deadline = newDeadline
    updateSecondsLeft()
    countdownTimer = setInterval(updateSecondsLeft, 1000)
  },
  { immediate: true }
)

function staySignedIn() {
  auth.keepAlive()
}

function logout() {
  auth.oauthLogout()
}

onBeforeUnmount(stopCountdown)
</script>
