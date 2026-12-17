@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: Laboratory Data Specification - LAB Content

    As a user, I want to review and refine the study laboratory assessments

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Laboratory Data Specification' page is opened

    Scenario: User must be able to view the LAB content reports and controls
        Given The neoDash 'LAB Content' tab is selected
        Then The following set of neoDash reports are displayed
            | report                            |
            | TABLE 1: REMOVE unwanted lab assessments |
            | Reminder                          |
            | TABLE 2                           |
            | Removed Activity Instance         |
            | Select assessments to REMOVE      |
