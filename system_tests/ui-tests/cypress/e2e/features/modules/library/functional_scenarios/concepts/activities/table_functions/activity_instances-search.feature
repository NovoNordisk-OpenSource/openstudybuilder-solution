@REQ_ID:novo-osb-urs-concept-definitions @skip_on_prv_val
Feature: Library - Concepts - Activities - Activity Instances - Search
    As a user, I want to manage every Activity Instances in the Concepts Library
    
    Background: User must be logged in
        Given The user is logged in
        And The '/library/activities/activity-instances' page is opened
    
    Scenario: [Test data] User must be able to prepare test data before tests
        When [API] First activity instance for search test is created
        And [API] Activity Instance is approved
        And [API] Second activity instance for search test is created
        And [API] Activity Instance is approved

    @smoke_test
    Scenario: [Table][Search][Postive case] User must be able to search created activity instance
        When [API] First activity instance for search test is created
        And [API] Second activity instance for search test is created
        And User sets status filter to 'draft'
        Then Activity Instance is searched for and found
        And The existing item is searched for by partial name
        Then More than one result is found

    Scenario: [Table][Search][Negative case] User must be able to search not existing group and table will correctly filtered
        When The not existing item is searched for
        Then The item is not found and table is correctly filtered

    Scenario: [Table][Search][Case sensitivity] User must be able to search item ignoring case sensitivity
        When User sets status filter to 'all'
        And The existing item in search by lowercased name
        Then More than one result is found

    Scenario: [Advanced search][Functions availability] User must be able to see all available functions of advanced search for activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
        And User switches the whole words only switch on
        And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
        And Advanced search can be performed on 8 columns
        And Field 'Activity Instance' is selected by default in advanced search
        And Field 'Sentence case name' is enabled for selection in advanced search
        And Field 'Definition' is enabled for selection in advanced search
        And Field 'Abbreviation' is enabled for selection in advanced search
        And Field 'NCI Concept ID' is enabled for selection in advanced search
        And Field 'NCI Concept Name' is enabled for selection in advanced search
        And Field 'Topic code' is enabled for selection in advanced search
        And Field 'ADaM parameter code' is enabled for selection in advanced search
        And User switches to fulltext mode of advanced search
        And Advanced search can be performed on 8 columns
        And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
        And Field 'Activity Instance' is selected by default in advanced search
        And Field 'Sentence case name' is disabled for selection in advanced search
        And Field 'Definition' is disabled for selection in advanced search
        And Field 'Abbreviation' is disabled for selection in advanced search
        And Field 'NCI Concept ID' is disabled for selection in advanced search
        And Field 'NCI Concept Name' is disabled for selection in advanced search
        And Field 'Topic code' is disabled for selection in advanced search
        And Field 'ADaM parameter code' is disabled for selection in advanced search

    Scenario: [Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for library activity instances page
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field value 'E2E Instance Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity Instance' which is used in advanced search is highlighted
        And More than one result is found
        And 'Albumin' value is visible in the table first row in column 'Activity Instance'
        And User is presented with information that search is performed in 'Activity Instance'

    Scenario: [Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User types in search field value 'E2E Instance Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Album'
        And User waits for the table
        And Column 'Activity Instance' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity Instance'
        And User is presented with information that search is performed in 'Activity Instance'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And No results are present the table
        And User types in search field value 'Albumin'
        And User waits for the table
        And Column 'Activity Instance' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity Instance'

    Scenario: [Advanced search][Contains][Sentence case name] User must be able to use advanced search contains option (Sentence case name selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Sentence case name'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E Instance Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'albumi'
        And User waits for the table
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity Instance'
        And User is presented with information that search is performed in 'Sentence case name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Sentence case name'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'albumi'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'albumin'
        And User waits for the table
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity Instance'
        And User is presented with information that search is performed in 'Sentence case name'

    Scenario: [Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Instance Definition Se'
        And User waits for the table
        And More than one result is found
        And "SearchTest" value is visible in the table first row in column 'Activity Instance'
        And User is presented with information that search is performed in 'Definition'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E Instance Definition Se'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Instance Definition SearchTest'
        And User waits for the table
        And More than one result is found
        And "SearchTest" value is visible in the table first row in column 'Activity Instance'
        And User is presented with information that search is performed in 'Definition'

    Scenario: [Advanced search][Contains][NCI Concept ID] User must be able to use advanced search contains option (NCI Concept ID selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'NCI Concept ID'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Instance NCI i'
        And User waits for the table
        And Column 'NCI Concept ID' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Instance NCI id" value is visible in the table first row in column 'NCI Concept ID'
        And User is presented with information that search is performed in 'NCI Concept ID'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'NCI Concept ID'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E Instance NCI i'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Instance NCI id'
        And User waits for the table
        And Column 'NCI Concept ID' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Instance NCI id" value is visible in the table first row in column 'NCI Concept ID'
        And User is presented with information that search is performed in 'NCI Concept ID'

    Scenario: [Advanced search][Contains][NCI Concept Name] User must be able to use advanced search contains option (NCI Concept Name selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'NCI Concept Name'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Instance NCI na'
        And User waits for the table
        And Column 'NCI Concept Name' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Instance NCI name" value is visible in the table first row in column 'NCI Concept Name'
        And User is presented with information that search is performed in 'NCI Concept Name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'NCI Concept Name'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E Instance NCI na'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Instance NCI name'
        And User waits for the table
        And Column 'NCI Concept Name' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Instance NCI name" value is visible in the table first row in column 'NCI Concept Name'
        And User is presented with information that search is performed in 'NCI Concept Name'

    Scenario: [Advanced search][Contains][Topic code] User must be able to use advanced search contains option (Topic code selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Topic code'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E Instance Definition'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Top'
        And User waits for the table
        And Column 'Topic code' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Topic" value is visible in the table first row in column 'Topic code'
        And User is presented with information that search is performed in 'Topic code'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Topic code'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E Top'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E Topic'
        And User waits for the table
        And Column 'Topic code' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E Topic" value is visible in the table first row in column 'Topic code'
        And User is presented with information that search is performed in 'Topic code'

    Scenario: [Advanced search][Contains][ADaM parameter code] User must be able to use advanced search contains option (ADaM parameter code selection) for library activity instances page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'ADaM parameter code'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'Albumin'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E ADa'
        And User waits for the table
        And Column 'ADaM parameter code' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E ADaM" value is visible in the table first row in column 'ADaM parameter code'
        And User is presented with information that search is performed in 'ADaM parameter code'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'ADaM parameter code'
        And User deselects to search in field 'Activity Instance'
        And User types in search field value 'E2E ADa'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'E2E ADaM'
        And User waits for the table
        And Column 'ADaM parameter code' which is used in advanced search is highlighted
        And More than one result is found
        And "E2E ADaM" value is visible in the table first row in column 'ADaM parameter code'
        And User is presented with information that search is performed in 'ADaM parameter code'