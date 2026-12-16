@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: Laboratory Data Specification - Lab Data Spec Metadata

    As a user, I want to select a study and laboratory specification version
    before preparing the laboratory data specification

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Laboratory Data Specification' page is opened

    Scenario: User must be able to view the metadata reports
        Given The neoDash 'Lab Data Spec Metadata' tab is selected
        Then The following set of neoDash reports are displayed
            | report                              |
            | Instructions                        |
            | Select Study (required)             |
            | Select lab specification version    |
            | Search for a Project                |
            | Search for a Study                  |
