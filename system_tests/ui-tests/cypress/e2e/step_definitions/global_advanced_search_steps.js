const { Given, When, Then } = require("@badeball/cypress-cucumber-preprocessor");

Then('User expands the advanced search options', () => cy.get('button[data-cy="advanced-search-button"]').click())

Then('User switches to contains mode of advanced search', () => cy.get('button[data-cy="search-mode-contains"]').click())

Then('User switches to fulltext mode of advanced search', () => cy.get('button[data-cy="search-mode-fulltext"]').click())

Then('Fulltext mode of advanced search is not available', () => cy.get('button[data-cy="search-mode-fulltext"]').should('not.exist'))

Then('Contains mode of advanced search is selected by default', () => cy.get('button[data-cy="search-mode-contains"].v-btn--active').should('be.visible'))

Then('Fulltext mode of advanced search is selected by default', () => cy.get('button[data-cy="search-mode-fulltext"].v-btn--active').should('be.visible'))

Then('User switches the whole words only switch on', () => cy.get('[data-cy="search-mode-word"] input').check())

Then('User switches the whole words only switch off', () => cy.get('[data-cy="search-mode-word"] input').uncheck())

Then('The whole words only switch is disabled', () => cy.get('[data-cy="search-mode-word"] input[disabled]').should('be.visible'))

Then('The whole words only switch is selected by default', () => cy.get('[data-cy="search-mode-word"] input').should('have.attr', 'checked'))

Then('User is presented with correct description of selected mode of advanced search - {string}', (text) => {
    cy.get('[data-cy="search-mode-description"]').should('have.text', text)
})

Then('User is presented with warning that at least one field must be selected for advanced search', () => {
    cy.get('[data-cy="search-in-last-field"]').should('have.text', 'At least one field must be searched. To replace the selected field, tick another one first.')
})

Then('Advanced search can be performed on {int} columns', (number) => {
    cy.get('[data-cy="search-in-field"] input').should('have.length', number)
})

Then('User selects to search in field {string}', (name) => {
    cy.contains('[data-cy="search-in-field"]', name).find('input').check()
})

Then('User deselects to search in field {string}', (name) => {
    cy.contains('[data-cy="search-in-field"]', name).find('input').uncheck()
})

Then('Field {string} is disabled for selection in advanced search', (name) => {
    cy.contains('[data-cy="search-in-field"]', name).find('input').should('have.attr', 'disabled')
})

Then('Field {string} is enabled for selection in advanced search', (name) => {
    cy.contains('[data-cy="search-in-field"]', name).find('input[aria-disabled="false"]').should('exist')
})

Then('Field {string} is selected by default in advanced search', (name) => {
    cy.contains('[data-cy="search-in-field"]', name).find('input').should('have.attr', 'checked')
})

Then('User types in search field value {string}', (value) => cy.get('[data-cy="search-field"] input').clear().type(value))

Then('User types in search field of overlay window value {string}', (value) => cy.get('.v-overlay [data-cy="search-field"] input').clear().type(value))

Then('Column {string} which is used in advanced search is highlighted', (name) => cy.contains('.nn-searched-column', name).should('exist'))

Then('User is presented with information that search is performed in {string}', (name) => {
    cy.get('[data-cy="search-hint"]').should('contain', `Searches in: ${name}`)
})

Then('User is presented with information that full-text search is enabled', () => {
    cy.get('[data-cy="search-hint"]').should('contain', 'Full-text, tolerates typos, ordered by relevance.')
})