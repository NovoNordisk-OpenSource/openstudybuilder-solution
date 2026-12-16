@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: Laboratory Data Specification - Visit

    As a user, I want to view the study visits associated with laboratory assessments

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Laboratory Data Specification' page is opened

    Scenario: User must be able to view the visit reports and controls
        Given The neoDash 'Visit' tab is selected
        Then The following set of neoDash reports are displayed
            | report                              |
            | Visits -                            |
            | Reminder                            |
            | Types of visits                     |
            | Include non - scheduled visit types |
            | Select Spec Type                    |
