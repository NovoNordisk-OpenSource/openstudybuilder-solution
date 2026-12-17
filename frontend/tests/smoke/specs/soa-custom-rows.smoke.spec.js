import { test, expect } from '../helpers/test.js'
import { setupConsoleSpy } from '../helpers/consoleSpy.js'
import { seedDemoAuth } from '../helpers/seedAuth.js'

const STUDY_UID = 'Study_000001'
const LEVELS = [
  { value: 'soaGroup', style: 'soaGroup' },
  { value: 'activityGroup', style: 'group' },
  { value: 'activitySubgroup', style: 'subGroup' },
]

test.use({ viewport: { width: 1400, height: 1100 } })

async function openRowForm(page) {
  await page.addInitScript(seedDemoAuth)
  await page.addInitScript((studyUid) => {
    window.localStorage.setItem(`soa-layout-${studyUid}`, 'protocol')
  }, STUDY_UID)
  await page.goto(`/studies/${STUDY_UID}/activities/soa`)
  await expect(page.locator('#protocolFlowchart table')).toBeVisible({
    timeout: 15_000,
  })
  await page.locator('[data-cy="add-custom-soa-row"]').click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByText('Add SoA row', { exact: true })).toBeVisible()
  return dialog
}

function previews(dialog) {
  return dialog.locator('[data-cy="custom-soa-row-level-preview"]')
}

function cards(dialog) {
  return dialog.locator('[data-cy="custom-soa-row-level-card"]')
}

function nameInput(dialog) {
  return dialog.locator('[data-cy="custom-soa-row-name"] input')
}

function levelRadios(dialog) {
  return dialog.locator('[data-cy="custom-soa-row-level"]').getByRole('radio')
}

async function rowStyle(cell) {
  return cell.evaluate((element) => {
    const style = getComputedStyle(element)
    return {
      background: style.backgroundColor,
      weight: style.fontWeight,
      fontSize: style.fontSize,
      padding: style.padding,
      border: style.borderTop,
      textAlign: style.textAlign,
    }
  })
}

test('smoke: custom SoA level cards preview the entered name and actual Protocol styles', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  const dialog = await openRowForm(page)
  const radios = levelRadios(dialog)
  const samples = previews(dialog)

  await expect(radios.nth(2)).toBeChecked()
  await expect(samples).toHaveCount(3)
  for (const sample of await samples.all()) {
    await expect(sample).toHaveText('Example row')
    await expect(sample).toHaveCSS('background-color', 'rgba(0, 0, 0, 0)')
    for (const cell of await sample.locator('td:not(:first-child)').all()) {
      await expect(cell).toHaveCSS('background-color', 'rgba(0, 0, 0, 0)')
    }
  }

  await nameInput(dialog).fill('My <em>mixed-case</em> row')
  for (const sample of await samples.all()) {
    await expect(sample).toHaveText('My <em>mixed-case</em> row')
    await expect(sample.locator('em')).toHaveCount(0)
  }
  for (const [index, level] of LEVELS.entries()) {
    expect(
      await rowStyle(samples.nth(index).locator('tr > :first-child'))
    ).toEqual(
      await rowStyle(
        page.locator(`#protocolFlowchart tbody .${level.style}`).first()
      )
    )
  }

  const boxes = await cards(dialog).all()
  const tops = await Promise.all(
    boxes.map(async (card) => (await card.boundingBox()).y)
  )
  expect(Math.max(...tops) - Math.min(...tops)).toBeLessThanOrEqual(1)

  await radios.nth(2).focus()
  await page.keyboard.press('ArrowLeft')
  await expect(radios.nth(1)).toBeChecked()
  await page.keyboard.press('ArrowLeft')
  await expect(radios.nth(0)).toBeChecked()
  await page.keyboard.press('ArrowRight')
  await expect(radios.nth(1)).toBeChecked()

  await nameInput(dialog).fill('   ')
  for (const sample of await samples.all()) {
    await expect(sample).toHaveText('Example row')
  }
  await dialog.getByRole('button', { name: 'Cancel', exact: true }).click()
  spy.assertClean()
})

for (const [index, level] of LEVELS.entries()) {
  test(`smoke: custom SoA row saves ${level.value} from its preview card`, async ({
    page,
  }) => {
    const spy = setupConsoleSpy(page)
    const dialog = await openRowForm(page)
    await nameInput(dialog).fill('Mixed-case row')
    const activities = dialog.locator('[data-cy="custom-soa-row-activities"]')
    const activityInput = activities.getByRole('combobox', {
      name: 'Activities',
      exact: true,
    })
    await activityInput.click()
    const menuId = await activityInput.getAttribute('aria-controls')
    await page.locator(`#${menuId}`).getByRole('option').first().click()
    await page.keyboard.press('Escape')
    await dialog.getByRole('radio', { name: /^Custom group/ }).check()
    await previews(dialog).nth(index).click()
    await expect(levelRadios(dialog).nth(index)).toBeChecked()
    await expect(activities.locator('.v-chip')).toHaveCount(1)
    await dialog.locator('[data-cy="save-custom-soa-row"]').click()

    await expect
      .poll(() => page.evaluate(() => window.__demoLastWrite))
      .toEqual({
        method: 'POST',
        path: `/studies/${STUDY_UID}/protocol-soa-custom-rows`,
        body: {
          name: 'Mixed-case row',
          level: level.value,
          type: 'custom_group',
          activity_uids: [expect.any(String)],
        },
      })
    await expect(dialog).not.toBeVisible()
    spy.assertClean()
  })
}

test('smoke: custom SoA level cards stack on narrow screens and wrap long names', async ({
  page,
}) => {
  const spy = setupConsoleSpy(page)
  await page.setViewportSize({ width: 390, height: 844 })
  const dialog = await openRowForm(page)
  const longName = 'LongUnbrokenProtocolRowName'.repeat(10)
  await nameInput(dialog).fill(longName)

  const cardList = cards(dialog)
  await expect(cardList).toHaveCount(3)
  await expect
    .poll(() =>
      cardList.evaluateAll(
        (elements) =>
          new Set(
            elements.map((element) => element.getBoundingClientRect().left)
          ).size
      )
    )
    .toBe(1)
  const bounds = await cardList.evaluateAll((elements) =>
    elements.map((element) => {
      const box = element.getBoundingClientRect()
      return {
        top: box.top,
        bottom: box.bottom,
        left: box.left,
        right: box.right,
        overflows: element.scrollWidth > element.clientWidth,
      }
    })
  )
  for (const [index, box] of bounds.entries()) {
    expect(box.overflows).toBe(false)
    expect(box.left).toBeGreaterThanOrEqual(0)
    expect(box.right).toBeLessThanOrEqual(390)
    if (index > 0) expect(box.top).toBeGreaterThan(bounds[index - 1].bottom)
    await expect(previews(dialog).nth(index)).toHaveText(longName)
  }

  await dialog.getByRole('button', { name: 'Cancel', exact: true }).click()
  spy.assertClean()
})
