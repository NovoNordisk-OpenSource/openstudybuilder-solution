@REQ_ID:novo-osb-urs-syntax-templates
@REQ_ID:novo-osb-urs-view-instantiations-syntax-templates
@neodash_tests
Feature: Syntax Template Dashboard - Pre-Instance Templates

    As a user, I want to view syntax templates used before an instance is created

    Background: User must be logged into the dashboard
        Given The user is logged in
        And The 'Syntax Template Dashboard' page is opened

    Scenario: User must be able to view pre-instance templates
        Given The neoDash 'Pre-Instance Templates' tab is selected
        Then The following set of neoDash reports are displayed
            | report                                                              |
            | Pre-instance Syntax Templates Using Selected Template Parameter and/or Value |
            | Selected Template Parameter and/or Value                            |
