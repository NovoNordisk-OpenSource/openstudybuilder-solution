@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: Pre-Define - ReadMe

    As a user, I want to understand how to review a study's define.xml-style view

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Pre-Define' page is opened

    Scenario: User must be able to read the Pre-Define guide
        Given The neoDash 'ReadMe' tab is selected
        Then The following set of neoDash reports are displayed
            | report |
            | Guide  |
        And The panel 'Guide' displays 'Select a Study'
        And The panel 'Guide' displays 'Select a standard'
        And The panel 'Guide' displays 'Review datasets'
