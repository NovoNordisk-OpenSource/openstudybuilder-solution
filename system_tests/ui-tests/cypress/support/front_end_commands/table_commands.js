let tableBodyLocator = (inOverlay) => inOverlay ? '.v-overlay table tbody' : 'table tbody'
let tableRowLocator = (inOverlay) => inOverlay ? '.v-overlay table tbody tr' : 'table tbody tr'
let tableHeaderLocator = (inOverlay) => inOverlay ? '.v-overlay table thead' : 'table thead'
let tableHeaderCellLocator = (inOverlay) => inOverlay ? '.v-overlay table thead th' : 'table thead th'
let expandActionsLocator = 'table-item-action-button'
let regex = (column) => new RegExp(`^${column}$`, 'g')

Cypress.Commands.add('tableRowActions', (rowIndex, action) => {
    cy.clickTableActionsButton(rowIndex)
    cy.clickButton(action, true)
})

Cypress.Commands.add('tableHeaderActions', (headerName, action) => {
    cy.waitForTable()
    cy.clickHeaderActionsButton(headerName)
    cy.contains('button', action).click()
})

Cypress.Commands.add('performActionOnSearchedItem', (action, message = null) => {
    cy.tableRowActions(0, action)
    if (message != null) cy.checkSnackbarMessage(message)
})

Cypress.Commands.add('performActionOnFlaggedItem', (action) => {
    cy.get('table tbody tr button').click()
    cy.clickButton(action)
})

Cypress.Commands.add('clickTableActionsButton', (rowIndex, inOverlay = false) => {
    cy.get(tableRowLocator(inOverlay)).filter(':visible').eq(rowIndex).within(() => cy.clickButton('table-item-action-button', true))
})

Cypress.Commands.add('clickHeaderActionsButton', (headerName, inOverlay = false) => {
    cy.get(tableHeaderLocator(inOverlay)).filter(':visible').contains(headerName).parent().find('button').click()
})

Cypress.Commands.add('searchAndCheckPresence', (value, shouldBePresent, inOverlay = false) => {
    cy.waitForTable()
    cy.searchFor(value)
    shouldBePresent ? cy.tableContains(value) : cy.confirmNoResultsFound(inOverlay)
})

Cypress.Commands.add('checkIfMoreThanOneResultFound', (inOverlay = false) => cy.get(tableRowLocator(inOverlay)).should('have.length.above', 1))

Cypress.Commands.add('checkOnlyOneResultReturned', (inOverlay = false) => cy.get(tableRowLocator(inOverlay)).should('have.length', 1))

Cypress.Commands.add('confirmNoResultsFound', (inOverlay = false) => cy.get(tableRowLocator(inOverlay)).should('have.text', 'No data available'))

Cypress.Commands.add('searchFor', (value) => {
    cy.get(`[data-cy="search-field"] input`).then(el => {
        cy.wrap(el).invoke('val').then((text) => {if (text.length > 0) cy.wrap(el).clear()})
        cy.wrap(el).type(value, { force: true, delay: 0 })
    })
    cy.longWaitForTable()
})

Cypress.Commands.add('clearSearchInPopUp', () => cy.get('.v-overlay__content [data-cy="search-field"]').clear())

Cypress.Commands.add('searchForInPopUp', (value) => {
    cy.get('.v-overlay__content [data-cy="search-field"]').type(value, { delay: 0 })
    cy.wait(1500)
})

Cypress.Commands.add('headerContains', (value, inOverlay = false) => {
    cy.get('button.v-btn--loading').should('not.exist')
    cy.get(tableHeaderLocator(inOverlay)).should('contain', value.toString())
})

Cypress.Commands.add('tableContains', (value) => {
    cy.get('table tbody').should('contain', value)
})

Cypress.Commands.add('tableContainsPredefinedData', (dataTable) => {
    dataTable.hashes().forEach(data => cy.checkRowByIndex(data.row, data.column, data.value))
})

Cypress.Commands.add('checkRowByIndex', (rowIndex, columnName, expected, inOverlay = false) => {
    checkValue(rowIndex, columnName, expected, inOverlay)
})

Cypress.Commands.add('checkLastRow', (columnName, expectedValue, inOverlay = false) => {
    cy.get(tableRowLocator(inOverlay)).then(rows => checkValue(rows.length - 1, columnName, expectedValue, inOverlay))
})

Cypress.Commands.add('getRowIndex', (rowKey, inOverlay = false) => {
    return cy.contains(tableRowLocator(inOverlay), rowKey).invoke('index')
})

Cypress.Commands.add('getCellValue', (rowIndex, columnName, inOverlay = false) => {
    return getCellByName(rowIndex, columnName, inOverlay).invoke('text')
})

Cypress.Commands.add('getCellValueNoVisibilityCheck', (rowIndex, columnName, inOverlay = false) => {
    return getCellByNameNoVisibilityCheck(rowIndex, columnName, inOverlay).invoke('text')
})

Cypress.Commands.add('addTableFilter', (filerName, inOverlay = false) => {
    cy.waitForTable()
    cy.contains(tableHeaderCellLocator(inOverlay), filerName).find('button').click()
    cy.contains('.v-overlay__content .v-list-item', 'Add to filter').click()
})

function getCellByName(rowIndex, columnName, inOverlay) {
    return cy.contains(tableHeaderCellLocator(inOverlay), regex(columnName))
            .invoke('index')
            .then((columnIndex) => cy.get(tableBodyLocator(inOverlay)).filter(':visible').find('tr').eq(rowIndex).find('td').eq(columnIndex))
}

function getCellByNameNoVisibilityCheck(rowIndex, columnName, inOverlay) {
    return cy.contains(tableHeaderCellLocator(inOverlay), regex(columnName))
            .invoke('index')
            .then((columnIndex) => cy.get(tableBodyLocator(inOverlay)).find('tr').eq(rowIndex).find('td').eq(columnIndex))
}

function checkValue(rowIndex, columnName, expected, inOverlay) {
    if (expected == null) {
        getCellByName(rowIndex, columnName, inOverlay).should('be.empty')
    } else {
        getCellByName(rowIndex, columnName, inOverlay).should('contain', expected)
    }
}
