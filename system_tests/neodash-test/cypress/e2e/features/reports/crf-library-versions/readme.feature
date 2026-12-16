@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests

Feature: CRF Library Versions - ReadMe

    As a user, I want to understand the CRF Library Versions report

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'CRF Library Versions' page is opened

    Scenario: User must be able to view the report guide
        Given The neoDash 'ReadMe' tab is selected
        Then The following set of neoDash reports are displayed
            | report |
            | Guide  |
