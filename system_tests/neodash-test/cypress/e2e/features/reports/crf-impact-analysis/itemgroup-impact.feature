@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: CRF Impact Analysis - ItemGroup Impact

    As a user, I want to view the impact reports for an ItemGroup

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'CRF Impact Analysis' page is opened

    Scenario: User must be able to view the ItemGroup Impact reports
        Given The neoDash 'ItemGroup Impact' tab is selected
        Then The following set of neoDash reports are displayed
            | report                       |
            | Select ItemGroup             |
            | Select ItemGroup OID         |
            | Select ItemGroup Version     |
            | ItemGroup Details            |
            | Items in ItemGroup           |
            | Forms using ItemGroup        |
            | Collections using ItemGroup  |
            | Impact Summary               |
