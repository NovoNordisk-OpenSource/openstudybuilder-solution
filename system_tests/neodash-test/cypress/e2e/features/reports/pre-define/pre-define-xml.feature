@REQ_ID:novo-osb-urs-status-versioning-library-elements
@neodash_tests
Feature: Pre-Define - Pre-Define.xml

    As a user, I want to review the datasets, variables, and controlled terminology for a study

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Pre-Define' page is opened

    Scenario: User must be able to view the study, standard, datasets, and codelist reports
        Given The neoDash 'Pre-Define.xml' tab is selected
        Then The following set of neoDash reports are displayed
            | report                              |
            | Study -                            |
            | Standard selection                 |
            | Datasets - Using                   |
            | Using                              |
            | Codelist/Terms -                   |
            | Select SDTM CT version             |
            | Select study version or subpart -  |
            | Filter Study                       |
            | Filter subpart for -               |
