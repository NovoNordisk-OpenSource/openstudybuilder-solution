const { Given, When, Then } = require("@badeball/cypress-cucumber-preprocessor");

Then('User clicks settings button', () => cy.clickButton('topbar-admin-icon'))

Then('User selects default search mode as {string}', (value) => cy.selectVSelect('default-search-mode', value, false))

Then('User sets max number of results from full-text advanced search {int}', (value) => {
    cy.contains('.v-input', 'Full-text search max results').find('input').clear().type(value)
})
