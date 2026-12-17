import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  DEFAULT_IDLE_TIMEOUT_MINUTES,
  MIN_IDLE_TIMEOUT_MINUTES,
  clampActivityTimestamp,
  idlePhase,
  parseIdleEnabled,
  parseIdleTimeoutMs,
} from '../../src/utils/idleTimeout.js'

const MINUTE = 60_000
const DEFAULT_MS = DEFAULT_IDLE_TIMEOUT_MINUTES * MINUTE

test('the idle logout is on when the switch is unset, empty or on', () => {
  for (const value of [
    undefined,
    null,
    '',
    '  ',
    'true',
    'TRUE',
    '1',
    ' Yes ',
  ]) {
    assert.deepEqual(
      parseIdleEnabled(value),
      { enabled: true, adjusted: false },
      String(value)
    )
  }
})

test('only an explicit off value disables the idle logout', () => {
  for (const value of [
    'false',
    'FALSE',
    ' False ',
    '0',
    'off',
    'no',
    'n',
    'f',
  ]) {
    assert.deepEqual(
      parseIdleEnabled(value),
      { enabled: false, adjusted: false },
      value
    )
  }
})

test('an unrecognised switch value keeps the idle logout on and is flagged', () => {
  for (const value of ['flase', 'disabled', '2']) {
    assert.deepEqual(
      parseIdleEnabled(value),
      { enabled: true, adjusted: true },
      value
    )
  }
})

test('an unset timeout falls back to the default without a warning', () => {
  assert.deepEqual(parseIdleTimeoutMs(undefined), {
    limitMs: DEFAULT_MS,
    adjusted: false,
  })
  assert.deepEqual(parseIdleTimeoutMs(''), {
    limitMs: DEFAULT_MS,
    adjusted: false,
  })
})

test('an unusable timeout falls back to the default and is flagged', () => {
  for (const value of ['abc', '-5', '0']) {
    assert.deepEqual(
      parseIdleTimeoutMs(value),
      { limitMs: DEFAULT_MS, adjusted: true },
      value
    )
  }
})

test('a positive timeout below the minimum is raised to it and flagged', () => {
  assert.deepEqual(parseIdleTimeoutMs('0.2'), {
    limitMs: MIN_IDLE_TIMEOUT_MINUTES * MINUTE,
    adjusted: true,
  })
  assert.equal(MIN_IDLE_TIMEOUT_MINUTES, 1)
})

test('a valid timeout is used as given, fractions included', () => {
  assert.deepEqual(parseIdleTimeoutMs('15'), {
    limitMs: 15 * MINUTE,
    adjusted: false,
  })
  assert.deepEqual(parseIdleTimeoutMs('1.5'), {
    limitMs: 1.5 * MINUTE,
    adjusted: false,
  })
  assert.deepEqual(parseIdleTimeoutMs('30'), {
    limitMs: 30 * MINUTE,
    adjusted: false,
  })
})

test('the phase changes exactly at the warning point and at the limit', () => {
  const limit = 15 * MINUTE
  const warn = MINUTE
  const last = 1_000_000
  assert.equal(idlePhase(last + limit - warn - 1, last, limit, warn), 'active')
  assert.equal(idlePhase(last + limit - warn, last, limit, warn), 'warning')
  assert.equal(idlePhase(last + limit - 1, last, limit, warn), 'warning')
  assert.equal(idlePhase(last + limit, last, limit, warn), 'expired')
})

test('negative elapsed time (clock set back) counts as no time passed', () => {
  assert.equal(idlePhase(1_000, 5_000_000, MINUTE, 30_000), 'active')
})

test('a stored timestamp is clamped to now, or rejected when unusable', () => {
  const now = 1_700_000_000_000
  assert.equal(clampActivityTimestamp(now + 3_600_000, now), now)
  assert.equal(clampActivityTimestamp(now - 5_000, now), now - 5_000)
  assert.equal(clampActivityTimestamp(String(now - 5_000), now), now - 5_000)
  for (const value of [NaN, 0, -1, null, undefined, '', 'abc']) {
    assert.equal(clampActivityTimestamp(value, now), null, String(value))
  }
})
