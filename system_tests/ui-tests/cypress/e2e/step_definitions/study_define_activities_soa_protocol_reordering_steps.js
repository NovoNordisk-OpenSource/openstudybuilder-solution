import { getCurrStudyUid } from '../../support/helper_functions'
const { Given, When, Then } = require('@badeball/cypress-cucumber-preprocessor')

const rowsSelector = '#protocolFlowchart table:first tbody tr[object-level]'
const prefixes = {
    'activity A1': 'GroupA_Subgroup1_Activity1',
    'activity A2': 'GroupA_Subgroup2_Activity1',
    'activity A3': 'GroupA_Subgroup3_Activity1',
    'activity B1': 'GroupB_Subgroup1_Activity1',
    'activity B2': 'GroupB_Subgroup1_Activity2',
    'activity B3': 'GroupB_Subgroup1_Activity3',
    'activity B4': 'GroupB_Subgroup1_Activity4',
}

let fixture, expectedRows, detailedOrder

function setReordering(enabled) {
    const switchSelector = '[data-cy="reorder-soa-rows"]'
    cy.get(switchSelector).should('be.visible').and('not.have.class', 'v-input--readonly')
    cy.get(`${switchSelector} input[type="checkbox"]`)[enabled ? 'check' : 'uncheck']()
    if (enabled) {
        cy.get('#protocolFlowchart .drag-handle').first().should('be.visible')
    }
}

function detailedOrderOf(items) {
    return items.map(item => ({
        uid: item.study_activity_uid,
        order: item.order,
        group: item.study_activity_group?.study_activity_group_uid,
        groupOrder: item.study_activity_group?.order,
        subgroup: item.study_activity_subgroup?.study_activity_subgroup_uid,
        subgroupOrder: item.study_activity_subgroup?.order,
    })).sort((a, b) => a.uid.localeCompare(b.uid))
}

function rowLabel(row) {
    const cell = row.cells[0].cloneNode(true)
    cell.querySelectorAll('sup, .soa-row-control').forEach(element => element.remove())
    return cell.textContent.trim()
}

function snapshot(rows) {
    return Array.from(rows, row => ({
        label: rowLabel(row),
        level: Number(row.getAttribute('object-level')),
    }))
}

function rowNamed(name) {
    return cy.contains(`${rowsSelector} > :first-child`, fixture[name]).parent('tr')
}

function movedRows(rows, fromName, toName) {
    const from = rows.findIndex(row => row.label === fixture[fromName])
    const to = rows.findIndex(row => row.label === fixture[toName])

    const endOfBlock = (start) => {
        let end = start + 1
        while (end < rows.length && rows[end].level > rows[start].level) end++
        return end
    }
    const sourceEnd = endOfBlock(from)
    const targetEnd = endOfBlock(to)
    const block = rows.slice(from, sourceEnd)
    const remaining = rows.slice(0, from).concat(rows.slice(sourceEnd))
    const insertAt = from < to ? targetEnd - block.length : to
    remaining.splice(insertAt, 0, ...block)
    return remaining
}

function dragRow(fromName, hoverName, expectedTargetName = hoverName) {
    cy.get(rowsSelector).then(rows => {
        expectedRows = movedRows(snapshot(rows), fromName, expectedTargetName)
    })

    cy.intercept('PUT', '**/protocol-soa-row-order').as('saveProtocolRowOrder')
    cy.intercept('GET', '**/flowchart.html?*').as('refreshProtocolRows')
    rowNamed(fromName).find('.drag-handle').should('be.visible').scrollIntoView().then(handle => {
        const element = handle[0]
        const win = element.ownerDocument.defaultView
        const box = element.getBoundingClientRect()
        const x = box.left + box.width / 2
        const y = box.top + box.height / 2
        const dataTransfer = new win.DataTransfer()
        element.dispatchEvent(new win.DragEvent('dragstart', {
            bubbles: true, cancelable: true, clientX: x, clientY: y, dataTransfer,
        }))

        rowNamed(hoverName).then(target => {
            target[0].dispatchEvent(new win.DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer }))
            target[0].dispatchEvent(new win.DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer }))
            element.dispatchEvent(new win.DragEvent('dragend', { bubbles: true, dataTransfer }))
        })
    })
    cy.wait('@saveProtocolRowOrder').its('response.statusCode').should('eq', 200)
    cy.wait('@refreshProtocolRows')
    cy.get('[data-cy="reorder-soa-rows"]').should('not.have.class', 'v-input--readonly')
}

Given('[API] The protocol reordering fixture is loaded with group B activities {string}', (visibility) => {
    fixture = {}
    cy.getStudyActivities(getCurrStudyUid()).then(items => {
        const activities = {}
        Object.entries(prefixes).forEach(([key, prefix]) => {
            const item = items.find(item => item.activity?.name.startsWith(prefix))
            if (!item) throw new Error(`Missing protocol reordering activity: ${prefix}`)
            activities[key] = item
            fixture[key] = item.activity.name
        })

        const a = activities['activity A1']
        const b = activities['activity B1']
        fixture['soa group'] = a.study_soa_group.soa_group_term_name
        fixture['group A'] = a.study_activity_group.activity_group_name
        fixture['group B'] = b.study_activity_group.activity_group_name
        fixture['subgroup A1'] = activities['activity A1'].study_activity_subgroup.activity_subgroup_name
        fixture['subgroup A2'] = activities['activity A2'].study_activity_subgroup.activity_subgroup_name
        fixture['subgroup A3'] = activities['activity A3'].study_activity_subgroup.activity_subgroup_name
        fixture['subgroup B1'] = b.study_activity_subgroup.activity_subgroup_name

        // A visible SoA parent keeps both activity groups in the same sibling list.
        cy.updateStudySoaGroupVisibility(getCurrStudyUid(), a.study_soa_group.study_soa_group_uid, true)

        Object.entries(activities).forEach(([key, item]) => {
            const visible = key.startsWith('activity B') && visibility === 'visible'
            if (item.show_activity_in_protocol_flowchart !== visible) {
                cy.updateStudyActivityVisibility(getCurrStudyUid(), item.study_activity_uid, visible)
            }
        })
    })
})

Given('The detailed SoA activity order is recorded', () => {
    cy.getStudyActivities(getCurrStudyUid()).then(items => detailedOrder = detailedOrderOf(items))
})

Then('Protocol SoA reordering handles are absent', () => {
    cy.get('#protocolFlowchart table').first().find('.drag-handle').should('not.exist')
})

When('Protocol SoA reordering is {string}', (mode) => {
    setReordering(mode === 'enabled')
})

Then('Protocol SoA reordering handles match the fixture hierarchy', () => {
    rowNamed('soa group').should('be.visible').find('.drag-handle').should('not.exist')
    for (const name of ['group A', 'group B', 'subgroup A1', 'subgroup A2', 'subgroup A3']) {
        rowNamed(name).find('.drag-handle').should('be.visible')
    }
    rowNamed('subgroup B1').should('be.visible').find('.drag-handle').should('not.exist')
    cy.get(rowsSelector).filter(':visible').find('.drag-handle').should('have.length', 5)
})

When('The protocol row {string} is dragged onto {string}', (from, to) => dragRow(from, to))

When('A protocol {word} is dragged towards the other group', (type) => {
    cy.get(rowsSelector).then(elements => {
        const rows = snapshot(elements)
        const siblings = type === 'subgroup'
            ? ['subgroup A1', 'subgroup A2', 'subgroup A3']
            : ['activity B1', 'activity B2', 'activity B3', 'activity B4']
        const target = type === 'subgroup' ? 'subgroup B1' : 'subgroup A1'
        const position = name => rows.findIndex(row => row.label === fixture[name])
        siblings.sort((a, b) => position(a) - position(b))
        if (position(target) < position(siblings[0])) siblings.reverse()
        dragRow(siblings[0], target, siblings[siblings.length - 1])
    })
})

Then('The protocol row order is saved and preserved after reload', () => {
    const verify = () => cy.get(rowsSelector).should(rows => {
        expect(snapshot(rows), 'protocol row order').to.deep.equal(expectedRows)
    })
    verify()
    cy.reload()
    cy.get('button[value="protocol"]').click()
    setReordering(true)
    verify()
})

Then('The detailed SoA activity order is unchanged', () => {
    cy.getStudyActivities(getCurrStudyUid()).then(items => expect(detailedOrderOf(items)).to.deep.equal(detailedOrder))
})
