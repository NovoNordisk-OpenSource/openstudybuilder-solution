import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import { seedDemoAuth } from '../helpers/seedAuth.js'

const STUDY_UID = 'Study_000001'

/** Tall enough that the whole SoA table fits, matching soa-reorder.smoke.spec.js. */
test.use({ viewport: { width: 1400, height: 1600 } })

/**
 * An eye click sets the show_*_in_protocol_flowchart flag of the row's study selection, which
 * hides that row only when the API builds the Protocol SoA; the demo backend does the same, without
 * the roll-up of check marks. This spec covers that the icons render, that a click reaches the
 * selection's endpoint, that the dimming class lands on that row only, and that a hide survives a
 * reload.
 *
 * Only ever writes to localStorage. Playwright gives each test a fresh context, so there is nothing
 * to clear.
 */
function seedProtocolLayout(studyUid) {
  window.localStorage.setItem(`soa-layout-${studyUid}`, 'protocol')
}

async function openProtocolSoa(page) {
  await page.addInitScript(seedDemoAuth)
  await page.addInitScript(seedProtocolLayout, STUDY_UID)
  await page.goto(`/studies/${STUDY_UID}/activities/soa`)
  await expect(page.locator('#protocolFlowchart table')).toBeVisible({
    timeout: 15_000,
  })
}

const visibilitySwitch = (page) =>
  page.locator('[data-cy="show-hide-soa-rows"] input')
const reorderSwitch = (page) =>
  page.locator('[data-cy="reorder-soa-rows"] input')

/** First-column text of every body row, in display order. */
function bodyLabels(page) {
  return page
    .locator('#protocolFlowchart tbody tr > *:first-child')
    .allInnerTexts()
}

function bodyRow(page, text) {
  return page.locator('#protocolFlowchart tbody tr', { hasText: text }).last()
}

/** The clickable eye button for a row. */
function eyeButton(page, text) {
  return bodyRow(page, text).locator('[data-cy="soa-row-visibility"]')
}

function eyeIcon(page, text) {
  return bodyRow(page, text).locator('.mdi-eye-outline, .mdi-eye-off-outline')
}

test('smoke: protocol SoA shows no eye icons until show/hide mode is on', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  await expect(page.locator('#protocolFlowchart .mdi-eye-outline')).toHaveCount(
    0
  )

  await visibilitySwitch(page).check()

  // One per body row — the demo flowchart has ten, and none in the header.
  const rows = (await bodyLabels(page)).length
  await expect(eyeIcon(page, 'GENERAL')).toHaveCount(1)
  await expect(
    page.locator('#protocolFlowchart tbody .mdi-eye-outline')
  ).toHaveCount(rows)
  await expect(
    page.locator('#protocolFlowchart thead .mdi-eye-outline')
  ).toHaveCount(0)

  spy.assertClean()
})

test('smoke: hiding a heading sets its flag and dims only that row', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)
  await visibilitySwitch(page).check()

  await eyeButton(page, 'Eligibility').click()
  await expect
    .poll(() => page.evaluate(() => window.__demoLastWrite), {
      timeout: 5_000,
    })
    .toEqual({
      method: 'PATCH',
      path: `/studies/${STUDY_UID}/study-activity-groups/StudyActivityGroup_001`,
      body: { show_activity_group_in_protocol_flowchart: false },
    })

  await expect(bodyRow(page, 'Eligibility')).toHaveClass(/soa-row-hidden/)
  await expect(
    bodyRow(page, 'Eligibility').locator('.mdi-eye-off-outline')
  ).toHaveCount(1)
  // Hiding is row-only: the rows beneath it stay shown, each with its own toggle
  for (const text of ['Inclusion / Exclusion', 'Informed Consent']) {
    await expect(bodyRow(page, text)).not.toHaveClass(/soa-row-hidden/)
    await expect(eyeButton(page, text)).toHaveCount(1)
  }

  // An activity sets its own flag
  await eyeButton(page, 'Informed Consent').click()
  await expect
    .poll(() => page.evaluate(() => window.__demoLastWrite), {
      timeout: 5_000,
    })
    .toEqual({
      method: 'PATCH',
      path: `/studies/${STUDY_UID}/study-activities/StudyActivity_001`,
      body: { show_activity_in_protocol_flowchart: false },
    })
  await expect(bodyRow(page, 'Informed Consent')).toHaveClass(/soa-row-hidden/)

  spy.assertClean()
})

test('smoke: hidden rows are removed with the mode off, and persist across a reload', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  await visibilitySwitch(page).check()
  await eyeButton(page, 'SAFETY').click()
  await expect(bodyRow(page, 'SAFETY')).toHaveClass(/soa-row-hidden/)
  await visibilitySwitch(page).uncheck()

  await expect
    .poll(() => bodyLabels(page), { timeout: 5_000 })
    .not.toContain('SAFETY')
  // Only the heading goes, the rows beneath it stay
  for (const text of ['Adverse Events', 'Renal', 'Acute Kidney Injury']) {
    expect(await bodyLabels(page)).toContain(text)
  }

  await page.reload()
  await expect(page.locator('#protocolFlowchart table')).toBeVisible({
    timeout: 15_000,
  })
  expect(await bodyLabels(page)).not.toContain('SAFETY')

  // And shown again
  await visibilitySwitch(page).check()
  await eyeButton(page, 'SAFETY').click()
  await expect(bodyRow(page, 'SAFETY')).not.toHaveClass(/soa-row-hidden/)
  await visibilitySwitch(page).uncheck()
  await expect
    .poll(() => bodyLabels(page), { timeout: 5_000 })
    .toContain('SAFETY')

  spy.assertClean()
})

test('smoke: leaving the show/hide mode never shows the table from before the change', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  await visibilitySwitch(page).check()
  await eyeButton(page, 'SAFETY').click()
  await expect(bodyRow(page, 'SAFETY')).toHaveClass(/soa-row-hidden/)

  // Records the table text at every change of it, until the HTML is shown again
  await page.evaluate(() => {
    window.__soaTexts = []
    const touchesTable = (node) =>
      node.nodeType === Node.ELEMENT_NODE &&
      (node.closest('#protocolFlowchart') ||
        node.querySelector('#protocolFlowchart'))
    new MutationObserver((mutations) => {
      const changed = mutations.some(
        (mutation) =>
          touchesTable(mutation.target) ||
          [...mutation.addedNodes].some(touchesTable)
      )
      if (changed) {
        window.__soaTexts.push(
          document.querySelector('#protocolFlowchart')?.innerText ?? ''
        )
      }
    }).observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
    })
  })
  await visibilitySwitch(page).uncheck()
  await expect
    .poll(() => page.evaluate(() => window.__demoLastRead), { timeout: 5_000 })
    .toMatchObject({
      path: `/studies/${STUDY_UID}/flowchart.html`,
      params: { include_hidden: false },
    })
  await expect(
    page.locator('#protocolFlowchart [data-cy="soa-row-visibility"]')
  ).toHaveCount(0)

  const texts = await page.evaluate(() => window.__soaTexts)
  expect(texts.length).toBeGreaterThan(0)
  expect(texts.filter((text) => text.includes('SAFETY'))).toEqual([])

  spy.assertClean()
})

test('smoke: the row modes fetch the hidden rows too', async ({ page }) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  // Switching the mode refetches only the flowchart, see __demoLastRead in src/demo/mockBackend.js
  const lastRead = () => page.evaluate(() => window.__demoLastRead)
  const flowchartPath = `/studies/${STUDY_UID}/flowchart.html`

  await visibilitySwitch(page).check()
  await expect
    .poll(lastRead, { timeout: 5_000 })
    .toMatchObject({ path: flowchartPath, params: { include_hidden: true } })

  await visibilitySwitch(page).uncheck()
  await expect
    .poll(lastRead, { timeout: 5_000 })
    .toMatchObject({ path: flowchartPath, params: { include_hidden: false } })

  // The hidden rows are ordered with the others, so reordering shows them too
  await reorderSwitch(page).check()
  await expect(
    page.locator('#protocolFlowchart .drag-handle').first()
  ).toBeVisible()
  expect(await lastRead()).toMatchObject({
    path: flowchartPath,
    params: { include_hidden: true },
  })

  spy.assertClean()
})

test('smoke: the reorder mode does not show the hidden rows', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  await visibilitySwitch(page).check()
  await eyeButton(page, 'SAFETY').click()
  await expect(bodyRow(page, 'SAFETY')).toHaveClass(/soa-row-hidden/)

  await reorderSwitch(page).check()
  await expect(
    page.locator('#protocolFlowchart .drag-handle').first()
  ).toBeVisible()
  // Fetched, to move with the rows they belong to, but not shown
  await expect(
    page.locator('#protocolFlowchart tbody tr.soa-row-hidden')
  ).not.toHaveCount(0)
  await expect(bodyRow(page, 'SAFETY')).toBeHidden()
  await expect(
    page.locator('#protocolFlowchart tbody tr.soa-row-hidden .drag-handle')
  ).toHaveCount(0)

  spy.assertClean()
})

test('smoke: the two row modes are mutually exclusive', async ({ page }) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  await reorderSwitch(page).check()
  await expect(visibilitySwitch(page)).not.toBeChecked()
  await expect(
    page.locator('#protocolFlowchart .drag-handle').first()
  ).toBeVisible()

  await visibilitySwitch(page).check()
  await expect(reorderSwitch(page)).not.toBeChecked()
  await expect(page.locator('#protocolFlowchart .drag-handle')).toHaveCount(0)
  await expect(
    page.locator('#protocolFlowchart tbody .mdi-eye-outline').first()
  ).toBeVisible()

  spy.assertClean()
})
