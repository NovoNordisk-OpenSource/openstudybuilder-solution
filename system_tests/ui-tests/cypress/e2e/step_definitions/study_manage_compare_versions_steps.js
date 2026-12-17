const { Given, When, Then } = require("@badeball/cypress-cucumber-preprocessor");

Given('User is presented with correct title for study version compare page', () => {
    cy.readFile('cypress/fixtures/study_metadata.json').then(data => {
        cy.get('.page-title').should('contain.text', `Compare Study Versions (CDISC DEV-${data.studyNumber})`)
    })
})

Given('User selects {string} as Version A to compare from', (name) => cy.selectVSelect('comparison-version-a', name, false))

Given('User selects {string} as Version B to compare to', (name) => cy.selectVSelect('comparison-version-b', name, false))

Given('User clicks compare versions button', () => cy.clickButton('comparison-compare'))

Given('User turns on the show only differences switch', () => cy.get('[data-cy="comparison-show-only-differences"] input').check())

Given('The study versions comparison is loaded', () => {
    cy.get('.v-progress-linear').should('not.be.visible')
    cy.get('[data-cy="comparison-summary"]').should('be.visible')
})

Then('The study version comparison summary shows correct value of {string} items', (value) => {
    cy.contains('[data-cy="comparison-summary"] .v-chip__content', value).should('be.visible').should('have.text', value)
})

Then('The study version comparison summary do not show the unchanged items', () => {
    cy.contains('[data-cy="comparison-summary"] .v-chip__content', 'unchanged').should('not.exist')
})

Then('The study version comparison details shows correct value {string} for {string}', (value, name) => {
    cy.contains('.v-expansion-panel', name).contains('.v-chip__content', value).should('be.visible').should('have.text', value)
})

Then('The study version comparison details do not show {string} if nothing changed', (name) => {
    cy.contains('.v-expansion-panel', name).should('not.exist')
})

Then('The study version comparison details do not show value of unchanged items for {string}', (name) => {
    cy.contains('.v-expansion-panel', name).should('not.contain.text', 'unchanged')
})