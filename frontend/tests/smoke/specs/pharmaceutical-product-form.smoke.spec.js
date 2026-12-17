import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import { seedDemoAuth } from '../helpers/seedAuth.js'

// Submits the library Pharmaceutical product and Medicinal product forms.
//
// Saving is what makes these forms create numeric values (strength, dose) and
// lag times first, then reference them by uid in the product POST. Those
// requests carry numbers typed into text fields, so they are where a number
// sent as a JSON string would show up. The spec only drives the flows: the
// request-contract fixture in ../helpers/test.js validates every request
// against api/openapi.json once the test body is done.
//
// Neither form has data-cy hooks, so fields are located by their visible label
// and the add buttons by the section heading they sit next to.

test.use({ viewport: { width: 1400, height: 1100 } })

/** Pick the first option of a Vuetify autocomplete, found by its label. */
async function pickFirstOption(page, scope, label) {
  await scope.getByLabel(label, { exact: true }).first().click()
  const option = page
    .locator('.v-overlay__content:visible')
    .last()
    .locator('.v-list-item')
    .first()
  await expect(option).toBeVisible({ timeout: 10_000 })
  await option.click()
}

/** The value + unit pair of a NumericValueWithUnitField, found by its value label. */
function numericField(scope, label) {
  return scope
    .locator('.d-flex', {
      has: scope.page().getByLabel(label, { exact: true }),
    })
    .last()
}

async function fillNumeric(page, scope, label, value) {
  const field = numericField(scope, label)
  await field.getByLabel(label, { exact: true }).fill(String(value))
  await pickFirstOption(page, field, 'Unit')
}

function addButton(scope, heading) {
  // The heading text and its "+" button share one element
  return scope
    .getByText(heading, { exact: true })
    .locator('button:has(.mdi-plus)')
}

async function openLibraryTab(page, tab, addTitle) {
  await page.addInitScript(seedDemoAuth)
  await page.goto(`/library/interventions/${tab}`)
  const add = page.locator(`button[title="${addTitle}"]`)
  await expect(add).toBeVisible({ timeout: 15_000 })
  await add.click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByText(addTitle, { exact: true })).toBeVisible()
  return dialog
}

test('smoke: Pharmaceutical product form saves strength and lag time', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openLibraryTab(
    page,
    'pharmaceutical-products',
    'Add pharmaceutical product'
  )

  await pickFirstOption(page, dialog, 'Dosage form')
  await pickFirstOption(page, dialog, 'Route of administration')

  await dialog.getByLabel('Formulation', { exact: true }).fill('Smoke tablet')
  await pickFirstOption(page, dialog, 'Active substance')

  await fillNumeric(page, dialog, 'Strength', 12.5)

  await addButton(dialog, 'Lag-times').click()
  await pickFirstOption(page, dialog, 'SDTM domain')
  await fillNumeric(page, dialog, 'Lag-time', 3)

  await dialog.locator('[data-cy="save-button"]').click()

  // A successful save closes the dialog and raises the success toast
  await expect(page.getByText('Pharmaceutical product added')).toBeVisible({
    timeout: 10_000,
  })
  await expect(dialog).toHaveCount(0)

  // The form created the numeric values and the lag time before the product
  const posts = requestContractCheck
    .filter((r) => r.method === 'POST')
    .map((r) => r.path.replace(/^\/api/, ''))
  expect(posts).toContain('/concepts/numeric-values-with-unit')
  expect(posts).toContain('/concepts/lag-times')
  expect(posts).toContain('/concepts/pharmaceutical-products')

  const numeric = requestContractCheck.find(
    (r) => r.method === 'POST' && r.path.endsWith('/numeric-values-with-unit')
  )
  expect(numeric.body.value).toBe(12.5)
  const lagTime = requestContractCheck.find(
    (r) => r.method === 'POST' && r.path.endsWith('/lag-times')
  )
  expect(lagTime.body.value).toBe(3)

  spy.assertClean()
})

test('smoke: Medicinal product form saves a dose value', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openLibraryTab(
    page,
    'medicinal-products',
    'Add medicinal product'
  )

  await dialog.getByLabel('Name', { exact: true }).fill('Smoke medicinal')
  await pickFirstOption(page, dialog, 'Compound')
  await pickFirstOption(page, dialog, 'Pharmaceutical product')

  await addButton(dialog, 'Dose values').click()
  await fillNumeric(page, dialog, 'Dose', 40)

  await dialog.locator('[data-cy="save-button"]').click()

  await expect(page.getByText('Medicinal product added')).toBeVisible({
    timeout: 10_000,
  })
  await expect(dialog).toHaveCount(0)

  const posts = requestContractCheck
    .filter((r) => r.method === 'POST')
    .map((r) => r.path.replace(/^\/api/, ''))
  expect(posts).toContain('/concepts/numeric-values-with-unit')
  expect(posts).toContain('/concepts/medicinal-products')

  const numeric = requestContractCheck.find(
    (r) => r.method === 'POST' && r.path.endsWith('/numeric-values-with-unit')
  )
  expect(numeric.body.value).toBe(40)

  spy.assertClean()
})
