import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import { seedDemoAuth } from '../helpers/seedAuth.js'

// The Units page holds a single NNTable with many titled columns, all shown by
// default. Column names are read from the picker, so the tests do not depend on
// the demo data or on the translations.
const ROUTE = '/library/units'
const TABLE_ID = 'library-units-table'

const PICKER = '[data-cy="show-columns-form"]'
const DRAG_HANDLES = `${PICKER} .columnDragHandle`
const PICKER_SWITCHES = `${DRAG_HANDLES} + .v-switch`
const TABLE_HEADERS = '[data-cy="data-table"] thead th'
const TABLE_ROWS =
  '[data-cy="data-table"] tbody tr:not(.v-data-table-rows-no-data):not(.v-data-table-rows-loading)'

// Tall enough that the picker menu fits without the page or the menu scrolling
// when it opens, as in soa-reorder.smoke.spec.js.
test.use({ viewport: { width: 1400, height: 1600 } })

async function loadUnits(page) {
  await page.goto(ROUTE)
  await expect(page.locator(TABLE_ROWS).first()).toBeVisible({
    timeout: 20_000,
  })
}

async function openPicker(page) {
  await page.locator('[data-cy="columns-layout-button"]').first().click()
  await expect(page.locator(PICKER_SWITCHES).first()).toBeVisible()
}

async function closePicker(page) {
  await page.keyboard.press('Escape')
  await expect(page.locator(PICKER)).toBeHidden()
}

// A click that lands while the menu is still settling after it opened does
// nothing, so click only while the switch is still on and retry until it is off.
async function switchOff(page, label) {
  const row = page
    .locator(PICKER_SWITCHES)
    .filter({ has: page.getByText(label, { exact: true }) })
  const input = row.locator('input')
  await expect(async () => {
    if (await input.isChecked()) {
      await row.locator('.v-label').click({ timeout: 2_000 })
    }
    expect(await input.isChecked()).toBe(false)
  }).toPass()
}

function readPicker(page) {
  return page.locator(PICKER_SWITCHES).evaluateAll((switches) =>
    switches.map((el) => ({
      label: el.querySelector('.v-label').textContent.trim(),
      checked: el.querySelector('input').checked,
    }))
  )
}

// Table header texts, narrowed to the titles the picker knows about.
async function readHeaders(page, labels) {
  const texts = await page.locator(TABLE_HEADERS).allTextContents()
  return texts
    .map((text) => text.trim())
    .filter((text) => labels.includes(text))
}

function readStoredLayout(page) {
  return page.evaluate((tableId) => {
    const stored = JSON.parse(localStorage.getItem('columns') ?? '{}')
    const key = Object.keys(stored).find((k) => k.endsWith(`::${tableId}`))
    return key ? stored[key] : null
  }, TABLE_ID)
}

// Mouse moves in steps, so the browser starts a native drag and the list sees
// dragover on the rows in between, as it would for a person.
async function dragRow(page, from, to) {
  const handle = page.locator(DRAG_HANDLES).nth(from)
  const target = page.locator(DRAG_HANDLES).nth(to).locator('xpath=..')
  await target.scrollIntoViewIfNeeded()
  await handle.scrollIntoViewIfNeeded()
  const h = await handle.boundingBox()
  const t = await target.boundingBox()
  const startX = h.x + h.width / 2
  const startY = h.y + h.height / 2
  await page.mouse.move(startX, startY)
  await page.mouse.down()
  await page.mouse.move(startX, startY + 8, { steps: 4 })
  await page.mouse.move(t.x + t.width / 2, t.y + t.height / 2, { steps: 20 })
  await page.mouse.up()
}

const labelsOf = (rows) => rows.map((row) => row.label)
const checkedByLabel = (rows) =>
  Object.fromEntries(rows.map((row) => [row.label, row.checked]))

test.describe('smoke: column picker', () => {
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(seedDemoAuth)
  })

  test('dragging a column reorders the picker and the table, and the order is kept', async ({
    page,
  }) => {
    const spy = setupConsoleSpy(page)
    await loadUnits(page)

    // The menu content is created anew every time it opens, and the drag
    // library is attached to it each time: it has to keep working afterwards.
    for (let i = 0; i < 3; i++) {
      await openPicker(page)
      await closePicker(page)
    }
    await openPicker(page)

    const before = await readPicker(page)
    const from = before.findIndex((row) => row.checked)
    const to = from + 2
    expect(before.length).toBeGreaterThan(to)
    const moved = before[from].label

    await dragRow(page, from, to)

    await expect
      .poll(async () => labelsOf(await readPicker(page)).indexOf(moved))
      .toBeGreaterThan(from)

    const after = await readPicker(page)
    const labelsAfter = labelsOf(after)
    // Nothing lost or duplicated, the other columns kept their relative order
    // and every switch stayed with its own column.
    expect([...labelsAfter].sort()).toEqual(labelsOf(before).sort())
    expect(labelsAfter.filter((label) => label !== moved)).toEqual(
      labelsOf(before).filter((label) => label !== moved)
    )
    expect(checkedByLabel(after)).toEqual(checkedByLabel(before))

    const shownLabels = after.filter((row) => row.checked).map((r) => r.label)
    await expect.poll(() => readHeaders(page, labelsAfter)).toEqual(shownLabels)

    const stored = await readStoredLayout(page)
    expect(Array.isArray(stored?.order)).toBe(true)

    await page.reload()
    await expect(page.locator(TABLE_ROWS).first()).toBeVisible({
      timeout: 20_000,
    })
    await expect.poll(() => readHeaders(page, labelsAfter)).toEqual(shownLabels)
    await openPicker(page)
    expect(labelsOf(await readPicker(page))).toEqual(labelsAfter)

    spy.assertClean()
  })

  test('a column can still be switched off after it was dragged', async ({
    page,
  }) => {
    await loadUnits(page)
    await openPicker(page)

    const before = await readPicker(page)
    const from = before.findIndex((row) => row.checked)
    const moved = before[from].label
    await dragRow(page, from, from + 2)
    await expect
      .poll(async () => labelsOf(await readPicker(page)).indexOf(moved))
      .toBeGreaterThan(from)

    const labels = labelsOf(await readPicker(page))
    await switchOff(page, moved)

    await expect
      .poll(async () => (await readHeaders(page, labels)).includes(moved))
      .toBe(false)
    const rest = labels.filter((label) => label !== moved)
    expect(await readHeaders(page, rest)).toEqual(
      (await readPicker(page)).filter((r) => r.checked).map((r) => r.label)
    )
  })

  test('switching a column without dragging stores no column order', async ({
    page,
  }) => {
    await loadUnits(page)
    await openPicker(page)

    const [toggled] = (await readPicker(page)).filter((row) => row.checked)
    await switchOff(page, toggled.label)
    await expect
      .poll(async () =>
        (await readHeaders(page, [toggled.label])).includes(toggled.label)
      )
      .toBe(false)

    const stored = await readStoredLayout(page)
    expect(stored).not.toBeNull()
    expect(stored).not.toHaveProperty('order')
  })
})
