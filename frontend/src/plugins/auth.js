import { eventBusEmit } from './eventBus'
import { UserManager } from 'oidc-client-ts'
import _throttle from 'lodash/throttle'
import roles from '@/constants/roles'
import { Buffer } from 'buffer'
import { demoAuthInterface } from '@/demo/demoAuth'
import { DEMO_MODE } from '@/demo/isDemoMode'
import { useSessionTimeoutStore } from '@/stores/session-timeout'
import {
  IDLE_WARNING_MS,
  clampActivityTimestamp,
  idlePhase,
  parseIdleEnabled,
  parseIdleTimeoutMs,
} from '@/utils/idleTimeout'

let manager = null

/*
 * Inactivity (idle) logout.
 *
 * The API is a stateless resource server, so the session lifetime is enforced
 * here. The last-activity timestamp is the source of truth; timers only decide
 * when to look at it again. Browsers throttle timers in background tabs and do
 * not advance them while the machine sleeps, so every check recomputes the
 * elapsed time instead of trusting that a timer fired on schedule.
 *
 * Tabs stay in sync through localStorage, which every check reads first, so no
 * tab acts on a stale timestamp. Only local activity, start-up and sign-in
 * write it (plus a one-off pin of a future value, see readStoredActivity); the
 * `storage` handler never records activity, so tabs cannot ping-pong.
 */
const ACTIVITY_KEY = 'studybuilder.idle.lastActivity'
const ACTIVITY_EVENTS = [
  'mousemove',
  'keydown',
  'click',
  'scroll',
  'touchstart',
]
// Capture, so `scroll` (which does not bubble) is seen for inner scrollers too.
const ACTIVITY_LISTENER_OPTIONS = { capture: true, passive: true }
const ACTIVITY_THROTTLE_MS = 2000
const MAX_TIMER_DELAY_MS = 2 ** 31 - 1 // setTimeout fires at once above this

let idleConfig = { enabled: false, limitMs: 0, warnMs: 0 }
// 'stopped' | 'starting' | 'running'. 'starting' is set synchronously by
// startIdleWatch(), so concurrent starts cannot double-bind.
let idleState = 'stopped'
let lastActivity = 0
let warnTimer = null
let logoutTimer = null

function writeStoredActivity(timestamp) {
  try {
    localStorage.setItem(ACTIVITY_KEY, String(timestamp))
  } catch {
    // Storage unavailable: this tab still tracks its own activity.
  }
}

function readStoredActivity() {
  let raw = null
  try {
    raw = localStorage.getItem(ACTIVITY_KEY)
  } catch {
    return null
  }
  const now = Date.now()
  const stored = clampActivityTimestamp(raw, now)
  if (stored !== null && Number(raw) > now) {
    // Pin a future value once. Left in place, it would be read as "now" on
    // every check and keep the session alive until that time.
    writeStoredActivity(stored)
  }
  return stored
}

// Adopts activity seen by other tabs while this one was idle or frozen.
function syncFromStorage() {
  // A clock set back leaves lastActivity in the future: restart from now
  // rather than wait for the clock to catch up.
  lastActivity = Math.min(lastActivity, Date.now())
  const stored = readStoredActivity()
  if (stored !== null && stored > lastActivity) {
    lastActivity = stored
  }
}

// The session timeout store is the single source of truth for "warning shown".
function isWarningShown() {
  return useSessionTimeoutStore().warningDeadline !== null
}

function enterWarning() {
  const store = useSessionTimeoutStore()
  // Absolute deadline, so the dialog countdown cannot drift from this timer.
  const deadline = lastActivity + idleConfig.limitMs
  if (store.warningDeadline !== deadline) {
    store.showWarning(deadline)
  }
}

function resetWarning() {
  if (isWarningShown()) {
    useSessionTimeoutStore().clearWarning()
  }
}

function clearIdleTimers() {
  clearTimeout(warnTimer)
  clearTimeout(logoutTimer)
  warnTimer = null
  logoutTimer = null
}

// Re-arms the timers from the current timestamp. Never writes to localStorage,
// so it is safe to call from the cross-tab `storage` handler.
function scheduleTimers() {
  clearIdleTimers()
  const elapsed = Math.max(0, Date.now() - lastActivity)
  const warnDelay = idleConfig.limitMs - idleConfig.warnMs - elapsed
  if (warnDelay > 0) {
    warnTimer = setTimeout(checkIdle, Math.min(warnDelay, MAX_TIMER_DELAY_MS))
  }
  const logoutDelay = Math.max(0, idleConfig.limitMs - elapsed)
  logoutTimer = setTimeout(checkIdle, Math.min(logoutDelay, MAX_TIMER_DELAY_MS))
}

// The single decision point: every entry point (alarm, visibility change,
// local activity, other tabs, keepAlive, start) goes through here.
function evaluateIdle() {
  syncFromStorage()
  const phase = idlePhase(
    Date.now(),
    lastActivity,
    idleConfig.limitMs,
    idleConfig.warnMs
  )
  if (phase === 'expired') {
    doIdleLogout()
  } else if (phase === 'warning') {
    enterWarning()
  } else if (isWarningShown()) {
    // Activity in another tab ended the warning: re-arm the consumed warn timer.
    resetWarning()
    scheduleTimers()
  }
  return phase
}

// Alarm: timer fired, or the tab became visible again.
function checkIdle() {
  if (evaluateIdle() !== 'expired') {
    scheduleTimers()
  }
}

function recordActivity() {
  lastActivity = Date.now()
  writeStoredActivity(lastActivity)
}

// Activity does not re-arm the timers: they are only alarms, and one that fires
// early re-arms itself. Invariant: while running, a timer is always pending.
const onLocalActivity = _throttle(() => {
  // Also bound on iframe windows, which outlive stopIdleWatch().
  if (idleState !== 'running') {
    return
  }
  // While the warning is up only "Stay signed in" counts; otherwise moving the
  // mouse towards the dialog's buttons would dismiss it. An expired session is
  // already being logged out: a late timer (sleep, background throttling) must
  // not be overtaken by the first mouse move after the user comes back.
  if (evaluateIdle() === 'active') {
    recordActivity()
  }
}, ACTIVITY_THROTTLE_MS)

function onStorageActivity(event) {
  // Re-check only: recording activity here would echo back to the other tabs.
  if (event.key === ACTIVITY_KEY) {
    evaluateIdle()
  }
}

function onVisibilityChange() {
  if (document.visibilityState === 'visible') {
    checkIdle()
  }
}

function stopIdleWatch() {
  idleState = 'stopped'
  clearIdleTimers()
  onLocalActivity.cancel()
  for (const type of ACTIVITY_EVENTS) {
    window.removeEventListener(type, onLocalActivity, ACTIVITY_LISTENER_OPTIONS)
  }
  window.removeEventListener('storage', onStorageActivity)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  resetWarning()
}

function doIdleLogout() {
  stopIdleWatch()
  authInterface.oauthLogout()
}

const authInterface = {
  validateAccess: function (to) {
    manager.getUser().then((user) => {
      if (!user || user.expired) {
        if (to.name !== 'Login') {
          sessionStorage.setItem('next', to.name)
          sessionStorage.setItem('nextParams', JSON.stringify(to.params))
        }
        manager.signinRedirect()
      }
    })
  },
  oauthLoginCallback: function () {
    return manager.signinRedirectCallback().then(() => {
      // Signing in counts as activity. Stamped before the watch starts, so it
      // cannot pick up a timestamp left by an earlier session (browser closed
      // without logout, SSO signing in again silently) and log the user
      // straight out. Only on success: a replayed callback (Back button) must
      // not reset the idle clock of every tab. Skipped when the idle logout
      // is off, so the disabled path leaves nothing behind in localStorage.
      if (idleConfig.enabled) {
        writeStoredActivity(Date.now())
      }
      eventBusEmit('userSignedIn')
    })
  },
  clear: function () {
    manager.clearStaleState()
  },
  getAccessToken: function () {
    return manager.getUser().then((user) => {
      if (!user) {
        return null
      }
      return user.access_token
    })
  },
  getUserInfo: function () {
    return manager.getUser().then((user) => {
      if (!user || user.expired) {
        return null
      }
      return JSON.parse(
        Buffer.from(user.access_token.split('.')[1], 'base64').toString()
      )
    })
  },
  oauthLogout: async function () {
    // Sole logout path (top bar, LogoutPage, idle timeout): stop the idle
    // watch first so its warning cannot appear while the redirect is in flight.
    stopIdleWatch()
    const user = await manager.getUser().catch((err) => {
      console.error('oauthLogout: getUser failed', err)
      return null
    })
    // oidc-client-ts adds id_token_hint itself. Entra only skips its account
    // picker given logout_hint, which must be the opaque login_hint ID-token
    // claim (optional claim on the UI app registration) - never a UPN or
    // email. Omitted when absent.
    const loginHint = user?.profile?.login_hint
    try {
      return await manager.signoutRedirect(
        loginHint ? { extraQueryParams: { logout_hint: loginHint } } : {}
      )
    } catch (err) {
      console.error('oauthLogout: signoutRedirect failed', err)
      // Never leave a usable local session behind a failed logout.
      await manager.removeUser().catch(() => {})
      // Land where a successful logout would; nothing else clears the screen.
      // Not rethrown: the user is logged out locally, so callers have nothing
      // to handle.
      window.location.assign('/')
    }
  },
  startIdleWatch: async function () {
    if (!idleConfig.enabled || idleState !== 'stopped') {
      return
    }
    idleState = 'starting'
    let user = null
    try {
      user = await manager.getUser()
    } catch (err) {
      console.error('startIdleWatch: getUser failed', err)
    }
    if (idleState !== 'starting') {
      return // stopped (logout) meanwhile
    }
    // Expired tokens are not renewed silently; signing in restarts this watch.
    if (!user || user.expired) {
      idleState = 'stopped'
      return
    }
    idleState = 'running'
    for (const type of ACTIVITY_EVENTS) {
      window.addEventListener(type, onLocalActivity, ACTIVITY_LISTENER_OPTIONS)
    }
    window.addEventListener('storage', onStorageActivity)
    document.addEventListener('visibilitychange', onVisibilityChange)
    // Continue from the shared timestamp, so reloading or restoring an idle tab
    // does not reset the clock. Logout leaves it in place, so a tab that still
    // holds a valid token cannot restart an expired session by reloading; only
    // a new sign-in (oauthLoginCallback) overwrites it.
    const stored = readStoredActivity()
    lastActivity = stored ?? Date.now()
    if (stored === null) {
      writeStoredActivity(lastActivity)
    }
    if (evaluateIdle() !== 'expired') {
      scheduleTimers()
    }
  },
  keepAlive: function () {
    if (idleState !== 'running') {
      return
    }
    if (evaluateIdle() === 'expired') {
      return // already being logged out
    }
    recordActivity()
    resetWarning()
    scheduleTimers()
  },
  watchFrameActivity: function (frameWindow) {
    // Events inside an iframe do not reach this window. Call after the frame's
    // document.close(), since document.open() drops the frame's listeners.
    // They die with the frame; while stopped, the handler ignores them.
    if (!frameWindow || !idleConfig.enabled) {
      return
    }
    for (const type of ACTIVITY_EVENTS) {
      frameWindow.addEventListener(
        type,
        onLocalActivity,
        ACTIVITY_LISTENER_OPTIONS
      )
    }
  },
}

const activeInterface = DEMO_MODE ? demoAuthInterface : authInterface

export default {
  install: (app, options) => {
    if (!DEMO_MODE) {
      manager = new UserManager({
        metadataUrl: options.config.OAUTH_METADATA_URL,
        authority: 'studybuilder-frontend',
        client_id: options.config.OAUTH_UI_APP_ID,
        redirect_uri: location.origin + '/oauth-callback',
        response_type: 'code',
        response_mode: 'fragment',
        post_logout_redirect_uri: location.origin,
        scope: `openid profile email offline_access api://${options.config.OAUTH_API_APP_ID}/API.call`,
      })
      // OAUTH_ENABLED is already a boolean here (prepareConfig in main.js);
      // the IDLE_TIMEOUT_* values are still strings, and the minutes may be
      // fractional. With the switch off the minutes are not even looked at.
      if (options.config.OAUTH_ENABLED) {
        const configuredSwitch = options.config.IDLE_TIMEOUT_ENABLED
        const idleSwitch = parseIdleEnabled(configuredSwitch)
        if (idleSwitch.adjusted) {
          console.warn(
            `IDLE_TIMEOUT_ENABLED ${JSON.stringify(configuredSwitch)} is not a recognised on/off value; the idle logout stays on`
          )
        }
        if (idleSwitch.enabled) {
          const configuredTimeout = options.config.IDLE_TIMEOUT_MINUTES
          const { limitMs, adjusted } = parseIdleTimeoutMs(configuredTimeout)
          if (adjusted) {
            console.warn(
              `IDLE_TIMEOUT_MINUTES ${JSON.stringify(configuredTimeout)} is invalid or below the minimum; using ${limitMs / 60_000} minutes`
            )
          }
          idleConfig = {
            enabled: true,
            limitMs,
            warnMs: Math.min(IDLE_WARNING_MS, limitMs / 2),
          }
        }
      }
    }
    app.config.globalProperties.$auth = activeInterface
    app.config.globalProperties.$roles = roles
    app.provide('roles', roles)
  },
}

export const auth = activeInterface
