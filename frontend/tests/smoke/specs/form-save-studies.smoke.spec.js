import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import {
  expectSaved,
  formDialog,
  gotoAndWaitFor,
  openForm,
  openRowAction,
  pickFirstOptionByCy,
  saveDialog,
  walkStepper,
  writeTo,
} from '../helpers/forms.js'

// Fill-and-save smoke tests for study forms.
//
// Each test fills the minimum valid input and saves. The request-contract
// fixture in ../helpers/test.js validates the body the save sends against
// api/openapi.json; the tests themselves check that the write happened and
// that numbers typed into text fields went out as JSON numbers.

const STUDY = '/studies/Study_000001'

test.use({ viewport: { width: 1400, height: 1100 } })

test('smoke: Study arm form saves an edited arm', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  // The add button opens the structure stepper; the arm form itself only
  // opens from Edit, for a study with the manual design class (the demo's).
  await gotoAndWaitFor(
    page,
    `${STUDY}/study_structure/arms`,
    page.locator('[data-cy="data-table"]')
  )
  await openRowAction(page, 'Edit')
  const dialog = formDialog(page)
  await expect(dialog.locator('[data-cy="arm-name"] input')).not.toHaveValue(
    '',
    { timeout: 10_000 }
  )

  await dialog
    .locator('[data-cy="arm-planned-number-of-subjects"] input')
    .fill('25')
  await saveDialog(dialog)
  await expectSaved(page, dialog, 'Study Arm updated')

  const patch = writeTo(requestContractCheck, 'PATCH', '')
  expect(patch.path).toMatch(/\/study-arms\/[^/]+$/)
  expect(patch.body.number_of_subjects).toBe(25)

  spy.assertClean()
})

test('smoke: Study cohort form saves a new cohort', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(
    page,
    `${STUDY}/study_structure/cohorts`,
    'add-study-cohort'
  )

  await pickFirstOptionByCy(page, dialog, 'study-arm', { multiple: true })
  await dialog.locator('[data-cy="study-cohort-name"] input').fill('Cohort A')
  await dialog.locator('[data-cy="study-cohort-short-name"] input').fill('CA')
  await dialog.locator('[data-cy="study-cohort-code"] input').fill('C1')
  await dialog
    .locator('[data-cy="study-cohort-planned-number-of-subjects"] input')
    .fill('1')
  await saveDialog(dialog)
  await expectSaved(page, dialog, 'Study Cohort created')

  const post = writeTo(requestContractCheck, 'POST', '/study-cohorts')
  expect(post.body.arm_uids).toHaveLength(1)
  expect(post.body.number_of_subjects).toBe(1)

  spy.assertClean()
})

test('smoke: Study compound form saves a new study compound', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(
    page,
    `${STUDY}/study_interventions/study_compounds`,
    'add-study-compound'
  )

  await walkStepper(dialog, [
    () => pickFirstOptionByCy(page, dialog, 'type-of-treatment'),
    async () => {
      await pickFirstOptionByCy(page, dialog, 'compound')
      // Filled in from the compound's preferred alias
      await expect(dialog.locator('[data-cy="compound-alias"]')).toContainText(
        'Demo compound alias',
        { timeout: 10_000 }
      )
      await pickFirstOptionByCy(page, dialog, 'medicinal-product')
    },
    async () => {},
  ])
  await expectSaved(page, dialog, 'Study compound added')

  const post = writeTo(requestContractCheck, 'POST', '/study-compounds')
  expect(post.body.compound_alias_uid).toBe('CompoundAlias_000001')
  expect(post.body.medicinal_product_uid).toEqual(expect.any(String))

  spy.assertClean()
})

test('smoke: Study compound dosing form saves a new dosing', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(
    page,
    `${STUDY}/study_interventions/study_compound_dosings`,
    'add-study-compound-dosing'
  )

  await walkStepper(dialog, [
    () => pickFirstOptionByCy(page, dialog, 'study-element'),
    () => pickFirstOptionByCy(page, dialog, 'select-compound'),
    () => pickFirstOptionByCy(page, dialog, 'dose-value'),
  ])
  await expectSaved(page, dialog, 'Study compound dosing added')

  const post = writeTo(requestContractCheck, 'POST', '/study-compound-dosings')
  expect(post.body.study_compound_uid).toEqual(expect.any(String))
  expect(post.body.dose_value_uid).toEqual(expect.any(String))

  spy.assertClean()
})

test('smoke: Study epoch form saves a new epoch', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const add = page.locator('[data-cy="create-epoch"]')
  await gotoAndWaitFor(page, `${STUDY}/study_structure/epochs`, add)
  await add.click()
  // The epoch stepper has its own actions: continue-stepper also saves
  const dialog = page
    .locator('[role="dialog"]:visible')
    .filter({ has: page.locator('[data-cy="cancel-stepper"]') })
  const next = dialog.locator('[data-cy="continue-stepper"]')

  // Step 1: create from scratch is the default method
  await next.click()

  await pickFirstOptionByCy(page, dialog, 'epoch-type')
  await pickFirstOptionByCy(page, dialog, 'epoch-subtype')
  // The name comes from a preview request for the chosen subtype
  await expect(
    dialog.locator('[data-cy="select-epoch"] input')
  ).not.toHaveValue('', { timeout: 10_000 })
  await dialog
    .locator('[data-cy="epoch-color-picker"] .v-color-picker-swatches__color')
    .first()
    .click()
  await expect(next).toBeEnabled()
  await next.click()
  await expectSaved(page, dialog, 'Epoch added')

  const post = writeTo(requestContractCheck, 'POST', '/study-epochs')
  expect(post.body.epoch_subtype).toEqual(expect.any(String))
  expect(post.body.color_hash).toMatch(/^#[0-9A-Fa-f]{6,8}$/)

  spy.assertClean()
})

test('smoke: Study branch arm form saves a new branch arm', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openForm(
    page,
    `${STUDY}/study_structure/branches`,
    'add-study-branch-arm'
  )

  // The form starts with one empty row
  await pickFirstOptionByCy(page, dialog, 'study-arm')
  await dialog
    .locator('[data-cy="study-branch-arm-name"] input')
    .first()
    .fill('Branch A')
  await dialog
    .locator('[data-cy="study-branch-arm-short-name"] input')
    .first()
    .fill('BA')
  await dialog.locator('[data-cy="continue-stepper"]').click()
  await expectSaved(page, dialog, 'Branch Arm created')

  const post = writeTo(requestContractCheck, 'POST', '/study-branch-arms/batch')
  expect(post.body).toHaveLength(1)
  expect(post.body[0].method).toBe('POST')
  expect(post.body[0].content.name).toBe('Branch A')

  spy.assertClean()
})

test('smoke: Other study attributes form saves the required attributes', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  // The form copies the table's rows when it opens, so wait for them
  await gotoAndWaitFor(
    page,
    `${STUDY}/study_properties/other_study_attributes`,
    page
      .locator('[data-cy="data-table"] tbody tr', { hasText: 'Required' })
      .first()
  )
  await page.locator('[data-cy="add-other-study-attributes-button"]').click()
  const dialog = formDialog(page)
  await expect(
    dialog.locator('[data-cy="other-attr-required-parameter-0"]')
  ).toBeVisible()

  // All demo attributes are required ones; drop the empty optional row
  await dialog.locator('[data-cy="other-attr-optional-remove-0"]').click()
  await saveDialog(dialog)
  await expectSaved(page, dialog, 'Other Study Attributes updated')

  const post = writeTo(
    requestContractCheck,
    'POST',
    '/study-other-attributes/batch'
  )
  expect(post.body.length).toBeGreaterThan(0)

  spy.assertClean()
})

/** Fill a DurationField, found by its own data-cy: a value and the first unit. */
async function fillDuration(page, scope, dataCy, value) {
  const field = scope.locator(`[data-cy="${dataCy}"]`)
  await field.locator('[data-cy="duration-value"] input').fill(String(value))
  await pickFirstOptionByCy(page, field, 'duration-unit')
}

// The study metadata forms all PATCH the study with one metadata section
const METADATA_FORMS = [
  {
    label: 'Study population',
    path: `${STUDY}/population`,
    section: 'study_population',
    toast: 'Study population updated',
    fill: async (page, dialog) => {
      await dialog
        .getByLabel('Total number of subjects', { exact: true })
        .fill('120')
      await fillDuration(page, dialog, 'planned-minimum-age', 18)
    },
    check: (section) => {
      expect(section.number_of_expected_subjects).toBe(120)
      expect(section.planned_minimum_age_of_subjects.duration_value).toBe(18)
    },
  },
  {
    label: 'Intervention type',
    path: `${STUDY}/study_properties/attributes`,
    section: 'study_intervention',
    toast: 'Intervention type updated',
    fill: (page, dialog) =>
      fillDuration(page, dialog, 'planned-study-length', 12),
    check: (section) => {
      expect(section.planned_study_length.duration_value).toBe(12)
    },
  },
  {
    label: 'Study type',
    path: `${STUDY}/study_properties/type`,
    section: 'high_level_study_design',
    toast: 'Study Type updated',
    fill: (page, dialog) =>
      fillDuration(page, dialog, 'confirmed-resp-min-dur', 4),
    check: (section) => {
      expect(section.confirmed_response_minimum_duration.duration_value).toBe(4)
    },
  },
]

for (const { label, path, section, toast, fill, check } of METADATA_FORMS) {
  test(`smoke: ${label} form saves durations as numbers`, async ({
    page,
    requestContractCheck,
  }) => {
    const spy = setupConsoleSpy(page)
    const dialog = await openForm(page, path, 'edit-content')

    await fill(page, dialog)
    await saveDialog(dialog)
    await expectSaved(page, dialog, toast)

    const patch = writeTo(
      requestContractCheck,
      'PATCH',
      '/studies/Study_000001'
    )
    check(patch.body.current_metadata[section])

    spy.assertClean()
  })
}

test('smoke: Study cohort form saves an edited cohort', async ({
  page,
  requestContractCheck,
}) => {
  const spy = setupConsoleSpy(page)
  await gotoAndWaitFor(
    page,
    `${STUDY}/study_structure/cohorts`,
    page.locator('[data-cy="data-table"]')
  )
  await openRowAction(page, 'Edit')
  const dialog = formDialog(page)
  await expect(
    dialog.locator('[data-cy="study-cohort-name"] input')
  ).not.toHaveValue('', { timeout: 10_000 })

  await dialog
    .locator('[data-cy="study-cohort-planned-number-of-subjects"] input')
    .fill('2')
  await saveDialog(dialog)
  await expectSaved(page, dialog, 'Study Cohort updated')

  const patch = writeTo(requestContractCheck, 'PATCH', '')
  expect(patch.path).toMatch(/\/study-cohorts\/[^/]+$/)
  expect(patch.body.number_of_subjects).toBe(2)

  spy.assertClean()
})
