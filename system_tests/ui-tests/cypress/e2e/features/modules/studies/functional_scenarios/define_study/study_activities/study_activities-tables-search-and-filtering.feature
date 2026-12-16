@REQ_ID:novo-osb-urs-study-activity-soa
Feature: Studies - Define Study - Study Activities - Search and Filtering

    As a system user,
    I want the system to ensure [Scenario],
    So that I can make complete and consistent specification of study activities.

    Background: User is logged in and study has been selected
        Given The user is logged in
        And User selects study with id 'CDISC DEV-9876'

    Scenario: [Test data] User must be able to create test data
        And [API] Study Activity is created and approved
        And [API] Get SoA Group 'INFORMED CONSENT' id
        And [API] Activity is added to the selected study
        And Activity, Group And Subgroup names are fetch to be used in SoA
        And Activity, Group And Subgroup created via API names are fetch to be used in Study Activities tests
        When [API] First activity for search test is created
        And [API] Activity is approved
        And [API] Second activity for search test is created
        And [API] Activity is approved

    @smoke_test
    Scenario: [SoA][Table][Search][Positive case] User must be able to search study activity
        Given The page 'activities/soa' is opened for current study
        And Detailed SoA table is loaded
        And User expand table
        When User search study activity
        Then Activity is found in table

    Scenario: [SoA][Table][Search][Case sensitivity] User must be able to search study activity ingnoring case sensitivity
        Given The page 'activities/soa' is opened for current study
        And Detailed SoA table is loaded
        And User expand table
        When User search study activity in lowercase
        Then Activity is found in table

    Scenario: [SoA][Table][Search][Partial text] User must be able to search activity by only inputing 3 characters
        Given The page 'activities/soa' is opened for current study
        And Detailed SoA table is loaded
        And User expand table
        When User search study activity by partial name
        Then Activity is found in table

    Scenario: [SoA][Table][Search][Negative] User must be able to search non-existing study activity
        Given The page 'activities/soa' is opened for current study
        And Detailed SoA table is loaded
        When User search for activity with name 'xxx'
        Then No activities are found

    Scenario: [SoA][Table][Search][By subgroup] User must be able to search activity by activity subgroup
        Given The page 'activities/soa' is opened for current study
        And Detailed SoA table is loaded
        When User search study activity by subgroup
        Then Activity is found in table

    Scenario: [SoA][Table][Search][By group] User must be able to search activity by activity group
        Given The page 'activities/soa' is opened for current study
        And Detailed SoA table is loaded
        When User search study activity by group
        Then Activity is found in table

    @smoke_test
    Scenario: [Activity List][Table][Search][Positive case] User must be able to search study activity
        Given The page 'activities/list' is opened for current study
        And User waits for the table
        Then The Study Activity is searched by name and is found

    Scenario: [Activity List][Table][Search][Case sensitivity] User must be able to search study activity ingnoring case sensitivity
        Given The page 'activities/list' is opened for current study
        And User waits for the table
        Then The Study Activity is searched by lowercased name
        And The Study Activity is available in the first row of the table

    Scenario: [Activity List][Table][Search][Partial text] User must be able to search activity by only inputing 3 characters
        Given The page 'activities/list' is opened for current study
        And User waits for the table
        Then The Study Activity is searched by partial name and is found

    Scenario: [Activity List][Table][Search][Negative] User must be able to search non-existing study activity
        Given The page 'activities/list' is opened for current study
        And User waits for the table
        When The not existing item is searched for
        Then The item is not found and table is correctly filtered

    Scenario: [Activity List][Table][Search][By subgroup] User must be able to search activity by activity subgroup
        Given The page 'activities/list' is opened for current study
        And User waits for the table
        Then The Study Activity is searched by subgroup and is found

    Scenario: [Activity List][Table][Search][By group] User must be able to search activity by activity group
        Given The page 'activities/list' is opened for current study
        And User waits for the table
        Then The Study Activity is searched by group and is found

    Scenario: [Advanced search][Functions availability] User must be able to see all available functions of advanced search for activities selection from library
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
        And User switches the whole words only switch on
        And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
        And Advanced search can be performed on 3 columns
        And Field 'Activity' is selected by default in advanced search
        And Field 'Definition' is enabled for selection in advanced search
        And Field 'Abbreviation' is enabled for selection in advanced search
        And User switches to fulltext mode of advanced search
        And Advanced search can be performed on 3 columns
        And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
        And Field 'Activity' is selected by default in advanced search
        And Field 'Definition' is disabled for selection in advanced search
        And Field 'Abbreviation' is disabled for selection in advanced search

    Scenario: [Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for activities selection from library
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field of overlay window value 'Glucose Metabolism'
        And User waits for the table
        And No results are present the overlay table
        And User types in search field of overlay window value 'Alubmina'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And 'Albumin' value is visible in the overlay table first row in column 'Activity'
        And User is presented with information that search is performed in 'Activity'

    Scenario: [Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for activities selection from library
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User types in search field of overlay window value 'E2E Definition'
        And User waits for the table
        And No results are present the overlay table
        And User types in search field of overlay window value 'Album'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "Albumin" value is visible in the overlay table first row in column 'Activity'
        And User is presented with information that search is performed in 'Activity'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And No results are present the overlay table
        And User types in search field of overlay window value 'Albumin'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "Albumin" value is visible in the overlay table first row in column 'Activity'

    Scenario: [Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for activities selection from library
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity'
        And User types in search field of overlay window value 'Albumin'
        And User waits for the table
        And No results are present the overlay table
        And User types in search field of overlay window value 'E2E Defini'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "E2E Definition" value is visible in the overlay table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity'
        And User types in search field of overlay window value 'E2E Defini'
        And User waits for the table
        And No results are present the overlay table
        And User types in search field of overlay window value 'E2E Definition'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "E2E Definition" value is visible in the overlay table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'

    Scenario: [Advanced search][Contains][Abbreviation] User must be able to use advanced search contains option (Abbreviation selection) for activities selection from library
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Abbreviation'
        And User deselects to search in field 'Activity'
        And User types in search field of overlay window value 'Albumin'
        And User waits for the table
        And No results are present the overlay table
        And User types in search field of overlay window value 'E2E Abbreviat'
        And User waits for the table
        And Column 'Abbreviation' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "E2E Abbreviation" value is visible in the overlay table first row in column 'Abbreviation'
        And User is presented with information that search is performed in 'Abbreviation'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Abbreviation'
        And User deselects to search in field 'Activity'
        And User types in search field of overlay window value 'E2E Abbreviat'
        And User waits for the table
        And No results are present the overlay table
        And User types in search field of overlay window value 'E2E Abbreviation'
        And User waits for the table
        And Column 'Abbreviation' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "E2E Abbreviation" value is visible in the overlay table first row in column 'Abbreviation'
        And User is presented with information that search is performed in 'Abbreviation'
