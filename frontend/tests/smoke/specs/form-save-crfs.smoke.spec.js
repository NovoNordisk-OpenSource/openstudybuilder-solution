import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import {
  continueToSave,
  expectSaved,
  openForm,
  pickOptionByCy,
  writeTo,
} from '../helpers/forms.js'

// Fill-and-save smoke tests for the CRF builder forms.
//
// Each test fills the first step's required fields, steps through the
// optional ones and saves. The request-contract fixture in ../helpers/test.js
// validates the body against api/openapi.json; the tests check that the write
// happened and that numbers went out as JSON numbers.

const CRF_BUILDER = '/library/crf-builder'

test.use({ viewport: { width: 1400, height: 1100 } })

test('smoke: CRF item form saves a new integer item', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(page, `${CRF_BUILDER}/items`, 'add-crf-item')

  await dialog.locator('[data-cy="item-name"] input').fill('Smoke item')
  await pickOptionByCy(page, dialog, 'item-data-type', 'integer')
  await dialog.locator('[data-cy="item-length"] input').fill('3')
  // Significant digits apply to float items only
  await expect(
    dialog.locator('[data-cy="item-significant-digits"]')
  ).toHaveCount(0)
  await continueToSave(dialog)
  await expectSaved(page, dialog, 'Item created')

  const post = writeTo(requestContractCheck, 'POST', '/odms/items')
  expect(post.body.datatype_uid).toBe('CTTerm_CODMDT_INTEGER')
  expect(post.body.length).toBe(3)
  expect(post.body.significant_digits).toBeNull()

  spy.assertClean()
})

test('smoke: CRF item form saves a new float item with significant digits', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(page, `${CRF_BUILDER}/items`, 'add-crf-item')

  await dialog.locator('[data-cy="item-name"] input').fill('Smoke float')
  await pickOptionByCy(page, dialog, 'item-data-type', 'float')
  await dialog.locator('[data-cy="item-length"] input').fill('5')
  await dialog.locator('[data-cy="item-significant-digits"] input').fill('2')
  await continueToSave(dialog)
  await expectSaved(page, dialog, 'Item created')

  const post = writeTo(requestContractCheck, 'POST', '/odms/items')
  expect(post.body.datatype_uid).toBe('CTTerm_CODMDT_FLOAT')
  expect(post.body.length).toBe(5)
  expect(post.body.significant_digits).toBe(2)

  spy.assertClean()
})

test('smoke: CRF item group form saves a new item group', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(
    page,
    `${CRF_BUILDER}/item-groups`,
    'add-crf-item-group'
  )

  await dialog.locator('[data-cy="item-group-name"] input').fill('Smoke group')
  await continueToSave(dialog)
  await expectSaved(page, dialog, 'Item Group created')

  const post = writeTo(requestContractCheck, 'POST', '/odms/item-groups')
  expect(post.body.name).toBe('Smoke group')
  expect(post.body.sdtm_domain_uids).toEqual([])
  spy.assertClean()
})
