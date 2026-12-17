import assert from 'node:assert/strict'
import { registerHooks } from 'node:module'
import { beforeEach, test } from 'node:test'

// Load the real composable, stubbing only its API, i18n and notification dependencies.
// Native Node module hooks resolve the Vite aliases without rewriting source code.
const moduleUrl = new URL(
  '../../src/composables/numericValues.js',
  import.meta.url
)
const dataModule = (source) =>
  `data:text/javascript,${encodeURIComponent(source)}`
const apiUrl = dataModule(`
  export const posts = []
  let failure
  export function reset() { posts.length = 0; failure = undefined }
  export function failWith(error) { failure = error }
  export default {
    async create(payload) {
      posts.push(payload)
      if (failure) throw failure
      return { data: { uid: 'NumericValue_' + posts.length } }
    }
  }
`)
const notificationsUrl = dataModule(`
  export const notifications = []
  export const notificationHub = {
    add(notification) { notifications.push(notification) }
  }
`)
const aliases = new Map([
  [
    '@/constants/libraries',
    new URL('../../src/constants/libraries.js', import.meta.url).href,
  ],
  ['@/api/concepts/numericValuesWithUnit', apiUrl],
  ['@/plugins/notificationHub', notificationsUrl],
  [
    'vue-i18n',
    dataModule(`
      export function useI18n() {
        return { t: (key) => 'localized:' + key }
      }
    `),
  ],
])
const hooks = registerHooks({
  resolve(specifier, context, nextResolve) {
    if (context.parentURL === moduleUrl.href && aliases.has(specifier)) {
      return { url: aliases.get(specifier), shortCircuit: true }
    }
    return nextResolve(specifier, context)
  },
})
let useNumericValues
try {
  const composable = await import(moduleUrl.href)
  useNumericValues = composable.useNumericValues
} finally {
  hooks.deregister()
}
const { posts, reset, failWith } = await import(apiUrl)
const { notifications } = await import(notificationsUrl)
const {
  createNumericValue,
  createNumericValues,
  createNumericValuePayload,
  hasNumericValue,
} = useNumericValues()
const errorKey = '_errors.finite_numeric_value'
const errorMessage = `localized:${errorKey}`
const unitUid = 'UnitDefinition_000129'

beforeEach(() => {
  reset()
  notifications.length = 0
})

test('integer and decimal strings become JSON numbers in a new Sponsor payload', async () => {
  for (const [value, expected] of [
    ['3', 3],
    ['3.5', 3.5],
    [' 3.5 ', 3.5],
    ['.5', 0.5],
    ['-2.5', -2.5],
    ['1e2', 100],
    ['5e-1', 0.5],
    [3, 3],
    [3.5, 3.5],
    [0, 0],
    ['0', 0],
  ]) {
    const item = Object.freeze({
      value,
      unit_definition_uid: unitUid,
      library_name: 'Other',
      name: 'Keep this field',
    })
    const uid = await createNumericValue(item)
    const payload = posts.at(-1)
    assert.equal(uid, `NumericValue_${posts.length}`)
    assert.notEqual(payload, item)
    assert.deepEqual(payload, {
      ...item,
      value: expected,
      library_name: 'Sponsor',
    })
    assert.equal(typeof JSON.parse(JSON.stringify(payload)).value, 'number')
    assert.equal(item.value, value)
    assert.equal(item.library_name, 'Other')
  }
  assert.equal(notifications.length, 0)
})

const invalidValues = [
  true,
  false,
  [],
  [3],
  {},
  Object(3),
  3n,
  Symbol('number'),
  NaN,
  Infinity,
  -Infinity,
  'NaN',
  'Infinity',
  '-Infinity',
  '3abc',
  '3,5',
  '3 5',
  '0x3',
  '0b11',
  '1e',
  '1e309',
]
const blankValues = [undefined, null, '', ' ', '\t\n']

test('direct calls reject invalid and blank values without posting or mutation', async () => {
  for (const value of [...invalidValues, ...blankValues]) {
    reset()
    notifications.length = 0
    const item = Object.freeze({ value, unit_definition_uid: unitUid })
    await assert.rejects(createNumericValue(item), {
      name: 'TypeError',
      message: errorMessage,
    })
    assert.equal(posts.length, 0)
    assert.deepEqual(notifications, [
      { msg: errorMessage, type: 'error', timeout: 0 },
    ])
    assert.equal(item.value, value)
    assert.equal(Object.hasOwn(item, 'library_name'), false)
  }
})

test('direct calls with no item or no value reject rather than converting to zero', async () => {
  for (const item of [undefined, null, { unit_definition_uid: unitUid }]) {
    await assert.rejects(createNumericValue(item), {
      name: 'TypeError',
      message: errorMessage,
    })
  }
  assert.equal(posts.length, 0)
})

test('batch creation preserves numeric and string zero values', async () => {
  const items = Object.freeze(
    [0, '0', '3', '3.5'].map((value) =>
      Object.freeze({ value, unit_definition_uid: unitUid })
    )
  )
  assert.deepEqual(await createNumericValues(items), [
    'NumericValue_1',
    'NumericValue_2',
    'NumericValue_3',
    'NumericValue_4',
  ])
  assert.deepEqual(
    posts.map((payload) => payload.value),
    [0, 0, 3, 3.5]
  )
  assert.deepEqual(
    items.map((item) => item.value),
    [0, '0', '3', '3.5']
  )
  assert.ok(items.every((item) => !Object.hasOwn(item, 'library_name')))
})

test('optional blank values and valid values without units remain skipped', async () => {
  const items = [
    {},
    ...blankValues.map((value) => ({ value, unit_definition_uid: unitUid })),
    { value: 0 },
    { value: '3.5' },
    { value: 3, unit_definition_uid: null },
    { value: 3, unit_definition_uid: '' },
  ]
  assert.deepEqual(await createNumericValues(items), [])
  assert.deepEqual(await createNumericValues([]), [])
  assert.equal(posts.length, 0)
  assert.equal(notifications.length, 0)
})

test('batch validation rejects malformed non-empty values even without a unit', async () => {
  for (const value of invalidValues) {
    for (const unit_definition_uid of [unitUid, undefined]) {
      reset()
      notifications.length = 0
      await assert.rejects(
        createNumericValues([
          { value: '3', unit_definition_uid: unitUid },
          { value, unit_definition_uid },
        ]),
        { name: 'TypeError', message: errorMessage }
      )
      assert.equal(posts.length, 0)
      assert.deepEqual(notifications, [
        { msg: errorMessage, type: 'error', timeout: 0 },
      ])
    }
  }
})

test('API failures propagate without a duplicate local notification', async () => {
  const error = new Error('API failure')
  failWith(error)
  const item = Object.freeze({ value: '3', unit_definition_uid: unitUid })
  await assert.rejects(
    createNumericValues([item]),
    (actual) => actual === error
  )
  assert.equal(posts.length, 1)
  assert.equal(posts[0].value, 3)
  assert.equal(notifications.length, 0)
  assert.equal(item.value, '3')
  assert.equal(Object.hasOwn(item, 'library_name'), false)
})

test('shared lag-time payloads preserve the SDTM domain and convert strings and zero without mutation', () => {
  for (const [value, expected] of [
    ['3', 3],
    ['3.5', 3.5],
    [3, 3],
    [3.5, 3.5],
    [0, 0],
    ['0', 0],
  ]) {
    const item = Object.freeze({
      value,
      unit_definition_uid: unitUid,
      sdtm_domain_uid: 'CTTerm_AE',
      library_name: 'Other',
    })
    assert.equal(hasNumericValue(item.value), true)
    const payload = createNumericValuePayload(item)
    assert.notEqual(payload, item)
    assert.deepEqual(payload, {
      ...item,
      value: expected,
      library_name: 'Sponsor',
    })
    const jsonPayload = JSON.parse(JSON.stringify(payload))
    assert.equal(typeof jsonPayload.value, 'number')
    assert.equal(jsonPayload.value, expected)
    assert.equal(jsonPayload.sdtm_domain_uid, item.sdtm_domain_uid)
    assert.equal(item.value, value)
    assert.equal(item.library_name, 'Other')
  }
  assert.equal(posts.length, 0)
  assert.equal(notifications.length, 0)
})

test('shared lag-time payload generation rejects invalid and blank values without mutation or posting', () => {
  for (const value of [...invalidValues, ...blankValues]) {
    notifications.length = 0
    const item = Object.freeze({
      value,
      unit_definition_uid: unitUid,
      sdtm_domain_uid: 'CTTerm_AE',
    })
    assert.equal(hasNumericValue(value), !blankValues.includes(value))
    assert.throws(() => createNumericValuePayload(item), {
      name: 'TypeError',
      message: errorMessage,
    })
    assert.deepEqual(notifications, [
      { msg: errorMessage, type: 'error', timeout: 0 },
    ])
    assert.equal(item.value, value)
    assert.equal(item.sdtm_domain_uid, 'CTTerm_AE')
    assert.equal(Object.hasOwn(item, 'library_name'), false)
  }
  assert.equal(posts.length, 0)
})
