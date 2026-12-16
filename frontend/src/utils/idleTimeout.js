// Pure helpers for the inactivity logout in src/plugins/auth.js. Kept free of
// imports and browser globals so tests/fixtures can load it under `node --test`.

// Fallback only: the runtime value is IDLE_TIMEOUT_MINUTES in config.json. Used
// when that key is missing (configs deployed before it existed) or invalid.
export const DEFAULT_IDLE_TIMEOUT_MINUTES = 15
// A shorter limit would log the user out again right after each login.
export const MIN_IDLE_TIMEOUT_MINUTES = 1
export const IDLE_WARNING_MS = 60_000

const MINUTE_MS = 60_000

// The complement of the true values prepareConfig (main.js) recognises.
const IDLE_OFF_VALUES = ['0', 'f', 'false', 'off', 'n', 'no']
const IDLE_ON_VALUES = ['1', 't', 'true', 'on', 'y', 'yes']

// On by default, also when the key is missing from an older config.json: only
// an explicit off value disables it, so a typo cannot silently switch off a
// security control. `adjusted` is true for a value that is neither on nor off.
export function parseIdleEnabled(value) {
  const text =
    value === undefined || value === null
      ? ''
      : String(value).trim().toLowerCase()
  if (text === '') {
    return { enabled: true, adjusted: false }
  }
  if (IDLE_OFF_VALUES.includes(text)) {
    return { enabled: false, adjusted: false }
  }
  return { enabled: true, adjusted: !IDLE_ON_VALUES.includes(text) }
}

// `adjusted` is true when the configured value could not be used as given.
// An unset key is normal, so it falls back to the default silently.
export function parseIdleTimeoutMs(value) {
  if (value === undefined || value === null || value === '') {
    return {
      limitMs: DEFAULT_IDLE_TIMEOUT_MINUTES * MINUTE_MS,
      adjusted: false,
    }
  }
  const minutes = Number(value)
  if (!Number.isFinite(minutes) || minutes <= 0) {
    return { limitMs: DEFAULT_IDLE_TIMEOUT_MINUTES * MINUTE_MS, adjusted: true }
  }
  if (minutes < MIN_IDLE_TIMEOUT_MINUTES) {
    return { limitMs: MIN_IDLE_TIMEOUT_MINUTES * MINUTE_MS, adjusted: true }
  }
  return { limitMs: minutes * MINUTE_MS, adjusted: false }
}

// A stored timestamp in the future (clock set back, hand-edited value) is
// clamped to `now`, so it cannot hold the session open until that time.
export function clampActivityTimestamp(value, now) {
  const timestamp = Number(value)
  if (!Number.isFinite(timestamp) || timestamp <= 0) {
    return null
  }
  return Math.min(timestamp, now)
}

export function idlePhase(now, lastActivity, limitMs, warnMs) {
  // Negative when the clock was set back: count it as no time passed.
  const elapsed = Math.max(0, now - lastActivity)
  if (elapsed >= limitMs) {
    return 'expired'
  }
  if (elapsed >= limitMs - warnMs) {
    return 'warning'
  }
  return 'active'
}
