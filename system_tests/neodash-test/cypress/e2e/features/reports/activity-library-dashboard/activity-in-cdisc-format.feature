@REQ_ID:novo-osb-urs-concept-definitions
@neodash_tests
Feature: Activity Library Dashboard - Activity in CDISC Format

    As a user, I want to view the CDISC representations of activities and instances

    Background: User must be logged into the dashboard
        Given The user is logged in

    Scenario: User must be able to view the Activity in CDISC Format reports
        Given The neoDash 'Activity in CDISC Format' tab is selected
        Then The following set of neoDash reports are displayed
            | report                                        |
            | Select Activity                              |
            | Limit List (Search Activity Subgroup)        |
            | Selected Activity                            |
            | Activity as CDISC SDTM Dataset Specialization |
            | Select CDISC SDTM Version                    |
            | Activity as CDISC BC Concept                 |
            | Select Instance                              |
            | BC tabular view                              |
            | SDTM Specialization tabular view             |
            | Info                                         |
