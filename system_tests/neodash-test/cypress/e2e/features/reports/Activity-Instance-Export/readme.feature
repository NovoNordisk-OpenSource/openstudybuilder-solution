@REQ_ID:novo-osb-urs-status-versioning-study-definition
@neodash_tests
Feature: Activity Instance Export - ReadMe

    As a user, I want to understand the Activity Instance Export report

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Activity Instance Export' page is opened

    Scenario: User must be able to view the export guide
        Given The neoDash 'ReadMe' tab is selected
        Then The following set of neoDash reports are displayed
            | report |
            | Guide  |
