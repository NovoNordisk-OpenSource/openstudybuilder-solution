@REQ_ID:novo-osb-urs-concept-definitions
@neodash_tests
Feature: ActivityItemClass - SDTM - Codelists - SDTM - ItemClasses

    As a user, I want to view codelists for SDTM domains and their Activity Item Classes

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'ActivityItemClass - SDTM - Codelists' page is opened

    Scenario: User must be able to view the SDTM - ItemClasses reports
        Given The neoDash 'SDTM - ItemClasses' tab is selected
        Then The following set of neoDash reports are displayed
            | report                     |
            | Select SDTM domain(s)      |
            | Codelists                 |
            | Terms in selected codelist |
