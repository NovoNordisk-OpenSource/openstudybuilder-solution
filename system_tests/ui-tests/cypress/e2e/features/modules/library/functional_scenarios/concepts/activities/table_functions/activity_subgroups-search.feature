@REQ_ID:novo-osb-urs-concept-definitions

Feature: Library - Concepts - Activities - Activity Subgroups - Search
    As a user, I want to manage every Activity Subgroups in the Concepts Library
    
    Background: User must be logged in
        Given The user is logged in
        And The '/library/activities/activity-subgroups' page is opened
    
    Scenario: [Test data] User must be able to prepare test data before tests
        When [API] First activity subgroup for search test is created
        And [API] Activity subgroup is approved
        And [API] Second activity subgroup for search test is created
        And [API] Activity subgroup is approved

    @smoke_test
    Scenario: [Table][Search][Postive case] User must be able to search created group
        When [API] First activity subgroup for search test is created
        When [API] First activity subgroup for search test is created
        And User sets status filter to 'draft'
        Then Activity subgroup is searched for and found
        And The existing item is searched for by partial name
        Then More than one result is found 

    Scenario: [Table][Search][Negative case] User must be able to search not existing group and table will correctly filtered
        When The not existing item is searched for
        Then The item is not found and table is correctly filtered

    Scenario: [Table][Search][Filtering] User must be able to combine search and filters to narrow table results
        When User sets status filter to 'final'
        And The existing item is searched for by partial name
        And More than one result is found
        And [API] Activity subgroup is created
        And [API] Activity subgroup is created
        And User sets status filter to 'draft'
        And User searches for 'API_SubGroup' without checking the result
        Then More than one result is found

    Scenario: [Table][Search][Case sensitivity] User must be able to search item ignoring case sensitivity
        When The existing item in search by lowercased name
        And More than one result is found

    Scenario: [Advanced search][Functions availability] User must be able to see all available functions of advanced search for activity subgroups page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
        And User switches the whole words only switch on
        And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
        And Advanced search can be performed on 6 columns
        And Field 'Activity subgroup' is selected by default in advanced search
        And Field 'Sentence case name' is enabled for selection in advanced search
        And Field 'Definition' is enabled for selection in advanced search
        And Field 'Abbreviation' is enabled for selection in advanced search
        And Field 'NCI Concept ID' is enabled for selection in advanced search
        And Field 'NCI Concept Name' is enabled for selection in advanced search
        And Fulltext mode of advanced search is not available

    Scenario: [Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for library activity subgroups page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User types in search field value 'E2E Group Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Adverse Eve'
        And User waits for the table
        And Column 'Activity subgroup' which is used in advanced search is highlighted
        And Only one row is present
        And "Adverse Event" value is visible in the table first row in column 'Activity subgroup'
        And User is presented with information that search is performed in 'Activity subgroup'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And No results are present the table
        And User types in search field value 'Adverse Event'
        And User waits for the table
        And Column 'Activity subgroup' which is used in advanced search is highlighted
        And Only one row is present
        And "Adverse Event" value is visible in the table first row in column 'Activity subgroup'

    Scenario: [Advanced search][Contains][Sentence case name] User must be able to use advanced search contains option (Sentence case name selection) for library activity subgroups page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Sentence case name'
        And User deselects to search in field 'Activity subgroup'
        And User types in search field value 'E2E Group Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'adverse eve'
        And User waits for the table
        And Column 'Sentence case name' which is used in advanced search is highlighted
        And Only one row is present
        And "adverse event" value is visible in the table first row in column 'Sentence case name'
        And User is presented with information that search is performed in 'Sentence case name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Sentence case name'
        And User deselects to search in field 'Activity subgroup'
        And User types in search field value 'adverse eve'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'adverse event'
        And User waits for the table
        And Column 'Sentence case name' which is used in advanced search is highlighted
        And Only one row is present
        And "adverse event" value is visible in the table first row in column 'Sentence case name'
        And User is presented with information that search is performed in 'Sentence case name'

    Scenario: [Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for library activity subgroups page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity subgroup'
        And User types in search field value 'Adverse Event'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Group Defini'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Group Definition" value is visible in the table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity subgroup'
        And User types in search field value 'E2E Group Defini'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Group Definition'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Group Definition" value is visible in the table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'

    Scenario: [Advanced search][Contains][Abbreviation] User must be able to use advanced search contains option (Abbreviation selection) for library activity subgroups page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Abbreviation'
        And User deselects to search in field 'Activity subgroup'
        And User types in search field value 'Adverse Event'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Group Abbreviat'
        And User waits for the table
        And Column 'Abbreviation' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Group Abbreviation" value is visible in the table first row in column 'Abbreviation'
        And User is presented with information that search is performed in 'Abbreviation'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Abbreviation'
        And User deselects to search in field 'Activity subgroup'
        And User types in search field value 'E2E Group Abbreviat'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Group Abbreviation'
        And User waits for the table
        And Column 'Abbreviation' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Group Abbreviation" value is visible in the table first row in column 'Abbreviation'
        And User is presented with information that search is performed in 'Abbreviation'
