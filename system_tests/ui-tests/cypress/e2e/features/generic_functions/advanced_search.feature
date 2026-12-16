@REQ_ID:novo-osb-urs-administrative-definitions

Feature: Global Preferences - Advanced Search

    Background: The user is logged in
        Given The user is logged in
        And User selects study with id 'CDISC DEV-9876'

    Scenario: [Contains] User must be able to set global preferences of advanced search as Contains 
        Given The '/administration/global-preferences' page is opened
        And User selects default search mode as 'Contains'
        And The button with text 'Save' is clicked
        And The pop up displays 'Global preferences updated' 
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And User types in search field value 'Album'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And User types in search field of overlay window value 'Album'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "Albumin" value is visible in the overlay table first row in column 'Activity'
        And User is presented with information that search is performed in 'Activity'

    Scenario: [Whole words only] User must be able to set global preferences of advanced search as Whole words only 
        Given The '/administration/global-preferences' page is opened
        And User selects default search mode as 'Whole words only'
        And The button with text 'Save' is clicked
        And The pop up displays 'Global preferences updated'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And The whole words only switch is selected by default
        And User types in search field value 'Album'
        And No results are present the table
        And User waits for the table
        And User types in search field value 'Albumin'
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And The whole words only switch is selected by default
        And User types in search field of overlay window value 'Album'
        And No results are present the overlay table
        And User waits for the table
        And User types in search field of overlay window value 'Albumin'
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "Albumin" value is visible in the overlay table first row in column 'Activity'

    Scenario: [Full-text] User must be able to set global preferences of advanced search as Full-text
        Given The '/administration/global-preferences' page is opened
        And User selects default search mode as 'Full-text'
        And The button with text 'Save' is clicked
        And The pop up displays 'Global preferences updated'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And Fulltext mode of advanced search is selected by default
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And Fulltext mode of advanced search is selected by default
        And User types in search field of overlay window value 'Alubmina'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And 'Albumin' value is visible in the overlay table first row in column 'Activity'
        And User is presented with information that search is performed in 'Activity'

    Scenario: [Full-text][Search result limit] User must be able to set global preferences of advanced search Full-text results limit
        Given The '/administration/global-preferences' page is opened
        And User sets max number of results from full-text advanced search 1
        And The button with text 'Save' is clicked
        And The pop up displays 'Global preferences updated'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And Only one row is present
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'
        Given The '/administration/global-preferences' page is opened
        And User sets max number of results from full-text advanced search 200
        And The button with text 'Save' is clicked
        And The pop up displays 'Global preferences updated'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'

    Scenario: [Contains] User must be able to set user preferences of advanced search as Contains
        Given The '/' page is opened
        And User clicks settings button
        And User selects default search mode as 'Contains'
        And The button with text 'Save' is clicked
        And The confirmation dilog is no longer available
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And User types in search field of overlay window value 'Album'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And "Albumin" value is visible in the overlay table first row in column 'Activity'
        And User is presented with information that search is performed in 'Activity'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And User types in search field value 'Album'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'

    Scenario: [Whole words only] User must be able to set user preferences of advanced search as Whole words only 
        Given The '/' page is opened
        And User clicks settings button
        And User selects default search mode as 'Whole words only'
        And The button with text 'Save' is clicked
        And The confirmation dilog is no longer available
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And The whole words only switch is selected by default
        And User types in search field of overlay window value 'Album'
        And No results are present the overlay table
        And User waits for the table
        And User types in search field of overlay window value 'Albumin'
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
         And "Albumin" value is visible in the overlay table first row in column 'Activity'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And Contains mode of advanced search is selected by default
        And The whole words only switch is selected by default
        And User types in search field value 'Album'
        And No results are present the table
        And User waits for the table
        And User types in search field value 'Albumin'
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And "Albumin" value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'

    Scenario: [Full-text] User must be able to set user preferences of advanced search as Full-text
        Given The '/' page is opened
        And User clicks settings button
        And User selects default search mode as 'Full-text'
        And The button with text 'Save' is clicked
        And The confirmation dilog is no longer available
        Given The page 'activities/list' is opened for current study
        When Study activity add button is clicked
        And Activity from library is selected
        And Form continue button is clicked
        When User expands the advanced search options
        And Fulltext mode of advanced search is selected by default
        And User types in search field of overlay window value 'Alubmina'
        And User waits for the table
        And Column 'Activity' which is used in advanced search is highlighted
        And More than one result is found in the overlay table
        And 'Albumin' value is visible in the overlay table first row in column 'Activity'
        And User is presented with information that search is performed in 'Activity'
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And Fulltext mode of advanced search is selected by default
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'

    Scenario: [Full-text][Search result limit] User must be able to set user preferences of advanced search Full-text results limit
        Given The '/' page is opened
        And User clicks settings button
        And User sets max number of results from full-text advanced search 1
        And The button with text 'Save' is clicked
        And The confirmation dilog is no longer available
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And Only one row is present
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'
        Given The '/' page is opened
        And User clicks settings button
        And User sets max number of results from full-text advanced search 200
        And The button with text 'Save' is clicked
        And The confirmation dilog is no longer available
        And The '/library/activities/activities' page is opened
        When User expands the advanced search options
        And User switches to fulltext mode of advanced search
        And User types in search field value 'Alubmina'
        And User waits for the table
        And Column 'Activity name' which is used in advanced search is highlighted
        And More than one result is found
        And 'Albumin' value is visible in the table first row in column 'Activity name'
        And User is presented with information that search is performed in 'Activity name'