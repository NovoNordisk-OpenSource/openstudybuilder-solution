@REQ_ID:novo-osb-urs-concept-definitions
@neodash_tests
Feature: ActivityItemClass - SDTM - Codelists - ReadMe

    As a user, I want to view the SDTM codelist guide

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'ActivityItemClass - SDTM - Codelists' page is opened

    Scenario: User must be able to view the codelist guide
        Given The neoDash 'ReadMe' tab is selected
        Then The following set of neoDash reports are displayed
            | report |
            | Guide  |
