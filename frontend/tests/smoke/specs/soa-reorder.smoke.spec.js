import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import { seedDemoAuth } from '../helpers/seedAuth.js'

const STUDY_UID = 'Study_000001'

/**
 * Tall enough that the whole SoA table fits without scrolling.
 *
 * This is required, not cosmetic. Playwright's dragTo() scrolls the target into view AFTER
 * mousedown, and a scroll between mousedown and the first mousemove cancels Chromium's pending
 * HTML5 drag — dragstart never fires, so a downward drag silently does nothing. With the table
 * fully in view no scroll is needed and drags in both directions behave.
 */
test.use({ viewport: { width: 1400, height: 1600 } })

/**
 * The protocol table's own unit tests cover the drag rules and the requests a move makes
 * (tests/fixtures/protocolSoaDrag.test.mjs). This spec covers what they cannot: that the
 * handles render, and that native HTML5 drag-and-drop actually fires against a <table>.
 */

/**
 * The layout is per-study localStorage state, restored in ScheduleOfActivities.restoreLayout().
 *
 * Only ever writes. Playwright gives each test a fresh context, so there is nothing to clear.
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

const reorderSwitch = (page) =>
  page.locator('[data-cy="reorder-soa-rows"] input')

function bodyRow(page, text) {
  return page.locator('#protocolFlowchart tbody tr', { hasText: text }).last()
}

function rowHandle(page, text) {
  return bodyRow(page, text).locator('.drag-handle')
}

/**
 * Drag one row onto an edge of another.
 *
 * The drag must START on the handle — the <tr> carries `draggable`, and the composable vetoes a
 * drag that did not begin on `.drag-handle`. It must END near the top or bottom edge of the target
 * rather than at its centre, which is the ambiguous midpoint the before/after tie-break resolves
 * downwards.
 */
async function dragRow(page, fromText, toText, edge) {
  const target = bodyRow(page, toText)
  const box = await target.boundingBox()
  await rowHandle(page, fromText).dragTo(target, {
    targetPosition: { x: 20, y: edge === 'top' ? 2 : box.height - 2 },
  })
}

test('smoke: protocol SoA shows no drag handles until reorder mode is on', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)

  await expect(page.locator('#protocolFlowchart .drag-handle')).toHaveCount(0)

  await reorderSwitch(page).check()
  await expect(
    page.locator('#protocolFlowchart .drag-handle').first()
  ).toBeVisible()

  // The demo flowchart has two SoA groups, each an only-child chain down to its activities:
  //   GENERAL > Eligibility > Inclusion / Exclusion > 3 activities
  //   SAFETY  > Adverse Events > Renal > 1 activity
  // So only rows with a sibling get a handle: the two SoA groups and GENERAL's three
  // activities. Every only child — both groups, both subgroups, and SAFETY's lone activity —
  // has nowhere legal to go and must not offer one.
  await expect(page.locator('#protocolFlowchart .drag-handle')).toHaveCount(5)
  for (const onlyChild of [
    'Eligibility',
    'Inclusion / Exclusion',
    'Adverse Events',
    'Renal',
    'Acute Kidney Injury',
  ]) {
    await expect(bodyRow(page, onlyChild).locator('.drag-handle')).toHaveCount(
      0
    )
  }

  // Never on the header rows, whatever the mode.
  await expect(
    page.locator('#protocolFlowchart thead .drag-handle')
  ).toHaveCount(0)

  spy.assertClean()
})

/** The last write the demo backend received, see __demoLastWrite in src/demo/mockBackend.js. */
function lastWrite(page) {
  return page.evaluate(() => window.__demoLastWrite)
}

const GENERAL = [
  'StudySoAGroup_001',
  'StudyActivityGroup_001',
  'StudyActivitySubGroup_001',
]
const SAFETY = [
  'StudySoAGroup_002',
  'StudyActivityGroup_002',
  'StudyActivitySubGroup_002',
  'StudyActivity_004',
]
const activities = (...numbers) => numbers.map((n) => `StudyActivity_00${n}`)

/** The Protocol SoA row order saved for a drop: the uids of all rows, top to bottom. */
const rowOrderWrite = (uids) => ({
  method: 'PUT',
  path: `/studies/${STUDY_UID}/protocol-soa-row-order`,
  body: { uids },
})

/*
 * A drop is saved through the API and the table refetched, so the new order shows once the API
 * returns it. The demo backend does not reorder its fixed flowchart, so these assert the row order a
 * drop saves. What the API builds from it is covered by the API's own tests.
 */

test('smoke: dragging a protocol SoA row saves its new order', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)
  await reorderSwitch(page).check()

  await dragRow(page, 'Vital Signs', 'Informed Consent', 'top')

  await expect
    .poll(() => lastWrite(page), { timeout: 5_000 })
    .toEqual(rowOrderWrite([...GENERAL, ...activities(3, 1, 2), ...SAFETY]))

  spy.assertClean()
})

test('smoke: dragging a SoA group moves its whole subtree', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)
  await reorderSwitch(page).check()

  await dragRow(page, 'SAFETY', 'GENERAL', 'top')

  await expect
    .poll(() => lastWrite(page), { timeout: 5_000 })
    .toEqual(rowOrderWrite([...SAFETY, ...GENERAL, ...activities(1, 2, 3)]))

  spy.assertClean()
})

test('smoke: a row cannot be dragged out of its own parent', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)
  await reorderSwitch(page).check()

  // Informed Consent lives under Inclusion / Exclusion; Acute Kidney Injury lives under Renal.
  // Dropping one on the other would re-parent it, which is not expressible. Instead the drop snaps
  // to the nearest legal slot among its OWN siblings — the target is below all of them, so it lands
  // last within Inclusion / Exclusion.
  await dragRow(page, 'Informed Consent', 'Acute Kidney Injury', 'bottom')

  await expect
    .poll(() => lastWrite(page), { timeout: 5_000 })
    .toEqual(rowOrderWrite([...GENERAL, ...activities(2, 3, 1), ...SAFETY]))

  spy.assertClean()
})

test('smoke: dragging a row down draws the insertion line below the hovered row', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await openProtocolSoa(page)
  await reorderSwitch(page).check()

  const target = bodyRow(page, 'Vital Signs')
  await rowHandle(page, 'Informed Consent').hover()
  await page.mouse.down()
  // The upper edge of the row: by the half of the row the pointer is in, the line would be drawn
  // above it, where a row dragged down from above is already
  const box = await target.boundingBox()
  await page.mouse.move(box.x + 20, box.y + 2)
  // Chromium fires dragover on the moves after the one that started the drag
  await page.mouse.move(box.x + 22, box.y + 2)
  await page.mouse.move(box.x + 24, box.y + 2)

  await expect(target).toHaveClass(/soa-drop-after/)
  await expect(target).not.toHaveClass(/soa-drop-before/)
  await page.mouse.up()

  spy.assertClean()
})
