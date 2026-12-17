import { defineStore } from 'pinia'
import { ref } from 'vue'

// Inactivity warning: written by the idle watch in src/plugins/auth.js, shown by
// SessionTimeoutDialog. Must not import that plugin, or anything that does
// (such as stores/auth.js), because the plugin imports this store.
export const useSessionTimeoutStore = defineStore('sessionTimeout', () => {
  // Absolute epoch ms of the idle logout, or null when no warning is shown.
  const warningDeadline = ref(null)

  function showWarning(deadline) {
    warningDeadline.value = deadline
  }

  function clearWarning() {
    warningDeadline.value = null
  }

  return {
    warningDeadline,
    showWarning,
    clearWarning,
  }
})
