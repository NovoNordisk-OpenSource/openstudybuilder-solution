@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: CRF Impact Analysis - ReadMe

    As a user, I want to view the CRF impact analysis guide

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'CRF Impact Analysis' page is opened

    Scenario: User must be able to view the impact guide
        Given The neoDash 'ReadMe' tab is selected
        Then The following set of neoDash reports are displayed
            | report |
            | Guide  |
