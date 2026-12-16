@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: CRF Impact Analysis - Item Impact

    As a user, I want to view the impact reports for an item

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'CRF Impact Analysis' page is opened

    Scenario: User must be able to view the Item Impact reports
        Given The neoDash 'Item Impact' tab is selected
        Then The following set of neoDash reports are displayed
            | report                    |
            | Select an Item to analyze |
            | Select Item Identifier    |
            | Select Item Version       |
            | Item Details              |
            | ItemGroups using Item     |
            | Forms using Item          |
            | Collections using Item    |
            | Dependency Chain          |
            | Impact Summary            |
