import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import {
  expectSaved,
  openForm,
  pickFirstOptionByCy,
  saveDialog,
  writeTo,
} from '../helpers/forms.js'

// Fill-and-save smoke tests for library forms.
//
// Each test fills the minimum valid input and saves. The request-contract
// fixture in ../helpers/test.js validates the body the save sends against
// api/openapi.json; the tests themselves check that the write happened and
// that numbers went out as JSON numbers.

test.use({ viewport: { width: 1400, height: 1100 } })

test('smoke: Compound form saves a compound and its alias', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(
    page,
    '/library/interventions/compounds',
    'add-compound'
  )

  await dialog
    .getByLabel('Compound name (INN if defined)', { exact: true })
    .fill('Smokeamide')
  await saveDialog(dialog)
  await expectSaved(page, dialog, 'Compound added')

  // The compound first, then its preferred alias with the same name
  const compound = writeTo(requestContractCheck, 'POST', '/concepts/compounds')
  expect(compound.body.name).toBe('Smokeamide')
  const alias = writeTo(
    requestContractCheck,
    'POST',
    '/concepts/compound-aliases'
  )
  expect(alias.body.name).toBe('Smokeamide')
  expect(alias.body.is_preferred_synonym).toBe(true)

  spy.assertClean()
})

test('smoke: Unit form saves a convertible unit', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(page, '/library/units', 'add-unit')

  await dialog.locator('[data-cy="unit-name"] input').fill('smoke unit')
  await pickFirstOptionByCy(page, dialog, 'unit-codelist-term', {
    multiple: true,
  })
  await dialog.getByText('Convertible unit', { exact: true }).click()
  const factor = dialog.locator('[data-cy="unit-conversion-factor"] input')
  await expect(factor).toBeEnabled()
  await factor.fill('2.5')
  await saveDialog(dialog)
  await expectSaved(page, dialog, 'Unit added')

  const post = writeTo(
    requestContractCheck,
    'POST',
    '/concepts/unit-definitions'
  )
  expect(post.body.ct_units).toHaveLength(1)
  expect(post.body.conversion_factor_to_master).toBe(2.5)

  spy.assertClean()
})
