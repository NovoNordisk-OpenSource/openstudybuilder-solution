@REQ_ID:novo-osb-urs-concept-definitions @skip_on_prv_val

Feature: Library - Concepts - Activities - Activities - Search
    As a user, I want to manage every Activities in the Concepts Library

    Background: User must be logged in
        Given The user is logged in
        Then The '/library/activities/activities' page is opened
    
    Scenario: [Test data] User must be able to prepare test data before tests
        When [API] First activity for search test is created
        And [API] Activity is approved
        And [API] Second activity for search test is created
        And [API] Activity is approved

    @smoke_test
    Scenario: [Table][Search][Postive case] User must be able to search created activity
        When [API] First activity for search test is created
        When [API] First activity for search test is created
        And User sets status filter to 'draft'
        Then Activity is searched for and found
        And The existing item is searched for by partial name
        Then More than one result is found 

    Scenario: [Table][Search][Negative case] User must be able to search not existing activity and table will correctly filtered
        When The not existing item is searched for
        Then The item is not found and table is correctly filtered

    Scenario: [Table][Search][Filtering] User must be able to combine search and filters to narrow table results
        When User sets status filter to 'final'
        And The existing item is searched for by partial name
        And More than one result is found
        And [API] Activity is created
        And [API] Activity is created
        And User sets status filter to 'draft'
        And User searches for 'API_Activity' without checking the result
        Then More than one result is found
    
    Scenario: [Table][Search][Case sensitivity] User must be able to search item ignoring case sensitivity
        When The existing item in search by lowercased name
        And More than one result is found

    Scenario: [Advanced search][Functions availability] User must be able to see all available functions of advanced search for activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
        And User switches the whole words only switch on
        And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
        And Advanced search can be performed on 6 columns
        And Field 'Activity name' is selected by default in advanced search
        And Field 'Sentence case name' is enabled for selection in advanced search
        And Field 'Definition' is enabled for selection in advanced search
        And Field 'Abbreviation' is enabled for selection in advanced search
        And Field 'NCI Concept ID' is enabled for selection in advanced search
        And Field 'NCI Concept Name' is enabled for selection in advanced search
        And User switches to fulltext mode of advanced search
        And Advanced search can be performed on 6 columns
        And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
        And Field 'Activity name' is selected by default in advanced search
        And Field 'Sentence case name' is disabled for selection in advanced search
        And Field 'Definition' is disabled for selection in advanced search
        And Field 'Abbreviation' is disabled for selection in advanced search
        And Field 'NCI Concept ID' is disabled for selection in advanced search
        And Field 'NCI Concept Name' is disabled for selection in advanced search

    Scenario: [Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for library activities page
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field value 'Glucose Metabolism'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'

    Scenario: [Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for library activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User types in search field value 'E2E Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Album'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And No results are present the table
        And User types in search field value 'Albumin'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity name'

    Scenario: [Advanced search][Contains][Sentence case name] User must be able to use advanced search contains option (Sentence case name selection) for library activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Sentence case name'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'E2E Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'abdom'
        And User waits for the table
        And Column 'Sentence case name' which is used in advanced search is highlighted
        And More than one result is found
        And "abdomen" value is visible in the table first row in column 'Sentence case name'
        And User is presented with information that search is performed in 'Sentence case name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Sentence case name'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'abdom'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'abdomen'
        And User waits for the table
        And Column 'Sentence case name' which is used in advanced search is highlighted
        And Only one row is present
        And "abdomen" value is visible in the table first row in column 'Sentence case name'
        And User is presented with information that search is performed in 'Sentence case name'

    Scenario: [Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for library activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Defini'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Definition" value is visible in the table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'E2E Defini'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Definition'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Definition" value is visible in the table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'

    Scenario: [Advanced search][Contains][Abbreviation] User must be able to use advanced search contains option (Abbreviation selection) for library activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Abbreviation'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Abbreviat'
        And User waits for the table
        And Column 'Abbreviation' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Abbreviation" value is visible in the table first row in column 'Abbreviation'
        And User is presented with information that search is performed in 'Abbreviation'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Abbreviation'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'E2E Abbreviat'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Abbreviation'
        And User waits for the table
        And Column 'Abbreviation' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Abbreviation" value is visible in the table first row in column 'Abbreviation'
        And User is presented with information that search is performed in 'Abbreviation'

    Scenario: [Advanced search][Contains][NCI Concept ID] User must be able to use advanced search contains option (NCI Concept ID selection) for library activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'NCI Concept ID'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E NCI i'
        And User waits for the table
        And Column 'NCI Concept ID' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E NCI id" value is visible in the table first row in column 'NCI Concept ID'
        And User is presented with information that search is performed in 'NCI Concept ID'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'NCI Concept ID'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'E2E NCI i'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E NCI id'
        And User waits for the table
        And Column 'NCI Concept ID' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E NCI id" value is visible in the table first row in column 'NCI Concept ID'
        And User is presented with information that search is performed in 'NCI Concept ID'

    Scenario: [Advanced search][Contains][NCI Concept Name] User must be able to use advanced search contains option (NCI Concept Name selection) for library activities page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'NCI Concept Name'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E NCI na'
        And User waits for the table
        And Column 'NCI Concept Name' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E NCI name" value is visible in the table first row in column 'NCI Concept Name'
        And User is presented with information that search is performed in 'NCI Concept Name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'NCI Concept Name'
        And User deselects to search in field 'Activity name'
        And User types in search field value 'E2E NCI na'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E NCI name'
        And User waits for the table
        And Column 'NCI Concept Name' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E NCI name" value is visible in the table first row in column 'NCI Concept Name'
        And User is presented with information that search is performed in 'NCI Concept Name'