import { expect } from './test.js'
import { seedDemoAuth } from './seedAuth.js'

// Helpers for smoke specs that fill in and save a form.
//
// The demo backend synthesizes every list from api/openapi.json, so a dropdown
// always has options: picking the first one is enough for a valid value. The
// request-contract fixture in ./test.js validates whatever the save sends, so
// a spec only has to drive the form and check that the write happened.

/** Open a Vuetify select/autocomplete (any element inside its field) and pick
 * the first option. Vuetify keeps the previous overlay in the DOM while it
 * transitions out, so the active menu is the last visible one. A multiple
 * select keeps its menu open after a pick, so it is closed with Escape.
 */
export async function pickFirstIn(page, field, { multiple = false } = {}) {
  await field.click()
  const overlay = page.locator('.v-overlay__content:visible').last()
  const option = overlay.locator('.v-list-item').first()
  await expect(option).toBeVisible({ timeout: 10_000 })
  await option.click()
  if (multiple) {
    await field.press('Escape')
    await expect(
      page.locator(
        '.v-overlay__content:visible:is(.v-autocomplete__content, .v-select__content)'
      )
    ).toHaveCount(0)
  }
}

/** Pick the first option of a select/autocomplete found by its visible label. */
export async function pickFirstOption(page, scope, label, options) {
  await pickFirstIn(
    page,
    scope.getByLabel(label, { exact: true }).first(),
    options
  )
}

/** Pick the first option of a select/autocomplete found by its data-cy. */
export async function pickFirstOptionByCy(page, scope, dataCy, options) {
  await pickFirstIn(
    page,
    scope.locator(`[data-cy="${dataCy}"] .v-field__input`).first(),
    options
  )
}

/** Pick the option with this exact text from a select/autocomplete found by
 * its data-cy, for when the first option is not the one a test needs. */
export async function pickOptionByCy(page, scope, dataCy, text) {
  await scope.locator(`[data-cy="${dataCy}"] .v-field__input`).first().click()
  const option = page
    .locator('.v-overlay__content:visible')
    .last()
    .locator('.v-list-item')
    .filter({ hasText: new RegExp(`^\\s*${text}\\s*$`) })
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

/** Fill a NumericValueWithUnitField: type the value, pick the first unit. */
export async function fillNumeric(page, scope, label, value) {
  const field = numericField(scope, label)
  await field.getByLabel(label, { exact: true }).fill(String(value))
  await pickFirstOption(page, field, 'Unit')
}

/** The "+" button that shares one element with a section heading. */
export function addButton(scope, heading) {
  return scope
    .getByText(heading, { exact: true })
    .locator('button:has(.mdi-plus)')
}

/** The open form dialog. Some tables wrap their form (itself a v-dialog) in
 * another v-dialog, so pick the one that has the form's own cancel button. */
export function formDialog(page) {
  return page
    .locator('[role="dialog"]:visible')
    .filter({ has: page.locator('[data-cy="cancel-button"]') })
    .first()
}

/** Go to a page as the demo user and wait for the given element to show. */
export async function gotoAndWaitFor(page, path, locator) {
  await page.addInitScript(seedDemoAuth)
  await page.goto(path)
  await expect(locator).toBeVisible({ timeout: 15_000 })
}

/** Go to a page, click its add button (by data-cy), return the form dialog. */
export async function openForm(page, path, addCy) {
  const add = page.locator(`[data-cy="${addCy}"]`).first()
  await gotoAndWaitFor(page, path, add)
  await expect(add).toBeEnabled({ timeout: 10_000 })
  await add.click()
  const dialog = formDialog(page)
  await expect(dialog).toBeVisible({ timeout: 10_000 })
  return dialog
}

/** Open the row actions menu of the first table row and pick an action. */
export async function openRowAction(page, label) {
  const rows = page.locator('[data-cy="data-table"] tbody tr')
  await expect(rows).not.toHaveCount(0, { timeout: 20_000 })
  await rows.first().locator('[data-cy="table-item-action-button"]').click()
  await page
    .locator('.v-overlay__content:visible')
    .last()
    .locator(`[data-cy="${label}"]`)
    .click()
}

/** Save a SimpleFormDialog form. */
export async function saveDialog(dialog) {
  await dialog.locator('[data-cy="save-button"]').click()
}

/** Walk a HorizontalStepperForm: run each step's fill function, then click
 * continue, and save after the last step. */
export async function walkStepper(dialog, steps) {
  for (const [index, fill] of steps.entries()) {
    await fill()
    const button =
      index === steps.length - 1 ? 'save-button' : 'continue-button'
    await dialog.locator(`[data-cy="${button}"]:visible`).first().click()
  }
}

/** Click continue through the remaining (optional) steps of a
 * HorizontalStepperForm, then save. */
export async function continueToSave(dialog) {
  const save = dialog.locator('[data-cy="save-button"]:visible')
  const next = dialog.locator('[data-cy="continue-button"]:visible')
  for (let step = 0; step < 10 && !(await save.isVisible()); step++) {
    await next.first().click()
  }
  await save.first().click()
}

/** A successful save raises the success toast and closes the dialog. */
export async function expectSaved(page, dialog, toast) {
  await expect(page.getByText(toast, { exact: true })).toBeVisible({
    timeout: 10_000,
  })
  await expect(dialog).toBeHidden()
}

/** The recorded writes with this method whose API path ends with `suffix`. */
export function writesTo(requests, method, suffix) {
  return requests.filter(
    (r) => r.method === method && r.path.replace(/\/$/, '').endsWith(suffix)
  )
}

/** The single recorded write with this method and path suffix. */
export function writeTo(requests, method, suffix) {
  const found = writesTo(requests, method, suffix)
  expect(
    found,
    `expected one ${method} to ...${suffix}, got: ${requests
      .filter((r) => r.method !== 'GET')
      .map((r) => `${r.method} ${r.path}`)
      .join(', ')}`
  ).toHaveLength(1)
  return found[0]
}
