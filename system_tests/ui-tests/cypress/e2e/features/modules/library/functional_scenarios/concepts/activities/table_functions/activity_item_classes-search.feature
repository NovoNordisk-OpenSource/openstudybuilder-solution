@REQ_ID:novo-osb-urs-concept-definitions

Feature: Library - Concepts - Activities - Activity Item Classes - Search
    As a user, I want to manage every Activities in the Concepts Library

    Background: User must be logged in
        Given The user is logged in
        And The '/library/activities/activity-item-classes' page is opened

    @smoke_test
    Scenario: [Table][Search][Postive case] User must be able to search created activity instance
        Then Activity Item class is searched for and found
        And Activity Item class is searched for by partial name
        Then More than one result is found

    Scenario: [Table][Search][Negative case] User must be able to search not existing group and table will correctly filtered
        When The not existing item is searched for
        Then The item is not found and table is correctly filtered

    Scenario: [Table][Search][Filtering] User must be able to combine search and filters to narrow table results
        And The user filters table by status 'Final'
        And Activity Item class is searched for by partial name
        Then More than one result is found

    Scenario: [Advanced search][Functions availability] User must be able to see all available functions of advanced search for activity item classes page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
        And User switches the whole words only switch on
        And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
        And Advanced search can be performed on 4 columns
        And Field 'Name' is selected by default in advanced search
        And Field 'Definition' is enabled for selection in advanced search
        And Field 'Label' is enabled for selection in advanced search
        And Field 'NCI code' is enabled for selection in advanced search
        And Fulltext mode of advanced search is not available

    Scenario: [Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for activity item classes page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User types in search field value 'Start Date and Time of Visit'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'visit_start_dat'
        And User waits for the table
        And Column 'Name' which is used in advanced search is highlighted
        And Only one row is present
        And "visit_start_datetime" value is visible in the table first row in column 'Name'
        And User is presented with information that search is performed in 'Name'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And No results are present the table
        And User types in search field value 'visit_start_datetime'
        And User waits for the table
        And Column 'Name' which is used in advanced search is highlighted
        And Only one row is present
        And "visit_start_datetime" value is visible in the table first row in column 'Name'

    Scenario: [Advanced search][Contains][Definition] User must be able to use advanced search contains option (definition selection) for activity item classes page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Name'
        And User types in search field value 'visit_start_datetime'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Start date/ti'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found
        And "Start date/time" value is visible in the table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Definition'
        And User deselects to search in field 'Name'
        And User types in search field value 'Start date/ti'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Start date/time'
        And User waits for the table
        And Column 'Definition' which is used in advanced search is highlighted
        And More than one result is found
        And "Start date/time" value is visible in the table first row in column 'Definition'
        And User is presented with information that search is performed in 'Definition'

    Scenario: [Advanced search][Contains][Label] User must be able to use advanced search contains option (Label selection) for activity item classes page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'Label'
        And User deselects to search in field 'Name'
        And User types in search field value 'visit_start_datetime'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Start Date and Ti'
        And User waits for the table
        And Column 'Label' which is used in advanced search is highlighted
        And More than one result is found
        And "Start Date and Time" value is visible in the table first row in column 'Label'
        And User is presented with information that search is performed in 'Label'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'Label'
        And User deselects to search in field 'Name'
        And User types in search field value 'Start Date and Ti'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'Start Date and Time of Visit'
        And User waits for the table
        And Column 'Label' which is used in advanced search is highlighted
        And Only one row is present
        And "Start Date and Time of Visit" value is visible in the table first row in column 'Label'
        And User is presented with information that search is performed in 'Label'

    Scenario: [Advanced search][Contains][NCI code] User must be able to use advanced search contains option (NCI code selection) for activity item classes page
        When User expands the advanced search options
        And User switches to contains mode of advanced search
        And User switches the whole words only switch off
        And User selects to search in field 'NCI code'
        And User deselects to search in field 'Name'
        And User types in search field value 'visit_start_datetime'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'C8343'
        And User waits for the table
        And Column 'NCI code' which is used in advanced search is highlighted
        And More than one result is found
        And "C8343" value is visible in the table first row in column 'NCI code'
        And User is presented with information that search is performed in 'NCI code'
        When User expands the advanced search options
        And User switches the whole words only switch on
        And User selects to search in field 'NCI code'
        And User deselects to search in field 'Name'
        And User types in search field value 'C8343'
        And User waits for the table
        And No results are present the table
        And User types in search field value 'C83436'
        And User waits for the table
        And Column 'NCI code' which is used in advanced search is highlighted
        And Only one row is present
        And "C83436" value is visible in the table first row in column 'NCI code'
        And User is presented with information that search is performed in 'NCI code'
