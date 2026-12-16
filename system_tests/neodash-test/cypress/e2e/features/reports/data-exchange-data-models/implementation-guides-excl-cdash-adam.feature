@neodash_tests
Feature: Data Exchange Data Models - Implementation Guides - Excl. CDASH and ADaM

    As a user, I want to view the implementation guides that exclude CDASH and ADaM

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Data Exchange Data Models' page is opened

    Scenario: User must be able to view the implementation guide reports
        Given The neoDash 'Implementation Guides - Excl. CDASH&ADaM' tab is selected
        Then The following set of neoDash reports are displayed
            | report                            |
            | Available Guides                  |
            | Versions -                        |
            | Datasets -                        |
            | Variables -                       |
            | Available in Sponsor Models       |
            | Sponsor Model Version of Variable |
