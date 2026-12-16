@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: CRF Impact Analysis - Form Impact

    As a user, I want to view the impact reports for a form

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'CRF Impact Analysis' page is opened

    Scenario: User must be able to view the Form Impact reports
        Given The neoDash 'Form Impact' tab is selected
        Then The following set of neoDash reports are displayed
            | report                    |
            | Select Form               |
            | Select Form OID           |
            | Select Form Version       |
            | Form Details              |
            | ItemGroups in Form        |
            | All Items in Form         |
            | Collections using Form    |
            | Impact Summary            |
