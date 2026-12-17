@REQ_ID:novo-osb-urs-concept-definitions
@neodash_tests
Feature: ActivityItemClass - SDTM - Codelists - ItemClass - SDTM

    As a user, I want to view the SDTM codelists for Activity Item Classes

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'ActivityItemClass - SDTM - Codelists' page is opened

    Scenario: User must be able to view the ItemClass - SDTM reports
        Given The neoDash 'ItemClass - SDTM' tab is selected
        Then The following set of neoDash reports are displayed
            | report                                      |
            | SDTM information for                       |
            | Select one (or more) Activity Item Classes |
            | Filter on (or more) Instance Class         |
            | Possible domains                           |
            | Codelists                                  |
            | Terms in selected codelist                 |
